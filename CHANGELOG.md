# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2026-11-28 — versão final (Code Freeze da Sprint 12)

### Adicionado
- Medição da CPU do processo gerador em cada janela de métricas (antes registrada como 0).
- Rota `/capacity` no alvo de laboratório (`scripts/qa/target.py`): 8 trabalhadores de 25 ms, latência cresce com a fila.
- Roteiro automático `scripts/sprint12/RODAR-SPRINT12.bat`: sobe o ambiente, roda os testes, coleta dados reais, treina, aprova o modelo e gera a comparação das três estratégias.
- Manual do Usuário, Manual Técnico, ficha do modelo e do conjunto de dados, relatórios das Sprints 11 e 12, planejamento dos vídeos e roteiro do ensaio.
- Evidências da Sprint 12 em `docs/evidences/sprint-12/`.

### Alterado
- Versão 1.0.0 no backend, frontend, contrato OpenAPI e interface ("Versão final · 1.0.0").
- Texto da área Relatórios com os nomes das estratégias em português.
- README com as seções das Sprints 07, 10, 11 e 12 e estrutura de pastas atual.

### Corrigido
- Imports não utilizados e variável de laço sem uso apontados pela revisão estática.
- `.gitignore` passa a ignorar `test-results/`, dumps de backup e cópias de artefatos.

## [1.0.0-rc.1] - 2026-11-15 — Release Candidate (Sprint 10)

- Encerramento seguro e recuperação de execuções após queda abrupta.
- Validador `check-db` do esquema final; contrato OpenAPI com 50 operações.
- Situações e estratégias em português na interface; 197 testes backend e 14 frontend.
