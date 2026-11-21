# Manual do Usuário

## Apresentação e objetivo do sistema

O **LoadForge — Stress and Resilience Evaluator** é uma aplicação web para planejar, executar e analisar testes de carga em aplicações próprias ou expressamente autorizadas. O sistema envia requisições HTTP simultâneas a um endereço cadastrado, mede o comportamento da aplicação (vazão, tempo de resposta e erros) e apresenta os resultados em monitores, relatórios, comparações e painéis.

O diferencial do LoadForge é o **controle adaptativo da carga**. Durante o teste, a cada janela de cerca de dois segundos, o sistema pode aumentar, manter ou reduzir o número de requisições simultâneas. Essa decisão pode ser tomada por regras fixas ou com apoio de um modelo de inteligência artificial treinado localmente, que estima o risco de a aplicação se degradar nas próximas janelas. Nenhum dado é enviado a serviços externos de IA.

Este manual descreve a versão **1.0.0-rc.1** e foi escrito para quem vai usar o sistema, sem exigir conhecimento do código.

## Público-alvo

| Público | Uso principal |
|---|---|
| Profissionais de QA e testes | Cadastrar alvos, configurar cenários, executar testes e gerar relatórios. |
| Desenvolvedores backend | Investigar gargalos, regressões e o efeito de mudanças no desempenho. |
| Profissionais de SRE e DevOps | Acompanhar capacidade, resiliência e o comportamento sob carga. |
| Gestores técnicos | Consultar dashboard, relatórios e comparações sem alterar dados. |

## Perfis de acesso

O LoadForge possui dois perfis. Além do perfil, algumas ações dependem de o usuário ser o **proprietário** do projeto (quem o criou).

| Ação | Visualizador | QA (não proprietário) | QA proprietário |
|---|---|---|---|
| Consultar projetos, execuções, relatórios e dashboard | Sim | Sim | Sim |
| Exportar CSV e PDF de resultados existentes | Sim | Sim | Sim |
| Criar projeto | Não | Sim | Sim |
| Alterar projeto, endpoint ou cenário | Não | Não | Sim |
| Executar carga, parar, gerar relatórios e comparações | Não | Não | Sim |
| Treinar e aprovar modelos de IA | Não | Sim | Sim |
| Administrar usuários e consultar a auditoria (Operações) | Não | Sim | Sim |
| Editar ou excluir a própria conta | Sim | Sim | Sim |

O sistema sempre mantém pelo menos uma conta QA: o último QA não pode ser excluído nem rebaixado para Visualizador.

## Acesso e autenticação

### Endereço

Em uma instalação local padrão, abra o navegador em **http://127.0.0.1:5173**. Se a equipe técnica tiver alterado a porta, use o endereço informado por ela.

### Primeiro acesso

A primeira conta QA é criada pela equipe técnica durante a instalação (consulte o Manual Técnico). Depois disso, novas contas podem ser criadas de duas formas:

- **Criar conta (cadastro público):** na tela inicial, escolha **Criar conta**, informe nome completo, e-mail e senha. Toda conta criada dessa forma recebe o perfil **Visualizador**.
- **Pela administração:** um QA abre **Usuários**, preenche o formulário **Novo usuário** e escolhe o perfil (QA ou Visualizador).

A senha deve ter **no mínimo 12 caracteres**. O e-mail precisa ser válido e não pode estar cadastrado em outra conta.

### Entrar e sair

1. Na tela inicial, selecione **Entrar**.
2. Informe e-mail e senha e confirme.
3. Após o login, o nome e o perfil aparecem no canto superior direito.
4. Para encerrar a sessão, clique em **Sair**.

A sessão permanece ativa ao recarregar a página e expira após **8 horas**. Quando isso acontece, o sistema exibe "Sua sessão expirou ou não é válida. Entre novamente."

![Tela de login (protótipo de referência; a interface implementada segue a mesma organização).](prototypes/exports/01-login.png)

## Visão geral da interface

Depois do login, a interface é dividida em:

- **Cabeçalho:** logotipo, identificação da versão, menu principal e botão **Sair**.
- **Menu principal:** **Projetos**, **Execuções**, **Relatórios**, **Dashboard** e **Usuários** (para o Visualizador, esta última área mostra apenas **Meu perfil**).
- **Título da área:** descreve a tela atual e mostra o selo **Acesso QA** ou **Somente leitura**.
- **Projeto ativo:** nas áreas Execuções, Relatórios e Dashboard há um seletor de projeto. Todas as informações exibidas se referem ao projeto selecionado.
- **Avisos:** mensagens de sucesso ou erro aparecem no canto inferior direito e podem ser fechadas no **×**.

O fluxo de uso recomendado é: **Projetos → Execuções → Relatórios → Dashboard**.

## Projetos e endpoints

Um **projeto** agrupa os alvos que serão testados. Um **endpoint** é o endereço HTTP de um alvo autorizado.

### Cadastrar um projeto (QA)

1. Abra **Projetos**.
2. No formulário **Novo projeto**, informe **Nome** (até 120 caracteres) e, se desejar, **Descrição**.
3. Clique em **Salvar projeto**. O projeto aparece na lista à esquerda.

Cada QA não pode ter dois projetos com o mesmo nome. Para alterar, selecione o projeto e clique em **Editar**; para remover, clique em **Excluir**. A exclusão só é permitida quando o projeto não possui endpoints nem cenários vinculados.

### Cadastrar um endpoint (QA proprietário)

1. Selecione o projeto na lista.
2. No formulário **Novo endpoint**, preencha:
   - **Nome:** identificação do alvo;
   - **URL do alvo:** endereço completo, por exemplo `https://exemplo.com/api`;
   - **Método:** GET, POST, PUT, PATCH, DELETE ou HEAD;
   - **Autorização do alvo confirmada:** marque somente se a organização responsável autorizou o teste;
   - **Evidência da autorização:** descreva o documento, e-mail ou chamado que comprova a autorização (obrigatória quando a autorização é marcada).
3. Clique em **Salvar endpoint**.

URLs com usuário/senha embutidos, fragmentos (`#`) ou métodos como TRACE são recusadas. Somente endpoints com autorização confirmada podem ser usados em cenários.

![Projeto e endpoint autorizado cadastrados e persistidos (captura real da aplicação, Sprint 09).](evidences/sprint-09/01-cadastro-persistido.png)

## Cenários de teste

Abra **Execuções** e selecione o **Projeto ativo**. A área **Inteligência e controle adaptativo** tem três colunas: **Cenários**, **Execuções** e **Modelos locais**, e, abaixo, o **Monitor adaptativo**.

Um **cenário** define como a carga será aplicada. No formulário **Novo cenário**, preencha:

| Campo | Significado | Limites |
|---|---|---|
| Nome | Identificação do cenário | Obrigatório, até 120 caracteres |
| Endpoint autorizado | Alvo que receberá a carga | Apenas endpoints autorizados |
| Duração (s) | Tempo total do teste | 1 a 3.600 segundos |
| Inicial | Requisições simultâneas no início | 1 a 500, menor ou igual à máxima |
| Máxima | Teto de requisições simultâneas | 1 a 500 |
| Ajuste | Aumento por janela (ramp-up) | 0 a 500; 0 mantém a carga fixa |
| P95 limite | Tempo de resposta máximo aceitável para 95% das requisições, em ms | Positivo |
| Erro limite | Taxa de erro máxima aceitável | Entre 0 e 1 (0,05 = 5%) |
| Estratégia | Forma de controle da carga | Fixa, Regras ou IA híbrida |
| Timeout por requisição (ms) | Tempo máximo de espera por resposta | 1 a 60.000 ms |

Clique em **Salvar cenário**. Se a concorrência inicial for maior que a máxima, o botão fica bloqueado e o sistema informa o problema.

**Estratégias disponíveis:**

- **Fixa:** segue a progressão configurada (inicial + ajuste por janela, até a máxima).
- **Regras:** reduz a carga quando o P95 ou a taxa de erro atingem o limite, mantém quando estão a 80% do limite e aumenta quando estão estáveis.
- **IA híbrida:** usa também o risco previsto pelo modelo aprovado. Risco a partir de 70% reduz a carga; a partir de 40% mantém. Se não houver modelo aprovado ou a previsão falhar, o sistema continua automaticamente por regras e mostra **Fallback por regras ativo**.

Para alterar um cenário, selecione-o e clique em **Editar cenário**; para cancelar a edição, use **Cancelar**. A edição vale apenas para novas execuções: as execuções anteriores guardam os parâmetros originais. **Excluir cenário** só é permitido quando não há execuções vinculadas.

![Validação do formulário: concorrência inicial maior que a máxima impede salvar (captura real, Sprint 09).](evidences/sprint-09/02-validacao-concorrencia.png)

## Executar um teste e acompanhar o monitor

1. Selecione o cenário na coluna **Cenários**.
2. Na coluna **Execuções**, marque **Confirmo que tenho autorização para testar este alvo**. Sem essa confirmação, a execução não é criada.
3. Clique em **Criar e iniciar**. O aviso "Execução iniciada. O monitor será atualizado automaticamente." é exibido.
4. Acompanhe o **Monitor adaptativo**. Cada linha é uma janela de cerca de 2 segundos com: **Janela**, **Concorrência**, **Throughput** (requisições por segundo), **P95** (ms), **Erros** (%), **Risco** (probabilidade prevista ou "regras") e **Decisão** (Aumentar, Manter ou Reduzir, com a concorrência anterior e a nova).
5. Ao término, a situação passa para **Concluída**.

Situações possíveis de uma execução: **Pendente**, **Em execução**, **Concluída**, **Cancelada** e **Falhou**. O seletor de execuções permite consultar testes anteriores do cenário.

![Execução concluída com janelas de métricas e decisões do controlador (captura real, Sprint 09).](evidences/sprint-09/03-execucao-metricas.png)

## Parada emergencial

Durante uma execução **Em execução**, o botão **Parada emergencial** interrompe o envio de novas requisições. As requisições já enviadas terminam por resposta ou timeout. A execução passa a **Cancelada**, o motivo é registrado e todas as métricas coletadas até o momento permanecem disponíveis no histórico.

Se o servidor da aplicação for desligado de forma abrupta durante um teste, ao reiniciar o sistema a execução é marcada como **Falhou**, com data e motivo visíveis. O LoadForge não reenvia tráfego automaticamente: para repetir o teste, crie uma nova execução.

![Execução interrompida pela parada emergencial (captura real, Sprint 09).](evidences/sprint-09/05-parada-emergencial.png)

## Modelos locais de inteligência artificial

A coluna **Modelos locais** lista as versões treinadas com algoritmo, quantidade de amostras, recall, F1 e acurácia.

1. **Treinar nova versão (QA):** o sistema usa as janelas de execuções concluídas para treinar e comparar Regressão Logística e Random Forest. É necessário ter ao menos **20 amostras temporais** com exemplos de funcionamento normal e de degradação. Sem dados suficientes, a mensagem informa o motivo e nenhum modelo é aprovado.
2. **Aprovar (QA):** torna a versão **Aprovado** e passa a ser usada pelas execuções com estratégia IA híbrida. Somente versões com **recall de pelo menos 0,80** podem ser aprovadas. A versão aprovada anteriormente passa a **Retirado**.

![Mensagem ao tentar treinar sem base suficiente (captura real, Sprint 09).](evidences/sprint-09/04-validacao-treinamento.png)

## Relatórios e comparação de estratégias

Abra **Relatórios** e selecione o projeto.

### Relatório individual

1. Em **Execuções do projeto**, filtre por estratégia se desejar.
2. Em uma execução encerrada (concluída, cancelada ou com falha), clique em **Gerar relatório** (QA proprietário).
3. O relatório consolida requisições, sucessos, timeouts, duração, throughput, P95, taxa de erro, concorrência máxima e conformidade com os limites. Ele pode ser baixado em **PDF**.

### Comparação

1. Selecione execuções **concluídas** do mesmo projeto, com **pelo menos três de cada estratégia** (Fixa, Regras e IA híbrida) e quantidades iguais. Os contadores indicam quando a seleção está balanceada.
2. Informe um nome e clique em **Gerar comparação**.
3. Em **Resultados comparativos**, veja média, desvio-padrão, mínimo, máximo e diferenças percentuais entre as estratégias. Expanda **Condições registradas** para conferir os parâmetros e as execuções usadas.
4. Use **Exportar comparação CSV** ou **Exportar comparação PDF**.

As execuções precisam ter o mesmo alvo e os mesmos parâmetros. A auditoria da comparação informa quantas janelas tiveram inferência de IA e quantas usaram regras; quando houve fallback, as diferenças não podem ser atribuídas à IA.

![Comparação entre as três estratégias com exportação CSV/PDF (captura real, Sprint 09).](evidences/sprint-09/06-comparacao.png)

## Dashboard, consultas e exportação

A área **Dashboard** possui três abas.

### Dashboard

Mostra, para o projeto ativo, o total de execuções, cenários, endpoints e comparações, a taxa de conclusão, o throughput médio, o P95 médio e o erro médio, além de gráficos de execuções por situação, por estratégia e por dia. Use os campos **De** e **Até** para limitar o período; **Limpar filtros** volta ao estado inicial. Os totais cadastrais (cenários, endpoints) não dependem do período.

![Dashboard com indicadores reais do projeto (captura real, Sprint 09).](evidences/sprint-09/07-dashboard.png)

### Consultas

Permite pesquisar execuções pelo nome do cenário e filtrar por período, situação e estratégia. O resultado é paginado. **Exportar CSV** baixa a lista com os mesmos filtros, e o botão **PDF** de cada linha baixa o relatório da execução (disponível apenas para execuções encerradas que já possuem relatório).

![Consulta com pesquisa e filtros combinados (captura real da Release Candidate, Sprint 10).](evidences/sprint-10/consultas-rc.jpg)

### Operações (somente QA)

Exibe o histórico de auditoria: criação, alteração e exclusão de projetos, endpoints, cenários e usuários, além das transições das execuções feitas pelo motor. Clique em um registro para ver os detalhes da alteração (valores anteriores e novos). Senhas e tokens nunca aparecem no histórico.

![Histórico de operações com detalhe expandido (captura real, Sprint 09).](evidences/sprint-09/10-auditoria.png)

## Usuários e meu perfil

- **QA:** a área **Usuários** lista as contas e permite **Criar usuário**, **Editar** (nome, e-mail, senha e perfil) e **Excluir**. Uma conta com projetos ou execuções vinculados não pode ser excluída.
- **Visualizador:** a área **Meu perfil** permite alterar nome, e-mail e senha da própria conta, ou excluí-la. O Visualizador não pode alterar o próprio perfil para QA.

Ao excluir a própria conta, a sessão é encerrada.

![Administração de usuários pelo QA (captura real, Sprint 09).](evidences/sprint-09/11-usuarios.png)

![Visualizador consultando o dashboard em modo somente leitura (captura real, Sprint 09).](evidences/sprint-09/12-visualizador.png)

## Mensagens, validações e situações comuns

| Situação | Mensagem ou comportamento | O que fazer |
|---|---|---|
| E-mail ou senha errados | "E-mail ou senha incorretos." | Verifique os dados; a senha diferencia maiúsculas e minúsculas. |
| Sessão expirada | "Sua sessão expirou ou não é válida. Entre novamente." | Faça login novamente. |
| E-mail já usado | "Este e-mail já está cadastrado." | Use outro e-mail ou recupere a conta com um QA. |
| Ação reservada ao QA | "Esta ação exige o perfil QA." | Peça a um QA para executar a ação ou alterar seu perfil. |
| Projeto de outro QA | "Somente o QA proprietário pode alterar este projeto." | Consulte os dados ou crie um projeto próprio. |
| Nome de projeto repetido | "Você já possui um projeto com esse nome." | Escolha outro nome. |
| Excluir projeto com dependências | "Remova primeiro os endpoints e cenários vinculados ao projeto." | Exclua os itens vinculados antes. |
| Excluir endpoint com cenários | "Remova primeiro os cenários vinculados a este endpoint." | Exclua ou altere os cenários. |
| Excluir cenário com execuções | "Este cenário possui execuções. Preserve o histórico e utilize outro cenário." | Crie um novo cenário; o histórico é mantido. |
| Remover o último QA | "O último QA do ambiente não pode ser removido." | Promova outra conta a QA antes. |
| Situação da execução mudou | "A situação da execução mudou. Atualize a consulta antes de tentar novamente." | Atualize a tela e verifique a situação. |
| Autorização não confirmada | A execução não é criada. | Marque a confirmação de autorização. |
| Período inválido | "A data inicial deve ser menor ou igual à data final" e a consulta/exportação fica bloqueada. | Corrija as datas ou use **Limpar filtros**. |
| Treino sem dados suficientes | Mensagem de amostras ou classes insuficientes. | Execute mais testes, incluindo períodos com degradação. |
| Comparação inválida | Mensagem sobre execuções não concluídas, desbalanceadas ou com condições diferentes. | Selecione três ou mais execuções concluídas de cada estratégia com os mesmos parâmetros. |
| PDF indisponível | Execuções pendentes ou em andamento não oferecem PDF; sem relatório, o sistema orienta a pedir a geração ao QA proprietário. | Aguarde o término e gere o relatório. |

Campos obrigatórios vazios, URLs inválidas, números fora dos limites e campos desconhecidos são recusados pelo servidor, e a mensagem indica qual campo precisa ser corrigido.

## Boas práticas e uso responsável

- Teste **somente** sistemas próprios ou com autorização formal, registrando a evidência no endpoint.
- Comece com duração e concorrência pequenas e aumente gradualmente.
- Use a **Parada emergencial** ao perceber impacto inesperado no alvo.
- Para comparar estratégias, mantenha alvo, parâmetros e ambiente iguais e repita cada estratégia pelo menos três vezes.
- Resultados de ensaios curtos em ambiente local demonstram o funcionamento do sistema, não a capacidade de produção do alvo.

## Glossário

| Termo | Significado |
|---|---|
| Concorrência | Número de requisições simultâneas enviadas ao alvo. |
| Throughput | Requisições concluídas por segundo (rps). |
| P50, P95, P99 | Tempo de resposta abaixo do qual estão 50%, 95% e 99% das requisições. |
| Janela | Intervalo de cerca de 2 segundos em que as métricas são agregadas. |
| Ramp-up (Ajuste) | Aumento da concorrência a cada janela. |
| Risco | Probabilidade, estimada pelo modelo, de degradação nas cinco janelas seguintes. |
| Fallback | Uso automático das regras quando o modelo não está disponível. |
| Recall | Proporção das degradações reais que o modelo conseguiu antecipar. |
