"""Roteiro automático da Sprint 12: dados reais, treino, aprovação e comparação.

Executa dentro de um contêiner python na rede do Docker Compose e usa apenas a
API pública do LoadForge (mesmas regras da interface). Gera as evidências em
/out (docs/evidences/sprint-12 no repositório).

Variáveis: LF_API (padrão http://api:8000), LF_EMAIL, LF_PASSWORD,
LF_TARGET (padrão http://loadforge-target:8080).
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = os.environ.get('LF_API', 'http://api:8000')
TARGET = os.environ.get('LF_TARGET', 'http://loadforge-target:8080')
OUT = Path(os.environ.get('LF_OUT', '/out'))
OUT.mkdir(parents=True, exist_ok=True)
TOKEN = ''
LOG = OUT / 'roteiro.log'

LOAD = {  # condições idênticas para treino e comparação
    'duration_seconds': 40,
    'initial_concurrency': 2,
    'max_concurrency': 40,
    'ramp_up_per_window': 2,
    'timeout_ms': 2000,
    'p95_limit_ms': 80,
    'error_rate_limit': 0.05,
}
TRAINING_RUNS = int(os.environ.get('LF_TRAINING_RUNS', '8'))
REPETITIONS = 3


def log(message: str) -> None:
    line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {message}"
    print(line, flush=True)
    with LOG.open('a', encoding='utf-8') as handle:
        handle.write(line + '\n')


def call(method: str, path: str, body: dict | None = None, raw: bool = False):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(API + path, data=data, method=method)
    request.add_header('Content-Type', 'application/json')
    if TOKEN:
        request.add_header('Authorization', f'Bearer {TOKEN}')
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = response.read()
            return payload if raw else (json.loads(payload) if payload else None)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors='replace')
        raise RuntimeError(f'{method} {path} -> {exc.code}: {detail}') from None


def save(name: str, content) -> None:
    path = OUT / name
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def wait_api() -> None:
    for _ in range(120):
        try:
            call('GET', '/health/ready')
            return
        except Exception:
            time.sleep(2)
    raise SystemExit('API não ficou pronta')


def run_execution(project: str, scenario: str) -> dict:
    base = f'/projects/{project}/scenarios/{scenario}/executions'
    execution = call('POST', base, {'authorization_acknowledged': True})
    call('POST', f"{base}/{execution['id']}/start")
    while True:
        time.sleep(3)
        current = call('GET', f"{base}/{execution['id']}")
        if current['status'] in ('COMPLETED', 'CANCELLED', 'FAILED'):
            break
    windows = call('GET', f"{base}/{execution['id']}/metric-windows")
    predictions = call('GET', f"{base}/{execution['id']}/risk-predictions")
    decisions = call('GET', f"{base}/{execution['id']}/control-decisions")
    p95 = [float(w['latency_p95_ms']) for w in windows]
    summary = {
        'id': current['id'],
        'strategy': current['strategy'],
        'status': current['status'],
        'model_version_id': current.get('model_version_id'),
        'windows': len(windows),
        'requests': sum(w['request_count'] for w in windows),
        'p95_mean_ms': round(statistics.mean(p95), 1) if p95 else None,
        'p95_max_ms': max(p95) if p95 else None,
        'windows_over_p95_limit': sum(1 for v in p95 if v >= LOAD['p95_limit_ms']),
        'max_concurrency': max((w['concurrency'] for w in windows), default=0),
        'ai_predictions': len(predictions),
        'decisions': {k: sum(1 for d in decisions if d['action'] == k) for k in ('INCREASE', 'HOLD', 'DECREASE')},
    }
    log(f"execução {summary['strategy']} {summary['id'][:8]} {summary['status']} "
        f"janelas={summary['windows']} p95_médio={summary['p95_mean_ms']} "
        f"acima_do_limite={summary['windows_over_p95_limit']} previsões_IA={summary['ai_predictions']}")
    return {'summary': summary, 'windows': windows, 'predictions': predictions, 'decisions': decisions}


def main() -> None:
    global TOKEN
    wait_api()
    TOKEN = call('POST', '/auth/login', {
        'email': os.environ['LF_EMAIL'], 'password': os.environ['LF_PASSWORD']})['access_token']
    log('login QA ok')

    project = call('POST', '/projects', {
        'name': f"Sprint 12 - evidências {datetime.now().strftime('%d/%m %H:%M')}",
        'description': 'Projeto gerado pelo roteiro da Sprint 12 contra o alvo local da equipe.'})
    pid = project['id']
    endpoint = call('POST', f'/projects/{pid}/endpoints', {
        'name': 'Alvo local com capacidade limitada',
        'base_url': f'{TARGET}/capacity',
        'http_method': 'GET',
        'authorization_confirmed': True,
        'authorization_evidence': 'Alvo da própria equipe (scripts/qa/target.py), rede interna do Docker.'})
    scenarios = {}
    for strategy, label in (('FIXED', 'Fixa'), ('RULES', 'Regras'), ('AI_HYBRID', 'IA híbrida')):
        scenarios[strategy] = call('POST', f'/projects/{pid}/scenarios', {
            'name': f'Capacidade 8 - {label}', 'endpoint_id': endpoint['id'], 'strategy': strategy, **LOAD})['id']
    log(f'projeto {pid} com endpoint e 3 cenários')

    results = {'project_id': pid, 'load': LOAD, 'training': [], 'comparison_runs': [], 'models': []}

    # 1. Coleta de dados reais para o treino (rampa contínua: normal -> degradação)
    model = None
    for round_number in range(3):
        for _ in range(TRAINING_RUNS if round_number == 0 else 4):
            results['training'].append(run_execution(pid, scenarios['FIXED'])['summary'])
        try:
            candidate = call('POST', '/intelligence/models/train')
        except RuntimeError as exc:
            log(f'treino recusado: {exc}')
            continue
        results['models'].append(candidate)
        log(f"modelo {candidate['version']} {candidate['algorithm']} recall={candidate['recall_score']} "
            f"f1={candidate['f1_score']} acurácia={candidate['accuracy_score']} amostras={candidate['training_sample_count']}")
        if float(candidate['recall_score']) >= 0.8:
            model = call('POST', f"/intelligence/models/{candidate['id']}/approve")
            log(f"modelo aprovado: {model['version']}")
            break
    save('modelos.json', call('GET', '/intelligence/models'))
    if model is None:
        save('resumo.json', results)
        log('NENHUM modelo atingiu recall 0,80; comparação não executada.')
        sys.exit(2)
    results['approved_model'] = model

    # 2. Comparação balanceada: 3 repetições de cada estratégia, com o modelo ativo
    runs = []
    for _ in range(REPETITIONS):
        for strategy in ('FIXED', 'RULES', 'AI_HYBRID'):
            run = run_execution(pid, scenarios[strategy])
            runs.append(run)
            results['comparison_runs'].append(run['summary'])
    hybrid = next(r for r in runs if r['summary']['strategy'] == 'AI_HYBRID')
    save('execucao-ia-hibrida-janelas.json', {k: hybrid[k] for k in ('summary', 'windows', 'predictions', 'decisions')})

    comparison = call('POST', f'/projects/{pid}/reports/comparisons', {
        'name': 'Sprint 12 - Fixa x Regras x IA híbrida (modelo aprovado)',
        'execution_ids': [r['summary']['id'] for r in runs]})
    results['comparison'] = comparison
    save('comparacao.json', comparison)
    save('comparacao.pdf', call('GET', f"/projects/{pid}/reports/comparisons/{comparison['id']}.pdf", raw=True))
    save('comparacao.csv', call('GET', f"/projects/{pid}/reports/comparisons/{comparison['id']}.csv", raw=True))

    sid = scenarios['AI_HYBRID']
    hid = hybrid['summary']['id']
    call('POST', f'/projects/{pid}/scenarios/{sid}/executions/{hid}/report')
    save('relatorio-execucao-ia-hibrida.pdf',
         call('GET', f'/projects/{pid}/scenarios/{sid}/executions/{hid}/report.pdf', raw=True))
    save('execucoes.csv', call('GET', f'/projects/{pid}/exports/executions.csv', raw=True))
    save('dashboard.json', call('GET', f'/projects/{pid}/dashboard'))
    save('resumo.json', results)
    log('roteiro concluído com sucesso')


if __name__ == '__main__':
    main()
