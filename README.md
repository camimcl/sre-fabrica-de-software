# LoadForge

Plataforma web para planejamento, execução e análise de testes de carga controlados, com previsão local de degradação por inteligência artificial e otimização adaptativa da concorrência.

Projeto Integrador de Fábrica de Software e Tópicos Avançados da UNINASSAU, turma 2026.2.

**Versão final: 1.0.0 (Code Freeze da Sprint 12, tag `v1.0.0`).** Repositório oficial:
[camimcl/sre-fabrica-de-software](https://github.com/camimcl/sre-fabrica-de-software).
Consulte o [Manual do Usuário](docs/manual-usuario.md), o
[Manual Técnico](docs/manual-tecnico.md), o [guia da RC](docs/release-candidate.md),
a [referência completa da API](docs/api/README.md), o
[relatório da Sprint 12](docs/relatorio-sprint-12.md) e o [CHANGELOG](CHANGELOG.md).

## Problema

Equipes de desenvolvimento nem sempre conseguem medir como uma aplicação se comporta quando o volume de acessos aumenta. Um gerador de carga mal dimensionado também pode saturar a própria máquina de teste e distorcer os resultados. Controladores baseados apenas em limites fixos reagem somente depois que a degradação já começou.

O LoadForge executa cenários autorizados de carga, coleta métricas em janelas temporais, estima o risco de degradação nas cinco janelas seguintes (dez segundos nominais) e usa esse sinal para ajustar a concorrência. A antecedência e o ganho de desempenho são medidos experimentalmente, não garantidos pelo algoritmo.

## Escopo do MVP

O MVP contempla:

- autenticação com perfis de QA e Visualizador;
- cadastro de projetos e endpoints autorizados;
- configuração de duração, concorrência, ramp-up e timeout;
- motor assíncrono de requisições HTTP em Python;
- coleta de throughput, latências, erros, timeouts, CPU e memória;
- formação de conjunto de dados próprio;
- treinamento e validação local de modelos preditivos;
- comparação entre regressão logística e Random Forest;
- inferência local de risco de degradação;
- controlador adaptativo com fallback por regras;
- comparação entre carga fixa, controle por regras e controle assistido por IA;
- persistência das configurações, métricas, previsões, decisões e resultados;
- relatórios e histórico das execuções.

Não fazem parte do MVP: chatbot, IA generativa, consumo de API externa de IA, execução distribuída em cluster, CUDA, aceleração por GPU, Celery, Redis, aplicativo móvel, cobrança, arquitetura multi-tenant ou plugins.

## Inteligência artificial e otimização

O diferencial computacional é formado por dois módulos:

1. **DegradationRiskModel:** recebe métricas agregadas em janelas de dois segundos nominais e estima a probabilidade de degradação nas cinco janelas seguintes. O tempo observado inclui as requisições em voo e pode exceder o nominal. O pipeline local prepara características e rótulos, divide os dados cronologicamente, compara regressão logística e Random Forest e versiona o candidato vencedor com métricas e hashes auditáveis.
2. **AdaptiveLoadController:** combina o risco previsto com as métricas atuais para aumentar, manter ou reduzir a concorrência. Se não houver modelo aprovado ou a inferência falhar, o controlador continua por regras e persiste o motivo do fallback.

O contrato preditivo é de **cinco janelas futuras**, não dez segundos exatos de relógio. As versões novas registram `prediction_horizon` com tipo, quantidade de janelas, duração nominal e extremos observados do intervalo. As fronteiras temporais usam o fim da observação de cada janela; assim, requisições lentas não são descritas nos metadados como um horizonte fixo.

A avaliação utilizará precisão, recall, F1, falsos positivos, antecedência da previsão, latência de inferência, throughput, latência p95, taxa de erro, uso de CPU e estabilidade do controle.

## Arquitetura implementada no MVP

O projeto utiliza um monólito modular em um único repositório:

```text
Navegador
   |
   | HTTP REST
   v
Frontend React
   |
   | JSON
   v
API FastAPI
   |-- usuários, projetos e endpoints
   |-- cenários e execuções
   |-- métricas e relatórios
   |-- pipeline de IA
   |-- controlador adaptativo
   |
   +----> PostgreSQL
   |
   +----> modelo local versionado
   |
   +----> aplicação autorizada sob teste
```

Essa arquitetura mantém as responsabilidades separadas por módulos, mas evita a complexidade operacional de microserviços, filas distribuídas e aceleração especializada antes que o fluxo principal esteja validado.

Os diagramas técnicos foram organizados com um caminho principal da esquerda para a direita e desdobramentos abaixo da entidade de origem. Para evitar linhas sobrepostas, referências secundárias aparecem como atributos UUID ou chaves estrangeiras dentro das tabelas. O [guia de leitura](docs/diagrams/README.md) reúne as convenções, as fontes editáveis e as exportações oficiais.

## Tecnologias

| Camada | Tecnologia | Responsabilidade |
|---|---|---|
| Frontend | React, Vite e TypeScript | Cadastro, cenários, execução, monitor adaptativo e modelos |
| Backend | Python 3.11 e FastAPI | Regras da aplicação e interface HTTP |
| Persistência | PostgreSQL 16 | Usuários, projetos, cenários, execuções, métricas, modelos e decisões |
| Mapeamento e migrations | SQLAlchemy 2 e Alembic | Modelo relacional e evolução do esquema |
| Motor de carga | Python asyncio e httpx | Requisições concorrentes com limites e cancelamento |
| IA local | scikit-learn e joblib | Treinamento, avaliação, versionamento e inferência |
| Ambiente | Docker Compose | Frontend, API, migrations e banco local |
| Testes | pytest | Validação dos módulos e do fluxo integrado |

## Estrutura do repositório

```text
backend/
  app/
    main.py, runtime.py, cli.py, api_documentation.py
    core/            configuração, segurança, URL do banco e filtros
    db/              base ORM, sessão, tipos e validador do esquema
    modules/
      auth/          cadastro, login e usuários
      projects/      projetos e endpoints autorizados
      load_tests/    cenários, execuções e motor de carga
      metrics/       janelas de métricas
      intelligence/  dataset, treino, versionamento e predição
      control/       controlador adaptativo por regras e risco
      reports/       relatórios e comparações
      dashboard/     indicadores agregados
      exports/       CSV e PDF
      audit/         trilha de operações
  migrations/        7 migrations Alembic (head 20261020_0007)
  tests/
frontend/
  src/               App.tsx e painéis de execução, relatórios e dashboard
  tests/
database/
  schema.sql
  seeds/
docs/
  manual-usuario.md
  manual-tecnico.md
  api/               guia, referência e contrato OpenAPI
  architecture/      ADRs
  diagrams/          fontes Mermaid e exportações
  evidences/         evidências por sprint
  relatorio-sprint-02.md ... relatorio-sprint-11.md
scripts/             referência da API, diagramas e laboratório de QA
docker-compose.yml
.env.example
```

## Sprint 02

A arquitetura, os modelos, o esquema inicial do PostgreSQL e o protótipo das telas estão consolidados no [Relatório Técnico da Sprint 02](docs/relatorio-sprint-02.md). As fontes editáveis e as imagens dos diagramas ficam em [`docs/diagrams`](docs/diagrams/README.md).

O protótipo editável está no [Figma — LoadForge Sprint 02](https://www.figma.com/design/isw6HZdCiomQvSekNScl9J), com descrição e capturas em `docs/prototypes/`. Ele funciona como referência inicial para navegação e organização das informações; a interface poderá mudar durante a implementação e os testes de usabilidade.

## Sprint 03

A aplicação possui um primeiro fluxo executável com banco conectado, cadastro, login, perfis QA e Visualizador e CRUD persistido de usuários, projetos e endpoints. A interface React consome a API FastAPI, e as regras de acesso são aplicadas no backend. Cada usuário pode atualizar ou excluir a própria conta; o QA também gerencia outras contas. A aplicação preserva ao menos um QA e impede a exclusão de usuários com projetos ou execuções vinculados. Consulte o [Relatório Técnico da Sprint 03](docs/relatorio-sprint-03.md) para a arquitetura executável e as evidências de cada requisito.

## Sprint 04

O módulo de testes de carga (`load_tests`) foi implementado com CRUD de cenários e ciclo de vida de execuções persistido, validações de negócio, mensagens de erro claras e a invariante de segurança de alvo autorizado. Sobre essa base, o motor de geração de carga real (`asyncio` + `httpx`) dispara requisições concorrentes contra o endpoint autorizado, coleta métricas por janela temporal (persistidas em `metric_windows`) e oferece parada de emergência efetiva. O motor roda em tarefa assíncrona em background e não bloqueia a API; a persistência das janelas usa a sessão síncrona fora do event loop.

## Sprint 05

O segundo módulo funcional integra `intelligence` e `control` ao motor de carga. A aplicação forma um conjunto de dados próprio com as janelas persistidas, rotula a ocorrência de degradação nas cinco janelas futuras, nominalmente dez segundos e com duração observada variável, compara dois algoritmos locais e armazena a versão candidata com precisão, recall, F1, acurácia e hashes do conjunto e do artefato. Um QA pode aprovar uma versão; as execuções `AI_HYBRID` passam a persistir uma previsão e uma decisão por janela, enquanto a ausência ou falha do modelo ativa o fallback por regras sem interromper o teste.

O painel React agora permite criar cenários, iniciar e interromper execuções, acompanhar métricas, riscos e decisões e administrar versões do modelo. A explicação técnica, as regras atualizadas, os testes e o registro de bugs estão no [Relatório Técnico da Sprint 05](docs/relatorio-sprint-05.md).

## Sprint 06

O terceiro módulo funcional reúne histórico, relatórios por execução e comparação experimental. Uma comparação só é persistida quando contém `FIXED`, `RULES` e `AI_HYBRID`, com as mesmas condições e pelo menos três repetições concluídas de cada estratégia. O resultado apresenta média, desvio-padrão, mínimos, máximos e diferenças percentuais, sem transformar uma amostra pequena em alegação de significância estatística.

O treinamento também passou a calibrar o limiar no conjunto de validação com prioridade para a meta de recall `0,80`; candidatos abaixo da meta não podem ser aprovados. O resultado histórico de recall `0,70370` continua documentado, sem ser reescrito. O [cronograma revisado](docs/cronograma-sprints.md), o [Relatório Técnico da Sprint 06](docs/relatorio-sprint-06.md) e o [índice de evidências](docs/evidences/sprint-06/README.md) registram o método, as limitações e a rastreabilidade.

## Sprint 07

Dashboard com indicadores reais, consultas com pesquisa, filtros por período,
situação e estratégia, paginação, exportação CSV/PDF de execuções e comparações e
histórico de operações (auditoria). Consulte o
[Relatório Técnico da Sprint 07](docs/relatorio-sprint-07.md).

## Sprint 08

A versão 0.8.0 consolida os módulos, completa edição/exclusão de cenários e
exportação de comparações na interface, revisa a matriz de permissões e registra
mudanças de contas e cenários na auditoria. A confirmação de autorização para
criar uma execução é obrigatória; a preservação do último QA foi protegida contra
alterações simultâneas. Consultas usam datas locais, incluem limpeza de filtros e
descartam respostas antigas ao navegar. O Vite foi atualizado para 7.3.7.

Consulte o [Relatório Técnico da Sprint 08](docs/relatorio-sprint-08.md), o
[cronograma atualizado](docs/cronograma-sprints.md) e as
[evidências](docs/evidences/sprint-08/README.md). O ambiente é compartilhado:
Visualizadores consultam resultados e alteram apenas a própria conta; QA administra
usuários e modelos, mas só modifica projetos que possui. O backend local exige
Python 3.11/3.12; os testes do frontend usam Node 22.18+ ou 24 (`npm test`).

## Sprint 09

Verificação em 06/11/2026: **167 testes backend com PostgreSQL, 11 testes frontend, 17 verificações do percurso integrado e dois retestes de respostas atrasadas aprovados**. A API reiniciada recuperou 11 execuções e uma comparação. Foram corrigidos quatro defeitos: consentimento coercível, erros HTTP nulos, contexto de endpoints e carregamento com período inválido.

Consulte o [relatório técnico](docs/relatorio-sprint-09.md), o [registro de bugs](docs/bugs-sprint-09.md), as [evidências](docs/evidences/sprint-09/README.md), o [roteiro de execução](docs/qa-sprint-09.md) e o [plano/divisão](docs/plano-sprint-09.md). O [guia de contribuição](CONTRIBUTING.md) estabelece branches por tarefa e revisão por PR. As metas experimentais de IA não são inferidas da comparação funcional com fallback.

## Sprint 10

Release Candidate **1.0.0-rc.1**: encerramento seguro e recuperação de execuções
após queda abrupta, validador `check-db` do esquema final, contrato OpenAPI com 50
operações documentadas, interface com situações e estratégias em português e
evidências com hashes. Verificação final (15/11/2026): 197 testes backend e 14
frontend aprovados. Os PRs #22 a #30 foram integrados à `main`. Consulte o
[relatório da Sprint 10](docs/relatorio-sprint-10.md) e a
[revisão dos feedbacks](docs/revisao-feedback-sprint-10.md).

## Sprint 11

Documentação final e preparação da entrega: [Manual do Usuário](docs/manual-usuario.md),
[Manual Técnico](docs/manual-tecnico.md), revisão completa do código e organização do
repositório. O [relatório da Sprint 11](docs/relatorio-sprint-11.md) registra a
revisão realizada, as correções, o índice da documentação consolidada e as pendências.

## Sprint 12

Versão final **1.0.0** com Code Freeze (tag `v1.0.0`): CPU do gerador medida por
janela, modelo de IA treinado com dados reais e aprovado (recall ≥ 0,80),
comparação Fixa × Regras × IA híbrida com o modelo ativo, planejamento dos vídeos e
roteiro do ensaio. Para reproduzir tudo no Windows com Docker Desktop aberto, dê dois
cliques em `scripts/sprint12/RODAR-SPRINT12.bat`. Consulte o
[relatório da Sprint 12](docs/relatorio-sprint-12.md),
o [planejamento dos vídeos](docs/planejamento-videos.md) e o
[roteiro do ensaio](docs/ensaio-apresentacao.md).

## Como executar localmente com Docker

Requisitos: Git, Docker Engine/Desktop ativo e Docker Compose v2. As portas
padrão são 5173 (interface), 8000 (API) e 5432 (banco local); altere-as no `.env`
se já estiverem ocupadas. Clone o repositório e entre na pasta antes dos passos:

```bash
git clone https://github.com/camimcl/sre-fabrica-de-software.git
cd sre-fabrica-de-software
```

1. Copie `.env.example` para `.env`.
2. Defina valores locais fortes e exclusivos para `POSTGRES_PASSWORD` e `LOADFORGE_TOKEN_SECRET`. A chave de token deve ter ao menos 32 caracteres. Mantenha o `.env` fora do controle de versão.
3. Inicie o ambiente:

   ```bash
   docker compose up --build -d
   ```

   A API aguarda o banco, aplica as migrations e inicia. O frontend aguarda a API ficar saudável.

4. Crie a primeira conta QA. A senha é digitada de forma interativa e não aparece no histórico do terminal:

   ```bash
   docker compose exec api python -m app.cli create-qa --name "Nome do QA" --email "qa@exemplo.com"
   ```

5. Abra `http://127.0.0.1:5173` e entre com a conta criada. A documentação interativa da API fica em `http://127.0.0.1:8000/docs`.
6. Confira o estado dos serviços:

   ```bash
   docker compose ps
   docker compose exec api python -m app.cli check-db
   ```

7. Para encerrar sem apagar os dados:

   ```bash
   docker compose down
   ```

Os volumes nomeados `loadforge_pgdata` e `loadforge_model_artifacts` preservam, respectivamente, os dados e os modelos aprováveis entre reinicializações. O serviço opcional `migrate` também permite aplicar as migrations isoladamente com `docker compose --profile tools run --rm migrate`. A porta do PostgreSQL fica limitada ao próprio computador (`127.0.0.1`).

O esquema final da RC mantém a migration `20261020_0007`: 13 tabelas e 33
restrições CHECK verificadas, além de índices, relacionamentos e tipos. O comando
`check-db` apenas inspeciona; ele falha quando o banco diverge do contrato.
O motor usa **uma API/worker por banco**. No encerramento normal, interrompe novas
requisições e aguarda as que estão em voo. Após interrupção abrupta, a próxima
inicialização marca execuções ainda ativas como falhas, preserva suas métricas e
registra a recuperação na auditoria, sem reenviar tráfego automaticamente.
Consulte [operação, limites e recuperação](docs/release-candidate.md).

### Desenvolvimento sem Docker para a aplicação

Use PostgreSQL 16 acessível, Python **3.11 ou 3.12**, uv **0.11.20** e Node
**22.18+ ou 24**. Na sessão do backend, configure `DATABASE_URL`,
`LOADFORGE_TOKEN_SECRET` (32 caracteres ou mais), `LOADFORGE_MODEL_DIR` e
`LOADFORGE_MANAGED_RUNTIME=1`. O `.env` da raiz é consumido pelo Compose;
fora dele, exporte as variáveis na sessão. Não exponha senhas no histórico.

No diretório `backend`:

```bash
uv sync --locked --extra dev --no-install-project
uv run --no-sync alembic upgrade head
uv run --no-sync python -m app.cli check-db
uv run --no-sync python -m app.cli create-qa --name "Nome do QA" --email "qa@exemplo.com"
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal, no diretório `frontend`:

```bash
npm ci
npm run dev
```

A interface usa o proxy `/api` para a API local. Não utilize `--workers` com
valor maior que 1; o runtime gerenciado rejeita outro processo no mesmo banco.
`create-qa` é executado somente no primeiro acesso; depois, gerencie contas pela
interface autenticada.

### Rotas principais

| Método e rota | Acesso | Finalidade |
|---|---|---|
| `GET /health/ready` | Público | Confirma a conexão real com o banco. |
| `POST /auth/register` | Público | Cria uma conta Visualizador. |
| `POST /auth/login` | Público | Autentica por e-mail e senha. |
| `GET /auth/me` | Autenticado | Consulta o perfil da sessão. |
| `GET /users` e `POST /users` | QA | Lista e cria usuários. |
| `PUT /users/{id}` e `DELETE /users/{id}` | Próprio usuário/QA | Atualiza ou exclui a própria conta; QA também gerencia outras contas. |
| `/projects` | Autenticado/QA | Consulta para ambos; mutações para QA. |
| `/projects/{id}/endpoints` | Autenticado/QA | Consulta para ambos; mutações pelo QA proprietário. |
| `/projects/{id}/scenarios` | Autenticado/QA | Consulta para ambos; mutações pelo QA proprietário. |
| `/projects/{id}/scenarios/{id}/executions` | Autenticado/QA | Consulta para ambos; criação e transições de estado pelo QA proprietário. |
| `.../executions/{id}/start` e `/cancel` | QA proprietário | Inicia a geração de carga real (assíncrona) e a parada de emergência efetiva. |
| `.../executions/{id}/metric-windows` | Autenticado | Consulta as janelas de métricas coletadas durante a execução (polling). |
| `.../executions/{id}/risk-predictions` | Autenticado | Consulta as previsões persistidas por janela. |
| `.../executions/{id}/control-decisions` | Autenticado | Consulta as ações e justificativas do controlador. |
| `GET /intelligence/models` | Autenticado | Lista versões, estados e métricas dos modelos locais. |
| `POST /intelligence/models/train` | QA | Treina e persiste uma nova versão candidata. |
| `POST /intelligence/models/{id}/approve` | QA | Valida o artefato e aprova uma única versão para inferência. |
| `GET /projects/{id}/reports/executions` | Autenticado | Lista o histórico integrado com os relatórios já gerados. |
| `POST` e `GET .../executions/{id}/report` | QA/Autenticado | Gera e consulta o relatório persistido de uma execução terminal. |
| `POST /projects/{id}/reports/comparisons` | QA proprietário | Compara três estratégias em condições equivalentes e repetidas. |
| `GET /projects/{id}/reports/comparisons` | Autenticado | Lista e recupera comparações persistidas. |
| `GET /projects/{id}/dashboard` | Autenticado | Indicadores agregados reais com filtro de período (Sprint 07). |
| `GET /projects/{id}/executions` | Autenticado | Execuções com busca, filtros (status, estratégia, período, usuário) e paginação. |
| `GET /projects/{id}/exports/executions.csv` | Autenticado | Exporta o histórico de execuções em CSV respeitando os filtros. |
| `GET .../executions/{id}/report.pdf` | Autenticado | Exporta o relatório de execução em PDF. |
| `GET /projects/{id}/reports/comparisons/{id}.csv` e `.pdf` | Autenticado | Exporta a comparação em CSV e PDF. |
| `GET /audit/logs` | QA | Consulta a trilha de auditoria de operações com filtros e paginação. |

### Testes

Para verificar a RC, consulte o [roteiro reproduzível](docs/release-candidate.md).
Os números das sprints abaixo são históricos; a evidência atual está no
[relatório da Sprint 10](docs/relatorio-sprint-10.md).

No diretório do backend, instale as dependências de desenvolvimento e execute:

```bash
uv sync --locked --extra dev --no-install-project
uv run --no-sync pytest -q
```

Em 16/10/2026, após integrar a `main` com o workflow de CI, a verificação local da Sprint 06 apresentou **65 testes aprovados e 5 ignorados**, sem falhas. Os cinco casos ignorados requerem PostgreSQL e incluem as migrations sobre históricos. Eles exigem um banco descartável cujo nome termine em `_test`, as migrations aplicadas e `LOADFORGE_TEST_DATABASE_URL` apontando para ele. Não use um banco de produção. A evidência da Sprint 05 com PostgreSQL permanece preservada e não é apresentada como se fosse uma nova execução.

O [relatório da Sprint 06](docs/relatorio-sprint-06.md) registra o terceiro módulo, a integração, o protocolo comparativo e as limitações da evidência atual. O [relatório da Sprint 05](docs/relatorio-sprint-05.md) continua registrando build Docker, fluxo real de IA, persistência após reinício e navegação.

O teste de navegador `frontend/tests/navigation-race.cjs` requer Playwright, um navegador instalado e um laboratório já populado. Configure `LOADFORGE_E2E_URL`, `LOADFORGE_E2E_EMAIL`, `LOADFORGE_E2E_PASSWORD` e `LOADFORGE_E2E_FIXTURE` no ambiente, nunca no código. O fixture segue a estrutura de `docs/evidences/sprint-05/fluxo-api.json` e seus IDs devem existir no laboratório utilizado; as credenciais não fazem parte do fixture. Execute `node frontend/tests/navigation-race.cjs`. O navegador padrão é Edge; `LOADFORGE_BROWSER` permite outro canal instalado.

### Integração contínua

O workflow [LoadForge CI](.github/workflows/ci.yml) executa, em PRs para `main` e pushes nessa branch, três verificações: suíte Python com PostgreSQL 16 e migrations, compilação TypeScript/Vite e construção das imagens Docker. O backend exige testes sem falhas nem skips e disponibiliza o relatório XML. O ambiente é descartável e não utiliza o banco ou as credenciais locais da equipe.

Não há deploy, publicação de imagens ou merge automático. Os testes de navegação continuam locais até que exista uma preparação independente de dados de teste. Consulte o [guia de integração contínua](docs/integracao-continua.md) para acompanhar falhas, conhecer os limites e configurar separadamente os checks obrigatórios da `main`.

### Atualização de bases antigas

A migration `20261001_0003` faz uma pré-verificação transacional dos limites de cenários e execuções. Se encontrar históricos incompatíveis, aborta com a mensagem `Sprint 05 preflight` e as contagens, antes de adicionar colunas ou atualizar registros. A equipe deve examinar esses dados e definir uma estratégia de preservação antes de repetir a migração. Não há exclusão nem redução automática de valores históricos. Bases compatíveis mantêm os registros e recebem o snapshot de ramp-up. A migration `20261015_0005` acrescenta as comparações e seus vínculos com as execuções sem alterar os relatórios históricos existentes.

`backend/uv.lock` fixa as dependências diretas e transitivas. A imagem da API instala a exportação `backend/requirements.lock` com verificação obrigatória de hashes, sem resolver versões novas a cada build. A execução local usa o código a partir do diretório `backend`, sem precisar instalar o próprio projeto como pacote editável. Para atualizar dependências intencionalmente, execute `uv lock --upgrade`, regenere com `uv export --frozen --no-emit-project --no-dev --no-header --output-file requirements.lock` e execute novamente os testes antes de registrar os dois arquivos. O lockfile não substitui auditoria de vulnerabilidades nem fixa a imagem-base do sistema operacional.

### Configuração sensível

O repositório mantém somente exemplos vazios de configuração. Senhas, tokens, chaves privadas e arquivos `.env` devem permanecer apenas no ambiente local ou em um gerenciador de segredos. Ao executar o backend fora do Compose, defina `DATABASE_URL` ou todos os componentes `POSTGRES_*`; não existe credencial padrão no código nem na configuração do Alembic. Artefatos `joblib` não são versionados: ficam no diretório definido por `LOADFORGE_MODEL_DIR`, e a aplicação confere caminho, versão, esquema de atributos e SHA-256 antes de carregá-los.

Se o volume `loadforge_pgdata` já tiver sido inicializado com outra senha, alterar apenas o `.env` não modifica a credencial armazenada pelo PostgreSQL. Nesse caso, a senha do usuário deve ser rotacionada no banco existente ou, quando os dados forem descartáveis, o ambiente local pode ser recriado conscientemente.

## Segurança e uso responsável

O LoadForge deve executar testes somente contra aplicações próprias ou expressamente autorizadas. Cada cenário possui limites máximos de concorrência, duração e timeout, declaração de autorização e parada emergencial. A parada impede novas requisições; as já iniciadas são encerradas conforme a resposta ou o timeout. Em implantação compartilhada, a rede de saída da API também deve ser restringida por política de infraestrutura para impedir acesso a destinos internos não autorizados.

## Equipe

**Turma:** CC8NB

| Integrante | GitHub | Papel |
|---|---|---|
| Camile Marcele Pereira de Araújo | [@camimcl](https://github.com/camimcl) | Product Owner e Analista de QA |
| Ricardo Cezar Ottoni Assis de Almeida | [@RicardoAlmeida06](https://github.com/RicardoAlmeida06) | Dados, infraestrutura e documentação |
| Aline Bianca Arantes da Silva | [@aline-exe](https://github.com/aline-exe) | Desenvolvimento backend em Python |
| Emerson Wallace Barcelos de Araújo | [@itswall](https://github.com/itswall) | Scrum Master e desenvolvimento backend |
| Cayo Vitor Fagundes | [@cayo-vitor](https://github.com/cayo-vitor) | Desenvolvimento frontend e UI UX |

**Orientação:** Prof. Antenor Parnaíba e Prof.ª Pryscilla Gonçalves.
