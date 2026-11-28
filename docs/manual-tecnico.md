# Manual Técnico

Este manual reúne as informações necessárias para compreender, instalar, executar e manter o LoadForge **1.0.0** (versão final, tag `v1.0.0`). As referências detalhadas permanecem no repositório e são indicadas em cada seção.

## Visão geral da arquitetura

O LoadForge é um **monólito modular** em um único repositório (monorepo). A interface React é servida por Nginx e consome uma API REST FastAPI. O backend concentra autenticação, cadastros, motor de carga, métricas, inteligência artificial, controle adaptativo, relatórios, exportações e auditoria. O PostgreSQL 16 armazena os dados transacionais e experimentais; os artefatos dos modelos de IA ficam em um diretório local persistente.

```text
Navegador
   │  HTTP
   ▼
Frontend React/Vite (Nginx, porta 5173) ── proxy /api ──►  API FastAPI (Uvicorn, porta 8000)
                                                           ├─ auth, projects, users
                                                           ├─ load_tests (cenários, execuções, motor asyncio/httpx)
                                                           ├─ metrics (janelas de ~2 s)
                                                           ├─ intelligence (dataset, treino, predição)
                                                           ├─ control (RulesController)
                                                           ├─ reports, dashboard, exports, audit
                                                           ├──► PostgreSQL 16 (13 tabelas + alembic_version)
                                                           ├──► Diretório de modelos (joblib + SHA-256)
                                                           └──► Aplicação autorizada sob teste
```

A escolha do monólito modular está registrada em `docs/architecture/decisions/ADR-001-modular-monolith.md`; a IA local com fallback, em `ADR-002-local-ai-and-fallback.md`. Diagramas editáveis (Mermaid) e exportações estão em `docs/diagrams/` (arquitetura, classes, MER, modelo relacional e os três painéis atualizados em `docs/diagrams/exports/sprint-09/`).

### Ciclo adaptativo (componente avançado)

1. **Coleta:** o motor assíncrono envia requisições e agrega cada janela (`MetricWindow`).
2. **Preparação:** `features_from_window` monta o vetor de 12 características, incluindo tendências.
3. **Inferência:** o `SklearnRiskPredictor` da versão aprovada retorna a probabilidade de degradação.
4. **Otimização:** o `RulesController` combina risco e métricas e decide aumentar, manter ou reduzir.
5. **Registro:** `RiskPrediction` e `ControlDecision` são persistidos com a versão do modelo.
6. **Relatório:** comparações e auditoria mostram quantas janelas usaram inferência ou fallback.

## Tecnologias, linguagens e bibliotecas

| Camada | Tecnologia | Versão / observação |
|---|---|---|
| Linguagens | Python, TypeScript, SQL | Python 3.11 (imagem) ou 3.12 (local) |
| API | FastAPI, Uvicorn, Pydantic | FastAPI ≥ 0.115; OpenAPI 3.1 |
| Persistência | PostgreSQL, SQLAlchemy 2, Alembic, psycopg 3 | PostgreSQL 16 |
| Motor de carga | asyncio, httpx | Respostas em streaming; pool acompanha o teto do cenário |
| IA local | scikit-learn 1.5, NumPy 1.26, SciPy 1.13, joblib | Sem API externa de IA |
| Relatórios | reportlab | Exportação PDF |
| Frontend | React 19, Vite 7.3, TypeScript 5.8 | Servido por Nginx 1.27 |
| Ambiente | Docker Compose v2 | Serviços `db`, `api`, `frontend` e `migrate` (opcional) |
| Testes | pytest; `node --test` | Backend com PostgreSQL; frontend sem dependências externas |
| Dependências | uv 0.11.20 (`uv.lock`), `requirements.lock` com hashes, `package-lock.json` | Builds reprodutíveis |
| CI | GitHub Actions (`.github/workflows/ci.yml`) | Backend+PostgreSQL, frontend, imagens Docker |

## Organização dos módulos e componentes

```text
backend/
  app/
    main.py               criação da API, rotas e ciclo de vida
    runtime.py            posse exclusiva do motor (advisory lock) e recuperação
    cli.py                create-qa, check-db, export-openapi
    api_documentation.py  descrições e exemplos do contrato OpenAPI
    core/                 configuração, segurança (PBKDF2, tokens), URL do banco, filtros
    db/                   base ORM, sessão, tipos e validador do esquema (check-db)
    modules/
      auth/               cadastro, login, sessão e usuários
      projects/           projetos, endpoints e regras de propriedade
      load_tests/         cenários, execuções, engine.py (motor) e target.py (snapshot do alvo)
      metrics/            MetricWindow
      intelligence/       dataset.py, training.py, predictor.py, rotas de modelos
      control/            contratos e RulesController
      reports/            relatórios individuais e comparações
      dashboard/          indicadores agregados
      exports/            CSV e PDF
      audit/              trilha de operações
  migrations/versions/    7 migrations Alembic (head 20261020_0007)
  tests/                  suíte pytest (unitários, integração e PostgreSQL)
frontend/
  src/App.tsx             autenticação, navegação, projetos, endpoints e usuários
  src/SprintFivePanel.tsx cenários, execuções, monitor adaptativo e modelos
  src/SprintSixReportsPanel.tsx  histórico, relatórios e comparações
  src/SprintSevenPanel.tsx dashboard, consultas, exportações e operações
  src/api.ts, download.ts, presentation.ts, query.ts  utilitários
  tests/                  testes node --test e roteiro de navegação
database/schema.sql       representação SQL equivalente às migrations
database/seeds/           dados fictícios de demonstração
scripts/                  exportação da referência da API, diagramas e laboratório de QA
docs/                     relatórios por sprint, manuais, API, diagramas e evidências
```

Os nomes `SprintFivePanel`, `SprintSixReportsPanel` e `SprintSevenPanel` são históricos (sprint em que o painel nasceu); a interface exibe títulos funcionais.

## Estrutura do banco de dados

PostgreSQL 16, revisão Alembic **20261020_0007**, 13 tabelas de aplicação, além de `alembic_version`. Chaves primárias UUID; 33 restrições CHECK; índices de consulta declarados também no ORM.

| Domínio | Tabelas | Principais vínculos |
|---|---|---|
| Identidade e configuração | `users`, `projects`, `endpoints` | Projeto → proprietário (`users`); endpoint → projeto |
| Carga e métricas | `test_scenarios`, `test_executions`, `metric_windows` | Cenário → projeto/endpoint; execução → cenário, com snapshot de parâmetros e alvo; janela → execução |
| Inteligência e controle | `model_versions`, `risk_predictions`, `control_decisions` | Previsão → janela e modelo (única por janela); decisão → janela e previsão opcional |
| Relatórios | `execution_reports`, `comparison_reports`, `comparison_report_executions` | Um relatório por execução; comparação ↔ execuções |
| Auditoria | `operation_logs` | Ator opcional (`SET NULL`); `entity_id` polimórfico sem FK |

Regras de integridade relevantes: um único modelo `APPROVED` (índice único parcial); exclusões com dependências retornam 409; o snapshot da execução preserva o histórico após edições do cenário. O comando `python -m app.cli check-db` confere revisão, tabelas, colunas, tipos, nulabilidade, PKs, FKs, unicidade, índices, enums e CHECKs, sem alterar dados. Diagramas: `docs/diagrams/mer.mmd` e `relational-model.mmd`.

## Requisitos de ambiente e dependências

**Execução recomendada (Docker):** Git, Docker Desktop/Engine ativo e Docker Compose v2; portas livres 5173 (interface), 8000 (API) e 5432 (banco, publicada apenas em `127.0.0.1`).

**Desenvolvimento sem Docker para a aplicação:** PostgreSQL 16 acessível, Python **3.11 ou 3.12** (3.13 não é suportado pelas versões fixadas de NumPy/SciPy/scikit-learn), uv 0.11.20 e Node **22.18+ ou 24**.

## Instalação e configuração

```bash
git clone https://github.com/camimcl/sre-fabrica-de-software.git
cd sre-fabrica-de-software
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
```

Edite o `.env` e defina valores locais fortes. **Nunca** versione esse arquivo (ele está no `.gitignore`).

### Variáveis de ambiente

| Variável | Uso | Observação |
|---|---|---|
| `POSTGRES_DB`, `POSTGRES_USER` | Nome do banco e usuário | Padrão `loadforge` |
| `POSTGRES_PASSWORD` | Senha do banco | Obrigatória; definida apenas no `.env` |
| `POSTGRES_PORT` | Porta publicada do banco | Altere em caso de conflito (ex.: 15432) |
| `POSTGRES_HOST` | Host do banco | Definido pelo Compose como `db` |
| `API_PORT`, `FRONTEND_PORT` | Portas publicadas | Padrão 8000 e 5173 |
| `LOADFORGE_TOKEN_SECRET` | Assinatura dos tokens de acesso | Obrigatória, ≥ 32 caracteres |
| `LOADFORGE_MODEL_DIR` | Diretório dos artefatos de IA | Volume `loadforge_model_artifacts` no Compose |
| `DATABASE_URL` | URL completa do banco | Apenas fora do Compose |
| `LOADFORGE_MANAGED_RUNTIME` | Posse exclusiva do motor e recuperação | `1` para servir tráfego (forçado no Compose) |
| `LOADFORGE_TEST_DATABASE_URL` | Banco descartável dos testes de integração | O nome deve terminar em `_test` |

Se o volume `loadforge_pgdata` já foi criado com outra senha, mudar o `.env` não altera a senha armazenada: rotacione a senha no banco ou recrie o ambiente quando os dados forem descartáveis.

## Procedimentos para executar o sistema

### Com Docker Compose

```bash
docker compose up --build -d                     # db → migrations → api → frontend
docker compose ps                                # serviços saudáveis
docker compose exec api python -m app.cli create-qa --name "Nome do QA" --email "qa@exemplo.com"
docker compose exec api python -m app.cli check-db
```

A senha do primeiro QA é solicitada de forma interativa (mínimo de 12 caracteres). Endereços: interface `http://127.0.0.1:5173`, Swagger `http://127.0.0.1:8000/docs`, ReDoc `/redoc`, contrato `/openapi.json`, prontidão `/health/ready` (consulta real ao banco) e vivacidade `/health/live`.

Encerrar sem apagar dados: `docker compose down`. **Não** use `docker compose down -v`, que apaga os volumes, salvo quando a exclusão for intencional. Migrations isoladas: `docker compose --profile tools run --rm migrate`.

### Sem Docker (desenvolvimento)

```bash
# backend/
uv sync --locked --extra dev --no-install-project
uv run --no-sync alembic upgrade head
uv run --no-sync python -m app.cli check-db
uv run --no-sync python -m app.cli create-qa --name "Nome do QA" --email "qa@exemplo.com"
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
# frontend/
npm ci
npm run dev
```

Use **um único processo/worker** da API por banco: o runtime mantém um advisory lock do PostgreSQL e recusa uma segunda API gerenciada.

### Testes e verificações

```bash
# backend/ (banco descartável *_test e LOADFORGE_TEST_DATABASE_URL configurados)
uv run --no-sync pytest -q -p no:cacheprovider --junitxml=test-results/pytest.xml
uv run --no-sync python ../scripts/export_api_reference.py --check
# frontend/
npm test
npm run build
```

Último resultado registrado (15/11/2026): **197 testes backend aprovados**, sem falhas nem skips; **14 testes frontend** aprovados; build TypeScript/Vite concluído (`docs/evidences/sprint-10-revisao/pytest.xml`).

## APIs e mecanismos de integração

A API REST expõe **50 operações**, todas documentadas em `docs/api/README.md` (guia e fluxo de ponta a ponta), `docs/api/referencia.md` (gerada) e `docs/api/openapi.json` (contrato versionado, conferido no CI contra `app.openapi()`).

**Autenticação:** `POST /auth/login` devolve `access_token` e `expires_in` (8 h). Nas demais chamadas, envie `Authorization: Bearer <token>`. O perfil é consultado no banco a cada requisição, então mudanças de papel valem imediatamente.

| Grupo | Operações principais |
|---|---|
| Saúde | `GET /health/live`, `GET /health/ready` |
| Autenticação e usuários | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET/POST /users`, `PUT/DELETE /users/{id}` |
| Projetos e endpoints | `GET/POST /projects`, `GET/PUT/DELETE /projects/{id}`, CRUD `/projects/{id}/endpoints` |
| Cenários e execuções | CRUD `/projects/{id}/scenarios`; `.../executions` (criar, listar, consultar); `start`, `cancel`, `complete`, `fail` |
| Dados da execução | `.../metric-windows`, `.../risk-predictions`, `.../control-decisions` |
| IA | `GET /intelligence/models`, `POST /intelligence/models/train`, `POST /intelligence/models/{id}/approve` |
| Relatórios | `GET /projects/{id}/reports/executions`; `POST/GET .../executions/{id}/report`; `POST/GET /projects/{id}/reports/comparisons[/{id}]` |
| Consulta e dashboard | `GET /projects/{id}/executions` (busca, filtros, paginação), `GET /projects/{id}/dashboard` |
| Exportações | `GET .../exports/executions.csv`, `.../report.pdf`, `.../comparisons/{id}.csv` e `.pdf` |
| Auditoria | `GET /audit/logs` (QA) |

Códigos de erro padronizados: 401 (credencial ausente/expirada), 403 (perfil ou propriedade), 404 (recurso inexistente), 409 (regra de negócio ou estado) e 422 (validação, com indicação do campo). A integração com o alvo sob teste é feita exclusivamente por HTTP a partir do motor, com limites de concorrência, duração e timeout.

## Componente de IA, processamento e otimização

### Motor de carga (processamento)

`load_tests/engine.py` usa `asyncio` e `httpx` com trabalhadores de longa duração ocupando as vagas de concorrência da janela. Respostas são lidas em streaming (sem reter o corpo), as latências usam relógio monotônico, e a persistência síncrona roda fora do event loop (`asyncio.to_thread`). Limites: duração 1–3.600 s, concorrência 1–500, timeout 1–60.000 ms. A parada emergencial interrompe novos envios; após queda abrupta, execuções `RUNNING` viram `FAILED` sem replay de tráfego.

### DegradationRiskModel (IA)

| Item | Implementação |
|---|---|
| Características (12) | concorrência, throughput, latências p50/p95/p99, taxa de erro, timeouts, CPU e memória do gerador e tendências de throughput, p95 e erro. A CPU é a do processo gerador na janela e a memória é o pico do processo (ver `docs/ficha-modelo-e-dataset.md`) |
| Rótulo | violação do limite de p95 ou da taxa de erro nas **5 janelas seguintes** (~10 s nominais) |
| Dados | apenas execuções concluídas; divisão cronológica 60/20/20 com exclusão nas fronteiras (`chronological-60-20-20-purged`) |
| Candidatos | Regressão Logística e Random Forest, `class_weight="balanced"`, `random_state=42` |
| Seleção | F1 na validação, recall e precisão como desempate; limiar calibrado na validação |
| Aprovação | recall ≥ **0,80** no teste reservado; mínimo de 20 amostras e duas classes em cada partição |
| Versionamento | `model_versions` com métricas, hashes SHA-256 do conjunto e do artefato, semente e horizonte |
| Inferência | local, por janela, com latência registrada em `risk_predictions` |

A ficha completa do modelo e a descrição do conjunto de dados estão em `docs/ficha-modelo-e-dataset.md`. Resultado histórico registrado na Sprint 05 (alvo controlado): F1 0,82609, recall 0,70370 e acurácia 0,82979; esse modelo não atingiria a meta atual de aprovação.

### AdaptiveLoadController (otimização)

`control/contracts.py` (`RulesController`) decide por janela:

- **Reduzir** (concorrência × 0,75, mínimo 1): risco ≥ 0,70 ou limite de p95/erro atingido;
- **Manter:** risco ≥ 0,40 ou métrica a 80% do limite;
- **Aumentar** (+ ajuste por janela do cenário, mínimo 1): métricas estáveis e baixo risco, até a concorrência máxima.

Sem modelo aprovado, com artefato adulterado ou falha de inferência, o controle continua por regras e registra a justificativa de fallback. Cada decisão guarda horário, versão do modelo, probabilidade, métricas, estratégia e concorrência anterior/nova.

## Segurança e proteção de informações

- Senhas com PBKDF2-HMAC-SHA256 (600.000 iterações e sal aleatório); tokens assinados com expiração.
- Autorização por perfil e propriedade aplicada no backend; a interface apenas reflete as regras.
- Pydantic rejeita campos extras, e-mails/URLs inválidos, métodos não permitidos e booleanos coercíveis (`strict=True` na confirmação de autorização).
- Segredos somente no `.env` local; o repositório contém apenas `.env.example` vazio; a auditoria não registra senhas, hashes nem tokens.
- Banco publicado apenas em `127.0.0.1`. Em ambiente compartilhado, restrinja também a rede de saída da API para impedir carga contra destinos internos não autorizados.
- Artefatos joblib são carregados somente do diretório controlado, com verificação de caminho, versão, esquema de atributos e SHA-256; não carregue arquivos de terceiros.

## Manutenção e continuidade do desenvolvimento

- **Fluxo de trabalho:** branches por tarefa (`feat/`, `fix/`, `docs/`, `test/`, `chore/`), commits descritivos e PR para `main` com o CI aprovado (`CONTRIBUTING.md`).
- **Mudanças no banco:** crie uma migration Alembic, atualize `database/schema.sql` e os modelos ORM, e mantenha os testes de equivalência e o `check-db` passando. Nunca use `create_all` em instalações.
- **Dependências:** `uv lock --upgrade`, depois `uv export --frozen --no-emit-project --no-dev --no-header --output-file requirements.lock`, e rode a suíte completa antes de versionar.
- **Contrato da API:** após alterar rotas ou schemas, regenere com `python ../scripts/export_api_reference.py` e confira com `--check`.
- **Backup e atualização:** siga `docs/release-candidate.md` (`pg_dump -Fc`, cópia dos artefatos, ensaio de restauração em banco vazio).
- **Diagnóstico:** `docker compose logs -f api`, `GET /health/ready`, `python -m app.cli check-db` e a aba Operações (auditoria).
- **Limites conhecidos:** uma API por banco, sem alta disponibilidade ou execução distribuída; a CPU medida é a do gerador, não a do alvo; os resultados da Sprint 12 vêm de um alvo de laboratório e não representam a capacidade de produção de outros sistemas.
