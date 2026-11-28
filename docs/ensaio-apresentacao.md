# Ensaio da apresentação

Roteiro e registro do ensaio completo exigido na Sprint 12. A preparação técnica do ambiente foi executada e verificada em 28/11/2026 pelo roteiro automático (`scripts/sprint12/RODAR-SPRINT12.bat`); o ensaio com falas e cronômetro é feito pela equipe e registrado na tabela ao final.

## 1. Preparação do ambiente (verificada em 28/11/2026)

| Item | Como verificar | Resultado |
|---|---|---|
| Docker Desktop ativo | `docker version` | Versão do servidor 29.5.2 |
| Serviços saudáveis | `docker compose ps` | db e api `healthy`, frontend `running` (`docs/evidences/sprint-12/servicos.txt`) |
| Banco íntegro | `python -m app.cli check-db` | `ok: true`, 13 tabelas, 33 CHECKs, revisão 20261020_0007 |
| Alvo autorizado | `docker ps` mostra `loadforge-target` | Alvo local com rota `/capacity` |
| Modelo de IA aprovado | Execuções → Modelos locais | Ver relatório da Sprint 12 |
| Dados de demonstração | Relatórios → comparação "Sprint 12 - Fixa x Regras x IA híbrida" | Ver relatório da Sprint 12 |

Para repetir: dar dois cliques em `scripts/sprint12/RODAR-SPRINT12.bat` com o Docker Desktop aberto. A conta QA local fica em `Documentos\loadforge-credenciais-locais.txt` (fora do repositório).

## 2. Sequência da apresentação (20 min)

| Ordem | Tempo previsto | Bloco | Responsável | O que mostrar |
|---|---|---|---|---|
| 1 | 2 min | Problema e público-alvo | Camile | Contexto e objetivo |
| 2 | 3 min | Arquitetura, tecnologias, processo | Emerson | Diagrama, sprints, GitHub, release v1.0.0 |
| 3 | 3 min | Motor de carga e segurança | Aline | Limites, autorização, parada emergencial |
| 4 | 3 min | IA e controlador | Ricardo | Modelo aprovado, métricas, risco por janela, fallback |
| 5 | 5 min | Demonstração ao vivo | Cayo + Camile | Roteiro de 10 passos (abaixo) |
| 6 | 2 min | Qualidade e documentação | Camile | Testes, bugs corrigidos, manuais |
| 7 | 2 min | Limitações e próximos passos | Todos | Ver relatório da Sprint 12 |

### Demonstração ao vivo (10 passos)

1. Login como QA.
2. Projeto "Sprint 12 - evidências": endpoint autorizado com evidência.
3. Execuções: mostrar a versão do modelo **Aprovado** em Modelos locais.
4. Validação: Inicial 50 e Máxima 10 bloqueiam o botão.
5. Criar e iniciar o cenário "Capacidade 8 - IA híbrida"; narrar o monitor (Risco em %, decisões).
6. Parada emergencial na mesma execução: situação Cancelada.
7. Relatórios: abrir a comparação da Sprint 12 e exportar o PDF.
8. Dashboard e Consultas com filtro "IA híbrida".
9. Operações: registro do cancelamento.
10. Visualizador: somente leitura.

## 3. Problemas técnicos possíveis e plano B

| Risco | Sinal | Plano B |
|---|---|---|
| Docker não sobe no notebook da apresentação | `docker version` sem servidor | Abrir o Docker Desktop 10 min antes; ter o vídeo 16:9 pronto para exibir |
| Porta 5432 ocupada | Erro `port is already allocated` | O `.env` do roteiro já usa 55432 |
| Sem internet na sala | Build falha ao baixar imagens | Rodar `docker compose up --build` em casa antes; as imagens ficam em cache |
| Execução demora | Monitor sem linhas | Usar a execução já concluída da comparação para explicar o monitor |
| Projetor corta a tela | Colunas do monitor escondidas | Zoom do navegador em 90% |
| Esquecer a senha local | Login falha | Arquivo `loadforge-credenciais-locais.txt` em Documentos |

## 4. Registro do ensaio (preencher pela equipe)

| Campo | Registro |
|---|---|
| Data e local | |
| Participantes | |
| Duração total | |
| Bloco que estourou o tempo | |
| Problemas técnicos encontrados | |
| Ajustes decididos | |
| Segundo ensaio necessário? | |

| Bloco | Tempo previsto | Tempo real | Observação |
|---|---|---|---|
| 1. Problema | 2:00 | | |
| 2. Arquitetura | 3:00 | | |
| 3. Motor e segurança | 3:00 | | |
| 4. IA | 3:00 | | |
| 5. Demonstração | 5:00 | | |
| 6. Qualidade | 2:00 | | |
| 7. Limitações | 2:00 | | |
