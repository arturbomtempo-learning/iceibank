# Respostas

# Sprint 1

## Funcionalidade adicional - Extrato consolidado

A funcionalidade adicional implementada, exigida pela seção 2.1, é o **extrato consolidado**: um endpoint `GET /extrato` que reúne todas as contas do usuário logado **nas três agências** e devolve o saldo somado, em uma única chamada.

A escolha recaiu sobre ela, entre as sugestões do roteiro, porque é a que mais depende do que este sprint tem de característico. Consultar o saldo de uma conta é trivial, já que a agência responsável guarda tudo o que precisa em memória. Somar os saldos de contas espalhadas por agências diferentes, não: nenhuma agência sozinha tem essa informação, porque a partição (`id_conta % 3`) garante justamente que cada uma só conheça a sua fatia. O endpoint só consegue responder conversando com as outras duas pela rede.

O funcionamento é o seguinte. A agência que recebe a chamada separa as contas locais do usuário e, para cada uma das outras agências, faz uma requisição a uma rota interna nova, `GET /interno/contas/<usuario>`, protegida pelo mesmo **token de serviço** usado no `creditar-remoto`. Ou seja, o token de sessão da pessoa não é repassado adiante, mantendo a decisão de design da Parte F. No fim, junta tudo, ordena por número de conta e devolve a lista com o campo `saldoTotal`.

O contrato ficou assim. A requisição precisa apenas do token de usuário, e pode ser feita a qualquer uma das três agências:

```
GET /extrato
Authorization: Bearer <token>
```

```json
{
    "usuario": "bomtempo",
    "contas": [
        { "id": 6, "nomeAluno": "Artur Bomtempo", "dono": "bomtempo", "saldo": 2500, "agencia": 0 },
        { "id": 7, "nomeAluno": "Artur Bomtempo", "dono": "bomtempo", "saldo": 800, "agencia": 1 },
        { "id": 8, "nomeAluno": "Artur Bomtempo", "dono": "bomtempo", "saldo": 450, "agencia": 2 }
    ],
    "saldoTotal": 3750,
    "agenciasIndisponiveis": []
}
```

O campo `agencia` em cada conta mostra de qual partição ela veio, e o `saldoTotal` é a soma que nenhuma agência conseguiria calcular sozinha. Para efeito de comparação, uma consulta direta pela rota comum `GET /contas/6` só funciona na Agência 0: as outras duas respondem "Conta não encontrada nesta agência", justamente porque não conhecem contas fora da sua fatia. É esse contraste que aparece na evidência em `evidencias/sprint1/funcionalidade-adicional.png`.

Duas decisões que valem registro:

1. **A rota interna não confia no papel informado por quem chama.** Ela consulta o repositório de usuários para descobrir se aquele usuário é gerente ou correntista, e só então decide se devolve todas as contas da agência ou apenas as dele. Se aceitasse um campo enviado pela agência chamadora, bastaria forjar esse campo para ler as contas de qualquer pessoa.
2. **A indisponibilidade de uma agência não derruba o extrato.** Se uma das agências estiver fora do ar, o endpoint devolve o que conseguiu reunir e lista as agências que não responderam no campo `agenciasIndisponiveis`, e o frontend avisa que a soma está incompleta. O teste derrubando a Agência 2 confirmou o comportamento: o extrato continuou respondendo com as contas das Agências 0 e 1 e sinalizando a ausência da terceira.

No frontend, é esse endpoint que faz a tela inicial parecer um internet banking de verdade: a pessoa entra e já vê os cartões de todas as suas contas com o saldo, sem precisar digitar número de conta nenhum.

## Parte B - Relógio de Lamport e registro de eventos

### Questão 1

Se a agência simplesmente adotasse o timestamp recebido, ela poderia estar "voltando no tempo" em relação aos próprios eventos que já processou, o que quebraria a garantia central do algoritmo de que causa vem antes de consequência. Ao usar `max(contador_local, timestampRecebido) + 1`, a agência garante que o novo valor é sempre maior tanto que o último evento que ela mesma processou quanto que o evento que originou a mensagem recebida. Isso é o que faz o relógio de Lamport respeitar a relação de causalidade: como o crédito remoto em creditarRemoto só acontece depois do envio que o originou, seu timestamp precisa necessariamente ser maior que o timestamp daquele envio, e usar apenas o valor recebido não garantiria isso caso a agência que recebe já estivesse com um contador mais adiantado.

### Questão 2

O novo valor do contador da Agência 0 seria `max(10, 3) + 1 = 11`, ou seja, o contador simplesmente continua a partir do próprio valor local (10), ignorando na prática o timestamp mais baixo recebido, e soma 1. Isso mostra que uma agência que processa muitos eventos rapidamente (como a Agência 0 nesse exemplo) tem seu relógio lógico avançando bem mais rápido que o de agências mais lentas, e mensagens vindas de agências atrasadas praticamente não têm efeito sobre o contador de quem já está adiantado. Na prática, isso significa que o valor absoluto do timestamp de Lamport não indica "quanto tempo real passou", só a ordem relativa de causalidade entre eventos relacionados; duas agências com cargas de trabalho muito diferentes podem ter contadores bem distantes um do outro mesmo estando sincronizadas em termos de comunicação.

## Parte D - Transferências

### Questão 1

Na transferência local, o débito e o crédito acontecem dentro do mesmo processo Flask, usando a mesma instância do relógio de Lamport e o mesmo dicionário de contas em memória: os dois eventos são apenas chamadas sequenciais de `relogio.evento_local()` dentro da mesma função, sem nenhuma mensagem cruzando a rede. Como não há troca de mensagem entre processos diferentes, a ordem entre débito e crédito já é garantida naturalmente pela própria execução sequencial do código, sem precisar de nenhum mecanismo especial. Já na transferência entre agências, o débito acontece no processo da agência de origem e o crédito acontece em outro processo (outra agência, com seu próprio relógio de Lamport, rodando de forma independente), comunicados por uma chamada HTTP. É exatamente para esse caso que existem `ao_enviar()` e `ao_receber()`: o timestamp gerado no envio viaja dentro do corpo da mensagem, e a agência de destino usa esse valor para ajustar seu próprio contador, garantindo que o timestamp do crédito remoto fique sempre à frente do timestamp do débito que o causou, preservando a relação de causalidade entre dois processos distintos.

### Questão 2

A falha foi reproduzida derrubando a Agência 1 e tentando transferir novamente da conta 0 para a conta 1. O log da Agência 0 (`agencia/data/eventos-agencia-0.jsonl`) mostra o débito sendo aplicado (`TRANSFERENCIA_DEBITO`, timestamp 7, valor 5) e logo em seguida a falha (`TRANSFERENCIA_FALHOU`, timestamp 9, com o erro `Conexão recusada por http://localhost:4036`). Consultando o saldo da conta 0 depois do erro, o valor debitado não foi revertido: o saldo ficou 55 (100 inicial, menos 30 de uma transferência anterior, menos 10 de uma transferência local, menos os 5 dessa transferência que falhou). Isso significa que o sistema ficou em um estado inconsistente: o dinheiro saiu da conta de origem mas nunca chegou à conta de destino, quebrando a propriedade mais básica esperada de uma transferência bancária, que é ser atômica (ou as duas pontas da operação acontecem, ou nenhuma acontece). Na prática, a soma total de dinheiro registrado no sistema diminuiu, o que numa aplicação bancária real seria inaceitável.

### Questão 3

Uma forma é aplicar um **2PC (two-phase commit)**: antes de debitar de fato, a agência de origem envia uma mensagem de "preparar" para a agência de destino, perguntando se ela está pronta para receber o crédito (conta existe, está disponível etc.); só depois que a agência de destino confirma que está pronta é que a origem efetivamente debita e manda confirmar o crédito. Se a preparação falhar, nada é debitado, evitando o problema atual. Outra forma é usar o padrão **Saga com transação compensatória**: manter o fluxo atual (debita primeiro, depois tenta creditar remotamente), mas, se a chamada remota falhar, disparar automaticamente uma operação de estorno na própria conta de origem, devolvendo o valor debitado e registrando essa compensação no log, em vez de deixar a inconsistência apenas anotada sem nenhuma correção.

## Parte E - Linha do tempo unificada

### Observação sobre os eventos empatados (tarefa 10.2)

Rodando o `mesclar_logs.py` com as três agências, apareceram vários empates de `timestampLamport` entre agências diferentes. O par analisado aqui é o do **Lamport 6**: a Agência 0 registrou um `TRANSFERENCIA_CREDITO` (o crédito da transferência local da conta 0 para a conta 3) às 18:34:28.271470, e a Agência 2 registrou um `TRANSFERENCIA_DEBITO` (início da transferência da conta 2 para a conta 0) às 18:39:14.263725.

Esses dois eventos são **concorrentes, não causalmente relacionados**. Nenhuma mensagem foi trocada entre as duas agências antes deles: cada um é resultado de uma operação local independente, e nenhum dos dois teve como influenciar o outro. O empate no timestamp é justamente o sintoma disso, porque as duas agências evoluíram seus contadores separadamente, sem nada que ligasse uma à outra, e chegaram ao valor 6 por caminhos completamente distintos.

Comparando com o campo `horaParede`, a ordem **não bate** com a de Lamport. Os dois eventos empatam no relógio lógico, mas estão separados por quase 5 minutos de tempo real. Um caso ainda mais evidente aparece entre os Lamport 6 e 7: o evento de Lamport 6 da Agência 2 (18:39:14) aconteceu cerca de 4 minutos e meio **depois** do evento de Lamport 7 da Agência 0 (18:34:48), ou seja, a ordem por Lamport é o inverso da ordem real do relógio de parede. Isso não é um defeito do algoritmo, é o comportamento esperado: para eventos concorrentes, o relógio de Lamport simplesmente não promete nada sobre a ordem.

O contraste com um par realmente causal fica visível no mesmo log: o `TRANSFERENCIA_DEBITO` da Agência 0 (Lamport 2) e o `TRANSFERENCIA_CREDITO_REMOTO` da Agência 1 (Lamport 4) fazem parte da mesma transferência, e aí o relógio respeitou corretamente a ordem (2 < 4), porque existiu uma mensagem ligando um evento ao outro. O mesmo vale para a última linha da linha do tempo, em que a Agência 0 estava no contador 9 e, ao receber uma mensagem com timestamp 7 vinda da Agência 2, aplicou `max(9, 7) + 1 = 10`.

A conclusão é que timestamps iguais não significam "aconteceram ao mesmo tempo", e sim "não há relação de causa e efeito entre eles". A única garantia do relógio de Lamport é a de ida: se A causou B, então `timestamp(A) < timestamp(B)`. A volta não vale, e é por isso que a hora de parede pode contradizer a ordem lógica sem que nada esteja errado.

### Questão 1

Na prática, isso significa que um timestamp de Lamport menor não é prova de causalidade, só uma condição necessária dela. Ao ver dois eventos com `timestamp(A) < timestamp(B)` na linha do tempo, existem duas possibilidades igualmente válidas: A pode ter causado B (por exemplo, um débito numa agência que gerou, via mensagem, o crédito remoto em outra) ou os dois podem ser totalmente independentes, e A só ficou com timestamp menor porque sua agência de origem processava menos eventos, ou processou aquele evento antes no tempo real, sem nenhuma relação com B. O relógio de Lamport, sozinho, não deixa claro em qual dos dois casos a situação se encaixa: para ter certeza, é preciso olhar o conteúdo dos eventos (por exemplo, ver que o `origemAgencia` de um crédito remoto bate com o débito correspondente) e não apenas o número do timestamp. Isso é justamente o que aconteceu nos pares observados no passo 3: só dava para afirmar que o Lamport 2 da Agência 0 causou o Lamport 4 da Agência 1 porque os `detalhes` de ambos os eventos mostravam a mesma operação de transferência, não porque um timestamp era menor que o outro.

### Questão 2

Não, o relógio de Lamport sozinho não é suficiente para isso. Ele só garante a implicação em um sentido (A antes de B causalmente implica `timestamp(A) < timestamp(B)`), mas a volta não vale, então, ao ver dois timestamps diferentes, o sistema não tem como saber se está diante de uma relação de causa e efeito ou de dois eventos concorrentes que por acaso ficaram em ordens diferentes. No passo 3, isso ficou evidente: o par do Lamport 6 (concorrente) e o par dos Lamport 6 e 7, entre a Agência 0 e a Agência 2, tinham a mesma "forma" na linha do tempo de qualquer outro par de timestamps diferentes ou iguais, e só dava para concluir que eram concorrentes analisando o contexto das operações e a hora de parede, não o timestamp de Lamport isoladamente. Um sistema bancário real, que precisa decidir com certeza se duas transferências concorrentes conflitam entre si (por exemplo, para detectar dupla gasto de saldo), não pode depender dessa análise manual e contextual. É exatamente essa lacuna que motiva o relógio vetorial: em vez de um único contador por processo, cada agência passa a manter um vetor com o contador de todas as agências, o que permite comparar dois timestamps e concluir de forma determinística se um aconteceu antes do outro ou se são genuinamente concorrentes, sem precisar inspecionar o conteúdo dos eventos.

## Parte F - Autenticação (JWT)

### Biblioteca escolhida

A biblioteca utilizada foi a **PyJWT**, uma das opções que o próprio roteiro sugere. Ela faz exatamente o necessário para este sprint (gerar e validar um token assinado, com verificação de expiração embutida) sem trazer nenhuma dependência extra de infraestrutura, como banco de sessão ou cache. Para o hash das senhas, o projeto usa `werkzeug.security`, que já vem junto do Flask.

### Formato das credenciais de login

O login é feito com **usuário e senha** em `POST /auth/login`, com a senha guardada em hash, nunca em texto puro. Cada usuário tem um **papel**: `admin`, que representa o gerente da agência, e `cliente`, que representa o correntista. As contas, por sua vez, ganharam um campo `dono`, que aponta para o usuário a quem aquela conta pertence.

Essa separação entre "usuário que faz login" e "conta bancária" resolve uma dependência circular do enunciado: o requisito 3 da seção 11.1 exige token válido inclusive para **criar conta**. Se o login dependesse de uma conta já existente, seria impossível criar a primeira conta do sistema, porque criá-la já exigiria um token vindo de uma conta que ainda não existe. Com papéis, isso deixa de ser um problema e o modelo ainda fica mais fiel ao mundo real, em que quem abre conta é o gerente, e não o próprio cliente.

O sistema nasce com um único usuário semeado, o `admin` (senha `admin1234`), que é o gerente. É ele quem cadastra os correntistas em `POST /usuarios` e depois abre as contas deles. Os usuários ficam em `agencia/data/usuarios.json`, um arquivo lido pelas três agências: as **contas** continuam particionadas, mas as **credenciais** são compartilhadas, senão um correntista cadastrado em uma agência não conseguiria entrar nem receber conta nas outras.

### Tempo de expiração: 1 hora

Um token eterno anularia o propósito da expiração, já que continuaria valendo para sempre caso vazasse. Por outro lado, um tempo muito curto atrapalharia o uso real: alguém consultando saldo e fazendo algumas operações pelo frontend leva minutos nisso, e ser deslogado no meio de uma operação seria uma péssima experiência. Uma hora é um valor bastante comum no mercado para tokens de acesso de sessões web e equilibra os dois lados, dando tempo para uma sessão completa e ainda assim limitando a janela de risco em caso de vazamento.

### A chamada entre agências não usa o mesmo tipo de token do usuário

A chamada de `creditar-remoto` (Parte D) **não reutiliza o token do usuário** que pediu a transferência. O token de usuário representa a sessão de uma pessoa e vale uma hora inteira, então repassá-lo para outra agência espalharia essa credencial para fora de onde ela foi emitida: se a chamada fosse interceptada, quem a capturasse teria acesso à sessão inteira daquela pessoa, e não apenas à transferência em andamento.

Por isso existe um segundo tipo de token, o de **serviço**: a agência de origem gera um token novo na hora da chamada, com `"tipo": "servico"` no lugar de `"usuario"`, sem identidade de pessoa nenhuma e com expiração de apenas 60 segundos. A rota `creditar-remoto` só aceita tokens de serviço, e as rotas de conta só aceitam tokens de usuário, então um token não serve na rota do outro mesmo estando assinado com a mesma chave. Isso segue o princípio de menor privilégio: cada token só vale para aquilo que foi emitido.

### Questão 1

Autenticação é responder "quem é você", e autorização é responder "o que você pode fazer, sendo quem você é". As duas acontecem nessa ordem: primeiro o sistema confirma a identidade de quem chamou a API, depois decide se essa identidade tem permissão para a operação pedida.

A implementação faz **as duas**, em funções separadas cujos nomes deixam a intenção explícita já na declaração das rotas:

1. **Autenticação**: `requer_autenticacao` valida a assinatura e a expiração do token. Token ausente, inválido ou expirado retorna **401**.
2. **Autorização por papel (RBAC)**: `requer_admin` protege a rota de abrir conta, que é operação de gerente. Um correntista autenticado que tente criar uma conta recebe **403**.
3. **Autorização por dono do recurso**: `auth_service.pode_operar_conta` compara o `sub` do token com o campo `dono` da conta nas rotas que leem ou movimentam uma conta específica. O gerente passa em qualquer conta, o correntista só nas dele, e a recusa é **403**.
4. **Separação do token interno**: `requer_servico` protege a rota `creditar-remoto`, que só aceita o token emitido por outra agência.

Respondendo ao exemplo do enunciado: não, um usuário autenticado **não** consegue sacar de uma conta que não é dele, a API responde `403 Forbidden`. O token está válido, o que falta é permissão, e é exatamente essa a diferença entre os dois conceitos. Vale notar que a transferência valida a posse apenas da conta de **origem**, já que receber dinheiro em conta de terceiro é justamente o objetivo de uma transferência.

Uma decisão consciente foi usar 401 e 403 com significados diferentes, como o próprio HTTP define: 401 é "não sei quem você é" e 403 é "sei quem você é, mas você não pode fazer isso". Outra foi guardar no `sub` do token o usuário, e não o id da conta: comparar o `sub` diretamente com o id da conta seria mais simples, mas amarraria cada pessoa a exatamente uma conta, o que não corresponde à realidade de um banco.

### Questão 2

Isso é possível porque o JWT é **autocontido e assinado digitalmente**: tudo o que é preciso para validá-lo (identidade, tipo e prazo de expiração) já vem dentro do próprio token, e a assinatura garante que ninguém alterou esse conteúdo depois que o servidor o emitiu. Para conferir a assinatura, o servidor só precisa da chave secreta que ele já tem em memória, sem perguntar a nenhum banco de dados se aquele token ainda vale.

Isso muda bastante a escalabilidade. Com sessões guardadas em memória no servidor, toda requisição precisaria chegar na mesma instância que criou a sessão, ou esse estado teria que ser compartilhado entre todas as instâncias por um banco ou um cache, o que adiciona uma dependência externa e mais um ponto de falha. Com JWT, qualquer instância que tenha a mesma chave valida o token sozinha, sem consultar nada, e é isso que permite as três agências funcionarem de forma independente sem que uma precise saber quem fez login na outra.

### Questão 3

Se a chave secreta vazasse, a segurança da autenticação inteira cairia por terra. Quem estivesse de posse dela conseguiria forjar tokens válidos sem saber a senha de ninguém: bastaria montar um payload com o papel desejado e um prazo de expiração no futuro, assinar com a chave vazada e operar qualquer conta em qualquer uma das três agências, já que todas compartilham a mesma chave. Pior ainda, essa mesma chave assina os tokens de serviço, então também seria possível forjar chamadas se passando por uma agência falando com a outra. A única forma de conter o estrago seria trocar a chave, o que invalida de uma vez todos os tokens já emitidos, inclusive os legítimos. É justamente por isso que ela nunca pode ir para o controle de versão e precisa vir de uma variável de ambiente ou de um cofre de segredos, como é feito com o arquivo `.env`, que não é versionado.

## Parte G - Frontend

### Questão 1

O token não é reenviado manualmente em lugar nenhum: isso acontece em um ponto único, o **interceptor de requisição** da instância de Axios que fica em `shared/services/api.ts`. Antes de qualquer requisição sair, ele lê a sessão guardada e, se ela existir, injeta o cabeçalho `Authorization: Bearer <token>`. Como todos os serviços do projeto usam essa mesma instância, nenhuma tela, store ou service precisa saber que o token existe: quem escreve uma chamada nova ganha a autenticação de graça, e não há risco de alguém esquecer de anexar o cabeçalho em uma rota.

O armazenamento em si fica isolado em `shared/services/token-storage.ts`, que é o único arquivo que toca no storage do navegador. A sessão é guardada no **`sessionStorage`**, e não no `localStorage`, porque assim o token morre junto com a aba, reduzindo o tempo em que ele fica disponível em uma máquina compartilhada. Junto do token é gravado o instante de expiração, calculado a partir do `expiraEmSegundos` que o login devolve, e toda leitura confere esse prazo antes de entregar a sessão.

### Questão 2

A pessoa é avisada de forma explícita, não recebe um erro genérico. O tratamento acontece em duas camadas.

A primeira é preventiva e local: como o `token-storage` valida o prazo de expiração a cada leitura, uma sessão já vencida é descartada antes mesmo de a requisição sair, e a navegação é barrada pelo guard de rotas.

A segunda vale para o caso em que o token vence entre uma tela e outra, ou é recusado pelo servidor por qualquer motivo. O **interceptor de resposta** identifica o `401`, exibe um aviso com o título "Sessão encerrada" e o texto "Faça login novamente para continuar", limpa a sessão do storage e redireciona para a tela de login. O teste injetando um token realmente expirado no navegador confirmou o fluxo: a aplicação mostrou o aviso e voltou para o login, sem deixar a pessoa presa em uma tela quebrada.

Um detalhe de implementação: o interceptor não importa o roteador nem a store de autenticação diretamente, porque isso criaria uma dependência circular. Em vez disso, ele expõe um `setUnauthorizedHandler`, e o `app/init.ts` registra ali a ação de deslogar e redirecionar quando a aplicação sobe.

### Questão 3

O padrão existe, mas não de forma tão literal quanto no backend, e vale ser honesto sobre isso. O Vue com Composition API não é um framework MVC clássico: ele é baseado em componentes, e o que mais se aproxima do modelo tradicional é o MVVM. Ainda assim, dá para mapear os três papéis:

- **Model**: os serviços em `shared/services/` (que definem os contratos com a API e os tipos como `Account` e `ConsolidatedStatement`) somados às stores do Pinia (`accounts.store`, `auth.store`, `agency.store`), que guardam o estado da aplicação e as regras de acesso a ele.
- **View**: os blocos `<template>` das páginas e os componentes reutilizáveis de `shared/components/`, que só recebem dados e emitem eventos, sem chamar a API diretamente.
- **Controller**: fica dividido entre as ações das stores e o `<script setup>` de cada página, que orquestra formulário, serviço e store. O `app/router` também assume parte desse papel, decidindo o que cada rota exige (autenticação, papel de gerente) antes de liberar a navegação.

O ponto mais misturado é justamente o Controller, que não mora em um arquivo próprio: ele está espalhado entre a store e o script da página. Na `TransferPage`, por exemplo, o script valida o formulário, chama o serviço, monta o resultado e manda a store recarregar os saldos, ou seja, faz trabalho de controller dentro do arquivo do componente. Foi uma escolha consciente por seguir a arquitetura por módulos definida no `INSTRUCTIONS.md` do projeto, que organiza o código por funcionalidade em vez de por camada, mas vale reconhecer que isso afasta o frontend do MVC estrito. Quem segue o padrão à risca é o backend, onde `routes.py`, `controllers/` e `services/` separam as camadas de forma bem mais clara.

# Sprint 2

## Funcionalidade adicional - Confirmação de entrega

A funcionalidade adicional implementada, exigida pela seção 2.1, é a **confirmação de entrega**: a agência de destino publica um segundo evento informando o desfecho do crédito, e a agência de origem o consome, fechando o ciclo da transferência.

A escolha recaiu sobre ela, entre as sugestões do roteiro, porque é a única que resolve um problema que este mesmo documento aponta como aberto. Na Questão 2 da Parte C ficou registrado que a mensageria trouxe desacoplamento temporal mas piorou a informação devolvida a quem chama: a origem passou a receber `HTTP 200` mesmo quando o crédito falha no destino, e o único registro da falha ficava no log da outra agência. A origem debitava, publicava e nunca mais sabia o que tinha acontecido.

O funcionamento acompanha o caminho inverso do crédito. A mensagem publicada em `agencia.<destino>.creditar` passou a carregar também o campo `idOrigem`, que é a conta de onde o dinheiro saiu. Depois de processar o crédito, com sucesso ou não, o destino publica em `agencia.<origem>.confirmacao` uma mensagem com `aplicado` verdadeiro ou falso, o motivo da falha quando houver, e um `vetorEnvio` novo obtido de `ao_enviar`. A agência de origem consome essa chave e decide o que fazer:

- Se `aplicado` é verdadeiro, registra `TRANSFERENCIA_CONFIRMADA` e encerra o ciclo.
- Se é falso, **credita o valor de volta na conta de origem** e registra `TRANSFERENCIA_ESTORNADA`, anotando o motivo que veio do destino.
- Se a própria conta de origem não existir mais, registra `ESTORNO_FALHOU`, deixando a inconsistência explícita em vez de silenciosa.

Esse estorno automático é exatamente o padrão **Saga com transação compensatória** que a Questão 3 da Parte D do Sprint 1 apontou como alternativa ao 2PC, agora implementado de fato.

A infraestrutura não precisou de fila nova. A chave `agencia.<id>.confirmacao` é vinculada à mesma `fila-agencia-<id>` que já existia, o que preserva a exigência de três filas, uma por agência. Para isso o `assinar` do `mensageria.py` passou a receber um dicionário de manipuladores por assunto, e o callback despacha pela última parte da routing key.

Os dois cenários foram testados de ponta a ponta com as três agências rodando e o RabbitMQ real da instância do CloudAMQP, e estão registrados em `evidencias/sprint2/funcionalidade-adicional.png`.

No **caminho feliz**, a transferência de R$ 300,00 da conta 0 para a conta 1 publicou `{"idConta": 1, "idOrigem": 0, "valor": 300, "vetorEnvio": [3, 0, 0], "origemAgencia": 0}`. O destino creditou, a origem recebeu a confirmação e registrou `TRANSFERENCIA_CONFIRMADA` com vetor `[4, 3, 0]`. Os saldos ficaram em R$ 700,00 na origem e R$ 800,00 no destino, somando os mesmos R$ 1.500,00 do início.

No **caminho de falha**, a conta de destino foi removida antes da transferência de R$ 200,00, reproduzindo o cenário da Parte C. A sequência observada foi esta:

```
[agencia-0] TRANSFERENCIA_DEBITO      [5, 3, 0]
[agencia-1] CREDITO_REMOTO_FALHOU     [6, 4, 0]  motivo: conta nao encontrada
[agencia-0] TRANSFERENCIA_ESTORNADA   [7, 5, 0]  motivo: conta nao encontrada
```

O saldo da origem caiu de R$ 700,00 para R$ 500,00 no débito e voltou para R$ 700,00 após a confirmação negativa. **A soma de dinheiro do sistema foi preservada**, que é precisamente o que não acontecia antes: no teste da Parte C, os R$ 200,00 sumiram e só restou uma linha de log dizendo que o crédito falhou.

O vetor também confirma que a confirmação é causalmente posterior ao crédito. O `TRANSFERENCIA_ESTORNADA` saiu com `[7, 5, 0]`, e o `5` na posição 1 só pode ter vindo da Agência 1 dentro da mensagem de confirmação, pelo `ao_receber`.

Três decisões merecem registro:

1. **A confirmação só é publicada para créditos vindos de outra agência.** Se `origemAgencia` for a própria agência, ou se faltar `idOrigem`, nada é publicado, porque transferência local já é resolvida de forma síncrona dentro do mesmo processo.
2. **Mensagem malformada não gera confirmação.** Quando o corpo não passa na validação, o evento vai para `CREDITO_REMOTO_FALHOU` e o ciclo não é fechado, já que não há como confiar no remetente declarado em uma mensagem que nem o formato respeita.
3. **Falha ao publicar a confirmação não desfaz o crédito.** A publicação fica em um `try`, e um erro ali é registrado no console sem reverter o que já foi aplicado, porque o crédito no destino é um fato consumado e desfazê-lo criaria uma inconsistência pior.

A limitação conhecida é a mesma do crédito remoto: não há controle de idempotência. Se o broker reentregar uma confirmação negativa, o estorno seria aplicado duas vezes. Resolver isso exige identificador único por transferência e registro das mensagens já processadas, que é tema do Sprint 4.

## Parte B - Relógio vetorial

### Questão 1

O vetor cresce **linearmente** com o número de processos, porque guarda exatamente um contador por agência. Com 10 agências, cada mensagem passaria a carregar 10 inteiros em vez de 3, e o mesmo vale para cada linha gravada nos arquivos de evento, já que o `registro_eventos.py` serializa o vetor inteiro no campo `timestampVetorial`.

O custo real foi medido serializando em JSON o corpo que o `transferencias_controller.py` envia para a rota `creditar-remoto` (`valor`, `timestampVetorial` e `origemAgencia`) e a linha correspondente no `.jsonl`:

| Agências | Corpo do `creditar-remoto` | Linha no log | Comparado ao Lamport |
| :------: | :------------------------: | :----------: | :------------------: |
|    3     |            65 B            |    200 B     |         1,2x         |
|    10    |            86 B            |    221 B     |         1,5x         |
|    50    |           206 B            |    341 B     |         3,7x         |
|   100    |           356 B            |    491 B     |         6,4x         |
|   1000   |           3056 B           |    3191 B    |        54,6x         |

Com Lamport o mesmo corpo ocupa 56 B, porque o timestamp é um único inteiro. Subir de 3 para 10 agências custa 21 bytes por mensagem, o que é irrelevante diante do próprio cabeçalho HTTP e do token JWT que já viajam em cada chamada. Nessa escala, portanto, **não é um problema**: o ganho de poder determinar concorrência com certeza compensa com folga alguns bytes a mais.

O custo só passa a pesar quando o número de processos cresce de verdade. Com 1000 agências o corpo fica quase 55 vezes maior que o de Lamport, e aí o vetor deixa de ser um detalhe e passa a dominar o tamanho da mensagem. Pior que o tráfego é o armazenamento: como cada evento registrado carrega o vetor completo, o log cresce na mesma proporção, e um script de análise como o `mesclar_logs.py` precisa manter todos esses vetores em memória para comparar pares.

No código deste projeto, porém, o limite mais concreto não é o tamanho em bytes, e sim o fato de o número de agências ser **fixo e conhecido na inicialização**. O relógio é construído em `app.py` como `RelogioVetorial(id_agencia, config.NUMERO_AGENCIAS)`, e o `_vetor_valido` do `transferencias_controller.py` recusa qualquer vetor cujo comprimento seja diferente de `config.NUMERO_AGENCIAS`. Esse comportamento foi testado enviando para a Agência 1 um corpo com `"timestampVetorial": [1, 2]`, de duas posições: a resposta foi **HTTP 400**, e o relógio da agência não foi alterado, continuando no mesmo vetor anterior. Ou seja, crescer de 3 para 10 agências não é uma troca de número no `config.py`: as mensagens em trânsito com 3 posições passariam a ser rejeitadas, e todos os eventos já gravados ficariam com vetores de comprimento incompatível com os novos, inviabilizando a comparação entre eventos antigos e recentes. Em um sistema real com entrada e saída dinâmica de nós, é esse acoplamento a uma composição fixa de participantes, mais do que os bytes, que torna o relógio vetorial difícil de escalar.

### Questão 2

Dado `V1 = [3, 1, 0]` e `V2 = [3, 2, 0]`, **V1 aconteceu antes de V2**.

Comparando posição a posição, `V1[i] <= V2[i]` vale para todas as três posições, e os vetores são diferentes:

|    Posição    | V1  | V2  | `V1[i] <= V2[i]` |
| :-----------: | :-: | :-: | :--------------: |
| 0 (Agência 0) |  3  |  3  |   sim (igual)    |
| 1 (Agência 1) |  1  |  2  |       sim        |
| 2 (Agência 2) |  0  |  0  |   sim (igual)    |

Como nenhuma posição de V1 é maior que a de V2, e a posição 1 é estritamente menor, V1 domina em nenhum ponto e é dominado em um: essa é exatamente a definição de `V1 -> V2`, ou seja, existe relação de causa e efeito.

Esse par foi reproduzido com a própria classe `RelogioVetorial` do projeto para confirmar que ele corresponde a uma sequência possível do sistema. A Agência 0 registra dois eventos locais, chegando a `[2, 0, 0]`, e então chama `ao_enviar()`, que incrementa a própria posição e produz `[3, 0, 0]`, o vetor que viaja dentro da mensagem. A Agência 1, ainda zerada, executa `ao_receber([3, 0, 0])`: o `max` posição a posição dá `[3, 0, 0]` e o incremento da posição 1 resulta em `V1 = [3, 1, 0]`. Em seguida, um `evento_local()` na mesma Agência 1 produz `V2 = [3, 2, 0]`. Os dois eventos são consecutivos **dentro do mesmo processo**, o que torna a relação causal evidente: o segundo só pôde acontecer depois do primeiro.

Esse mesmo formato apareceu no servidor rodando de verdade. No teste com as três agências, a Agência 1 registrou `[0, 1, 0]` no `CRIAR_CONTA` e `[3, 2, 0]` no `TRANSFERENCIA_CREDITO_REMOTO`, que é exatamente o `V2` desta questão, e a comparação posição a posição classifica o par como **ANTES**, pelo mesmo motivo: um vetor é menor ou igual ao outro em todas as posições.

### Questão 3

Dado `V1 = [3, 1, 0]` e `V2 = [1, 3, 0]`, os eventos são **concorrentes**.

Aqui nenhum dos dois vetores domina o outro:

|    Posição    | V1  | V2  |   Relação    |
| :-----------: | :-: | :-: | :----------: |
| 0 (Agência 0) |  3  |  1  | V1 **maior** |
| 1 (Agência 1) |  1  |  3  | V1 **menor** |
| 2 (Agência 2) |  0  |  0  |    iguais    |

Como `V1 <= V2` falha na posição 0 e `V2 <= V1` falha na posição 1, não vale nem `V1 -> V2` nem `V2 -> V1`. Isso significa que nenhum dos dois eventos teve como influenciar o outro: cada processo avançou por um caminho que o outro não conhecia. Lendo o conteúdo dos vetores, V1 pertence a um ponto da execução em que já se sabia de 3 eventos da Agência 0 mas de apenas 1 da Agência 1, enquanto V2 vem de um ponto em que se sabia de 3 eventos da Agência 1 mas de apenas 1 da Agência 0. Nenhum dos dois estados é alcançável a partir do outro.

Os dois vetores foram reproduzidos com a classe real, em cenários independentes. No primeiro, a Agência 0 avança dois eventos locais e envia, e a Agência 1, ainda zerada, recebe: o resultado é `[3, 1, 0]`. No segundo, é a Agência 1 que avança dois eventos locais antes de receber uma mensagem de uma Agência 0 recém-iniciada, produzindo `[1, 3, 0]`. São duas histórias que não se cruzam, e é por isso que a comparação devolve `CONCORRENTES`.

Esse é justamente o cenário que o relógio de Lamport não conseguia distinguir, como registrado na Parte E do Sprint 1. No teste com o servidor real, um depósito foi gerado na Agência 2 sem nenhuma relação com a transferência que acontecia entre as Agências 0 e 1: o `TRANSFERENCIA_DEBITO` da Agência 0, com `[5, 3, 0]`, e o `DEPOSITO` da Agência 2, com `[0, 0, 2]`, saem como **CONCORRENTES** pela mesma regra desta questão, com cada vetor maior em uma posição e menor em outra.

Dos 57 pares entre agências diferentes daquele log, 22 saíram como concorrentes e 35 como causalmente ordenados. A distribuição por dupla de agências é o que mais confirma a regra:

| Dupla                 | Pares | Concorrentes | Causais |
| :-------------------- | :---: | :----------: | :-----: |
| Agência 0 e Agência 1 |  24   |      2       |   22    |
| Agência 0 e Agência 2 |  24   |      14      |   10    |
| Agência 1 e Agência 2 |   9   |      6       |    3    |

As Agências 0 e 1 são as que mais trocaram mensagens, com duas transferências e as respectivas confirmações, e quase tudo entre elas aparece como causal. A Agência 2 entrou tarde na conversa, com uma única transferência recebida, e por isso mantém mais pares concorrentes.

O detalhe mais interessante está na última linha. As Agências 1 e 2 **nunca trocaram mensagem diretamente**, nenhuma publicou nada para a fila da outra, e ainda assim 3 pares entre elas saem como causalmente ordenados. Isso não é erro do algoritmo, é a **transitividade** da relação de causalidade: a Agência 0 recebeu informação da Agência 1 e, mais tarde, publicou para a Agência 2 carregando no vetor tudo o que já sabia. O relógio vetorial enxerga essa cadeia indireta, que é exatamente o tipo de relação que uma inspeção manual do conteúdo dos eventos não revelaria, já que nenhum campo do evento da Agência 2 menciona a Agência 1. A ordem causal só aparece onde a informação circulou, direta ou indiretamente, e é isso que o vetor registra.

## Parte C - Publish/Subscribe entre agências

### Questão 1

Quando a Agência 1 voltou, **a mensagem foi entregue, mas a conta não existia mais para receber o crédito**. Assim que o processo subiu e o consumidor se ligou à fila, o log dela registrou:

```
[mensageria] consumindo fila-agencia-1 com a chave agencia.1.creditar
[Vetor [5,1,0]] CREDITO_REMOTO_FALHOU {'idConta': 1, 'valor': 200, 'origemAgencia': 0, 'motivo': 'conta nao encontrada'}
```

A mensagem, portanto, **não sumiu**: ela ficou retida no broker durante todo o tempo em que a Agência 1 esteve fora do ar e foi entregue no instante da reconexão. É o que a configuração do `mensageria.py` garante, com `durable=True` na exchange e na fila e `delivery_mode=2` na publicação, que fazem o RabbitMQ gravar a mensagem em disco em vez de descartá-la por falta de consumidor.

O próprio vetor comprova a entrega. A Agência 1 reiniciada tinha o relógio zerado em `[0, 0, 0]`, e mesmo assim o evento foi registrado com `[5, 1, 0]`. O `5` na posição 0 não poderia ter sido produzido por ela, já que ela nunca executou nenhum evento da Agência 0: esse valor só pode ter chegado dentro da mensagem, pelo `ao_receber`, que fez o `max` entre `[0, 0, 0]` e o `[5, 0, 0]` publicado pela origem e depois incrementou a própria posição.

A publicação também se confirmou mesmo com o destino fora do ar. A resposta da transferência, capturada com `curl -i`, foi `HTTP/1.1 200 OK` às 00:58:30, com o corpo `{"mensagem":"Transferência publicada para a agência de destino (entrega assíncrona)."}`, e o log da Agência 0 marcou `[Vetor [4,0,0]] TRANSFERENCIA_DEBITO` no mesmo instante. Ou seja, a origem debitou e publicou normalmente, sem nem saber que a outra agência estava desligada, que é exatamente a indireção que a mensageria introduz.

**A falha, então, não foi da mensageria.** O motivo registrado é `conta nao encontrada`, e a causa é a ausência de persistência das contas. No `app.py`, o estado é criado como `app.config["CONTAS"] = {}`, um dicionário em memória: ao encerrar o processo da Agência 1, a conta 1 deixou de existir junto com ele. Quando a mensagem chegou, o consumidor encontrou a fila funcionando, o vetor correto e o valor certo, mas nenhuma conta onde aplicar o crédito. O relógio vetorial também é perdido pelo mesmo motivo, e é por isso que ele reiniciou em `[0, 0, 0]`.

O efeito prático é que o dinheiro continua desaparecido, só que por um motivo diferente do Sprint 1. Conferindo os saldos depois do teste, a conta 0 ficou com R$ 500,00, resultado de R$ 1.000,00 iniciais menos os R$ 300,00 da primeira transferência e os R$ 200,00 desta, enquanto a consulta à conta 1 respondia "Conta não encontrada nesta agência". Os R$ 200,00 saíram da origem e não chegaram a lugar nenhum. A diferença é que agora essa perda está registrada de forma explícita como `CREDITO_REMOTO_FALHOU`, com o motivo anotado no log, em vez de apenas um erro de rede do lado de quem chamou.

### Questão 2

O que melhorou foi o **desacoplamento temporal** entre as duas agências. No Sprint 1, a origem chamava `POST /contas/<id>/creditar-remoto` na agência de destino e ficava presa ao resultado daquela chamada: se o destino estivesse fora do ar, o `requests` levantava exceção, o evento `TRANSFERENCIA_FALHOU` era gravado e o cliente recebia `HTTP 502` com a frase "Falha ao contatar agência de destino. Débito já aplicado.". A tentativa de crédito morria ali, sem nenhum registro do lado do destino, e nada no sistema guardava a intenção de creditar. Com a mensageria, a mesma situação devolveu `HTTP 200` e a mensagem ficou retida na fila até a Agência 1 voltar, momento em que foi entregue. A origem nem precisa saber se o destino está no ar, que é justamente o ponto da comunicação indireta: ela publica num broker e segue em frente.

O que continua em aberto é a **correção do sistema**, e essa distinção é o centro da pergunta. Que a mensagem não se perca diz apenas que a intenção de creditar sobreviveu à queda. Não diz que ela foi cumprida. No teste realizado, ela foi entregue e mesmo assim o crédito não aconteceu, porque a conta tinha desaparecido junto com o processo, gerando `CREDITO_REMOTO_FALHOU`. O saldo final comprova: a conta 0 ficou com R$ 500,00 e os R$ 200,00 debitados não estão em lugar nenhum. A soma de dinheiro do sistema diminuiu, exatamente como no Sprint 1. A mensageria resolveu a perda da mensagem, não a atomicidade da operação.

Há ainda um ponto em que a mudança **piorou** a situação, e vale registrar com honestidade. No Sprint 1, o cliente recebia `502` e sabia que algo tinha dado errado; a resposta era ruim, mas informativa. Agora ele recebe `200` com a mensagem "Transferência publicada", e esse `200` significa apenas que o broker aceitou a publicação. Ele não promete que o crédito vai ser aplicado, e no teste realizado não foi. Ou seja, quem chamou a API ficou com **menos** informação do que tinha antes, porque o sucesso aparente esconde uma falha que só vai aparecer no log da outra agência. O frontend herda esse problema: ele mostra a transferência como concluída e recarrega os saldos, mas o saldo do destino pode nunca ser atualizado.

Resolver isso de verdade exige garantir atomicidade entre as duas pontas, que é o tema do Sprint 4. Com o que existe hoje, dariam para reduzir os sintomas uma persistência das contas em disco, que evitaria o caso específico reproduzido, e um evento de confirmação publicado de volta pelo destino, que permitiria à origem saber se o crédito foi aplicado e estornar o débito quando não tiver sido.

### Questão 3

**Sim, é um problema de segurança**, e ele é maior do que parece, porque representa uma proteção que existia no Sprint 1 e deixou de existir.

Na versão anterior, o crédito remoto entrava por uma rota HTTP registrada como `requer_servico(transferencias_controller.creditar_remoto)`. Qualquer requisição precisava apresentar um token de serviço assinado com a chave do sistema, e a proteção se confirma na prática: chamando uma rota de serviço com um token comum de usuário, a resposta é `HTTP 403`. Agora o crédito entra pela fila, e o `aplicar_credito_remoto` valida apenas o formato da mensagem, ou seja, se `idConta` é inteiro, se `valor` é positivo e se `vetorEnvio` tem o tamanho certo. Nada ali verifica **quem** publicou.

Essa exposição foi testada publicando na fila da Agência 1 uma mensagem forjada, sem credencial nenhuma:

```
{"idConta": 7, "valor": 999999, "vetorEnvio": [1, 0, 0], "origemAgencia": 0}
```

O consumidor aceitou e registrou um `TRANSFERENCIA_CREDITO_REMOTO` normal, levando o saldo da conta de R$ 100,00 para R$ 1.000.099,00. O campo `origemAgencia` é apenas um dado dentro do corpo, declarado por quem publica, então não serve como identificação: é o mesmo tipo de confiança indevida já evitado na rota interna do extrato consolidado, onde o papel do usuário é consultado no repositório em vez de aceito do chamador.

A pergunta sugere pensar em quem consegue publicar na exchange hoje, e a resposta é o ponto central. O `RABBITMQ_URL` da instância CloudAMQP contém usuário e senha com permissão total sobre o vhost, e **as três agências compartilham exatamente a mesma credencial**. Não existe usuário por agência nem restrição de routing key: qualquer processo que tenha essa URL pode publicar em `agencia.0.creditar`, `agencia.1.creditar` ou `agencia.2.creditar`, se passando por qualquer uma das outras. A única barreira real é o sigilo da URL, que hoje vive em uma variável de ambiente.

No ambiente de desenvolvimento o risco prático é baixo, já que a instância é individual e a URL não é publicada. Mas a propriedade de segurança que sustenta isso deixou de ser "o sistema verifica quem está pedindo" e passou a ser "ninguém mais conhece a senha do broker", o que é bem mais frágil e não sobreviveria a um ambiente real. Duas correções seriam possíveis sem sair do que o projeto já tem: incluir no corpo da mensagem o mesmo token de serviço do Sprint 1 e verificá-lo no consumidor antes de aplicar o crédito, mantendo a autenticação independente do transporte; ou criar um usuário por agência no RabbitMQ com permissão de publicação restrita por routing key, de modo que a Agência 0 sequer consiga publicar na fila fingindo ser a Agência 2.

## Parte D - Linha do tempo causal

### Questão 1

O que torna a comparação confiável é o vetor guardar **um contador separado por agência**, em vez de comprimir tudo em um número só. Cada posição responde a uma pergunta específica: quantos eventos daquela agência este evento já conhece. É essa informação que o relógio de Lamport destrói.

O Lamport garante apenas uma implicação, e em um sentido só: se `a` causou `b`, então o timestamp de `a` é menor que o de `b`. A volta não vale. Timestamp menor não prova causalidade, porque dois eventos sem nenhuma relação entre si também podem receber números diferentes, apenas por terem acontecido depois de quantidades diferentes de eventos locais em cada processo.

Isso aparece de forma direta na evidência capturada no Sprint 1, em `evidencias/sprint1/linha-do-tempo.png`. Lá estão estas duas linhas:

```
[Lamport 1] (2026-09-04T18:33:14) agencia-1 - CRIAR_CONTA {"id": 1, "nomeAluno": "Bruno", "saldoInicial": 50}
[Lamport 2] (2026-09-04T18:33:24) agencia-0 - TRANSFERENCIA_DEBITO {"idOrigem": 0, "idDestino": 1, "valor": 30}
```

Olhando só para `1 < 2`, a leitura natural é que a abertura da conta do Bruno aconteceu antes do débito e poderia tê-lo influenciado. Isso é falso: são agências diferentes, nenhuma mensagem passou entre elas antes desses dois eventos, e o `1` da Agência 1 só reflete que aquela agência tinha executado um evento local, não que ela estivesse atrás da Agência 0. O mesmo log também traz o caso oposto, com `TRANSFERENCIA_DEBITO` da Agência 0 e `CRIAR_CONTA` da Agência 2 ambos em `[Lamport 2]`, onde os números iguais igualmente não dizem nada. Em resumo, nenhum dos dois casos permite concluir coisa alguma, e é por isso que o script do Sprint 1 só conseguia ordenar eventos, nunca classificá-los.

No relógio vetorial esse mesmo par vira `[0,1,0]` contra `[2,0,0]`, e agora a resposta é definitiva. A relação deixa de ser uma implicação de mão única e passa a valer nos dois sentidos: `a` precede `b` **se e somente se** o vetor de `a` for menor ou igual ao de `b` em todas as posições. Quando nenhum dos dois domina o outro, a concorrência está provada, não suposta.

O mecanismo que sustenta isso está no `ao_receber` do `relogio_vetorial.py`. Ele faz `max` posição a posição entre o vetor local e o recebido antes de incrementar a própria posição, e esse `max` é o que transporta o conhecimento causal de uma agência para a outra sem misturá-lo. O Lamport fazia `max` sobre um escalar, o que juntava as histórias de todos os processos em um valor único e tornava impossível saber de quem veio o quê.

Na prática, a parte decisiva da comparação são as posições que cada evento ocupa no próprio vetor. Se o evento `a` da Agência 0 tem `V[0] = 2` e o evento `b` da Agência 1 tem `V[0] = 0`, então `b` não pode ter sido causado por `a`, porque a Agência 1 não tinha recebido nada da Agência 0 naquele momento. A equivalência dessa leitura com a comparação completa foi verificada testando as duas regras lado a lado em 2.999.025 pares gerados e também em todos os pares dos logs reais do projeto: **zero divergências** entre elas.

### Questão 2

O par que o script classificou como concorrente e que foi escolhido para análise é este:

```
[agencia-0] CRIAR_CONTA ([1,0,0])  x  [agencia-1] CRIAR_CONTA ([0,1,0])
```

São a abertura da conta 0, do Artur Bomtempo, com saldo inicial de R$ 1.000,00 na Agência 0, e a abertura da conta 1, da Maria Souza, com R$ 500,00 na Agência 1. **Faz todo sentido serem concorrentes**, e o motivo é que nenhuma das duas operações precisou de qualquer informação vinda da outra agência para acontecer.

Abrir uma conta é uma operação inteiramente local. O `criar_conta` valida o corpo, confere no `repositorio_usuarios` se o dono existe, verifica pelo `config.agencia_responsavel` se o id pertence àquela agência e grava a conta no dicionário em memória. Em nenhum ponto desse caminho há uma chamada de rede para outra agência, e a regra de partição `id % 3` é calculada localmente, com uma constante do `config.py`, sem consultar ninguém. Nada do que a Agência 1 fez poderia alterar o resultado do que a Agência 0 fez, e vice versa.

Os próprios vetores registram essa ignorância mútua de forma explícita. O evento da Agência 0 saiu como `[1,0,0]`, com zero na posição 1, o que significa que, naquele instante, a Agência 0 nunca tinha absorvido nenhum evento da Agência 1. O evento da Agência 1 saiu como `[0,1,0]`, com zero na posição 0, dizendo o mesmo na direção oposta. Como cada um desconhece completamente o outro, nenhum dos dois pode ser causa do outro, e é exatamente essa dupla ignorância que o algoritmo detecta quando conclui que nenhum vetor domina o outro.

Vale destacar o que a hora de parede diz sobre esse par, porque é aí que a intuição falha. Os dois eventos foram registrados às 13:33:25,894 e às 13:33:25,916, a apenas **22 milissegundos** um do outro, o que poderia sugerir que são simultâneos no sentido físico. Mas o mesmo log mostra que essa proximidade é irrelevante para a classificação.

Basta olhar os dois extremos entre os pares concorrentes desse log. O mais próximo no relógio físico são o `TRANSFERENCIA_DEBITO [2, 0, 0]` da Agência 0 e o `CRIAR_CONTA [0, 1, 0]` da Agência 1, separados por 15 milissegundos. O mais distante são o `CRIAR_CONTA [1, 0, 0]` da Agência 0 e o `DEPOSITO [0, 0, 2]` da Agência 2, separados por **11,3 minutos**, às 13:33:25 e às 13:44:42. Os dois pares recebem exatamente a mesma classificação. Ordenados por hora de parede, o segundo par aparece com onze minutos de separação e qualquer leitura ingênua concluiria que existe uma sequência entre eles, mas o vetor desmente. A distância no relógio físico não tem relação nenhuma com a resposta: o que decide é apenas se houve troca de informação entre as agências, e em nenhum dos dois casos houve.

O contraste com o par causal do mesmo log fecha o raciocínio. O `TRANSFERENCIA_DEBITO [2,0,0]` da Agência 0 e o `TRANSFERENCIA_CREDITO_REMOTO [3,2,0]` da Agência 1 são as duas pontas da mesma transferência de R$ 300,00, e ali sim existe causa e efeito, porque uma mensagem carregando o vetor `[3,0,0]` viajou de uma agência para a outra. O `2` na posição 0 do evento de crédito é a prova material de que a Agência 1 já sabia do débito quando creditou, e por isso o script não lista esse par como concorrente.

### Questão 3

Em um sistema real com milhões de eventos, **sim, seria um problema sério**, e não apenas teórico. O custo do próprio laço do script foi medido, com três agências e eventos gerados aleatoriamente, para ver o crescimento na prática:

| Eventos | Pares comparados |  Tempo  | Crescimento |
| :-----: | :--------------: | :-----: | :---------: |
|   500   |      83.013      | 0,031 s |             |
|  1.000  |     333.023      | 0,123 s |    4,0x     |
|  2.000  |    1.332.284     | 0,499 s |    4,0x     |
|  4.000  |    5.333.137     | 1,995 s |    4,0x     |
|  8.000  |    21.332.092    | 8,036 s |    4,0x     |

O fator é exatamente **4,0x a cada vez que o número de eventos dobra**, que é a assinatura do crescimento quadrático. Extrapolando a mesma taxa medida, um milhão de eventos daria mais de 333 bilhões de pares e cerca de **35 horas de CPU** para uma única análise. E isso ignora a memória, porque o script carrega todos os eventos de uma vez em `todos_eventos` antes de comparar qualquer coisa, então um log desse tamanho também não caberia confortavelmente na RAM.

A primeira melhoria é no custo de cada comparação. Hoje o `comparar_vetores` percorre as `n` posições do vetor, mas isso é desnecessário: para dois eventos de agências diferentes, basta olhar a posição que cada um ocupa no próprio vetor. Os dois são concorrentes se, e somente se, `V1[agencia1] > V2[agencia1]` e `V2[agencia2] > V1[agencia2]`. Foi a regra validada na Questão 1, com zero divergências em quase três milhões de pares. Isso derruba o custo por par de proporcional ao número de agências para constante, o que ajuda bastante com muitas agências, mas não muda o fato de o número de pares continuar quadrático.

A melhoria que realmente resolve é parar de enumerar todos os pares, e para isso vale questionar a pergunta que o script responde. Listar toda a relação de concorrência é inerentemente quadrático, porque a saída em si pode ter tamanho quadrático. Só que, na prática, ninguém quer essa lista inteira: quer saber o que é concorrente com **um** evento específico, normalmente ao investigar um incidente. E essa pergunta é barata, porque o vetor já é um índice. Como os eventos de cada agência são totalmente ordenados pelo próprio contador, o valor `V[j]` do evento investigado aponta diretamente o corte na sequência da agência `j`: tudo até ali o precede, tudo depois é concorrente ou posterior. Com os eventos indexados por agência e contador, responder isso custa uma busca binária por agência, ou seja, algo próximo de `O(agências × log n)` em vez de `O(n²)`.

Além disso, há três ganhos estruturais que valem em qualquer escala. O processamento pode ser incremental, comparando cada evento novo apenas contra a fronteira atual de cada agência conforme ele chega, em vez de reprocessar o histórico inteiro a cada execução. Pode ser recortado por janela de tempo de parede, já que eventos separados por horas raramente interessam, lembrando que isso é uma heurística e não uma garantia. E pode ser paralelizado sem dificuldade, porque cada par é independente dos demais, o que permite dividir o trabalho entre núcleos ou máquinas.

No tamanho deste projeto a discussão é puramente conceitual: os logs reais têm uma dezena de eventos e o script roda instantaneamente. Ele é uma ferramenta didática para enxergar a causalidade, não um pipeline de observabilidade. É justamente por isso que sistemas de rastreamento reais, como Jaeger e Zipkin, não fazem comparação de todos contra todos: eles registram a relação de pai e filho explicitamente em cada span, no momento em que ela acontece, e reconstroem a árvore causal lendo essas referências, sem nunca precisar comparar pares.

# Sprint 3

## Funcionalidade adicional - Indicador de agências ativas

A funcionalidade adicional implementada, exigida pela seção 2.1, é o **indicador de agências ativas**: o painel de liderança do app passa a mostrar, para cada uma das 3 agências, se ela está no ar, quanto tempo levou para responder e qual líder ela reconhece.

A escolha recaiu sobre ela, entre as sugestões do roteiro, porque torna visível o que este sprint tem de mais difícil de enxergar: o consenso. O painel da Parte D mostra a líder segundo uma única agência, e a Questão 2 daquela parte discute, só em texto, o que acontece quando as agências ainda não concordam. Com o indicador, esse momento aparece na tela. As outras sugestões ficavam menos interessantes: o histórico de líderes repetiria o aviso de troca que o painel já tem, a eleição sob demanda quase não muda nada quando as 3 agências estão no ar, porque a de maior id vence de novo, e o timeout configurável não teria nada para mostrar fora do terminal.

A cada ciclo de 3 segundos, o app consulta `GET /bully/lider` nas 3 agências **em paralelo**, medindo o tempo de resposta de cada uma. A líder em destaque continua vindo da primeira agência que responde, na ordem fixa 0 → 1 → 2, então o comportamento defendido na Parte D não muda. O que muda é que o app passa a enxergar a rede inteira, e classifica o que vê em quatro situações, mostradas numa faixa logo abaixo das agências:

1. **Consenso:** "3 de 3 agências no ar. Todas reconhecem a Agência 2." A líder ganha o selo verde.
2. **Líder que não responde:** as agências no ar ainda apontam para uma líder que já caiu. É a janela entre a queda e o próximo heartbeat, discutida na Parte B, agora visível. A líder aparece como "a confirmar", com um alerta, e o nó dela fica vermelho com "Fora do ar, era a líder".
3. **Divergência:** as agências no ar apontam para líderes diferentes, por exemplo "a Agência 0 vê a 2 e a Agência 1 vê a 1". O nó que discorda fica destacado em vermelho.
4. **Eleição em andamento:** as agências respondem, mas sem líder definida.

Cada agência que responde emite um pulso animado no próprio nó, e as ligações entre agências no ar ficam verdes. Assim dá para perceber que o painel está vivo mesmo quando nada muda. A evidência `evidencias/sprint3/funcionalidade-adicional.png` mostra o antes e o depois de derrubar a líder. Às 00:31:07, as 3 agências estavam no ar, respondendo em 3 ms, e todas reconheciam a Agência 2. Às 00:31:13, a Agência 2 aparecia fora do ar e as 2 ativas já reconheciam a Agência 1, eleita às 00:31:10. A gravação não chegou a mostrar a situação de líder que não responde: a agência derrubada recusou a conexão na hora, e o heartbeat detectou a queda e elegeu a nova líder dentro de um único ciclo do app. Essa situação aparece quando a detecção demora mais do que o intervalo de consulta, por exemplo com uma líder travada em vez de desligada, e está coberta pelos testes do app.

Duas decisões que valem registro:

1. **O custo de rede é a troca consciente desta funcionalidade.** Na Questão 1 da Parte D, o app fazia uma consulta por ciclo. Agora faz três, em paralelo, então o tempo de cada ciclo continua o da agência mais lenta, limitado a 2 segundos. São respostas de uns 30 bytes, só com o app aberto e pausadas em segundo plano. Para um painel de demonstração do consenso, ver as 3 agências vale essas duas consultas a mais. Num app de banco de verdade, essa visão ficaria numa tela de diagnóstico, e não na home.
2. **A agência de destino fixada é ignorada.** O indicador sempre consulta as 3, mesmo que a pessoa tenha fixado uma agência para as operações. Ele existe justamente para mostrar a rede inteira.

## Parte A - Mensagens de eleição e coordenador

### Questão 1

O Bully elege o maior id porque o algoritmo precisa de um critério que **todos os processos calculem sozinhos e cheguem ao mesmo resultado**, sem negociar. Qualquer ordem total sobre os identificadores serve para isso. A escolha do maior é uma convenção do artigo original de Garcia-Molina, de 1982, e é ela que dá nome ao algoritmo: o processo de id mais alto "intimida" os menores, que se calam ao receber a resposta dele.

O que garante a correção não é o sentido da comparação, e sim duas propriedades que valem nos dois sentidos. A primeira é a **unicidade**: os ids são distintos, então existe exatamente um maior e exatamente um menor entre os ativos, e nunca há empate a desfazer. A segunda é a **concordância**: como a regra é determinística e conhecida por todos, qualquer agência que avalie o mesmo conjunto de agências ativas chega à mesma líder.

Se a regra fosse invertida, o resultado seria **diferente, mas ainda correto**. Bastaria espelhar o algoritmo: a mensagem de eleição iria para as agências de id menor, e venceria a de menor id entre as ativas. Neste projeto, com as três no ar, a líder passaria a ser a Agência 0 em vez da Agência 2. Unicidade e concordância continuariam valendo, então a troca muda **quem** lidera, não **se** o sistema converge.

A diferença aparece na dinâmica, e a execução real deixa isso visível. Na subida registrada em `evidencias/sprint3/eleicao-inicial.png`, as agências foram iniciadas em sequência, com cerca de 13 segundos entre uma e outra, na ordem 0, 1 e 2. Com a regra do maior id, a liderança mudou de mão duas vezes durante a subida: a Agência 0 se declarou líder às 16:51:29, a Agência 1 tomou o posto às 16:51:42 e a Agência 2 às 16:51:56. Com a regra invertida e essa mesma ordem de subida, a Agência 0 venceria logo de início e **nunca mais perderia o posto**, porque toda agência que chegasse depois teria id maior e encontraria a 0 respondendo. A regra do maior favorece quem tem prioridade mais alta, mesmo que chegue depois. A do menor favorece estabilidade quando os processos sobem em ordem crescente.

Nas três agências do ICEIBank essa escolha é arbitrária, porque elas rodam o mesmo código e nenhuma é mais capaz que a outra. Em sistemas reais o id costuma carregar significado, como a versão mais recente dos dados ou a máquina mais potente, e aí faz diferença qual extremo vence. Com apenas as agências 0 e 1 no ar, por exemplo, a líder observada foi a 1. Quando a 2 subiu, ela assumiu a liderança na hora, que é exatamente o comportamento de "valentão" previsto pelo nome.

### Questão 2

É **comportamento esperado do algoritmo**, não um bug. Duas execuções reais mostram isso de ângulos diferentes.

A primeira é a subida em sequência, registrada no print da evidência. As **três** agências declararam `TORNOU_LIDER`, cada uma em um momento:

```
16:51:29.984  agencia-0  ELEICAO_INICIADA  [1, 0, 0]
16:51:29.992  agencia-0  TORNOU_LIDER      [4, 0, 0]
16:51:42.440  agencia-1  ELEICAO_INICIADA  [0, 1, 0]
16:51:42.446  agencia-1  TORNOU_LIDER      [0, 3, 0]
16:51:42.447  agencia-0  LIDER_ANUNCIADO   [7, 4, 0]  liderId: 1
16:51:56.416  agencia-2  ELEICAO_INICIADA  [0, 0, 1]
16:51:56.416  agencia-2  TORNOU_LIDER      [0, 0, 2]
16:51:56.425  agencia-0  LIDER_ANUNCIADO   [8, 4, 3]  liderId: 2
16:51:56.434  agencia-1  LIDER_ANUNCIADO   [0, 6, 4]  liderId: 2
```

Cada declaração estava **certa no momento em que foi feita**. Quando a Agência 0 se declarou líder, as agências 1 e 2 ainda não existiam, e ela era de fato o maior id ativo. O intervalo de apenas 8 milissegundos entre o `ELEICAO_INICIADA` e o `TORNOU_LIDER` confirma isso: as conexões com as agências 1 e 2 foram recusadas na hora, porque nenhum processo ouvia naquelas portas, e o timeout de 1 segundo nem chegou a ser usado. O mesmo vale para a Agência 1 treze segundos depois. Os vetores mostram ainda um detalhe. A Agência 2 se declarou líder com `[0, 0, 2]`, sem ter recebido nenhuma mensagem de ninguém, porque o maior id não precisa perguntar nada a ninguém: ele não tem a quem enviar a eleição e vence direto.

A segunda execução é a subida simultânea, com as três agências iniciadas no mesmo instante. Aqui aparece a "tempestade" descrita no roteiro: a **Agência 2 declarou `TORNOU_LIDER` três vezes**, com os vetores `[0, 0, 2]`, `[0, 2, 6]` e `[4, 2, 11]`, e cada uma das agências 0 e 1 recebeu três anúncios de coordenador. A causa está no passo 4 do algoritmo, implementado em `receber_eleicao`. Toda vez que uma agência recebe uma eleição de alguém menor, ela responde e inicia a própria eleição. A Agência 2 recebeu duas eleições, uma da 1 e outra da 0, e somou a própria eleição de subida. Como não há ninguém acima dela, cada uma dessas três eleições terminou imediatamente em `TORNOU_LIDER` e em um novo anúncio para as outras.

As repetições são inofensivas porque o anúncio de coordenador é **idempotente**. Receber `liderId: 2` pela segunda ou terceira vez só grava o mesmo valor de novo em `_lider_atual`, sem mudar nada. O que o algoritmo garante não é uma única mensagem por eleição, e sim que todas as agências terminem concordando com o maior id ativo. Foi o que aconteceu nas duas execuções: consultadas pela rota `/bully/lider`, as três responderam `liderAtual: 2`.

O preço da tempestade é tráfego, não correção. O Bully é conhecido justamente por trocar muitas mensagens quando vários processos detectam a falta de líder ao mesmo tempo, algo da ordem do quadrado do número de processos no pior caso. Com três agências isso significa alguns POSTs a mais durante a subida, sem efeito prático.

### Questão 3

Hoje, neste projeto, **o risco é real mas limitado**. A vulnerabilidade existe e foi reproduzida, mas duas condições do ambiente atual impedem que ela cause dano de verdade. Ela passa a ser grave no Sprint 4, e por isso vale corrigir antes disso.

A vulnerabilidade foi testada com as três agências rodando e a líder já eleita. Um processo qualquer enviou à Agência 0 um anúncio forjado, `POST /bully/coordenador` com `{"liderId": 0, "vetorEnvio": [0, 0, 0]}`, e a agência aceitou com HTTP 200. O resultado foi uma **divergência entre as agências**:

```
{"idAgencia":0,"liderAtual":0}
{"idAgencia":1,"liderAtual":2}
{"idAgencia":2,"liderAtual":2}
```

A Agência 0 passou a acreditar que ela mesma era a líder, enquanto as outras duas continuavam reconhecendo a 2. O vetor forjado também foi aceito sem questionamento e entrou no log como `LIDER_ANUNCIADO [7, 2, 13]`. A validação que existe hoje só confere o formato: se `liderId` é o id de uma agência e se o vetor tem três posições não negativas. Ela não tem como saber se a mensagem veio de quem diz ter vindo.

A rota citada na pergunta, `/bully/eleicao`, é a menos perigosa das duas. O mesmo teste enviou à Agência 1 uma eleição forjada, em nome da Agência 0, e o efeito foi apenas uma **eleição extra**: a Agência 1 iniciou a própria eleição, a 2 respondeu, venceu de novo e reanunciou o resultado a todas. A líder continuou sendo a 2. Por coincidência, esse reanúncio até desfez a mentira anterior na Agência 0, que voltou a reportar `liderAtual: 2`. Uma eleição falsa não muda o vencedor, porque o resultado depende de quem está vivo, não de quem pediu a eleição. O dano possível é de disponibilidade: cada requisição forjada gera uma cascata de mensagens entre as agências, então uma enxurrada delas manteria o sistema em eleição permanente. A rota perigosa de fato é `/bully/coordenador`, porque ela permite **escolher** a líder.

Duas condições do ambiente limitam o risco hoje:

1. **As agências só aceitam conexões da própria máquina.** O servidor é criado com `make_server("127.0.0.1", ...)`, e o `lsof` confirmou as três portas ouvindo apenas em `127.0.0.1:4035`, `127.0.0.1:4036` e `127.0.0.1:4037`. Nenhum processo de outra máquina da rede consegue sequer abrir a conexão. Para forjar uma mensagem, o atacante já precisa estar executando código no mesmo computador, e nesse ponto ele teria formas mais diretas de causar dano.
2. **A líder ainda é só informativa.** Nenhuma operação bancária consulta `_lider_atual` neste sprint. Uma líder forjada altera o que a rota `/bully/lider` responde e o que o app vai exibir, mas não move dinheiro nem bloqueia nenhuma transferência.

As duas condições acabam no Sprint 4. Lá, a líder vai coordenar as transações distribuídas com 2PC, e um anúncio forjado passaria a decidir quem conduz o commit ou o abort de transferências reais. Bastaria o sistema ser exposto na rede, por exemplo ouvindo em `0.0.0.0` para ser acessado por outra máquina, para qualquer um na mesma rede conseguir fazer isso. Há ainda um efeito colateral sobre o relógio. Como o `ao_receber` faz `max` posição a posição, um `vetorEnvio` forjado com valores enormes elevaria permanentemente os contadores da agência que o recebe, e passaria a distorcer a análise causal de todos os eventos seguintes no `mesclar_logs.py`.

A correção não exige nada novo, porque o projeto já tem a peça certa. As chamadas internas do extrato consolidado usam um **token de serviço** de curta duração, assinado com a chave JWT compartilhada e validado pelo `requer_servico`. Aplicar a mesma proteção a `/bully/eleicao` e `/bully/coordenador` resolveria a falsificação. Faltaria ainda uma checagem: o `sub` do token, como `agencia-2`, deve coincidir com o `liderId` anunciado, para que nenhuma agência consiga anunciar outra como líder. A rota `/bully/lider` pode continuar sem autenticação, porque é só leitura e o app mobile precisa consultá-la. Nesta parte a proteção foi mantida de fora de propósito, porque o roteiro define as rotas sem autenticação e a pergunta pede justamente essa análise.

## Parte B - Heartbeat e failover automático

### Questão 1

O intervalo é uma troca entre **tempo de detecção** e **custo**. Para medir, as três agências foram executadas variando só o valor passado a `iniciar_heartbeat`, e a líder, a Agência 2, foi derrubada em cada execução:

|     Intervalo      | Heartbeats recebidos pela líder | Detecção da queda | Nova líder acordada |
| :----------------: | :-----------------------------: | :---------------: | :-----------------: |
|       100 ms       |         18 por segundo          |      0,02 s       |       0,03 s        |
| 3 s (o do projeto) |         0,6 por segundo         |      1,33 s       |       1,38 s        |
|        60 s        |    1 a cada 30 s (calculado)    |      51,36 s      |       51,41 s       |

Com **100 ms**, a detecção é quase instantânea, mas a líder recebe 30 vezes mais consultas, porque o tráfego cresce como `(n - 1) / intervalo`. Com 100 agências seriam quase mil requisições por segundo só de heartbeat. Pior que o tráfego são os **falsos positivos**: uma única verificação sem resposta já dispara uma eleição, então quanto mais verificações, mais chance de uma resposta lenta virar uma troca de líder desnecessária.

Com **60 segundos**, o custo some, mas as agências passaram **51 segundos** acreditando em uma líder que já tinha caído. No Sprint 4, seria quase um minuto de transferências paradas esperando uma coordenadora que não existe.

Os 1,33 s com o intervalo de 3 segundos têm uma explicação: a agência derrubada recusa a conexão na hora, sem esperar o timeout, então a detecção depende apenas de quanto faltava para a próxima verificação, entre zero e cerca de 3 segundos. Sistemas reais separam frequência de decisão: o etcd envia heartbeats a cada 100 ms, mas só considera a líder perdida depois de 1 segundo sem nenhum deles. Para este projeto, 3 segundos é um valor razoável.

### Questão 2

Na maioria dos sistemas **não é desejável**. A evidência `failover-retorno.png` mostra a troca acontecendo sem motivo: a Agência 1 liderava normalmente desde 21:14:50 e, às 21:16:02, perdeu o posto só porque a Agência 2 voltou e tem id maior.

Isso causa três problemas práticos:

1. **Troca no meio de uma operação.** No Sprint 4, se a Agência 1 tiver enviado o `prepare` de um 2PC e ainda não o `commit`, a transação fica órfã: os participantes já votaram e ficam bloqueados esperando uma decisão que a nova líder nem sabe que existe. Em um banco, é dinheiro travado sem saber se a transferência aconteceu.
2. **A nova líder é a que menos sabe.** Ela voltou com o vetor `[0, 0, 1]` e a memória vazia, e mesmo assim assume o comando no lugar de quem acompanhou tudo.
3. **Instabilidade.** Uma agência que reinicia com frequência tiraria a liderança a cada volta, gerando duas trocas por ciclo.

A retomada só faz sentido quando o id representa prioridade real e a troca é planejada. A correção mais simples aqui seria a agência consultar `/bully/lider` ao subir e só convocar eleição se não houver líder respondendo. O Raft vai além: um nó desatualizado não consegue votos para vencer.

### Questão 3

O sistema entra em **instabilidade permanente**. Isso foi reproduzido mantendo a Agência 2 viva, mas atrasando em 1,5 segundo as respostas dela às rotas `/bully/*`:

```
  1,0 s  agencia-1  TORNOU_LIDER
  1,5 s  agencia-2  TORNOU_LIDER
  5,0 s  agencia-1  TORNOU_LIDER
  5,5 s  agencia-2  TORNOU_LIDER
  ...
 30,2 s  agencia-1  TORNOU_LIDER
 30,7 s  agencia-2  TORNOU_LIDER
```

Foram **19 declarações de liderança em 30 segundos**, e em **nenhuma das 12 consultas** a `/bully/lider` as três agências concordaram. O ciclo acontece porque o mesmo timeout decide duas coisas:

1. O heartbeat das agências 0 e 1 espera a resposta da 2 por 1 segundo, desiste e registra `LIDER_NAO_RESPONDEU`.
2. Na eleição, a resposta da 2 também passa de 1 segundo, então a Agência 1 conclui que ninguém maior está vivo e se declara líder.
3. Mas a Agência 2 recebeu a eleição, porque estava lenta, não morta. Ela inicia a própria eleição, se declara líder meio segundo depois e todos voltam a reconhecê-la, até o próximo heartbeat repetir tudo.

O problema de fundo é que **um timeout não distingue uma agência morta de uma lenta**. O resultado são duas agências se declarando líder em sequência, o que no Sprint 4 significaria duas coordenadoras dando ordens conflitantes. Dá para reduzir o risco tratando timeout como suspeita e não como prova, já que a conexão recusada da Questão 1 sim prova a queda; exigindo várias falhas seguidas antes de convocar eleição; e usando mandatos numerados, como os termos do Raft, para que ordens de uma líder antiga sejam recusadas.

## Parte C - Observando a eleição

### Questão 1

Na execução registrada em `evidencias/sprint3/historico-lideranca.png`, a liderança **mudou de mãos duas vezes** antes de estabilizar. A linha do tempo de líderes começa assim:

```
A partir de 00:44:46.327: Agência 0 é a líder
A partir de 00:44:56.629: Agência 1 é a líder
A partir de 00:45:05.993: Agência 2 é a líder
```

As agências foram iniciadas com cerca de 10 segundos entre uma e outra, então cada uma se declarou líder ao subir e foi superada pela seguinte: 0 para 1 e 1 para 2. A quarta linha da saída, às 00:45:22, já é o failover da Parte B.

Vale separar **declarações** de **trocas**. Na subida simultânea testada na Parte A, a Agência 2 registrou `TORNOU_LIDER` três vezes, mas a liderança nunca mudou de mãos: foi sempre ela. Ou seja, a tempestade pode gerar trocas reais, quando as agências sobem em momentos diferentes, ou apenas reafirmações repetidas da mesma líder, quando sobem juntas.

Em nenhum dos dois casos o resultado final muda, mas **há custo real**:

- **Rede.** Na subida simultânea, as agências trocaram 9 requisições de eleição e de anúncio, quando o mínimo para chegar à mesma líder seria 5: as três mensagens de eleição para agências maiores e um único anúncio para as outras duas. Os 4 POSTs a mais foram anúncios repetidos da Agência 2, ou seja, 80% de tráfego extra. No pior caso, o Bully troca uma quantidade de mensagens proporcional ao quadrado do número de processos.
- **Tempo.** Durante a subida em sequência, o sistema passou cerca de **20 segundos** sem uma líder definitiva, das 00:44:46 às 00:45:05, e cada agência que voltava ao ar provocava mais uma troca. Aqui cada etapa foi rápida porque as agências ausentes recusam a conexão na hora. Se alguma estivesse travada em vez de desligada, cada tentativa esperaria o timeout de 1 segundo, uma após a outra.
- **Efeitos colaterais.** Cada troca gera eventos, incrementa os relógios vetoriais e reescreve a líder em todas as agências. Hoje isso é só informação, mas no Sprint 4 cada troca no meio de uma transação 2PC poderia deixar operações órfãs, como discutido na Questão 2 da Parte B.

## Parte D - App Flutter com painel de liderança

### Questão 1

O app consulta `/bully/lider` **a cada 3 segundos**, o mesmo intervalo do heartbeat das agências. Consultar mais rápido não adianta: a troca só existe depois que o heartbeat detecta a queda e a eleição termina, então o app passaria a maior parte do tempo recebendo a mesma resposta.

O resultado medido confirma a escolha. Em `app-failover.png`, os logs registram a Agência 1 assumindo às 00:01:24,17 e o painel mostra a nova líder às 00:01:26, **2 segundos depois**, sem nenhum toque na tela. No retorno, em `app-failover-retorno.png`, a Agência 2 se declarou às 00:03:34,8 e o app mostrou às 00:03:36. No pior caso, somando heartbeat, timeout, eleição e a próxima consulta, a pessoa vê a troca em cerca de 7 segundos.

Do lado do celular, o custo foi controlado em quatro pontos:

1. **Uma consulta por vez.** A próxima só é agendada quando a anterior termina, então uma agência lenta não acumula requisições.
2. **Timeout curto.** Cada agência tem 2 segundos para responder antes de o app tentar a próxima.
3. **Pausa em segundo plano.** Com o app minimizado ou a tela bloqueada, as consultas param, e voltam na hora em que o app reabre.
4. **Resposta pequena.** São cerca de 20 consultas por minuto, com uns 30 bytes de JSON cada, menos de 0,5 MB por hora contando os cabeçalhos.

No celular, o que mais gasta bateria não é o volume de dados, e sim acordar o rádio repetidas vezes. Por isso pausar em segundo plano pesa mais do que aumentar o intervalo. Num app real, o ideal seria o servidor avisar a troca, por WebSocket ou push, em vez de o app perguntar.

### Questão 2

O app **consulta sempre na mesma ordem**: começa pela Agência 0 e só passa para a 1 ou a 2 se a anterior não responder. Assim, enquanto a Agência 0 estiver no ar, todas as respostas vêm dela, e o painel nunca alterna entre duas versões da liderança.

Se uma agência ainda não souber da nova eleição, o pior que acontece é o painel mostrar a líder antiga por alguns segundos a mais. Isso **se resolve sozinho**: o heartbeat de 3 segundos faz a agência consultada descobrir a queda e reconhecer a nova líder, e a próxima consulta do app já traz a resposta certa. No `app-failover.png`, o painel continuou mostrando a Agência 2 até que a Agência 0, a consultada, descobriu a troca. A mudança apareceu 2 segundos depois da eleição, sem nenhuma oscilação no meio.

Para o painel, então, **não é um problema real**: é atraso, não informação errada que fica. Seria problemático se o app fizesse algo com essa resposta, como mandar uma transferência para a "líder" do Sprint 4. Nesse caso, uma ordem enviada para a líder antiga falharia ou seria recusada. A defesa adequada seria a dos mandatos numerados citados na Parte B: a resposta traria o número do mandato, e o app descartaria qualquer resposta com mandato menor do que o último que já viu.

O painel também trata os casos em que não há uma resposta clara:

- **Eleição em andamento:** quando a agência responde sem líder (`liderAtual: null`), o painel mostra esse estado em vez de manter a líder antiga.
- **Nenhuma agência no ar:** em `app-sem-agencias.png`, o painel mostra a **última líder conhecida** e avisa que nenhuma das 3 respondeu. Ele não inventa uma líder atual.

### Questão 3

O que foi **reaproveitado** são os conceitos, não o código:

- **Mesmo contrato com a API:** login com JWT no cabeçalho `Authorization`, as mesmas rotas e a mesma leitura do campo `erro` para mostrar a mensagem da agência.
- **Mesmas regras de negócio:** a conta mora na agência `id % 3`, o app tenta outra agência quando uma cai, um 401 encerra a sessão, e as validações de formulário são as mesmas dos esquemas do web.
- **Mesma divisão em camadas:** os services e stores do web viraram repositórios e view models, e as páginas viraram telas. Os tokens do design system (cores, raios, espaçamentos) também foram replicados.
- **Mesma preferência de agência de destino**, salva até com a mesma chave usada no web.

O que precisou ser **pensado de outra forma**:

1. **Guardar o token.** O web usa `localStorage`. No celular, o token vai para o Keychain do iOS e o Keystore do Android. Como o Keychain sobrevive à desinstalação do app, ele é limpo na primeira abertura depois de reinstalar.
2. **Endereço da API.** No navegador basta `localhost`. O emulador Android precisa de `10.0.2.2`, e as duas plataformas bloqueiam HTTP sem criptografia por padrão. Foi preciso liberar só a rede local, nas configurações do iOS e do Android.
3. **Ciclo de vida.** Uma aba do navegador quase não tem esse problema. No celular, o app é pausado e retomado o tempo todo, e o painel precisa parar e voltar junto, como discutido na Questão 1.
4. **Rede instável.** O celular troca de rede e perde sinal. Por isso o app tem timeouts curtos, tenta outra agência e mostra estados explícitos ("Sem sinal", "Eleição em andamento") em vez de travar.
5. **Interação.** As rotas e o menu lateral do web viraram as ações rápidas da home, telas empilhadas e folhas que sobem de baixo. Os valores são digitados no teclado numérico, centavo a centavo. Entram também vibração em confirmações, gestos (puxar para atualizar, arrastar para fechar), tema seguindo o sistema e animações que respeitam o "reduzir movimento" do iPhone.

## Parte E - Sincronização offline-first no backend

### Questão 1

Porque o saldo diz **quanto** a conta tem, mas não diz **o que aconteceu** desde a última leitura do app. O vetor funciona como a versão do estado da agência: se ele não é igual ao que o app guardou, a decisão que a pessoa tomou offline foi baseada em um retrato que já não vale mais.

Em `conflito-sincronizacao.png`, o app guardou `[9, 4, 3]` ao consultar a conta 300. Um depósito direto levou a agência para `[10, 4, 3]`, e a sincronização com o vetor antigo foi recusada com 409. Aqui o saldo também mudou, de 100 para 150, então as duas comparações pegariam o conflito. A diferença aparece nos casos em que o saldo engana:

1. **Mudanças que se anulam.** Se, enquanto o app estava offline, alguém depositasse 50 e sacasse 50, o saldo voltaria ao mesmo valor e a comparação de saldo diria "nada mudou". O vetor teria avançado duas posições e acusaria o conflito. Num banco, isso importa: um saque de 50 que a pessoa não reconhece é exatamente o tipo de coisa que ela precisa ver antes de confirmar outra operação.
2. **Operações duplicadas.** Se a pessoa fizesse o mesmo saque pelo web enquanto o app estava offline, o app não teria como saber, olhando só o saldo, se o seu saque pendente já foi feito por outro caminho ou se é uma operação nova. O vetor mostra que houve um evento que o app não conhece.
3. **Causalidade entre agências.** Um crédito de transferência vindo da Agência 1 chega com o vetor dela e avança a posição 1 do vetor da Agência 0. A comparação diz não só que algo mudou, mas que a agência viu eventos que o app não viu, a mesma relação "aconteceu antes" do `mesclar_logs.py`, agora usada em tempo real.

Em resumo, comparar saldo detecta **efeitos**. Comparar vetores detecta **eventos**, inclusive os que não deixam rastro no saldo.

### Questão 2

A simplificação existe porque o relógio vetorial é **da agência**, não da conta. Há um único vetor por processo, e a posição da agência avança a cada evento local, seja ele qual for: criar conta, depositar, sacar, receber crédito ou participar de uma eleição. Olhando o vetor, a agência sabe que **algo** aconteceu desde a leitura do app, mas não sabe **em qual conta**. Diante dessa dúvida, o mais seguro é recusar.

A evidência extra `conflito-outra-conta.png` mostra o custo. O app guardou `[11, 4, 3]` para a conta 300, e a criação da conta 303 levou a agência para `[12, 4, 3]`. A sincronização da conta 300 foi recusada, embora ela continuasse com os mesmos 120 que o app conhecia. É um **falso positivo**, e ele cresce com o movimento da agência. Num banco real, com milhares de operações por segundo, praticamente toda sincronização offline seria recusada.

Para detectar por conta, cada conta precisa da sua própria versão:

1. **Vetor por conta.** Além do vetor global, cada conta guarda o vetor do último evento que a alterou: depósito, saque, débito ou crédito de transferência, estorno. A consulta de saldo devolve esse vetor, e a sincronização compara com ele. A operação da conta 303 não tocaria o vetor da conta 300, e a sincronização passaria.
2. **Ou um contador de versão por conta**, o controle de concorrência otimista usado em bancos de dados e no `ETag`/`If-Match` do HTTP. Como as alterações de uma conta acontecem todas na agência que a guarda, um número inteiro que sobe a cada mudança já basta para detectar o conflito.

O vetor global continua necessário para o que ele faz bem: ordenar causalmente os eventos das três agências nos logs. Indo além, nem toda mudança concorrente precisaria ser conflito: um depósito pendente pode ser aplicado sobre qualquer saldo sem risco, porque depósitos somam. O risco real está nos saques, que dependem do saldo para não deixar a conta negativa.

### Questão 3

O app deve **perguntar à pessoa usuária**, mostrando o estado real da conta. Ele não descarta sozinho e não tenta de novo sozinho. Essa é a estratégia que vou implementar na Parte F.

As alternativas falham assim:

1. **Descartar em silêncio** faria sumir uma operação que a pessoa viu como feita, inclusive com o saldo provisório atualizado na tela. Num banco, ela poderia achar que pagou algo que não pagou.
2. **Tentar de novo automaticamente**, reenviando com o `vetorAtual` devolvido no 409, é exatamente aplicar às cegas, o que o 409 existe para impedir. O app estaria usando o vetor novo sem que ninguém olhasse o que mudou. Se o conflito foi causado pelo mesmo saque feito pelo web, a retentativa automática **sacaria duas vezes**. Se outro saque reduziu o saldo, a retentativa pode ser recusada por saldo insuficiente, ou consumir um dinheiro que a pessoa já tinha destinado a outra coisa.
3. **Perguntar** é o único caminho em que alguém decide com a informação certa. A resposta 409 já traz tudo o que é preciso: `contaAtual` com o saldo real e o `vetorAtual` para uma nova tentativa.

Na Parte F, o comportamento planejado é:

1. Substituir o saldo provisório pelo saldo real de `contaAtual`.
2. Marcar a operação na fila como **em conflito**, sem apagá-la.
3. Mostrar à pessoa a operação pendente ao lado do estado atual da conta, com duas opções:
    - **"Aplicar mesmo assim"**: reenvia com o `vetorAtual` do 409, agora como uma decisão consciente;
    - **"Descartar"**: remove a operação da fila.

O custo é um toque a mais. Em um app bancário, uma confirmação extra é muito mais barata do que mover dinheiro sem a pessoa saber.

## Parte F - App Flutter no modo offline-first

### Questão 1

Escolhi o **SQLite, pelo pacote `sqflite`**. O que o app guarda tem formato de tabela: cada conta tem saldo, vetor e a hora da última leitura, e a fila de operações tem ordem, situação e dono. O SQL resolve isso diretamente:

1. **Ordem garantida.** A fila usa uma chave autoincremental, então `ORDER BY id` devolve as operações na ordem em que foram feitas. Isso importa porque um saque pode depender de um depósito anterior.
2. **Transações.** Ao atualizar o cache de contas, o app apaga as contas antigas da agência e grava as novas numa única transação, sem risco de ficar com o cache pela metade se o app fechar no meio.
3. **Consultas por usuário.** Tudo é separado pelo nome de usuário. Dois correntistas no mesmo aparelho não veem os dados um do outro, e as pendências de quem saiu continuam guardadas até a próxima entrada.
4. **Leveza.** No iOS e no Android, o `sqflite` usa o SQLite que já vem no sistema, sem aumentar o tamanho do app.

Alternativas consideradas:

- **Hive:** é rápido e não exige SQL, mas é chave-valor, sem consultas nem transações entre caixas. Além disso, o autor abandonou o projeto, que hoje sobrevive num fork da comunidade.
- **Drift:** é a opção mais completa, com SQL tipado e migrações, mas depende de geração de código com `build_runner`, peso demais para duas tabelas.
- **Isar:** também foi abandonado pelo autor.
- **`shared_preferences`:** o app já usa para um indicador simples, mas ele serve para preferências, não para uma fila com ordem e situação.

O armazenamento fica atrás de uma interface (`OfflineStore`). O resto do app não conhece o SQLite, e os testes usam uma versão em memória com o mesmo contrato. O token de login continua fora do banco, no Keychain e no Keystore, como na Parte D.

### Questão 2

A evidência `app-conflito.png` registra a sequência, com a conta 301, da Agência 1:

1. Com o celular em modo avião, fiz um depósito de R$ 20,00. O app o guardou na fila com o vetor `[0, 8, 4]`, que tinha lido da agência logo depois da sincronização anterior, às 23:49:45.
2. Ainda com o app offline, depositei R$ 30,00 na mesma conta por `curl`. A agência foi para `[0, 9, 4]`, com saldo de R$ 180,00.
3. Ao desligar o modo avião, sem nenhum toque meu, o app enviou a operação pendente, e a agência respondeu **409** às 23:54:37.

Na tela, no mesmo segundo:

- o saldo, que estava em **R$ 170,00 provisórios** (150 reais mais os 20 pendentes), passou para **R$ 180,00**, o valor real devolvido em `contaAtual`, sem a marca de provisório;
- apareceu o aviso vermelho **"Uma operação não pôde ser aplicada automaticamente. Toque nela para ver o saldo real e decidir."**, e o celular vibrou;
- a operação continuou na lista, agora como **"Não aplicada · Saldo real: R$ 180,00"**, com uma seta indicando que exige decisão.

Ao tocar nela, abre uma escolha com o saldo real e três opções: **"Aplicar mesmo assim"**, que reenvia com o `vetorAtual` do 409; **"Descartar operação"**; e **"Decidir depois"**. É a abordagem defendida na Questão 3 da Parte E:

- **descartar em silêncio** faria sumir um depósito que a pessoa viu como guardado;
- **tentar de novo sozinho** seria aplicar às cegas exatamente o que o 409 existe para impedir. Se o depósito de R$ 30 tivesse sido a mesma operação feita por outro caminho, a nova tentativa contaria o dinheiro duas vezes;
- **perguntar** é o único caminho em que alguém decide sabendo o que mudou.

A operação em conflito fica guardada no SQLite até a decisão, inclusive se o app for fechado. A evidência também mostra que o conflito foi real, e não um falso positivo da fila: a operação anterior foi sincronizada com sucesso, e só o depósito externo avançou o vetor.

### Questão 3

O risco é a pessoa **agir com base em dinheiro que ainda não existe**. Num app de rede social, uma curtida otimista que falha não causa dano. Num banco, um saldo provisório pode levar a pessoa a pagar uma conta, prometer um valor a alguém ou sacar contando com um depósito que depois volta como conflito ou é recusado. O risco aumenta quando alguém mexe na conta por outro caminho, porque o saldo provisório soma sobre um saldo que pode já ter mudado. E perder uma operação que a tela mostrou como feita destrói a confiança no app.

O design reduz esse risco em várias camadas:

1. **O provisório nunca se passa por real.** O recibo diz "Depósito guardado", e não "realizado", com um selo de relógio e "Saldo provisório". A home marca "Saldo provisório, com operações a sincronizar", cada conta afetada ganha um ícone de relógio, e a seção "Operações pendentes" diz para qual agência cada operação está esperando.
2. **A verdade continua na agência.** O saldo provisório é só um cálculo na tela: o saldo real guardado mais as pendências. O dado gravado no aparelho nunca é alterado pela UI otimista. No conflito, a tela troca o provisório pelo `contaAtual` devolvido pela agência.
3. **Limites também offline.** O saque offline é validado contra o saldo provisório, então não dá para sacar duas vezes o mesmo dinheiro, e a agência valida de novo o saldo real na sincronização.
4. **Nada é aplicado às cegas nem duplicado.** O vetor conhecido viaja com a operação. Mesmo quando um envio dá timeout e a operação acaba guardada, uma eventual aplicação anterior aparece como conflito, e não como um segundo depósito.
5. **Nada se perde.** A fila fica no SQLite, sobrevive ao fechamento do app e até à saída da conta, com um aviso na confirmação de saída.
6. **Escopo limitado ao seguro.** Só depósitos e saques vão para a fila, que é o que a agência sabe sincronizar. Transferências envolvem duas agências e o estorno da Saga, e continuam exigindo conexão.

Fica um risco residual: a tela de transferência mostra o saldo já com as pendências. Se a pessoa tentar transferir dinheiro que ainda está só na fila, a agência recusa por saldo insuficiente, o que é seguro mas pode confundir. Um app real separaria "saldo disponível" de "saldo a confirmar", como os bancos fazem com depósitos em cheque, e só deixaria movimentar o disponível.

# Sprint 4

## Funcionalidade adicional - Outbox de comprovantes

A funcionalidade adicional implementada, exigida pela seção 2.1, é o **padrão outbox** (_transactional outbox_) para os eventos de comprovante: nenhuma decisão do 2PC fica sem comprovante, mesmo que a coordenadora caia entre decidir e publicar, que a decisão venha do aborto presumido ou que a nuvem esteja fora do ar.

Entre as sugestões do roteiro, escolhi o outbox porque ele corrige uma falha que os próprios testes deste sprint encontraram e documentaram, em vez de acrescentar algo à parte. Na Parte F, o evento era publicado uma única vez e só existia em memória. Os comprovantes se perdiam em três situações reais, todas registradas na Questão 3 daquela parte:

- a coordenadora caindo entre gravar a decisão e publicar (o ponto `coordenador-apos-decidir`);
- o aborto presumido, que nunca publicava nada (`regressao-cenario-3.png`, sem `NUVEM_EVENTO_PUBLICADO`);
- a nuvem fora do ar no momento da publicação (`nuvem-fora-do-ar.png`, terminando em `404`).

As outras sugestões ficavam menos interessantes. O `GET /saude` resolveria um problema que o projeto não tem. A _dead-letter queue_ seria difícil de demonstrar, porque a Lambda quase nunca falha. A implantação na AWS real traria custo e credenciais para um ganho só de ambiente.

**Como funciona.** A implementação é igual nos dois backends: `services/outbox.py` no Flask e `services/outbox.js` no Express.

1. **O evento é gravado junto com a decisão.** No `coordenar`, o `outbox.registrar(coordenacao)` acrescenta à coordenação o campo `evento`, com o payload completo (incluindo o `decididaEm`), e `eventoPublicado: false`, **antes** do `estado.salvar()` que grava a decisão. Como o `EstadoDuravel` grava o arquivo inteiro de forma atômica (temporário, `fsync` e `os.replace`), decisão e evento pendente passam a existir juntos ou não existem. O `recuperar()` faz o mesmo ao aplicar o aborto presumido.
2. **A primeira tentativa continua imediata.** Logo depois da decisão, o `publicar_agora` tenta publicar em segundo plano, como antes. Se der certo, registra `NUVEM_EVENTO_PUBLICADO` e marca `eventoPublicado: true` no disco.
3. **Um relay tenta de novo até conseguir.** Uma tarefa periódica, no mesmo modelo da reentrega de decisões, varre a cada 5 segundos as coordenações com `eventoPublicado: false` e tenta publicá-las. Só marca o evento como publicado depois da confirmação do SNS, e então registra `NUVEM_EVENTO_REPUBLICADO`. A falha é registrada uma única vez por transação (`NUVEM_PUBLICACAO_FALHOU`), para o log não ser inundado a cada ciclo.
4. **Só conta como entregue se alguém for receber.** Antes de publicar, o `eventos_nuvem` confere se o tópico tem pelo menos uma assinatura. Sem isso, logo depois de o LocalStack voltar vazio, um evento publicado entre a criação do tópico e a da inscrição da fila seria aceito pelo SNS e perdido, e o outbox o marcaria como entregue.

O `transacoes.py` (e o `transacoes.js`) passou a mostrar `comprovante=PENDENTE` ou `comprovante=PUBLICADO` em cada coordenação, o que permite acompanhar o outbox.

**Evidências** (06/12/2026, LocalStack `2026.11.2`):

- **`outbox-comprovante-recuperado.png`, nuvem fora do ar (21:56:08).** É o mesmo teste da evidência `nuvem-fora-do-ar.png`, que antes terminava em `404`. Com o LocalStack parado, a transferência `88ff24b1` de 50 foi concluída com `HTTP 200` e registrou `NUVEM_PUBLICACAO_FALHOU` com `EndpointConnectionError`. O comprovante ficou `PENDENTE`, e continuou `PENDENTE` mesmo com o LocalStack de volta e ainda sem recursos: o relay tentava e falhava sem registrar de novo. Depois do `init.sh`, apareceu `NUVEM_EVENTO_REPUBLICADO`, o comprovante passou a `PUBLICADO`, e a API respondeu **`200`** com o comprovante COMMIT. O `decididaEm` (00:56:37 UTC) e o `emitidoEm` (00:58:33 UTC) mostram que o comprovante foi gerado quase dois minutos depois da decisão, com o horário da decisão original preservado.
- **`outbox-coordenador-apos-decidir.png`, queda entre decidir e publicar (22:00:09).** Com `FALHA_2PC_2=coordenador-apos-decidir`, a líder gravou `2PC_DECISAO_COMMIT` da transação `3683eda8` e caiu antes de publicar. O cliente recebeu `HTTP 503`. Ao reiniciar, a líder reentregou a decisão aos participantes, e o relay encontrou o evento pendente no disco e registrou `NUVEM_EVENTO_REPUBLICADO`. A API respondeu `200` com o comprovante COMMIT, e os saldos foram de 150/1350 para 100/1400. Não aparece `NUVEM_PUBLICACAO_FALHOU`, porque a primeira tentativa nunca chegou a acontecer. Esse comprovante também resolve o problema discutido na Questão 3 da Parte D: o cliente recebeu um erro, mas agora tem como confirmar que a transferência aconteceu.
- **`outbox-aborto-presumido.png`, aborto presumido (22:02:24).** Com `FALHA_2PC_2=coordenador-antes-de-decidir`, a líder caiu na fase 1. Ao reiniciar, registrou `2PC_ABORTO_PRESUMIDO` da transação `4733c511` e, pela primeira vez, `NUVEM_EVENTO_REPUBLICADO` com `'resultado': 'ABORT'`. A API respondeu `200` com o comprovante ABORT e a mensagem "Transferencia nao realizada.", e os saldos ficaram inalterados (100, 1400 e 300). Na `regressao-cenario-3.png`, essa mesma situação terminava sem comprovante nenhum.

Em todos os cenários, a soma dos saldos continuou 1800 e nenhuma reserva ficou presa: o outbox não interfere no 2PC.

Três decisões que valem registro:

1. **Entrega "pelo menos uma vez", não "exatamente uma vez".** O relay pode publicar e cair antes de gravar `eventoPublicado: true`, publicando de novo ao voltar. Isso é aceitável porque a Lambda `gerar-comprovante` é idempotente (Parte F, Questão 1), e o payload fica congelado no disco: a reentrega publica exatamente o mesmo evento, com o mesmo `decididaEm`.
2. **A publicação continua fora do caminho crítico.** Nenhuma tentativa bloqueia o 2PC: a primeira roda em segundo plano, e o relay roda na própria tarefa periódica. A evidência `outbox-comprovante-recuperado.png` mostra a transferência respondendo `HTTP 200` com a nuvem fora do ar.
3. **Coordenações antigas não são republicadas.** Só entram no outbox as decisões tomadas depois da implantação, que têm o campo `evento`. As transações dos testes anteriores continuam sem comprovante, o que evita uma rajada de publicações retroativas na primeira subida.

## Parte A - Persistência, containers e rotas internas protegidas

### Questão 1

Porque sobrescrever o arquivo definitivo não é uma operação única. Abrir com `open(caminho, "w")` **zera o arquivo na hora**, e só depois o conteúdo novo é escrito, aos pedaços. Se a agência cair entre esses dois momentos, o disco pode ficar com:

- **um arquivo vazio**, se a queda vier logo depois da abertura;
- **um JSON pela metade**, como `{"contas": [[0, {"id": 0, "sal`, se vier no meio da escrita;
- **um arquivo de tamanho certo, mas com lixo ou zeros**, se a máquina perder energia antes de o sistema operacional descarregar o cache no disco.

Nos três casos a perda é total, e não só da última operação. Na volta, o `json.load` falha e a agência não sobe. Com o `restart: on-failure`, ela entra em um ciclo de quedas; ou, se alguém tratasse o erro como "arquivo novo", começaria sem nenhuma conta.

O `EstadoDuravel` do `armazenamento.py` evita isso em três passos:

1. **Escreve tudo em `estado-agencia-N.json.tmp`.** Uma queda aqui só estraga o temporário, que a carga ignora e o próximo `salvar()` sobrescreve.
2. **Chama `os.fsync`.** Garante que os bytes estão no disco, e não só no cache, **antes** de o nome definitivo passar a apontar para eles.
3. **Troca o nome com `os.replace`.** É atômico no mesmo sistema de arquivos (o temporário fica na mesma pasta, dentro do volume): quem ler o arquivo vê a versão antiga inteira ou a nova inteira, nunca uma mistura.

Gravar contas, coordenações e participações **no mesmo arquivo** completa a garantia: a mudança de saldo e a mudança de estado da transação entram juntas ou não entram. No Flask, o `salvar()` ainda roda sob um `RLock`, porque o servidor atende requisições em várias threads e duas gravações simultâneas disputariam o mesmo `.tmp`. Vale notar que o `repositorio_usuarios.py` já usava temporário e `os.replace` desde o Sprint 1, mas sem `fsync`: protegia contra queda do processo, não contra queda de energia.

### Questão 2

**As contas sumiriam.** O disco de um container é efêmero: o `docker compose down` remove o container e tudo o que ele escreveu fora de um volume. No `up` seguinte, a agência sobe sem o `estado-agencia-N.json` e começa com zero contas, e os logs de eventos também se perdem. No ICEIBank Flask ainda iria junto o `usuarios.json`, que fica no volume compartilhado `usuarios`: sobraria só o `admin` semeado na primeira execução.

Um detalhe: como o `Dockerfile` declara `VOLUME /dados`, o Docker criaria um **volume anônimo** mesmo sem a linha no compose. Isso não salva os dados: depois do `down`, o novo container ganha outro volume anônimo, vazio, e o antigo fica órfão, sem nome e sem ninguém que o monte. Na prática o efeito é o mesmo. O volume nomeado (`dados-0`, `dados-1`, `dados-2`) é o que liga o estado ao **serviço**, e não ao container.

No meio de um 2PC, a perda é pior do que sumir saldo. Um participante que votou SIM fez uma **promessa durável**: gravou a participação como `PREPARADO`, com a reserva do valor, e só então respondeu. Perdendo o disco, ele esquece:

- **que a transação existe**, e por isso também que deve consultar o coordenador para resolvê-la;
- **o voto que deu** e a operação que prometeu aplicar;
- **a reserva**, então o dinheiro prometido volta a parecer livre para outro saque ou transferência.

O coordenador decidiu COMMIT justamente porque contou com essa promessa. Ao receber a decisão, o participante responde "Transação desconhecida por este participante." e não aplica nada, enquanto o outro lado aplica normalmente. O resultado é a quebra da **atomicidade**, que é o único motivo de o 2PC existir: o débito acontece e o crédito não, ou o contrário. É o mesmo dinheiro sumindo que o Sprint 4 veio corrigir, agora causado pela infraestrutura e não pelo código. E ninguém percebe sozinho, porque o coordenador já registrou a transação como concluída.

### Questão 3

**Sim.** O vetor vive só na memória do `RelogioVetorial`, mas os logs agora sobrevivem ao reinício, porque o `registro_eventos.py` grava no `DATA_DIR`, dentro do volume. O resultado é um log antigo com contadores altos seguido de eventos novos com contadores baixos, da mesma agência.

Um cenário concreto, com a Agência 0:

1. Ela registra três depósitos locais e chega a `[5, 2, 3]`. Depósitos não geram mensagem, então as outras agências não ficam sabendo desses eventos.
2. O container é reiniciado (`docker compose restart agencia-0`) e o relógio volta a `[0, 0, 0]`.
3. Ela registra um saque, com o vetor `[1, 0, 0]`.

No log, o saque vem **depois** dos depósitos, mas `[1, 0, 0] < [5, 2, 3]` em todas as posições. Qualquer ferramenta que leia o vetor, como o `mesclar_logs.py` ou o `comparar_vetores` da Parte E do Sprint 3, concluiria que o saque **aconteceu antes** dos depósitos: a causalidade fica invertida. Pior, o contador da própria agência se repete, e dois eventos distintos passam a ter o mesmo carimbo. A sincronização offline do app também sofre: um app que guardou `vetorConhecido = [5, 2, 3]` recebe 409 contra um vetor "menor", sem conflito real.

As mensagens das outras agências corrigem parte disso, porque o `ao_receber` faz o máximo posição a posição e devolve à Agência 0 o último valor dela **que as outras viram**. Mas eventos locais nunca enviados, como esses depósitos, ninguém viu, então a lacuna fica.

A correção simples é **restaurar o vetor na subida**. Há dois caminhos, e o primeiro é o mais direto:

- **Gravar o vetor no `EstadoDuravel`**, junto com as contas, a cada `salvar()`, e carregá-lo no construtor do `RelogioVetorial`. Ele já seria gravado de forma atômica junto com a operação que o avançou.
- **Reconstruir a partir do próprio log**: ao subir, ler `eventos-agencia-N.jsonl` e iniciar o vetor com o máximo, posição a posição, de todos os `timestampVetorial` registrados. Não muda o formato de nenhum arquivo, mas a subida fica mais lenta à medida que o log cresce.

Nos dois casos, o primeiro evento depois do reinício sai com `[6, 2, 3]`, e a ordem causal se mantém.

### Questão 4

A proteção resolve o problema que o roteiro descreve: alguém que descobre a URL de uma agência não consegue mais chamar `/bully/eleicao` ou `/2pc/decidir`. Os limites aparecem quando se pergunta **quem** está do outro lado:

1. **Não há identidade.** O token prova que quem chama conhece o segredo, não **qual** agência é. A Agência 1 pode enviar `{"origemId": 2}` ou se passar pela coordenadora de uma transação, e a rota aceita.
2. **Um único vazamento compromete tudo.** É o mesmo valor nas 3 agências, guardado em `.env` e em variáveis de ambiente que aparecem em `docker inspect`. Quem o obtiver chama qualquer rota interna de qualquer agência, inclusive `/2pc/decidir` com COMMIT.
3. **Trafega em texto claro.** As agências conversam por HTTP, sem TLS. Qualquer um na mesma rede lê o cabeçalho `x-token-interno` e pode reutilizá-lo.
4. **Não expira e não protege contra repetição.** Uma requisição capturada pode ser reenviada depois. A idempotência do 2PC evita aplicar a mesma decisão duas vezes, mas não impede alguém de chamar `preparar` para reservar fundos de terceiros.
5. **As rotas internas ficam expostas.** O compose publica as portas 4000-4002 na máquina, então as rotas internas ficam acessíveis de fora da rede do Docker, só atrás do token.

Mais robusto, em ordem de esforço:

- **Rede privada.** Servir as rotas internas em uma porta própria, ligada só à rede interna do Docker e sem `ports:`, e publicar apenas as rotas públicas. O segredo deixa de ser a única barreira.
- **Assinatura por requisição.** Em vez de enviar o segredo, enviar um HMAC do corpo com data e hora, e recusar mensagens antigas. O segredo nunca trafega, e a repetição fica limitada a uma janela curta. O projeto já tem algo nessa linha: o token de serviço JWT do `/interno/contas`, que expira e carrega a agência emissora no `sub`.
- **TLS mútuo.** Cada agência recebe um certificado próprio, emitido por uma autoridade interna, e as duas pontas se autenticam. Resolve de uma vez a identidade, o sigilo do canal e o vazamento único, porque comprometer uma agência não permite se passar pelas outras. É o que malhas de serviço como Istio e Linkerd fazem automaticamente.

Em qualquer opção, o segredo deveria sair do `.env` e ir para um gerenciador de segredos com rotação, como o AWS Secrets Manager, que o LocalStack da Parte F também emula.

## Parte B - O participante do 2PC

### Questão 1

Porque o voto SIM é uma **promessa**, e quem recebe a promessa age com base nela. Assim que o coordenador recebe SIM de todos, ele decide COMMIT e manda o outro participante aplicar a parte dele. A partir desse momento, a promessa precisa sobreviver a qualquer queda, e a única memória que sobrevive é o disco.

No `participante.py`, a ordem dentro do `preparar` é: reservar o valor na conta, gravar a participação como `PREPARADO` com `estado.salvar()` (temporário, `fsync` e `os.replace`) e só então devolver `{"voto": "SIM"}`. O ponto de falha `participante-apos-votar` fica exatamente entre a gravação e a resposta, para provar essa garantia: com `FALHA_2PC=participante-apos-votar`, a agência cai sem responder e, ao voltar, a conta ainda mostra `reservado: 100` e `disponivel: 900`. A participação continua `PREPARADO`, e a agência passa a consultar o coordenador sozinha.

Se gravasse **depois** de responder, haveria uma janela em que o SIM já saiu, mas nada está no disco. Uma queda nessa janela faz a agência voltar **sem saber que prometeu nada**:

- **A reserva some.** Os R$ 100 voltam a parecer livres, e outro saque ou transferência pode gastá-los antes de o COMMIT chegar.
- **O COMMIT é recusado.** Quando a decisão chega, o participante não encontra a transação e responde 409, "Transação desconhecida por este participante.". O outro participante já aplicou o crédito, então o dinheiro aparece numa conta sem sair da outra.
- **Ninguém resolve a dúvida.** A rotina de resolução só procura participações `PREPARADO` no disco. Uma promessa esquecida nunca é consultada.

Gravar antes de responder fecha essa janela: ou a agência caiu antes de gravar, e o coordenador não recebeu voto nenhum (conta como NAO, e a transação aborta), ou caiu depois, e a promessa está no disco. O pior caso deixa de ser inconsistência e passa a ser só demora.

### Questão 2

Ser idempotente significa que **receber a mesma mensagem uma vez ou várias produz exatamente o mesmo efeito**. No participante, isso vale para as duas fases:

- **`preparar` repetido** encontra a participação pela chave `txId:tipo`, devolve o mesmo voto e não reserva de novo;
- **`decidir` repetido** só aplica participações ainda em `PREPARADO`. A partir da segunda vez, elas já estão `COMMITADO` ou `ABORTADO` e são ignoradas, mas a resposta continua `{"ok": true}`.

A evidência `participante-commit-idempotente.png`, de 01:17:56, mostra isso: o mesmo COMMIT do `teste-1` foi enviado duas vezes. As duas responderam `HTTP 200`, a conta terminou com `saldo: 900` e `reservado: 0`, e o log da agência registra **um único** `2PC_COMMIT_APLICADO`. Sem a idempotência, o segundo COMMIT teria debitado mais R$ 100.

É obrigatório porque, numa rede, **quem envia nunca sabe se a mensagem foi processada** quando a resposta não volta. Um timeout pode significar três coisas indistinguíveis: o pedido se perdeu, o participante caiu antes de aplicar, ou aplicou e a resposta se perdeu. A única reação segura é reenviar, e o próprio protocolo faz isso de propósito: o coordenador reentrega a decisão até receber confirmação, e um participante em dúvida pode receber a mesma decisão tanto pela consulta ao coordenador quanto pela reentrega. Repetição não é exceção, é parte do protocolo. Se repetir uma mensagem pudesse mover dinheiro duas vezes, o sistema teria de escolher entre perder decisões e duplicar valores.

### Questão 3

Porque, depois de votar SIM, o participante **não tem informação suficiente para decidir**. A decisão não depende só dele: o coordenador pode já ter recebido SIM de todos, decidido COMMIT e entregue a decisão ao outro participante, que aplicou o crédito. Do ponto de vista de quem está em dúvida, "o coordenador está demorando" é indistinguível de "o coordenador já decidiu COMMIT e a mensagem ainda não chegou".

Se ele abortasse por timeout nesse cenário, liberaria a reserva enquanto o crédito já foi aplicado do outro lado. A atomicidade quebra: o dinheiro aparece no destino sem sair da origem. No código, o problema fica até escondido: com a participação já `ABORTADO`, um COMMIT que chegasse depois seria ignorado pelo `decidir`, que só aplica participações `PREPARADO`, e ainda responderia `{"ok": true}`. O coordenador registraria a transação como concluída, sem que ninguém percebesse a perda.

O voto SIM tem justamente esse significado: abrir mão do direito de decidir sozinho. Antes de votar, o participante pode abortar à vontade, porque isso equivale a votar NAO. Depois, só resta perguntar. É o que o `resolver_em_duvida` faz: a cada 3 segundos consulta `/2pc/status/<txId>` no coordenador e só aplica uma decisão que venha dele.

A execução real mostra esse custo. O `teste-1` foi preparado às 01:15:42 e ficou em dúvida até eu enviar o COMMIT à mão, às 01:18:11. Foram quase dois minutos e meio com R$ 100 travados, e os logs da agência 2 na evidência `participante-abort.png` mostram a consulta `GET /2pc/status/teste-1` repetida a cada 3 segundos, sempre sem resposta (a rota do coordenador só chega na Parte C). O `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR` foi registrado uma única vez, mas a espera continuou. Esse é o **bloqueio do 2PC**, que o próprio roteiro assume como limitação: o protocolo troca disponibilidade por consistência, e protocolos como o 3PC e o Paxos existem para reduzir essa espera.

### Questão 4

Porque a fase 1 é só uma **pergunta**: a transação ainda pode abortar, e nenhum efeito visível deveria acontecer antes da decisão. Debitar logo teria três problemas:

1. **Desfazer vira compensação.** Num ABORT, seria preciso devolver o dinheiro com um crédito de volta, que é o estorno da Saga do Sprint 2, com todas as falhas que ele pode ter no caminho. Com a reserva, abortar é só liberar o que estava travado: o saldo nunca mudou.
2. **Estados intermediários ficam visíveis.** Um saldo debitado por uma transação que depois aborta seria visto pelo app, pelo extrato e por outras operações como se fosse definitivo.
3. **O efeito acontece antes do compromisso.** O 2PC separa decidir de aplicar justamente para que nada mude enquanto ainda não se sabe o resultado.

A reserva cria um meio-termo: o dinheiro continua na conta (`saldo`), mas não pode ser gasto por mais ninguém (`disponivel = saldo - reservado`). A evidência `participante-abort.png` mostra isso. Com o `teste-2` preparado, a conta tinha `saldo: 900`, `reservado: 200` e `disponivel: 700`. Depois do ABORT, voltou a `reservado: 0` e `disponivel: 900`, com o saldo parado em 900 o tempo todo.

Sem a reserva, a fase 1 só verificaria o saldo, e duas transferências simultâneas quebrariam essa verificação. Com R$ 1.000 na conta, duas transferências de R$ 700 chegando quase juntas:

1. A transação A pergunta "dá para debitar 700?". O saldo é 1.000, então o participante vota SIM.
2. A transação B pergunta o mesmo. Nada mudou, o saldo continua 1.000, então ele vota SIM de novo.
3. Os dois coordenadores decidem COMMIT, e o participante, preso às duas promessas, aplica as duas. A conta termina em **R$ -400**.

É uma condição de corrida clássica, do tipo verificar e depois agir. Com a reserva, a primeira transação deixa o disponível em 300, e a segunda vota NAO por saldo insuficiente. No Flask há ainda um cuidado extra: como o servidor atende várias requisições em threads, a verificação e a reserva acontecem dentro do mesmo `estado.lock`, senão as duas threads poderiam verificar ao mesmo tempo antes de qualquer uma reservar. A reserva também vale fora do 2PC: o saque comum e a sincronização offline do app verificam o `saldo_disponivel`, então não conseguem gastar um dinheiro que já foi prometido a uma transferência.

## Parte C - O coordenador do 2PC

### Questão 1

Porque a decisão é o **único fato do protocolo que não pode ser esquecido**. A partir do momento em que um participante recebe COMMIT e aplica, a decisão precisa continuar existindo, mesmo que o coordenador caia em seguida. Os participantes em dúvida, a reentrega e a consulta `/2pc/status/<txId>` dependem dela.

No `coordenador.py`, a ordem do `coordenar` é: registrar a decisão como `DECIDIDA` com `estado.salvar()`, e só então chamar `_entregar_decisao` em paralelo. O ponto de falha `coordenador-apos-decidir` fica entre essas duas etapas. Nos testes, com `FALHA_2PC=coordenador-apos-decidir`, o líder caiu sem avisar ninguém e, ao voltar, a decisão estava no disco: os participantes em dúvida a obtiveram pelo `/2pc/status` e a reentrega a cada 3 segundos completou a transação.

Com a ordem invertida, o coordenador poderia enviar COMMIT para a agência do crédito, que aplica, e cair antes de gravar. Ao voltar, o disco mostraria a transação ainda em `PREPARANDO`, e o `recuperar()` aplicaria o **aborto presumido**. A agência do débito, que estava em dúvida, consultaria o status, receberia ABORT e liberaria a reserva. Resultado: o crédito foi aplicado e o débito não, e o dinheiro foi criado do nada. O coordenador teria contradito a própria decisão porque não lembrava dela.

Gravar antes de comunicar garante que **nenhum participante conhece uma decisão que o coordenador não conheça**. Uma queda antes da gravação não fez ninguém aplicar nada, e o aborto é seguro. Uma queda depois deixa a decisão no disco, e ela só pode ser repetida, nunca trocada.

### Questão 2

Na fase 1, a transação ainda está em `PREPARANDO`: o coordenador não decidiu, então **nenhum participante recebeu decisão e nenhum aplicou nada**. O máximo que existe são reservas. Abortar nesse ponto é compatível com qualquer combinação de votos, porque ABORT é sempre uma decisão válida: o coordenador pode escolhê-la mesmo que todos tenham votado SIM. Cada participante só libera a sua reserva, e o saldo volta exatamente ao que era. O `recuperar()` faz isso na inicialização, e o `status_de` aplica a mesma regra a transações desconhecidas, respondendo ABORT com "transação desconhecida (aborto presumido)".

Presumir COMMIT não seria seguro porque o COMMIT exige **SIM de todos**, e o coordenador que caiu na fase 1 não sabe se isso aconteceu:

- **Um participante pode ter votado NAO.** Na evidência `2pc-abort.png`, a agência 0 votou NAO por saldo insuficiente. Um COMMIT presumido mandaria a agência 1 creditar 99.999 sem débito correspondente, e a agência 0 nem teria reserva para aplicar.
- **Um participante pode nem ter recebido o pedido.** Sem reserva e sem promessa gravada, ele não teria como aplicar o COMMIT. O `decidir` responderia 409, "Transação desconhecida por este participante.".
- **Os votos se perderam com a queda.** Eles só eram guardados em memória até a decisão, então não há como recuperá-los para conferir.

Ou seja: ABORT nunca contradiz uma promessa feita, enquanto COMMIT pode exigir algo que algum participante recusou.

### Questão 3

Não causa problema, porque **coordenador e participante são papéis separados**, mesmo quando rodam no mesmo processo. No código:

- **Comunicação pela mesma rota.** O coordenador não chama o `Participante` diretamente. Ele envia `POST /2pc/preparar` e `POST /2pc/decidir` pela URL da própria agência, com o mesmo `cliente_interno` e o mesmo token. O caminho é idêntico ao de um participante remoto, incluindo timeout, voto e confirmação.
- **Sem segurar o lock durante o HTTP.** O `coordenar` só usa o `estado.lock` para gravar e ler a coordenação, nunca durante as chamadas. Se segurasse, a própria agência receberia o `/2pc/preparar`, tentaria pegar o lock que já está ocupado e a requisição travaria até dar timeout, o que viraria um voto NAO falso.
- **Estados independentes.** A coordenação fica em `estado.coordenacoes` e a participação em `estado.participacoes`, com chaves e ciclos de vida próprios. As duas são persistidas no mesmo arquivo, cada gravação de forma atômica.
- **Recuperação coerente.** Se a agência cair, o `recuperar()` primeiro resolve a coordenação (aborto presumido se estiver em `PREPARANDO`). Depois, o `resolver_em_duvida` do participante consulta o `/2pc/status` da própria agência e recebe essa mesma decisão.

A evidência `2pc-abort-conta-inexistente.png` mostra um caso parecido: a conta 99 pertence à agência 0 (`99 % 3 = 0`), então a agência 0 recebeu o DEBITO e o CREDITO da mesma transação. A chave `txId:tipo` separou as duas participações: o DEBITO votou SIM e reservou 50, o CREDITO votou NAO por conta inexistente, e o ABORT liberou a reserva. A conta 0 continuou com saldo 800.

O único custo é que a queda dessa agência derruba os dois papéis de uma vez. Isso não quebra o protocolo, porque ambos persistem o estado antes de agir.

### Questão 4

No Sprint 2, a agência de origem debitava, gravava e só depois publicava a mensagem no RabbitMQ para a agência de destino creditar. As duas metades eram **independentes**: o débito já era definitivo antes de se saber se o crédito seria possível. Se a conta de destino não existisse, a mensagem não tinha onde ser aplicada e o dinheiro sumia. Desfazer exigia um estorno compensatório, que também podia falhar.

O 2PC garante **atomicidade**: ou o débito e o crédito são aplicados, ou nenhum dos dois. Nada é aplicado antes de todos os participantes prometerem que conseguem. As evidências mostram isso:

- **`2pc-commit.png`:** o débito e o crédito foram aplicados juntos, e a soma das contas continuou igual.
- **`2pc-abort.png`:** com saldo insuficiente, a agência 0 votou NAO, a resposta foi `HTTP 422` com o motivo, e os saldos ficaram em 800 e 700.
- **`2pc-abort-conta-inexistente.png`:** é justamente o caso do Sprint 2. O destino 99 votou NAO, a reserva de 50 foi liberada e a conta 0 continuou com 800. Nenhum dinheiro sumiu.

Os custos são:

- **Latência.** Uma transferência agora faz duas rodadas de mensagens (preparar e decidir) com cada participante, mais o encaminhamento para o líder e várias gravações com `fsync`. O cliente só recebe a resposta no fim. No Sprint 2, a resposta saía logo após o débito local.
- **Disponibilidade.** Todas as agências envolvidas e o líder precisam estar no ar ao mesmo tempo. Se um participante não responde em 2 segundos, o timeout conta como NAO e a transação aborta. Sem líder, a rota responde 503. No Sprint 2, o RabbitMQ guardava a mensagem até o destino voltar.
- **Bloqueio.** Um participante que votou SIM e perdeu o contato com o coordenador fica com o valor reservado até conseguir consultar a decisão. Esse foi o caso de quase dois minutos e meio da Parte B.
- **Ponto central.** Todas as transferências passam pelo líder, que vira gargalo e depende da eleição do Bully para ser substituído.

Em resumo, o 2PC troca disponibilidade e desempenho por consistência. Para um banco, é a troca correta: é melhor recusar uma transferência do que perder ou criar dinheiro.

## Parte D - Testes de falha

Os cinco cenários rodaram no Docker Compose, em 05/12/2026, entre 17:19 e 17:37. A falha foi ativada com `FALHA_2PC_<id>`, e o `restart: on-failure` reiniciou a agência derrubada. Antes e depois de cada cenário, a função `contas` consultou as contas 0, 1 e 2 (uma em cada agência) e somou os saldos. O invariante verificado em todos eles é: **a soma dos saldos continua 1800 e nenhuma conta termina com `reservado` maior que zero**.

| Cenário | Falha | Resposta ao cliente | Decisão final | Soma final | Reservas presas |
|---|---|---|---|---|---|
| 1 | agência 1 parada antes da transferência | 422 | ABORT | 1800 | nenhuma |
| 2 | `participante-apos-votar` na agência 1 | 422 | ABORT | 1800 | nenhuma |
| 3 | `coordenador-antes-de-decidir` na líder 2 | 503 | ABORT presumido | 1800 | nenhuma |
| 4 | `coordenador-apos-decidir` na líder 2 | 503 | COMMIT | 1800 | nenhuma |
| 5 | `coordenador-antes-de-decidir` sem reinício | 503 | ABORT presumido, após o bloqueio | 1800 | nenhuma ao final |

### Cenário 1 - Participante fora do ar na fase 1

**O que foi feito:** com saldos 700, 800 e 300, parei a agência 1 (`docker compose stop agencia-1`) e transferi 100 da conta 0 para a conta 1. Depois subi a agência 1 de novo. Evidência: `falha-timeout.png`, às 17:19:46.

**O que era esperado:** ABORT por timeout, com a reserva da conta 0 liberada.

**O que foi observado:** a resposta foi `HTTP 422` com `"motivos":["Agência não respondeu a tempo."]` e `"pendentesDeConfirmacao":[1]`. A conta 0 ficou com `reservado 0` logo em seguida. Enquanto a agência 1 estava fora, a líder tentou reentregar o ABORT a cada 3 segundos. Quando ela voltou, a entrega foi confirmada e a transação foi concluída:

```
agencia-2-1 | [Vetor [12,2,47]] 2PC_DECISAO_ENVIADA {'txId': 'bf6a0ad7-...', 'para': 1, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [12,2,53]] 2PC_DECISAO_ENVIADA {'txId': 'bf6a0ad7-...', 'para': 1, 'decisao': 'ABORT'}
agencia-2-1 | [Vetor [12,5,55]] 2PC_CONCLUIDA {'txId': 'bf6a0ad7-...', 'decisao': 'ABORT'}
```

**Invariante:** respeitado. Os saldos finais foram 700, 800 e 300, com soma 1800 e nenhuma reserva. Com a agência 1 fora, a soma aparecia como 1000 só porque a conta 1 não podia ser consultada.

### Cenário 2 - Participante cai depois de votar

**O que foi feito:** ativei `FALHA_2PC_1=participante-apos-votar` e transferi 100 da conta 0 para a conta 1. Evidência: `falha-participante.png`, às 17:24:29.

**O que era esperado:** a agência 1 grava a promessa e cai antes de responder. O coordenador conta a falta do voto como NAO e decide ABORT. Quando a agência 1 volta, ela está em dúvida, consulta o coordenador e aplica o ABORT.

**O que foi observado:** exatamente isso. A resposta foi `HTTP 422`, e a agência 1 resolveu a dúvida pela consulta assim que reiniciou:

```
agencia-1-1 | [Vetor [12,8,63]] 2PC_VOTO_SIM {'txId': '05ef293c-...', 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 100}}
agencia-1-1 | [FALHA INJETADA] participante-apos-votar: derrubando a agência 1 agora
agencia-2-1 | [Vetor [17,5,65]] 2PC_VOTO_TIMEOUT {'txId': '05ef293c-...', 'agencia': 1}
agencia-2-1 | [Vetor [17,5,66]] 2PC_DECISAO_ABORT {'txId': '05ef293c-...'}
agencia-0-1 | [Vetor [19,5,67]] 2PC_ABORT_APLICADO {'txId': '05ef293c-...', 'tipo': 'DEBITO', 'valor': 100}
agencia-1-1 | [Vetor [0,3,0]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '05ef293c-...', 'decisao': 'ABORT'}
agencia-1-1 | [Vetor [0,4,0]] 2PC_ABORT_APLICADO {'txId': '05ef293c-...', 'tipo': 'CREDITO', 'valor': 100}
agencia-2-1 | [Vetor [20,8,77]] 2PC_CONCLUIDA {'txId': '05ef293c-...', 'decisao': 'ABORT'}
```

**Invariante:** respeitado. Os saldos ficaram 700, 800 e 300, com soma 1800 e nenhuma reserva.

### Cenário 3 - Coordenador cai antes de decidir

**O que foi feito:** ativei `FALHA_2PC_2=coordenador-antes-de-decidir` na líder e transferi 100 da conta 0 para a conta 1. Evidência: `falha-coordenador.png`, às 17:27:34.

**O que era esperado:** os dois participantes votam SIM e ficam em dúvida. A líder reinicia, aplica o aborto presumido no `recuperar()`, e os participantes recebem ABORT e liberam as reservas.

**O que foi observado:** o cliente recebeu `HTTP 503`. A líder voltou tão rápido que a `contas` feita logo depois da transferência já mostrava `reservado 0`:

```
agencia-0-1 | [Vetor [30,19,75]] 2PC_VOTO_SIM {'txId': 'b208374f-...', 'operacao': {'tipo': 'DEBITO', 'idConta': 0, 'valor': 100}}
agencia-1-1 | [Vetor [24,23,75]] 2PC_VOTO_SIM {'txId': 'b208374f-...', 'operacao': {'tipo': 'CREDITO', 'idConta': 1, 'valor': 100}}
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-2-1 | [Vetor [0,0,1]] 2PC_ABORTO_PRESUMIDO {'txId': 'b208374f-...'}
agencia-0-1 | [Vetor [38,29,75]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': 'b208374f-...', 'decisao': 'ABORT'}
agencia-0-1 | [Vetor [39,29,75]] 2PC_ABORT_APLICADO {'txId': 'b208374f-...', 'tipo': 'DEBITO', 'valor': 100}
agencia-1-1 | [Vetor [34,33,75]] 2PC_ABORT_APLICADO {'txId': 'b208374f-...', 'tipo': 'CREDITO', 'valor': 100}
agencia-2-1 | [Vetor [42,36,78]] 2PC_CONCLUIDA {'txId': 'b208374f-...', 'decisao': 'ABORT'}
```

**Invariante:** respeitado. Os saldos ficaram 700, 800 e 300, com soma 1800 e nenhuma reserva.

### Cenário 4 - Coordenador cai depois de decidir COMMIT

**O que foi feito:** ativei `FALHA_2PC_2=coordenador-apos-decidir` e transferi 100 da conta 0 para a conta 1. Evidência: `falha-coordenador-apos-decidir.png`, às 17:30:38.

**O que era esperado:** a decisão COMMIT já estava no disco, então, ao reiniciar, a líder a entrega e a transferência se completa, mesmo com o cliente recebendo erro.

**O que foi observado:** o cliente recebeu `HTTP 503` com **"Coordenador indisponível. Nada foi aplicado; tente novamente."**, mas a transferência aconteceu. A conta 0 foi de 700 para 600 e a conta 1 de 800 para 900. Os participantes obtiveram a decisão pela consulta, e a reentrega da líder confirmou depois:

```
agencia-2-1 | [Vetor [52,52,78]] 2PC_DECISAO_COMMIT {'txId': '97f9e7de-...'}
agencia-2-1 | [FALHA INJETADA] coordenador-apos-decidir: derrubando a agência 2 agora
agencia-1-1 | [Vetor [45,53,75]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': '97f9e7de-...', 'coordenador': 2}
agencia-0-1 | [Vetor [54,46,75]] 2PC_RESOLVIDA_POR_CONSULTA {'txId': '97f9e7de-...', 'decisao': 'COMMIT'}
agencia-0-1 | [Vetor [55,46,75]] 2PC_COMMIT_APLICADO {'txId': '97f9e7de-...', 'tipo': 'DEBITO', 'valor': 100}
agencia-1-1 | [Vetor [45,56,75]] 2PC_COMMIT_APLICADO {'txId': '97f9e7de-...', 'tipo': 'CREDITO', 'valor': 100}
agencia-2-1 | [Vetor [58,59,78]] 2PC_CONCLUIDA {'txId': '97f9e7de-...', 'decisao': 'COMMIT'}
```

**Invariante:** respeitado. Os saldos ficaram 600, 900 e 300, com soma 1800 e nenhuma reserva. A mensagem do 503 é que está errada: ela afirma algo que a agência que encaminhou não tem como saber. O texto veio do roteiro e foi mantido, mas o correto seria algo como "não foi possível confirmar o resultado; consulte o extrato antes de tentar de novo". Se o cliente seguir o conselho e repetir a operação, transfere duas vezes.

### Cenário 5 - O bloqueio do 2PC

**O que foi feito:** repeti o cenário 3 com uma transferência de 500, mas desativei o reinício automático da líder antes (`docker update --restart=no iceibank-agencia-2-1`). Isso foi mais confiável que tentar um `docker compose stop` a tempo, porque o `restart: on-failure` reinicia o container em menos de um segundo. Depois de observar o bloqueio, subi a líder com `docker compose start agencia-2`. Evidência: `bloqueio.png`, às 17:34:59.

**O que era esperado:** os participantes ficam bloqueados com o dinheiro reservado, um saque desse valor é recusado, e tudo se resolve quando a líder volta.

**O que foi observado:** as duas agências registraram o bloqueio. A conta 0 ficou com `saldo 600 | reservado 500 | disponivel 100`, e um saque de 300 foi recusado com "Saldo insuficiente.", mesmo com saldo 600. Quando a líder voltou, o aborto presumido liberou tudo:

```
agencia-2-1 | [FALHA INJETADA] coordenador-antes-de-decidir: derrubando a agência 2 agora
agencia-0-1 | [Vetor [63,46,75]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': 'f996aa02-...', 'coordenador': 2}
agencia-1-1 | [Vetor [45,64,75]] 2PC_BLOQUEADA_AGUARDANDO_COORDENADOR {'txId': 'f996aa02-...', 'coordenador': 2}
agencia-2-1 | [Vetor [0,0,1]] 2PC_ABORTO_PRESUMIDO {'txId': 'f996aa02-...'}
agencia-0-1 | [Vetor [72,74,75]] 2PC_ABORT_APLICADO {'txId': 'f996aa02-...', 'tipo': 'DEBITO', 'valor': 500}
agencia-1-1 | [Vetor [66,79,75]] 2PC_ABORT_APLICADO {'txId': 'f996aa02-...', 'tipo': 'CREDITO', 'valor': 500}
agencia-2-1 | [Vetor [75,82,78]] 2PC_CONCLUIDA {'txId': 'f996aa02-...', 'decisao': 'ABORT'}
```

**Invariante:** respeitado ao final, com saldos 600, 900 e 300, soma 1800 e nenhuma reserva. Durante o bloqueio, a reserva de 500 ficou presa pelo tempo em que a líder esteve fora, que é exatamente o defeito do 2PC que o cenário quer mostrar. A soma de 1500 nesse intervalo só reflete a conta 2, que não podia ser consultada.

### Divergências encontradas

- **Código do saque recusado.** O roteiro espera `422` no saque recusado, mas o Flask responde `HTTP 400`, porque o `contas_controller.py` manteve o código usado desde os sprints anteriores para saldo insuficiente. O comportamento está correto (o saque é recusado porque o `saldo_disponivel` desconta a reserva); só o código HTTP difere do roteiro e do Express.
- **Mensagem do 503 no cenário 4.** Ela diz que nada foi aplicado quando, na verdade, o resultado é desconhecido para quem respondeu.
- **Relógio vetorial reiniciado.** O relógio fica só em memória. Por isso, depois de reiniciar, a agência volta com o próprio componente zerado: a líder registrou `2PC_ABORTO_PRESUMIDO` com `[0,0,1]`, e a agência 1 registrou `2PC_RESOLVIDA_POR_CONSULTA` com `[0,3,0]`, embora já tivessem eventos anteriores com valores maiores. O componente se recupera na primeira mensagem recebida, por causa do máximo elemento a elemento (a líder voltou a `[42,36,78]`), mas os eventos registrados antes disso aparecem como se não fossem causalmente posteriores aos anteriores à queda. Persistir o vetor junto com o estado durável resolveria.
- **Linhas de log concatenadas.** No cenário 4, dois `2PC_DECISAO_ENVIADA` aparecem colados na mesma linha. As entregas rodam em threads paralelas e escrevem no stdout ao mesmo tempo. É só um efeito visual do log, sem impacto no protocolo.

### Questão 1

Porque o voto SIM é uma **promessa de obedecer à decisão**, não uma decisão. Ao votar SIM, o participante diz "consigo aplicar, se mandarem", e o protocolo continua permitindo qualquer uma das duas decisões. Só o coordenador decide, e ABORT é sempre uma decisão válida: ele pode escolhê-la mesmo com todos os votos SIM. O único caso que geraria inconsistência seria o coordenador decidir COMMIT sem ter o SIM de todos, e isso não acontece, porque um voto que não chegou conta como NAO.

Quem vence, portanto, é o **coordenador**. A decisão dele está gravada em disco e nunca muda. No cenário 2, a agência 1 gravou `PREPARADO` e caiu antes de responder. A líder registrou `2PC_VOTO_TIMEOUT` e `2PC_DECISAO_ABORT`, e a agência 0 liberou a reserva do débito. A promessa da agência 1 ficou "sobrando", mas promessa sem COMMIT não move dinheiro: no crédito, ela nem reserva nada.

O participante fica sabendo da decisão por um de dois caminhos, o que chegar primeiro:

- **Consulta.** Ao reiniciar, o `resolver_em_duvida` encontra a participação `PREPARADO` e pergunta ao coordenador em `/2pc/status/<txId>`. Foi o que aconteceu: `2PC_RESOLVIDA_POR_CONSULTA` com `'decisao': 'ABORT'`, no vetor `[0,3,0]`, seguido de `2PC_ABORT_APLICADO`.
- **Reentrega.** O coordenador continua enviando o ABORT a cada 3 segundos até receber confirmação. A confirmação chegou logo depois, e a transação terminou com `2PC_CONCLUIDA`.

Como o `decidir` é idempotente, receber a decisão pelos dois caminhos não causa nada além da primeira aplicação.

### Questão 2

É uma falha de **disponibilidade (liveness)**, não de segurança (safety).

- **Safety** é a garantia de que nada de ruim acontece. No 2PC, isso significa que nenhum participante aplica uma decisão diferente dos outros e que nenhum dinheiro é criado ou destruído. No cenário 5, isso se manteve o tempo todo: a soma voltou a 1800, nenhuma agência aplicou nada por conta própria, e o saque de 300 foi recusado justamente para proteger o valor em dúvida.
- **Liveness** é a garantia de que algo bom acaba acontecendo. É isso que falhou: enquanto a líder esteve fora, a transação não andou, e os R$ 500 ficaram reservados (`reservado 500 | disponivel 100`), com as duas agências em `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`.

O bloqueio é a consequência direta de o protocolo **escolher safety**. O participante poderia destravar o dinheiro por conta própria, mas, como explicado na Parte B, isso arriscaria contradizer um COMMIT que o coordenador já tivesse decidido. Ele prefere esperar a errar. O cenário mostra o custo: a transação só terminou quando a líder voltou. Se ela nunca voltasse (por exemplo, com o volume perdido), o dinheiro ficaria travado para sempre, que é o caso extremo de perda de liveness. Protocolos como o 3PC e o Paxos Commit existem justamente para reduzir essa espera, sem abrir mão da safety.

### Questão 3

Do jeito que está, **não é aceitável**, mas o problema não é o resultado: é a informação dada ao cliente. Em sistemas distribuídos, um timeout é ambíguo por natureza, e "o cliente recebeu erro e a operação foi concluída depois" sempre vai poder acontecer. O que um banco não pode é **mentir sobre o resultado**. A resposta do cenário 4 diz "Nada foi aplicado; tente novamente.", mas a conta 0 foi de 700 para 600. Um cliente que obedecesse transferiria duas vezes. O correto seria responder que o resultado é **desconhecido** e orientar a consulta antes de tentar de novo.

Para o cliente descobrir o resultado real, a API poderia oferecer:

1. **Identificador da transação desde o início.** Hoje o `txId` é gerado pela líder. Quando a líder cai, a agência que encaminhou responde 503 sem nenhum identificador, e o cliente não tem o que consultar. Se a agência que recebe o pedido gerasse o `txId` (ou aceitasse uma chave enviada pelo cliente) e o devolvesse mesmo no 503, o cliente poderia acompanhar a transação.
2. **Rota de consulta pública.** Algo como `GET /transferencias/<txId>`, autenticada pelo JWT, que consultaria internamente o `/2pc/status` da coordenadora e responderia `EM_ANDAMENTO`, `COMMIT` ou `ABORT`.
3. **Idempotência na requisição.** Um cabeçalho `Idempotency-Key`: se o cliente repetir a mesma transferência com a mesma chave, a líder devolve o resultado da original em vez de criar outra. Isso elimina o risco do pagamento em dobro.
4. **Comprovante.** É o que a Parte F cria: um comprovante consultável por `txId`, gerado a partir da decisão publicada. Ele é a prova definitiva do resultado, independente da resposta HTTP que se perdeu. O extrato da conta também já mostra a operação, mas sem a garantia de um documento.

### Questão 4

Ninguém, até a líder antiga voltar. O código **não cobre** a resolução por outra agência.

O que acontece hoje:

- **O Bully elege outra líder.** Se a agência 2 cai, o heartbeat detecta e as agências 0 e 1 elegem a agência 1. As **novas** transferências passam a ser coordenadas por ela normalmente.
- **As transações antigas ficam com a agência 2.** A coordenação delas (`estado.coordenacoes`) está gravada só no volume `dados-2`, que a nova líder não acessa. Os participantes em dúvida consultam `participacao["coordenador"]`, que continua sendo a agência 2, e não a líder atual. Foi o que aconteceu no cenário 5: os logs mostram `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR` com `'coordenador': 2`.
- **Isso é intencional, e correto.** Se os participantes perguntassem à nova líder, ela não conheceria a transação, e o `status_de` responderia ABORT por aborto presumido, mesmo que a líder antiga tivesse decidido COMMIT antes de cair, como no cenário 4. Uma parte desfaria o que a outra já aplicou. Esperar pela coordenadora original é a única opção segura com o estado que existe.
- **A resolução vem com a volta da agência 2.** Quando ela reinicia, o `recuperar()` presume ABORT para o que estava em `PREPARANDO`, e a reentrega e o `/2pc/status` resolvem o que estava `DECIDIDA`. Nenhuma dessas rotinas depende de ela ser a líder: funcionam mesmo que o Bully não a tivesse reeleito. Na prática, ela é reeleita, por ter o maior id.

O que faltaria para outra agência assumir:

1. **Decisão replicada.** O coordenador gravaria a decisão em mais de uma agência (ou num armazenamento compartilhado, como um banco ou o S3 da Parte F) antes de comunicá-la. Assim, a nova líder poderia ler o log da antiga e responder o `/2pc/status` por ela.
2. **Protocolo de terminação cooperativa.** Um participante em dúvida perguntaria aos **outros participantes**. Se algum já aplicou COMMIT ou ABORT, ou votou NAO, a decisão é conhecida ou segura. Esse protocolo só não resolve o caso em que todos votaram SIM e ninguém recebeu a decisão, que é o bloqueio intrínseco do 2PC.
3. **Consenso na decisão.** Protocolos como o Paxos Commit registram a decisão num grupo de réplicas por maioria. Com isso, a queda de uma única agência não bloqueia mais a transação.

## Parte E - Observabilidade das transações

O script do roteiro (`transacoes.js`) foi portado para o backend Flask como `agencia/transacoes.py`. Ele consulta `GET /2pc/transacoes` em cada agência com o `x-token-interno` e lista as coordenações e participações que cada uma conhece. Com as agências no Docker, roda com `PORTA_BASE=4000 .venv/bin/python transacoes.py`, e o token interno vem do `agencia/.env`.

**Depois de uma transferência bem-sucedida** (`transacoes-js-commit.png`, 05/12/2026 às 18:57:04): a transação `8593f7e4` aparece nas três agências, cada uma com o seu papel:

```
=== Agência 0 ===  [participante] 8593f7e4  DEBITO conta 0 valor 100  estado=COMMITADO
=== Agência 1 ===  [participante] 8593f7e4  CREDITO conta 1 valor 100  estado=COMMITADO
=== Agência 2 ===  [coordenador] 8593f7e4  estado=CONCLUIDA  decisao=COMMIT
```

O coordenador é a **agência 2**, a líder eleita pelo Bully: só ela tem linhas `[coordenador]`. As agências 0 e 1 aparecem apenas como participantes, porque guardam as contas de origem e de destino. Os estados finais são `CONCLUIDA` no coordenador (decisão tomada e confirmada por todos) e `COMMITADO` nos participantes. O histórico também mostra os estados `ABORTADO` dos testes anteriores. Dois casos chamam atenção:

- **`f289698e`:** aparece duas vezes na agência 0, como `DEBITO` e como `CREDITO conta 99`, porque a conta 99 pertence à agência 0.
- **`bf6a0ad7`:** não aparece na agência 1, que estava parada no cenário 1 e nunca recebeu o `preparar`.

**Durante o bloqueio** (`transacoes-js.png`, 06/12/2026 às 01:38:58): com a líder derrubada por `coordenador-antes-de-decidir` e sem reinício automático, a transferência de 200 respondeu `HTTP 503`, e o script mostrou:

```
=== Agência 0 ===  [participante] 1cddfa51  DEBITO conta 0 valor 200  estado=PREPARADO
=== Agência 1 ===  [participante] 1cddfa51  CREDITO conta 1 valor 200  estado=PREPARADO
=== Agência 2 ===  fora do ar
```

Os participantes estão em **`PREPARADO`**: votaram SIM, gravaram a promessa e aguardam a decisão. Por isso, a conta 0 mostrava `reservado 200 | disponivel 300`. O coordenador **não pode ser observado**. No disco dele, a transação está em `PREPARANDO`, porque caiu antes de gravar a decisão, mas isso só fica visível quando ele volta. Depois do `docker compose start agencia-2` (`transacoes-js-apos-bloqueio.png`, 01:40:37), a mesma `1cddfa51` passou a aparecer como `CONCLUIDA ABORT` na agência 2 e `ABORTADO` nas agências 0 e 1. O aborto presumido do `recuperar()` funcionou, com saldos 500, 1000 e 300, soma 1800 e nenhuma reserva.

### Questão 1

Sim, é um problema. Hoje, `coordenacoes` e `participacoes` guardam todas as transações para sempre, e o custo cresce com o histórico:

- **Escrita mais cara a cada transação.** O `EstadoDuravel` regrava o arquivo inteiro, com `fsync`, a cada mudança. Cada transação nova deixa todas as seguintes mais lentas.
- **Memória e respostas maiores.** Todo o estado fica em memória, e o `/2pc/transacoes` (e este script) devolve a lista completa. Com só 12 transferências de teste, a saída já ocupa uma tela inteira.
- **Varreduras mais longas.** A reentrega e a resolução em dúvida filtram a coleção inteira a cada 3 segundos.

A política que eu proporia:

1. **Coordenador:** só pode esquecer uma transação **em `CONCLUIDA`**, isto é, depois que todos os participantes confirmaram a decisão, e ainda assim após um prazo de retenção (por exemplo, alguns dias). Aqui está o cuidado com o aborto presumido: para o `status_de`, transação desconhecida significa ABORT. Se o coordenador apagasse uma transação COMMIT que algum participante ainda não aplicou, esse participante perguntaria, receberia ABORT por presunção e desfaria a parte dele, enquanto o outro já teria aplicado o COMMIT. Por isso, transações em `PREPARANDO` ou `DECIDIDA` nunca podem ser removidas. Depois que todos confirmaram, ninguém mais vai perguntar, e esquecer passa a ser seguro.
2. **Participante:** só pode remover participações em estado final (`COMMITADO` ou `ABORTADO`), nunca em `PREPARADO`, porque a promessa precisa sobreviver até a decisão. O prazo de retenção também deve ser maior que o tempo máximo de uma reentrega atrasada. Assim, um `preparar` ou `decidir` duplicado ainda encontra o registro e é tratado de forma idempotente, em vez de virar uma reserva nova.
3. **Arquivar, não apagar.** Num banco, o histórico tem valor de auditoria. O que sai do estado ativo deveria ir para um armazenamento de arquivo (como o comprovante no S3 da Parte F), mantendo o estado de trabalho pequeno sem perder a prova do que aconteceu.

### Questão 2

O horário de parede só diz **quando** cada agência registrou um evento, segundo o próprio relógio. O vetor diz **o que cada agência sabia** naquele momento. Numa falha do 2PC, a pergunta importante quase sempre é a segunda: "o coordenador decidiu já sabendo do voto?" ou "o participante aplicou antes ou depois da decisão?".

O cenário 2 da Parte D mostra isso com os vetores reais:

```
agencia-1-1 | [Vetor [12,8,63]] 2PC_VOTO_SIM       {'txId': '05ef293c-...'}
agencia-2-1 | [Vetor [17,5,66]] 2PC_DECISAO_ABORT  {'txId': '05ef293c-...'}
```

O componente da agência 1 no vetor da decisão é **5**, menor que o **8** do voto. Isso prova que a decisão ABORT foi tomada **sem conhecimento** do voto SIM: os dois eventos são concorrentes, o voto nunca chegou ao coordenador. Pelo horário de parede, o voto aparece antes da decisão, e quem lesse o log poderia concluir, erradamente, que o coordenador recebeu SIM e mesmo assim abortou, o que seria um defeito grave. O vetor mostra que não houve defeito: a mensagem se perdeu na queda.

O vetor também protege contra **relógios dessincronizados**. Aqui as três agências rodam na mesma máquina e compartilham o relógio, mas em servidores separados uma diferença de poucos milissegundos bastaria para o log mostrar um `2PC_COMMIT_APLICADO` "antes" do `2PC_DECISAO_COMMIT` que o causou. Com o vetor, a relação de causa e efeito vem das mensagens trocadas e não depende de relógio nenhum. A ressalva, registrada na Parte D, é que o vetor também não é persistido: depois de uma queda, a agência recomeça com o próprio componente zerado até receber a primeira mensagem.

## Parte F - Nuvem local com LocalStack

As evidências foram capturadas em 06/12/2026, entre 21:03 e 21:26, com o LocalStack `2026.11.2` (edição `pro`, `persistence: disabled`). A agência Flask publica cada decisão do 2PC no SNS pelo `services/eventos_nuvem.py`, o equivalente em Python do `eventosNuvem.js`. A segunda função, `consultar-comprovante`, foi escrita em Python (`serverless/consultar-comprovante/index.py`): ela busca o `txId` no DynamoDB, devolve 404 se ele não existir e, se existir, lê o comprovante completo no S3. É exposta pelo API Gateway em `GET /comprovantes/{txId}`, criado pelo `localstack/init.sh`. Na evidência `api-comprovante.png`, ela devolveu `200` para o COMMIT `a4181ed3` e para o ABORT `6b949601`, e `404` para `nao-existe-123`.

### Questão 1

A idempotência está no `PutCommand` do DynamoDB, em `serverless/gerar-comprovante/index.mjs`:

```javascript
ConditionExpression: 'attribute_not_exists(txId)',
...
} catch (erro) {
    if (erro.name !== 'ConditionalCheckFailedException') {
        throw erro;
    }
}
```

O índice só é gravado se ainda não existir um item com aquele `txId` (linha 52). Se a mesma mensagem chegar de novo, o DynamoDB recusa a escrita com `ConditionalCheckFailedException`, e a função trata isso como sucesso (linha 56): o comprovante já existe, e não há nada a fazer. A gravação no S3 também não duplica nada, porque a chave é determinística, `comprovantes/${ev.txId}.json` (linha 34): a reentrega sobrescreve o mesmo objeto, em vez de criar outro.

A garantia, porém, não é perfeita. O comprovante no S3 recebe um `emitidoEm` novo a cada processamento (linha 24). Numa reentrega, o objeto do S3 passa a ter um `emitidoEm` diferente do que ficou registrado no DynamoDB, que manteve o primeiro. O resultado, o valor e as contas continuam iguais, mas o horário de emissão diverge. Para ser idempotente de verdade, o S3 deveria ser gravado com `IfNoneMatch: '*'`, que só cria o objeto se ele não existir, ou o `emitidoEm` deveria ser derivado do evento (por exemplo, do `decididaEm`).

Um cenário concreto em que a mesma mensagem chega duas vezes:

1. A coordenadora publica o COMMIT `a4181ed3`. O SNS entrega na fila `comprovantes`, e o SQS entrega a mensagem à Lambda, que fica **invisível** na fila durante o _visibility timeout_.
2. A Lambda grava o comprovante no S3 e o índice no DynamoDB, mas é interrompida antes de devolver a resposta: estoura o tempo limite de execução, o ambiente de execução é reciclado, ou a função lança uma exceção por causa de **outra** mensagem do mesmo lote (ver a Questão 2).
3. Como o SQS não recebeu a confirmação de sucesso, a mensagem não é apagada. Quando o _visibility timeout_ acaba, ela volta a ficar visível, e a Lambda a recebe de novo.
4. Na segunda execução, o `PutObject` sobrescreve o mesmo arquivo, e o `PutCommand` falha com `ConditionalCheckFailedException`, que é ignorado. Resultado: continua existindo **um** comprovante e **um** item no DynamoDB, como na tabela da evidência `comprovante-s3-dynamo.png`.

Isso é a garantia de entrega "pelo menos uma vez" do SQS. Ele prefere entregar duas vezes a correr o risco de não entregar nenhuma, e cabe ao consumidor tolerar a repetição. É a mesma lógica do `decidir` idempotente do participante na Parte B.

### Questão 2

Porque o lote é processado como uma unidade pelo SQS. Se a Lambda lança uma exceção, o serviço interpreta que **o lote inteiro falhou**. Nenhuma mensagem é apagada da fila, e todas voltam a ficar visíveis no fim do _visibility timeout_.

Com `--batch-size 5`, imagine um lote com 5 decisões em que só a terceira falha (por exemplo, um corpo corrompido que quebra o `JSON.parse`):

- **Lançando exceção:** as mensagens 1, 2, 4 e 5 já tinham gerado os comprovantes, mas voltam para a fila e serão processadas de novo, junto com a 3. Se a 3 falhar sempre, o lote inteiro fica preso num ciclo de reprocessamento: as 4 mensagens boas são reprocessadas indefinidamente, gastando invocações e atrasando os comprovantes de todas as outras transferências que chegam depois. Só a idempotência da Questão 1 impede que isso gere duplicatas.
- **Com `batchItemFailures`:** a função captura o erro da mensagem 3, adiciona `{ itemIdentifier: registro.messageId }` à lista (linha 62) e continua o laço. No fim, devolve `{ batchItemFailures: falhas }` (linha 66). Como o mapeamento foi criado com `--function-response-types ReportBatchItemFailures` no `init.sh`, o SQS apaga as 4 mensagens que deram certo e devolve à fila **só a 3**.

Isso isola a falha na mensagem que realmente falhou. Num sistema real, essa mensagem ainda deveria ter um limite de tentativas (`maxReceiveCount`) e uma fila de mensagens mortas (_dead-letter queue_), para não ficar voltando para sempre e poder ser analisada à parte.

### Questão 3

Não é aceitável para um banco: o comprovante é a prova do resultado para o cliente, e a Parte D mostrou que ele é justamente o que o cliente precisa quando recebe um erro ambíguo. Os testes mostram três situações reais em que o comprovante se perde:

- **Coordenadora cai entre a decisão e a publicação.** No `coordenador.py`, a decisão é gravada (linha 173), o ponto de falha `coordenador-apos-decidir` vem logo depois (linha 178) e só então acontece a publicação (linha 181). Se a agência cair ali, ela volta com a decisão no disco e a reentrega completa a transação, mas nada republica o evento.
- **Aborto presumido.** Na evidência `regressao-cenario-3.png`, a transação `508fb04c` terminou em `2PC_ABORTO_PRESUMIDO` e `2PC_CONCLUIDA ABORT` **sem nenhum `NUVEM_EVENTO_PUBLICADO`**, com o LocalStack no ar. O `recuperar()` decide sem passar pela publicação.
- **Nuvem fora do ar no momento da publicação.** Na evidência `nuvem-fora-do-ar.png`, a transferência `49664e5f` foi concluída com `HTTP 200`, registrou `NUVEM_PUBLICACAO_FALHOU` com `EndpointConnectionError` e, depois que o LocalStack voltou, a consulta respondeu `404`. A publicação é feita uma única vez (`total_max_attempts: 1`), sem guardar o evento.

O **padrão outbox** (_transactional outbox_) resolve os três casos. A ideia é **gravar o evento a ser publicado na mesma escrita atômica que grava a mudança de estado**, e deixar a publicação de verdade para um processo separado, que tenta até conseguir. Aplicado ao ICEIBank:

1. **Gravar junto com a decisão.** No `coordenar`, no mesmo bloco que muda a coordenação para `DECIDIDA`, acrescentar à coordenação um campo `eventoPublicado: false`, ou uma entrada numa lista `estado.outbox`, antes do `estado.salvar()`. Como o `EstadoDuravel` grava o arquivo inteiro de forma atômica (temporário, `fsync` e `os.replace`), a decisão e o evento pendente passam a existir juntos ou não existem. O `recuperar()` faria o mesmo ao aplicar o aborto presumido.
2. **Um relay de publicação.** Uma thread em segundo plano, como a `iniciar_reentrega` que já existe, varreria a cada poucos segundos as coordenações com `eventoPublicado: false`, publicaria no SNS e só marcaria `true` (com novo `salvar()`) depois da confirmação. Se o SNS estiver fora, a entrada continua pendente e é tentada de novo no ciclo seguinte. Se a agência cair, o relay retoma após a reinicialização, porque a pendência está no disco.
3. **Aceitar duplicatas.** O relay pode publicar e cair antes de marcar `true`, publicando de novo ao voltar. O outbox garante entrega "pelo menos uma vez", nunca "exatamente uma vez". Isso já está coberto pela idempotência da Lambda da Questão 1.

A publicação continua fora do caminho crítico, como hoje: a evidência `nuvem-fora-do-ar.png` mostra o `NUVEM_PUBLICACAO_FALHOU` registrado só depois do `2PC_CONCLUIDA`. A diferença é que, em vez de "melhor esforço", ela passa a ser "garantida em algum momento".

### Questão 4

| Aspecto | Coordenação em containers (agências) | Comprovante em serverless (Lambda) |
|---|---|---|
| **Escala** | Manual e fixa: são 3 agências, com ids e portas definidos no `docker-compose.yml`. Acrescentar uma agência muda o Bully e a regra `id_conta % 3`. | Automática: o LocalStack (e a AWS) executa quantas instâncias forem necessárias para esvaziar a fila, sem nenhuma configuração do ICEIBank. |
| **Custo** | Paga-se pelo container ligado o tempo todo, mesmo sem nenhuma transferência. | Paga-se por invocação e tempo de execução. Sem transferências, o custo é zero. |
| **Estado** | Natural: cada agência tem um volume (`dados-0..2`) com o `EstadoDuravel`, e threads de longa duração (heartbeat, reentrega e resolução em dúvida). | Não tem estado entre invocações. Tudo o que precisa ser lembrado vai para o S3 e o DynamoDB, e a função não pode ter tarefas em segundo plano. |
| **Latência de partida** | Paga uma vez, ao subir o container. Depois, a agência responde em milissegundos. | Tem _cold start_: a primeira execução precisa criar o ambiente. Nos testes, o primeiro comprovante e a primeira consulta pela API levaram vários segundos. |

Os dois modelos combinam bem com o tipo de trabalho. A coordenação precisa estar sempre ligada, lembrar decisões e responder a outras agências. O comprovante é um trabalho curto, disparado por evento, que pode atrasar alguns segundos sem prejudicar ninguém.

O 2PC seria uma má ideia dentro de uma função serverless por quatro motivos:

- **O coordenador precisa de memória durável e local.** Ele grava a decisão antes de comunicá-la e precisa encontrá-la depois para responder ao `/2pc/status`. Uma função não tem disco persistente: o estado teria de ir para um banco externo a cada passo, e esse banco passaria a ser o coordenador de fato.
- **O protocolo depende de tarefas contínuas.** A reentrega a cada 3 segundos, a resolução de transações em dúvida e o heartbeat do Bully não existem numa função, que só roda quando é invocada e termina em seguida.
- **O tempo de execução é limitado e a partida é lenta.** Um coordenador que espera votos com timeout de 2 s pode ser interrompido pelo limite da função, ou sofrer _cold start_ no meio de uma transação, deixando participantes bloqueados com reservas, como no cenário 5 da Parte D.
- **Não há identidade estável.** Os participantes perguntam ao coordenador pelo id dele (`participacao["coordenador"]`). Instâncias serverless são anônimas e descartáveis: não haveria "a agência 2" para consultar.

### Questão 5

O aspecto mais provável de aparecer só na AWS real são as **permissões (IAM)**. No `init.sh`, o papel `lambda-role` é criado só com a política de confiança, que permite à Lambda assumi-lo, sem **nenhuma** política de acesso a recursos. Mesmo assim, as duas funções gravaram e leram o S3 e o DynamoDB normalmente, porque o LocalStack, por padrão, não aplica as regras de IAM. Na AWS real, a `gerar-comprovante` falharia com `AccessDenied` no `PutObject` e no `PutItem`, e a `consultar-comprovante` no `GetItem` e no `GetObject`. O mapeamento da fila também falharia sem `sqs:ReceiveMessage` e `sqs:DeleteMessage`, e o API Gateway precisaria de permissão (`lambda:AddPermission`) para invocar a função. Também seria preciso conceder `sns:Publish` às agências, e uma política na fila para o SNS poder entregar nela. Isso só seria descoberto ao implantar. O LocalStack até pode simular IAM (`ENFORCE_IAM=1`), mas não estava ativado.

Outras diferenças que o emulador esconde:

- **Limites e cotas.** Concorrência máxima de Lambdas por conta, tamanho de mensagem, limite de taxa de publicação no SNS e capacidade do DynamoDB podem causar _throttling_ sob carga, algo que o LocalStack não reproduz.
- **Latência e _cold start_.** Na AWS, o tempo de partida depende do runtime, do tamanho do pacote e da região, e a rede entre os serviços tem latência real. O timeout de 2 s da publicação, calibrado no LocalStack, pode ser curto ou longo demais.
- **Custos.** O LocalStack não cobra nada. Na AWS, cada publicação, mensagem, invocação, objeto armazenado e leitura no DynamoDB tem preço. O _retry loop_ da Questão 2, sem `batchItemFailures`, viraria uma conta inesperada.
- **Detalhes de comportamento.** O próprio LocalStack mudou entre versões: nesta, o `awslocal` foi descontinuado em favor do `lstk`, e o `restart` preservou a tabela do DynamoDB mesmo com `persistence: disabled`, o que exigiu `--force-recreate`. Na AWS, regras como consistência, ordem de entrega no SQS e URLs do API Gateway (`execute-api` em vez de `_user_request_`) têm detalhes próprios.

## Continuidade dos sprints anteriores

O checklist do Sprint 4 pede que JWT, frontend web, mensageria, Bully e app Flutter continuem funcionando. Antes da entrega, as três agências Flask foram executadas com o código final e uma bateria de chamadas percorreu as funcionalidades dos quatro sprints. Todas responderam como esperado:

| Sprint | Funcionalidade                         | Resultado observado                                                                    |
| :----: | -------------------------------------- | -------------------------------------------------------------------------------------- |
|   1    | Login, cadastro e abertura de contas   | `201` para o usuário e para as contas, já com `reservado` e `disponivel`               |
|   1    | JWT nas rotas de conta                 | `401` sem token; `200` com token válido                                                |
|   1    | Depósito, saque e transferência local  | `200`, com o saldo atualizado; a transferência local passa pelo 2PC e devolve `txId`  |
|   1    | ⭐ Extrato consolidado                 | `200`, reunindo as contas das três agências pela rota interna com token de serviço     |
|   3    | Sincronização offline                  | `200` com o vetor atual e `409` com o vetor antigo, devolvendo o estado da conta       |
|   3    | Bully                                  | Agência 2 eleita líder; `GET /bully/lider` continua público                            |
|   4    | Rotas internas                         | `401` sem o `x-token-interno`                                                          |

**Frontend e app.** Os dois clientes não precisaram mudar. Eles já mostravam o campo `erro` de qualquer resposta fora de `2xx`, então o `422` do ABORT e o `503` sem líder aparecem com a mensagem devolvida pela API, como pede a seção 2.2. A única diferença é a porta: com as agências no Docker Compose, os clientes precisam apontar para 4000 a 4002, como explica o `README.md`.

**Mensageria do Sprint 2.** A transferência entre agências deixou de usar o RabbitMQ, e isso é intencional: o roteiro do Sprint 4 substitui o fluxo "debita e publica" pelo 2PC, que garante a atomicidade que a mensageria não garantia (Parte C, Questão 4). Com isso, a confirmação de entrega com estorno, funcionalidade adicional do Sprint 2, também deixou de ser necessária: o 2PC não debita sem creditar, então não há o que estornar. O módulo `mensageria.py` foi mantido no repositório como registro daquela etapa, sem uso, e a variável `RABBITMQ_URL` deixou de ser obrigatória.
