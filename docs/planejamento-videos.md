# Planejamento dos vídeos

Dois vídeos obrigatórios para a entrega final: um horizontal (16:9, até 10 min) e um vertical (9:16, divulgação no Instagram). Este documento traz roteiro, tomadas, falas, responsáveis e checklist de produção. A gravação e a edição ficam com a equipe.

**Decisão de produção:** ninguém aparece na câmera. Os dois vídeos mostram apenas o produto funcionando (gravação de tela, diagramas e telas de título), com narração em off e legendas. Os integrantes são identificados por cartelas de texto, não por imagem.

## Situação

| Vídeo | Formato | Duração | Situação em 28/11/2026 | Responsável pela edição |
|---|---|---|---|---|
| Apresentação completa | 1920×1080, 16:9 | 8 a 10 min | Roteiro e tomadas definidos; gravação pendente | Cayo |
| Divulgação | 1080×1920, 9:16 | 30 a 45 s | Roteiro definido; gravação pendente | Camile |

## Vídeo 1 — horizontal (16:9), até 10 minutos

Objetivo: mostrar problema, solução, arquitetura, tecnologias, funcionamento e o componente de IA, com o sistema rodando de verdade, apenas em gravação de tela, sem imagem dos integrantes.

| Tempo | Bloco | Na tela | Narração em off (resumo) | Quem narra |
|---|---|---|---|---|
| 0:00–0:30 | Abertura | Cartela animada com logo LoadForge e nomes do grupo (texto) | "Somos o Grupo 21 e este é o LoadForge, uma plataforma de testes de carga com controle adaptativo por IA." | Camile |
| 0:30–1:30 | Problema | Gráfico simples de latência subindo com a carga; manchete genérica de indisponibilidade | Sistemas caem quando o acesso cresce; geradores de carga comuns só percebem depois que a degradação aconteceu. | Camile |
| 1:30–2:30 | Solução | Diagrama do ciclo: motor → métricas → IA → controlador | A cada 2 s o LoadForge mede, prevê o risco de degradação e ajusta a carga antes de quebrar o alvo. | Emerson |
| 2:30–3:45 | Arquitetura e tecnologias | Diagrama de arquitetura (Manual Técnico) + logos React, FastAPI, PostgreSQL, scikit-learn, Docker | Monólito modular, 13 tabelas, 50 rotas, Docker Compose, CI no GitHub. | Emerson |
| 3:45–5:15 | Cadastro e segurança | Gravação de tela: login, projeto, endpoint com autorização, cenário, validação Inicial > Máxima | Só alvos autorizados, confirmação a cada execução, limites e parada emergencial. | Aline |
| 5:15–7:15 | IA em ação | Modelos locais com modelo **Aprovado**; execução IA híbrida com coluna Risco em % e decisões Manter/Reduzir | Modelo treinado com dados reais, recall ≥ 0,80, previsão local por janela, fallback por regras. | Ricardo |
| 7:15–8:30 | Resultados | Comparação Fixa × Regras × IA híbrida, PDF exportado, Dashboard | Números reais da Sprint 12: violações de P95, throughput e quantas janelas usaram a IA. | Ricardo |
| 8:30–9:15 | Qualidade | Terminal com testes aprovados, release v1.0.0 no GitHub | Testes automatizados, Code Freeze e documentação completa. | Cayo |
| 9:15–10:00 | Encerramento | Cartela final com nomes do grupo e link do repositório (sobre a tela do sistema) | Limitações assumidas e próximos passos; agradecimento aos professores. | Todos |

### Tomadas de tela a gravar

1. Login e selo "Acesso QA".
2. Projetos → endpoint com evidência de autorização.
3. Execuções → cenário IA híbrida → **Criar e iniciar** → monitor por 20 s.
4. Coluna **Modelos locais** com a versão aprovada (recall, F1).
5. Parada emergencial em uma execução.
6. Relatórios → comparação da Sprint 12 → **Exportar PDF**.
7. Dashboard e Consultas com filtro.
8. Login como Visualizador ("Somente leitura").
9. GitHub: página da release v1.0.0.

## Vídeo 2 — vertical (9:16), 30 a 45 segundos

Objetivo: chamar atenção no Instagram; ritmo rápido, legendas grandes, música sem direitos autorais. Sem pessoas na imagem: só tela do produto, cartelas e animações de texto.

| Tempo | Cena | Texto na tela |
|---|---|---|
| 0–3 s | Zoom na tela do monitor do sistema, com a latência subindo em vermelho | "Seu sistema aguenta o pico?" |
| 3–8 s | Cartela com logo LoadForge sobre a tela do dashboard | "Grupo 21 criou o LoadForge" |
| 8–18 s | Tela do monitor: concorrência subindo, IA decide **Reduzir** | "IA prevê a degradação e reduz a carga antes de quebrar" |
| 18–28 s | Comparação Fixa × Regras × IA (cartões) | "Menos violações de latência com IA" (usar o número real da Sprint 12) |
| 28–38 s | Cortes rápidos: React, FastAPI, PostgreSQL, scikit-learn, Docker | "Feito em Fábrica de Software" |
| 38–45 s | Logo + @ dos professores | "@pryscillabgoncalves @antenorparnaiba" |

Legenda do post (sugestão): "LoadForge: testes de carga com IA que prevê a degradação antes que o sistema caia. Projeto do Grupo 21 em Fábrica de Software e Tópicos Avançados. @pryscillabgoncalves @antenorparnaiba #FabricaDeSoftware #IA #SRE".

## Checklist de produção

- [ ] Ambiente rodando com os dados da Sprint 12 (seção "Ensaio" do relatório da Sprint 12)
- [ ] Gravação de tela em 1080p, cursor visível, zoom de 125% no navegador
- [ ] Narração em off gravada em local silencioso (cada integrante grava seu bloco); nenhuma imagem de câmera ou rosto nos vídeos
- [ ] Legendas em português nos dois vídeos
- [ ] Música livre de direitos (biblioteca do YouTube Studio ou do editor)
- [ ] Revisão de tempo: 16:9 ≤ 10:00
- [ ] Cartelas de texto com nomes do grupo no início e no fim do vídeo 16:9
- [ ] Revisão de conteúdo: nenhum dado sensível (senhas, `.env`, tokens) aparece na tela
- [ ] Exportar MP4 H.264; publicar o 9:16 marcando os professores
