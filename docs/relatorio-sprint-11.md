# Relatório Técnico da Sprint 11 — Documentação final e organização da entrega

**Grupo 21 | LoadForge — Stress and Resilience Evaluator | Turma CC8NB**
Registro: 21/11/2026. Versão do produto: 1.0.0-rc.1.
Base analisada: `main` em `fd574a6` (15/11/2026), após a integração dos PRs #22 a #30.

| Integrante | Papel |
|---|---|
| Camile Marcele Pereira de Araújo | Product Owner e Analista de QA |
| Emerson Wallace Barcelos de Araújo | Scrum Master e desenvolvimento backend |
| Aline Bianca Arantes da Silva | Desenvolvimento backend em Python |
| Ricardo Cezar Ottoni Assis de Almeida | Dados, infraestrutura e documentação |
| Cayo Vitor Fagundes | Desenvolvimento frontend e UI/UX |

## Entregas da Sprint 11

| Entrega obrigatória | Onde está |
|---|---|
| Manual do Usuário | [`docs/manual-usuario.md`](manual-usuario.md) |
| Manual Técnico | [`docs/manual-tecnico.md`](manual-tecnico.md) |
| Documentação final consolidada | Índice e conformidade abaixo; ficha do modelo em [`docs/ficha-modelo-e-dataset.md`](ficha-modelo-e-dataset.md) |
| Revisão completa do código | Seções "Revisão do código" e "Correções e melhorias" |
| Organização do GitHub | Seção "Organização do repositório" e README atualizado |

## Documentação final consolidada

### Índice da documentação

| Tema | Documento |
|---|---|
| Visão geral, instalação e equipe | `README.md` |
| Requisitos, casos de uso, backlog e cronograma inicial | Documento das Sprints 01–02 (`docs/deliverables/`) e `docs/relatorio-sprint-02.md` |
| Cronograma revisado | `docs/cronograma-sprints.md` |
| Arquitetura e decisões | `docs/architecture/README.md`, ADR-001 e ADR-002 |
| Diagramas (arquitetura, classes, MER, relacional) | `docs/diagrams/` e `docs/diagrams/exports/sprint-09/` |
| Banco de dados | `backend/migrations/`, `database/schema.sql`, seção de banco do Manual Técnico |
| API | `docs/api/README.md`, `docs/api/referencia.md`, `docs/api/openapi.json` |
| IA (ficha do modelo e conjunto de dados) | `docs/ficha-modelo-e-dataset.md` |
| Operação, backup e recuperação | `docs/release-candidate.md` |
| Integração contínua | `docs/integracao-continua.md` |
| QA, bugs e evidências | `docs/qa-sprint-09.md`, `docs/bugs-sprint-09.md`, `docs/evidences/` |
| Relatórios por sprint | `docs/relatorio-sprint-02.md` a `docs/relatorio-sprint-11.md` |
| Manuais e apresentação | `docs/manual-usuario.md`, `docs/manual-tecnico.md`, `docs/roteiro-apresentacao.md` |

### Conformidade com os requisitos funcionais

| Requisito | Situação na 1.0.0-rc.1 | Observação |
|---|---|---|
| RF01 Cadastro, login e perfis | Atendido | QA e Visualizador; sessão de 8 h |
| RF02 Projetos e endpoints | Atendido | Mutação restrita ao QA proprietário |
| RF03 Configuração do teste | Atendido | Método, duração, concorrência, ramp-up, timeout, limites e estratégia |
| RF04 Autorização e parada | Atendido | Confirmação booleana estrita; parada emergencial |
| RF05 Motor concorrente | Atendido | asyncio/httpx com limites |
| RF06 Coleta por janelas | Parcial | Throughput, latências, erros e timeouts coletados; CPU do gerador registrada como 0 e memória como pico do processo |
| RF07 Pipeline de IA | Atendido | Preparação, rotulagem, divisão cronológica, treino e validação |
| RF08 Modelo aprovado e risco | Atendido | Aprovação exige recall ≥ 0,80 |
| RF09 Controle híbrido | Atendido | Limiares 0,40/0,70 combinados às métricas |
| RF10 Fallback por regras | Atendido | Justificativa persistida |
| RF11 Persistência | Atendido | 13 tabelas, migration 20261020_0007 |
| RF12 Comparação das estratégias | Atendido | Média, desvio, extremos e deltas; mediana não implementada |
| RF13 Consulta pelo Visualizador | Atendido | Escrita recusada com 403 na API |

### Decisões que diferem do planejamento inicial

- O rótulo de degradação usa violação de P95 ou de taxa de erro nas cinco janelas futuras; a queda de throughput não compõe o rótulo.
- A comparação usa média, desvio-padrão, mínimo e máximo; a mediana prevista no plano não foi implementada.
- A IA e o controlador foram antecipados para a Sprint 05; a Sprint 11 da disciplina foi dedicada à documentação final, e a campanha experimental com modelo aprovado ficou para antes da entrega final.
- Modelos são globais ao ambiente (sem isolamento por projeto) e há uma única API/worker por banco.
- A documentação das Sprints 09 e 10 registrava o PR #28 como aberto; ele foi integrado à `main` em 15/11/2026, junto com #22, #26, #29 e #30.

## Revisão do código

### Método

A revisão percorreu os módulos do backend (`auth`, `projects`, `load_tests`, `metrics`, `intelligence`, `control`, `reports`, `dashboard`, `exports`, `audit`, `core`, `db`, `runtime`, `cli`), os quatro painéis e utilitários do frontend, os scripts e a configuração (Dockerfiles, Compose, CI, `.gitignore`). Foram aplicados:

| Verificação | Ferramenta | Resultado |
|---|---|---|
| Compilação de todo o backend e scripts | `python3.12 -m compileall` | Sem erros |
| Análise estática (erros, bugs, segurança) | `ruff` (regras F, E9, B, S) | 37 apontamentos analisados; 6 corrigidos; os demais são falsos positivos (anotações em string do SQLAlchemy, fixtures do pytest, senhas de teste, subprocess do laboratório) |
| Testes do frontend | `npm test` (`node --test`) | 14 aprovados, 0 falhas |
| Sintaxe dos roteiros de navegação | `node --check` | Todos válidos |
| Contrato da API | `docs/api/openapi.json` × `docs/api/referencia.md` | 50 operações em ambos |
| Esquema | `database/schema.sql` | 13 tabelas, iguais às migrations e ao ORM |
| Integridade das evidências | `sha256sum -c` (Sprint 10) e `sha256.json` (Sprint 09) | Todos os arquivos conferem (37 + 10) |
| Segredos versionados | busca por `.env`, chaves, tokens e senhas | Nenhum segredo encontrado; seed usa hash inválido de demonstração |
| Últimos resultados registrados | `docs/evidences/sprint-10-revisao/pytest.xml` | 197 testes backend, 0 falhas, 0 skips (15/11/2026) |

### Pontos positivos observados

- Regras de acesso aplicadas no backend e refletidas na interface, com mensagens traduzidas.
- Validações Pydantic estritas, códigos HTTP consistentes (401/403/404/409/422) e auditoria na mesma transação da operação.
- Motor assíncrono sem bloquear o event loop, relógio monotônico, streaming de respostas e recuperação após queda.
- Dependências fixadas com hashes, segredos fora do repositório e CI cobrindo backend com PostgreSQL, frontend e imagens.

### Problemas identificados

| Problema | Severidade | Tratamento |
|---|---|---|
| CPU do gerador sempre 0 (`_local_cpu_percent`), embora a característica faça parte do modelo e a eficiência dependa dela | Média | Documentado como pendência; a correção altera a distribuição de uma característica do modelo e exige nova coleta e retreino |
| Memória registrada como pico acumulado do processo, não por janela | Baixa | Documentado na ficha do modelo |
| Imports não utilizados e variável de laço sem uso | Baixa | Corrigido |
| Imports intencionais (reexportação e registro de modelos ORM) sem marcação | Baixa | Marcados com `noqa` explicativo |
| Descrição da área Relatórios com códigos em inglês (FIXED, RULES, AI_HYBRID), diferente do restante da interface | Baixa | Corrigido para Fixa, Regras e IA híbrida |
| `.gitignore` não cobria `test-results/`, dumps e cópias de artefatos sugeridos pelo guia de backup | Média | Corrigido |
| README sem seções das Sprints 07, 10 e 11, com estrutura de pastas desatualizada e frase obsoleta sobre publicação | Baixa | Corrigido |
| Ausência de ficha do modelo e descrição do conjunto de dados (RNF14) | Média | Criado `docs/ficha-modelo-e-dataset.md` |
| Imagem da API executa como root | Baixa | Recomendado para a próxima versão (usuário sem privilégios no Dockerfile) |
| 28 branches remotas já incorporadas à `main` | Baixa | Recomendada a exclusão após confirmação da equipe |

## Correções e melhorias efetuadas

| Arquivo | Alteração |
|---|---|
| `docs/manual-usuario.md` | Novo Manual do Usuário |
| `docs/manual-tecnico.md` | Novo Manual Técnico |
| `docs/ficha-modelo-e-dataset.md` | Nova ficha do modelo e descrição do conjunto de dados |
| `docs/relatorio-sprint-11.md` | Este relatório |
| `docs/roteiro-apresentacao.md` | Roteiro da apresentação na disciplina |
| `README.md` | Links dos manuais, seções das Sprints 07, 10 e 11, estrutura de pastas atualizada |
| `docs/cronograma-sprints.md` | Registro da Sprint 11 |
| `.gitignore` | `test-results/`, `*.dump`, `model-artifacts-backup/`, `.idea/` |
| `frontend/src/App.tsx` | Texto da área Relatórios com rótulos em português |
| `backend/app/modules/reports/service.py` | Variável de laço não utilizada renomeada |
| `backend/app/modules/load_tests/engine.py`, `scripts/render_current_models.py` | Imports intencionais marcados |
| `backend/tests/test_api.py`, `backend/tests/test_postgres_integration.py` | Imports não utilizados removidos |

As alterações de código não mudam comportamento. Depois delas, o lint não aponta imports não utilizados, o backend compila e os 14 testes do frontend continuam aprovados. **A suíte backend completa (PostgreSQL) não foi reexecutada nesta revisão**, porque o ambiente usado não tinha acesso ao repositório de pacotes Python; ela deve ser rodada pela equipe (`uv run --no-sync pytest -q`) e pelo CI antes do merge.

## Organização do repositório

Repositório: https://github.com/camimcl/sre-fabrica-de-software

| Item verificado | Situação |
|---|---|
| Organização das pastas e arquivos | Monorepo com `backend/`, `frontend/`, `database/`, `docs/` e `scripts/`, descrito no README |
| Código-fonte atualizado | `main` contém a RC 1.0.0-rc.1 (PRs #22–#30 integrados) |
| README com instruções de execução | Docker e execução local, variáveis, testes, rotas e segurança |
| Documentação técnica disponível | Manuais, API, diagramas, ADRs, relatórios e evidências em `docs/` |
| Configuração e dependências | `docker-compose.yml`, `.env.example`, `uv.lock`, `requirements.lock`, `package-lock.json` |
| Histórico de commits | 204 commits; 30 PRs com branches por tarefa e mensagens convencionais |
| Arquivos desnecessários e informações sensíveis | Nenhum segredo versionado; `.gitignore` ampliado; documentos `.docx/.pdf` antigos em `docs/deliverables/` (≈8 MB) podem ser movidos para uma Release |
| Integrantes e informações gerais | Seção "Equipe" do README, com papéis e orientadores |

## Pendências e próximos passos

1. Revisar e integrar esta branch (`docs/s11-documentacao-final`) por PR, com a suíte backend e os checks do CI aprovados.
2. Regularizar a cobrança da conta no GitHub Actions, se o bloqueio da Sprint 10 persistir, e repetir os checks hospedados.
3. Medir a CPU do gerador por janela, coletar novos dados e retreinar; executar a campanha com modelo aprovado (recall ≥ 0,80) e três repetições de Fixa, Regras e IA híbrida.
4. Ensaiar backup e restauração conforme `docs/release-candidate.md`.
5. Excluir as branches já incorporadas e mover os entregáveis binários antigos para uma Release.
6. Gravar os vídeos e preparar a apresentação final (05/12/2026).
