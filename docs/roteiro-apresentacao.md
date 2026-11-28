# Roteiro de apresentação

Sugestão para uma apresentação de 15 a 20 minutos na disciplina, com demonstração ao vivo da versão 1.0.0-rc.1.

## Preparação (antes da aula)

1. Subir o ambiente com `docker compose up --build -d` e conferir `docker compose ps` e `python -m app.cli check-db`.
2. Ter duas contas: um QA proprietário e um Visualizador.
3. Deixar pronto um projeto com endpoint **local e autorizado** (nunca um site de terceiros) e três cenários equivalentes: Fixa, Regras e IA híbrida.
4. Executar antes três repetições de cada estratégia, para que a comparação possa ser gerada na hora sem esperar.
5. Abrir em abas: interface (`:5173`), Swagger (`:8000/docs`) e o repositório no GitHub.

## Roteiro

| Tempo | Quem | Conteúdo |
|---|---|---|
| 0–2 min | PO (Camile) | Problema, público-alvo e objetivo: medir resiliência sob carga com controle adaptativo e IA local |
| 2–5 min | Scrum Master (Emerson) | Arquitetura em monólito modular, tecnologias, organização por sprints, PRs e CI |
| 5–8 min | Backend (Aline) | Motor assíncrono, janelas de métricas, limites de segurança e parada emergencial |
| 8–11 min | Dados (Ricardo) | Pipeline de IA: características, rótulo de 5 janelas, divisão cronológica, Regressão Logística × Random Forest, meta de recall 0,80 e fallback |
| 11–16 min | Frontend (Cayo) + PO | Demonstração: login → projeto/endpoint → cenário → execução com monitor → parada emergencial → relatório e comparação → dashboard, consulta e exportação PDF → auditoria → login como Visualizador (somente leitura) |
| 16–18 min | PO | Qualidade: 197 testes backend, 14 frontend, verificações de navegação, bugs corrigidos; manuais e documentação |
| 18–20 min | Todos | Limitações honestas (comparações curtas com fallback não provam ganho da IA; CPU do gerador não medida) e próximos passos |

## Mensagens-chave

- A IA é **local** e **integrada** ao controle da carga; sem modelo aprovado, o sistema continua por regras e registra isso.
- Segurança vem antes da carga: alvo autorizado, confirmação explícita, limites e parada emergencial.
- Tudo é rastreável: snapshot dos parâmetros, decisões por janela, versões do modelo com hash e auditoria.

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Por que não usar uma ferramenta pronta (JMeter, k6)? | O objetivo é o controle adaptativo com previsão de degradação, integrado a cadastro, autorização, histórico e comparação. |
| A IA melhora o resultado? | Ainda não comprovado: as comparações registradas usaram fallback. A campanha com modelo aprovado é o próximo passo. |
| Por que recall como meta? | Deixar de prever uma degradação é pior do que um alerta a mais: o alerta só mantém ou reduz a carga. |
| E se a API cair no meio de um teste? | A execução vira "Falhou" no reinício, as métricas ficam preservadas e o tráfego não é reenviado. |
