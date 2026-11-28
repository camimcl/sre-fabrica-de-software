# Relatório da Sprint 12 — LoadForge v1.0.0 (versão final)

Grupo 21 · Fábrica de Software · Turma CC8NB
Repositório: https://github.com/camimcl/sre-fabrica-de-software

## 1. Descrição da versão final

LoadForge 1.0.0 é um monólito modular com frontend React 19/Vite/TypeScript (Nginx, porta 5173), backend FastAPI (porta 8000) e PostgreSQL 16 (13 tabelas, migração Alembic `20261020_0007`). O sistema executa testes de carga com um motor assíncrono (asyncio + httpx), mede métricas em janelas de cerca de 2 s e compara três estratégias de concorrência: **FIXED**, **RULES** e **AI_HYBRID** (modelo scikit-learn local mais regras e *fallback*). A API tem 50 operações, perfis QA e VIEWER, e sobe com Docker Compose. Manuais e fichas estão em `docs/`.

## 2. Evidências dos módulos

Todas foram geradas no computador da PO (Windows + Docker) pelo script `RODAR-SPRINT12.bat`, e estão em `docs/evidences/sprint-12/`.

| Módulo | Evidência | Resultado |
|---|---|---|
| Infraestrutura | `servicos.txt`, `status.json` | api (healthy), db (healthy), frontend no ar |
| Banco de dados | `check-db.json` | `ok: true`, head `20261020_0007`, 13 tabelas, 33 *check constraints*, 0 problemas |
| Backend | `backend-tests.txt`, `pytest.xml` | **198 testes passaram** (1 aviso) |
| Frontend | `frontend-tests.txt` | 14/14 testes e *build* de produção concluído |
| Contrato da API | `backend-tests.txt` | referência da API confere com o OpenAPI |
| Motor de carga | `execucoes.csv`, `resumo.json` | 8 execuções de treino + 9 de comparação concluídas, 0 erros |
| Modelo de IA | `modelos.json` | 1 modelo APPROVED (ver seção 3) |
| Comparação | `comparacao.json/.csv/.pdf` | 3 execuções por estratégia (ver seção 3) |
| Relatório de execução | `relatorio-execucao-ia-hibrida.pdf`, `execucao-ia-hibrida-janelas.json` | 20 janelas com previsão de risco |
| CPU/memória | `cpu-memoria-por-estrategia.txt` | CPU medida por janela (≈2,2 %), memória ≈183–185 MB |

## 3. IA comprovada

Antes não havia comprovação porque nenhum modelo fora treinado com execuções reais nem usado em uma comparação. Nesta sprint:

1. Foram feitas 8 execuções FIXED (40 s, concorrência 2→40) contra o alvo controlado `/capacity`, que satura de verdade (limite 80 ms de P95).
2. O treino gerou 112 amostras (12 *features*, rótulo = violação de P95/erro nas 5 janelas seguintes, divisão cronológica 60/20/20 com purga). Foram avaliados regressão logística e *random forest*; o *random forest* foi aprovado com recall ≥ 0,80 (versão `lf-20261128200415223254`, artefato com SHA-256 `c05c7640…7046`).
3. A comparação rodou 3 repetições por estratégia nas mesmas condições (hash `a1e3712b…e4ab`).

| Estratégia | P95 médio (ms) | Conformidade (janelas dentro do limite) | Pico de concorrência | Vazão média (req/s) | Erros |
|---|---|---|---|---|---|
| FIXED | 74,33 | 60 % | 40 | 285,09 | 0 % |
| RULES | 57,65 | 100 % | 18 | 285,52 | 0 % |
| AI_HYBRID | 44,72 | 100 % | 16 | 285,38 | 0 % |

As três execuções AI_HYBRID tiveram `ai_predictions = 20` em 20 janelas e `model_version_id` preenchido (exemplo: 15 decisões INCREASE e 5 DECREASE), ou seja, a IA decidiu de fato, sem cair no *fallback*.

**Ressalvas honestas (devem constar na apresentação):**
- As métricas do modelo são perfeitas (1,0) porque o alvo é sintético e determinístico; isso não demonstra generalização para sistemas reais.
- A vazão foi praticamente igual nas três estratégias: o alvo limita a vazão, então o ganho está na latência, não na capacidade.
- O comparativo é descritivo; não há teste de significância. 3 repetições por estratégia.
- RULES já alcança 100 % de conformidade; a vantagem da IA sobre RULES é de P95 (≈ 13 ms menor) e concorrência menor, e é restrita a este cenário.

## 4. Registro da correção de bugs

| # | Problema | Correção | Verificação |
|---|---|---|---|
| 1 | `cpu_percent` das janelas ficava 0 (sem medição), zerando uma *feature* do modelo e o requisito RF06 | `engine.py`: CPU do processo por janela (`process_time`/`perf_counter`, normalizada por núcleos, limitada a 100) | teste `test_window_cpu_percent_is_measured_and_bounded`; valores ≈2,2 % em `cpu-memoria-por-estrategia.txt` |
| 2 | Alvo de teste não saturava, então a latência não crescia com a carga | `scripts/qa/target.py`: rota `/capacity` com semáforo (8) e 25 ms, servidor com threads | FIXED atinge P95 ≈74 ms e 8 janelas acima do limite |
| 3 | Conta QA: e-mail `.local` rejeitado e erro de aspas no PowerShell | cadastro pela API + `update users set role='QA'`; e-mail `qa.grupo21@loadforge.dev` | "Conta QA criada" no `execucao-windows.log` |
| 4 | `ParseError` no `run-sprint12.ps1` (chave `}` extra) | chave removida | execução completa com `status.json` zerado |
| 5 | Versão divergente entre arquivos | `1.0.0` em backend, frontend, OpenAPI, referência e UI | `check`: referência confere com OpenAPI |

**CI (GitHub Actions):** os jobs falham antes de iniciar (0 passos) com a mensagem "account is locked due to a billing issue". Não é falha de código: é bloqueio de cobrança da conta. Resolver em *GitHub → Settings → Billing and plans*; depois, reexecutar os *workflows*. Enquanto isso, a validação equivalente foi feita localmente (198 + 14 testes).

## 5. Versão congelada (Code Freeze)

- Versão: **v1.0.0**; branch de origem `release/v1.0.0`; tag `v1.0.0` e GitHub Release criadas após o merge.
- A partir da tag, só entram correções críticas, com novo patch (v1.0.1).
- Histórico em `CHANGELOG.md`.

## 6. Link do repositório

https://github.com/camimcl/sre-fabrica-de-software

## 7. Planejamento e andamento dos dois vídeos

Roteiros, cenas, tempos e legendas em `docs/planejamento-videos.md`: vídeo 16:9 de até 10 min (apresentação do projeto, demonstração e IA) e vídeo 9:16 para Instagram marcando @pryscillabgoncalves e @antenorparnaiba. Os vídeos não mostram a equipe na câmera: apenas o produto funcionando (gravação de tela), com narração em off e cartelas de texto.

**Andamento:** roteiros e planejamento prontos; gravação, edição e publicação **pendentes** (a cargo do grupo).

## 8. Registro do ensaio completo

Plano e cronograma em `docs/ensaio-apresentacao.md` e `docs/roteiro-apresentacao.md`.

**Andamento:** o ensaio com o grupo ainda **não foi realizado**. Após fazê-lo, registrar data, duração, participantes, problemas e ajustes na tabela do arquivo `docs/ensaio-apresentacao.md`.

## 9. Ajustes finais necessários

- Resolver o bloqueio de cobrança do GitHub e confirmar CI verde.
- Gravar e publicar os dois vídeos; preencher os links.
- Realizar e registrar o ensaio.
- Conferir prints da interface (login, projetos, execução ao vivo, comparação, modelo) com o sistema rodando em http://127.0.0.1:5173.
- Entrega do PDF único (Sprints 1–12) pelo Scrum Master, com nome `Grupo21_LoadForge_...`.
