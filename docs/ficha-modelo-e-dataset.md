# Ficha do modelo e descrição do conjunto de dados

Documento exigido pelo RNF14. Descreve o `DegradationRiskModel` implementado em
`backend/app/modules/intelligence/` na versão 1.0.0. Os valores numéricos
de uma versão específica (métricas, hashes, contagens e limiar) ficam registrados
na própria tabela `model_versions` e são exibidos em **Modelos locais**.

## Finalidade

Estimar, a cada janela de métricas, a probabilidade de a aplicação sob teste
violar o limite de latência P95 ou de taxa de erro configurado no cenário nas
**cinco janelas seguintes** (cerca de 10 s nominais). A probabilidade é usada
somente pelo controlador adaptativo da estratégia IA híbrida para manter ou
reduzir a concorrência. O modelo não decide sozinho: sem versão aprovada ou em
caso de falha, o controle continua por regras.

**Uso fora do escopo:** prever falhas de produção, comparar aplicações diferentes
daquelas que geraram os dados ou substituir monitoramento real.

## Conjunto de dados

| Item | Descrição |
|---|---|
| Origem | Janelas persistidas em `metric_windows` pelo próprio motor do LoadForge |
| Execuções elegíveis | Somente `test_executions` com situação **COMPLETED** |
| Unidade de amostra | Uma janela atual com as cinco janelas seguintes disponíveis |
| Filtros | Descarta sequências com janela menor que 1.900 ms, sem requisições ou com lacunas na numeração |
| Ordem | Ordenação pelo fim da observação (`observed_at`), execução e sequência |
| Identificação | `dataset_sha256` registra o hash canônico das amostras usadas |
| Dados pessoais | Não há: apenas métricas agregadas de desempenho |

### Características (12)

| Característica | Unidade | Observação |
|---|---|---|
| `concurrency` | requisições simultâneas | Concorrência aplicada na janela |
| `throughput_rps` | req/s | Requisições concluídas por segundo observado |
| `latency_p50_ms`, `latency_p95_ms`, `latency_p99_ms` | ms | Percentis da janela (relógio monotônico do event loop) |
| `error_rate` | 0–1 | Erros e timeouts sobre o total |
| `timeout_count` | contagem | Timeouts da janela |
| `cpu_percent` | % | CPU do processo gerador na janela (`process_time` ÷ tempo de parede ÷ núcleos), desde a versão 1.0.0 |
| `memory_mb` | MB | Pico de memória residente do processo gerador (`ru_maxrss`) |
| `throughput_trend`, `latency_p95_trend`, `error_rate_trend` | diferença | Variação em relação à janela anterior |

### Rótulo

`degraded_within_horizon = 1` quando, em qualquer uma das cinco janelas futuras,
`latency_p95_ms >= p95_limit_ms` **ou** `error_rate >= error_rate_limit` da
execução. A queda de throughput citada no planejamento inicial não é usada como
rótulo; o throughput permanece como característica.

## Treinamento e seleção

| Etapa | Implementação |
|---|---|
| Mínimo | 20 amostras e presença das duas classes em treino, validação e teste |
| Divisão | Cronológica 60/20/20 com exclusão de rótulos que cruzam a fronteira (`chronological-60-20-20-purged`) |
| Candidato 1 | `StandardScaler` + `LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)` |
| Candidato 2 | `RandomForestClassifier(n_estimators=120, max_depth=8, class_weight="balanced", random_state=42)` |
| Limiar | Escolhido apenas na validação entre 0,20 e 0,80 (passo 0,05), priorizando recall ≥ 0,80 |
| Seleção | Melhor F1 na validação; recall e precisão como desempate |
| Avaliação final | Precisão, recall, F1, acurácia e falsos positivos no teste reservado |
| Aprovação | Somente com recall ≥ **0,80**; uma única versão `APPROVED`; a anterior vira `RETIRED` |
| Artefato | Arquivo joblib local em `LOADFORGE_MODEL_DIR`, com SHA-256, versão e esquema de atributos conferidos antes da carga |

## Métricas e resultados registrados

| Registro | Resultado | Interpretação |
|---|---|---|
| Sprint 05, candidato `lf-20261003205134324294` (Random Forest) | F1 0,82609; recall 0,70370; acurácia 0,82979 | Alvo local controlado; abaixo da meta de recall atual, não seria aprovável hoje |
| Sprints 06–10 | Comparações executadas sem modelo aprovado (fallback) | Comprovam integração, não ganho da IA |

Metas do plano: F1 ≥ 0,75, recall ≥ 0,80 e inferência < 100 ms por janela.
A latência de cada inferência é gravada em `risk_predictions.inference_latency_ms`.

## Limitações e riscos

- Os dados vêm de alvos locais e ensaios curtos; o modelo não generaliza para outras aplicações sem nova coleta.
- `cpu_percent` mede o processo do LoadForge, não o alvo; modelos treinados antes da 1.0.0 viam esse valor sempre como 0.
- Ainda não há campanha com modelo aprovado e repetições suficientes para medir antecedência e ganho em relação às regras.
- O hash garante integridade em relação ao registro; não torna seguro um arquivo joblib de terceiros.

## Reprodutibilidade

Semente `42`, divisão cronológica determinística, hash do conjunto, hash do
artefato, parâmetros e métricas persistidos em `model_versions`. Para reproduzir:
executar cenários autorizados até haver amostras suficientes e acionar
`POST /intelligence/models/train` (ou **Treinar nova versão** na interface).
