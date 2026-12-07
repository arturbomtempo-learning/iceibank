# ICEIBank

Um banco distribuído em três agências independentes, onde cada agência é um serviço REST autônomo, dono de uma partição das contas, que roda em container com estado persistido em disco, elege uma líder pelo algoritmo de Bully, conclui transferências entre agências por Two-Phase Commit coordenado por essa líder e ordena os eventos do sistema com relógio vetorial. Cada decisão gera um comprovante em uma nuvem AWS emulada pelo LocalStack, com SNS, SQS, Lambda, S3, DynamoDB e API Gateway.

![License](https://img.shields.io/badge/License-MIT-red?style=for-the-badge&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)
![Vue](https://img.shields.io/badge/Vue.js-3.5-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-6.0-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-4.3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Flutter](https://img.shields.io/badge/Flutter-3.47-02569B?style=for-the-badge&logo=flutter&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-3.13-0175C2?style=for-the-badge&logo=dart&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-offline--first-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![JWT](https://img.shields.io/badge/Auth-JWT-D63AFF?style=for-the-badge&logo=jsonwebtokens&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-Pub%2FSub-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![LocalStack](https://img.shields.io/badge/LocalStack-AWS_emulada-232F3E?style=for-the-badge&logo=amazonwebservices&logoColor=white)
![Conceito](https://img.shields.io/badge/Sistemas_Distribuídos-Transações_Distribuídas_e_2PC-555555?style=for-the-badge)
![Status](https://img.shields.io/badge/Sprint_4-Concluído-brightgreen?style=for-the-badge)
![Repo Size](https://img.shields.io/github/repo-size/arturbomtempo-learning/iceibank?style=for-the-badge)
![Last Commit](https://img.shields.io/github/last-commit/arturbomtempo-learning/iceibank?style=for-the-badge)

---

## 🚧 Status do Projeto

Os quatro sprints estão concluídos. As três agências rodam simultaneamente com partição de contas, relógio vetorial e autenticação e autorização via JWT. Desde o Sprint 3, elas elegem uma líder entre si pelo algoritmo de Bully, detectam sozinhas a queda dela com heartbeat e failover automático, e aceitam a sincronização de operações feitas offline, detectando conflitos pelo relógio vetorial.

O Sprint 4 tornou as transferências **atômicas**. A líder eleita deixou de ser informativa e passou a coordenar cada transferência entre agências pelo protocolo **Two-Phase Commit (2PC)**, com reserva de fundos, voto e decisão gravados em disco, reentrega de decisões e aborto presumido. As agências passaram a rodar em **containers do Docker Compose**, com o estado persistido em volumes e as rotas internas protegidas por um token compartilhado. Fora do caminho crítico, cada decisão é publicada em uma **nuvem AWS emulada pelo LocalStack**, onde uma função serverless gera o comprovante no S3 e no DynamoDB, e uma segunda função o devolve por uma API.

Dois clientes consomem a mesma API: o **frontend web** em Vue e o **app mobile** em Flutter, com o fluxo bancário completo, um painel que mostra a líder atual em tempo real e o modo offline-first, com armazenamento local, fila de operações pendentes e sincronização automática ao reconectar. Cada sprint tem sua funcionalidade adicional: o extrato consolidado no Sprint 1, a confirmação de entrega com estorno automático no Sprint 2, o indicador de agências ativas no app do Sprint 3 e o outbox de comprovantes no Sprint 4. As evidências de teste e as respostas conceituais de cada sprint estão registradas no repositório.

São quatro sprints ao longo do semestre: cada um parte do código do anterior e adiciona um novo conceito de Sistemas Distribuídos.

---

## 📚 Índice

- [ICEIBank](#iceibank)
    - [🚧 Status do Projeto](#-status-do-projeto)
    - [📚 Índice](#-índice)
    - [📝 Sobre o Projeto](#-sobre-o-projeto)
    - [🎬 Apresentações](#-apresentações)
    - [✨ Funcionalidades Principais](#-funcionalidades-principais)
    - [⭐ Funcionalidades Adicionais](#-funcionalidades-adicionais)
        - [Sprint 1: extrato consolidado](#sprint-1-extrato-consolidado)
        - [Sprint 2: confirmação de entrega com estorno automático](#sprint-2-confirmação-de-entrega-com-estorno-automático)
        - [Sprint 3: indicador de agências ativas](#sprint-3-indicador-de-agências-ativas)
        - [Sprint 4: outbox de comprovantes](#sprint-4-outbox-de-comprovantes)
    - [🛠 Tecnologias Utilizadas](#-tecnologias-utilizadas)
    - [🏗 Arquitetura](#-arquitetura)
        - [Backend: as três agências](#backend-as-três-agências)
        - [Fluxo de uma transferência entre agências](#fluxo-de-uma-transferência-entre-agências)
        - [Frontend: o internet banking](#frontend-o-internet-banking)
        - [Nuvem: comprovantes no LocalStack](#nuvem-comprovantes-no-localstack)
        - [Mobile: o app Flutter](#mobile-o-app-flutter)
        - [Sobre a pasta `agencia-express`](#sobre-a-pasta-agencia-express)
        - [Limitações conhecidas do Sprint 4](#limitações-conhecidas-do-sprint-4)
    - [⚙️ Instalação e Execução](#️-instalação-e-execução)
        - [Pré-requisitos](#pré-requisitos)
        - [📦 Passo 1: clonar e preparar o backend](#-passo-1-clonar-e-preparar-o-backend)
        - [🐳 Passo 2: subir as agências com Docker Compose (recomendado)](#-passo-2-subir-as-agências-com-docker-compose-recomendado)
        - [☁️ Passo 2.1: subir a nuvem local (LocalStack)](#️-passo-21-subir-a-nuvem-local-localstack)
        - [🏦 Alternativa: subir as três agências sem Docker](#-alternativa-subir-as-três-agências-sem-docker)
        - [💻 Passo 3: subir o frontend](#-passo-3-subir-o-frontend)
        - [🛑 Como parar](#-como-parar)
        - [🔑 Passo 4: primeiro acesso](#-passo-4-primeiro-acesso)
        - [📱 Passo 5: rodar o app mobile](#-passo-5-rodar-o-app-mobile)
        - [🕒 Linha do tempo unificada](#-linha-do-tempo-unificada)
        - [🔍 Estado das transações 2PC](#-estado-das-transações-2pc)
        - [🧪 Testes de falha](#-testes-de-falha)
        - [🧯 Problemas comuns](#-problemas-comuns)
    - [🔌 Endpoints da API](#-endpoints-da-api)
    - [📂 Estrutura de Pastas](#-estrutura-de-pastas)
    - [🖼️ Evidências](#️-evidências)
        - [Sprint 1](#sprint-1)
        - [Sprint 2](#sprint-2)
        - [Sprint 3](#sprint-3)
        - [Sprint 4](#sprint-4)
            - [Como as evidências do Sprint 4 foram geradas](#como-as-evidências-do-sprint-4-foram-geradas)
    - [📖 Referências](#-referências)
    - [🤖 Uso Responsável de IA](#-uso-responsável-de-ia)
    - [🙏 Agradecimentos](#-agradecimentos)
    - [👤 Autor](#-autor)
    - [📄 Licença](#-licença)

---

## 📝 Sobre o Projeto

O **ICEIBank** é um banco simplificado dividido em agências, desenvolvido como projeto da disciplina de Laboratório de Desenvolvimento de Aplicações Móveis e Distribuídas. A ideia central não é o domínio bancário em si, mas usá-lo como cenário para aplicar conceitos de Sistemas Distribuídos em um sistema que realmente funciona.

O ponto de partida é uma decisão de arquitetura: as contas são **particionadas**, não replicadas. Cada conta pertence a exatamente uma agência, determinada pela regra `número_da_conta % 3`. A conta 0 vive na Agência 0, a conta 1 na Agência 1, a conta 2 na Agência 2, a conta 3 volta para a Agência 0, e assim por diante. Nenhuma agência conhece as contas das outras.

Essa escolha é o que dá sentido a tudo o mais. Uma transferência entre contas da mesma agência envolve um único dono. Já uma transferência entre agências exige que duas agências diferentes, com dois relógios diferentes, concordem sobre uma operação só: o débito em uma e o crédito na outra precisam acontecer juntos, ou não acontecer.

É aí que entram os conceitos centrais do projeto. O Sprint 1 trouxe o **relógio lógico de Lamport**, e o Sprint 2 o substituiu pelo **relógio vetorial**: em vez de um contador único por agência, cada uma passa a manter um contador por agência, o que permite afirmar com certeza se dois eventos são causalmente relacionados ou concorrentes, distinção que o Lamport não conseguia fazer. Todo evento do sistema é registrado em log com seu timestamp vetorial, e um script mescla os logs das três agências em uma linha do tempo única, apontando os pares concorrentes.

O projeto também expõe, de forma deliberada, as limitações de cada etapa. No Sprint 1, se a agência de destino caísse no meio de uma transferência, o débito já aplicado não era revertido. A mensageria do Sprint 2 resolveu a entrega, porque a mensagem fica retida na fila e é entregue quando a agência volta, e a confirmação de entrega resolveu o crédito que falha no destino, porque a origem recebe o desfecho e devolve o valor. O que ainda falta é **atomicidade**: o estorno é uma compensação posterior, não uma transação única, não há controle de idempotência para mensagens reentregues, e se a publicação no broker falhar depois do débito, o valor fica debitado sem chegar ao destino. Essas lacunas não são escondidas, elas são registradas no log e documentadas, porque resolvê-las de verdade é o tema do Sprint 4, com transações distribuídas.

O Sprint 3 segue a mesma linha. A líder eleita pelo Bully era só **informativa**: nenhuma operação passava por ela. E a detecção de conflito offline-first é propositalmente simples: como o vetor é da agência, e não da conta, qualquer evento na agência conta como mudança, inclusive em outra conta. O app não resolve o conflito sozinho: mostra o saldo real e deixa a pessoa decidir.

O Sprint 4 fecha a lacuna de atomicidade. A transferência entre agências passa a ser coordenada pela líder com o **Two-Phase Commit**: na primeira fase, cada agência envolvida reserva o valor e grava em disco a promessa de que consegue concluir; só se todas votarem SIM a líder decide COMMIT, e grava essa decisão antes de comunicá-la. Assim, o débito nunca acontece sem o crédito, mesmo com quedas no meio do caminho, e a mensageria e o estorno do Sprint 2 deixam de ser necessários. O preço também é exposto de propósito: enquanto a coordenadora está fora do ar, os participantes que já votaram ficam **bloqueados**, com o dinheiro reservado, porque não podem decidir sozinhos. Esse bloqueio foi provocado e documentado nos testes de falha.

| Sprint | Conceito de Sistemas Distribuídos               |   Situação   |
| :----: | ----------------------------------------------- | :----------: |
| **1**  | **Relógio lógico de Lamport**                   | ✅ Concluído |
| **2**  | **Relógio vetorial e mensageria**               | ✅ Concluído |
| **3**  | **Consenso (eleição de líder) e app Flutter**   | ✅ Concluído |
| **4**  | **Transações distribuídas (2PC) e nuvem local** | ✅ Concluído |

---

## 🎬 Apresentações

**Sprint 1.** Como parte da entrega, foi gravado um vídeo apresentando o projeto em funcionamento:

**▶️ [Assistir à apresentação do Sprint 1](https://youtu.be/fpBiZ1JiXc8)**

A pasta [`presentations/`](presentations/) reúne o material das apresentações em sala, com uma pasta por apresentação. Cada uma tem os slides e o vídeo de demonstração exibido dentro deles:

```
presentations/
├── sprint-2-and-3/
│   ├── index.html      # Slides das Sprints 2 e 3
│   └── demo.mp4        # Demonstração no web e no app (1min59)
└── sprint-4/
    ├── index.html      # Slides do Sprint 4
    └── demo.mp4        # Demonstração no terminal (2min17)
```

Para apresentar, basta abrir o `index.html` da pasta no navegador, sem servidor nem instalação. Os atalhos são os mesmos nas duas: as setas ou a barra de espaço trocam os slides, **N** mostra as notas de fala de cada slide, **T** liga o cronômetro e **F** coloca em tela cheia. O vídeo começa sozinho ao chegar no slide de demonstração e pausa ao sair dele.

**Sprints 2 e 3.** Apresentação de 3 minutos, em [`sprint-2-and-3/`](presentations/sprint-2-and-3/):

| Arquivo                                                 | Conteúdo                                                                                                             |
| ------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| [`index.html`](presentations/sprint-2-and-3/index.html) | Os slides, com capa, sumário, o que é o projeto, decisões de design, Sprint 2, Sprint 3, demonstração e encerramento |
| [`demo.mp4`](presentations/sprint-2-and-3/demo.mp4)     | Vídeo de demonstração de 1min59, exibido dentro do slide 7                                                           |

**Como os slides foram feitos.** Os slides das Sprints 2 e 3 são um único arquivo de **HTML, CSS e JavaScript puros**, sem framework nem biblioteca. Eles seguem a identidade visual do projeto: as cores do design system do frontend, as fontes Plus Jakarta Sans e Inter, o logo de barras e o mascote, carregado da própria pasta do frontend. As animações seguem o estilo do app:

- os elementos entram com um deslizar suave, um após o outro;
- no slide do Sprint 2, uma transferência atravessa o RabbitMQ com o relógio vetorial atualizando em cada etapa;
- no slide do Sprint 3, uma réplica do painel de liderança do app mostra a líder caindo e uma nova sendo eleita.

O conteúdo se ajusta a qualquer tamanho de tela e respeita a preferência de movimento reduzido do sistema.

**Como o vídeo foi gravado.** A gravação foi automatizada, com as 3 agências e o frontend realmente no ar:

- **Web:** um script em Node controla o Chrome pelo Chrome DevTools Protocol e grava a tela quadro a quadro. Um cursor visível mostra cada clique, e os campos são digitados letra por letra.
- **App:** um teste de integração do Flutter percorre o fluxo no simulador do iPhone, conversando com as agências reais, enquanto o `xcrun simctl io recordVideo` grava a tela.
- **Edição:** feita com o **ffmpeg**, obtido pelo pacote `imageio-ffmpeg`. As legendas, as vinhetas de abertura e encerramento e a moldura do iPhone foram desenhadas em HTML com a identidade do projeto e convertidas em imagem pelo Chrome.

A montagem seguiu o método da skill [**brag**](https://github.com/latent-spaces/brag): abertura forte, uma legenda por passo com tempo suficiente para leitura, cortes no início de cada ação e aceleração só dos trechos de espera. O [**Recordly**](https://github.com/webadderallorg/recordly) também foi avaliado, mas, por ser um gravador operado por interface gráfica, deu lugar à gravação automatizada descrita acima.

O vídeo mostra:

- no web, a página inicial de ponta a ponta e o gerente cadastrando o correntista `artur`, abrindo as contas 7 (Agência 1) e 8 (Agência 2) e vendo as duas no painel;
- no app:
    - login, saldo, o cartão girando e um passeio pela home inteira;
    - depósito e saque;
    - um saque bloqueado por deixar o saldo negativo;
    - um depósito feito sem conexão e sincronizado sozinho;
    - uma transferência entre agências;
    - o painel de liderança e a troca de tema.

Como o simulador do iOS não tem modo avião, a falta de conexão desse trecho foi simulada cortando a rede dentro do app, com as agências no ar; o código percorrido é o mesmo de uma queda real. Todo o resto conversa com as agências de verdade.

**Uso de IA no material das Sprints 2 e 3.** Todo o conteúdo da apresentação é meu: o texto e a ordem dos slides, o estilo minimalista, as ideias de cada animação, o roteiro do vídeo e o que demonstrar em cada passo. A inteligência artificial potencializou essa criação na parte técnica: escreveu o código HTML, CSS e JavaScript dos slides a partir das minhas definições, automatizou a gravação e montou o vídeo. Revisei cada slide e cada cena antes de considerar o material pronto.

**Sprint 4.** Apresentação de 5 minutos, em [`sprint-4/`](presentations/sprint-4/): cerca de 2min40 de slides e 2min17 de vídeo.

| Arquivo                                           | Conteúdo                                                                                                                                                                     |
| ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`index.html`](presentations/sprint-4/index.html) | 13 slides: capa, sumário, onde estávamos, a ideia do sprint, o 2PC, fundação, testes de falha, nuvem local, serviços da AWS, outbox, evidências, demonstração e encerramento |
| [`demo.mp4`](presentations/sprint-4/demo.mp4)     | Vídeo de demonstração de 2min17 no terminal, exibido dentro do slide 12                                                                                                      |

Os slides do Sprint 4 seguem a mesma identidade e o mesmo formato dos anteriores, com três diferenças visuais para marcar o novo material: o fundo pontilhado nos slides claros, uma capa com uma animação do 2PC (a líder pedindo os votos, as agências votando SIM e o COMMIT voltando) e o cronômetro de 5 minutos. Dois slides têm demonstrações animadas: o do Two-Phase Commit, com as duas fases e os saldos mudando, e o do outbox, com a nuvem fora do ar, o comprovante pendente, as novas tentativas e a publicação quando a nuvem volta. Um slide apresenta, um a um, os serviços da AWS emulados pelo LocalStack (SNS, SQS, Lambda, S3, DynamoDB, API Gateway e IAM), com o papel de cada um no comprovante. O slide de evidências apresenta as funções auxiliares que aparecem no vídeo, sem os comandos completos, que estão em [Como as evidências do Sprint 4 foram geradas](#como-as-evidências-do-sprint-4-foram-geradas).

**Como o vídeo do Sprint 4 foi gerado.** Como o frontend e o app não mudaram neste sprint, a demonstração é toda no backend, pelo terminal:

- **Sessão real:** os comandos foram executados de verdade, num ambiente de demonstração separado (um projeto `iceibank-demo` no Docker Compose, com volumes próprios), que começou do zero. Um script em Python executou cada passo e guardou as saídas dos comandos e os logs das agências, com o horário de cada linha.
- **Reprodução:** uma página HTML com a identidade do projeto desenha o terminal e a legenda de cada cena, no mesmo formato do vídeo anterior: a explicação à esquerda e o terminal à direita, com os comandos em cima e os logs das agências embaixo, coloridos por tipo de evento. O tema é claro, para facilitar a leitura no projetor.
- **Gravação e edição:** um script em Node controla o Chrome pelo Chrome DevTools Protocol, desenha cada quadro a 30 fps e envia as imagens ao **ffmpeg**, obtido pelo pacote `imageio-ffmpeg`.

Seguindo o método da skill [**brag**](https://github.com/latent-spaces/brag), cada cena tem tempo de leitura para a legenda, a digitação dos comandos é animada e só os trechos de espera (subir os containers, recriar a nuvem, esperar a Lambda) são acelerados, sempre com o selo "⏩ ACELERADO". Para caber na tela, os `txId` aparecem abreviados e os logs mostram só os eventos do 2PC e da nuvem, sem as linhas repetidas de envio e reentrega.

O vídeo mostra, em 10 cenas:

- o `docker compose up` subindo as três agências e o LocalStack, com a Agência 2 eleita líder, e o `init.sh` criando os recursos da nuvem;
- o banco populado do zero e uma rota interna recusando a chamada sem o token, com `401`;
- uma transferência pelo 2PC com as duas fases nos logs, e uma transferência sem saldo terminando em ABORT, com `422` e os saldos iguais;
- uma agência reiniciada voltando com o mesmo saldo;
- a líder caindo antes de decidir e aplicando o aborto presumido ao voltar;
- o comprovante gerado na nuvem e consultado pela API;
- o outbox: com a nuvem fora, a transferência conclui e o comprovante fica pendente, e quando ela volta, é publicado sozinho;
- no encerramento, o aviso de que o frontend e o app não mudaram neste sprint.

**Uso de IA no material do Sprint 4.** Defini o que a apresentação precisava ter: os tópicos, o tempo de cada parte, o que demonstrar no vídeo, o formato igual ao das apresentações anteriores e o tema claro. A inteligência artificial redigiu os slides e as notas de fala a partir dessas definições, escreveu o código dos slides, executou a sessão de demonstração e montou o vídeo. Revisei cada slide e cada cena antes de considerar o material pronto.

---

## ✨ Funcionalidades Principais

**Partição de contas entre agências.** Cada conta pertence a uma única agência, calculada por `id % 3`. Uma agência recusa explicitamente operar contas que não são suas, respondendo com erro em vez de fingir que a conta não existe.

**Relógio vetorial.** Implementa as três regras do algoritmo: incremento da própria posição a cada evento local, incremento e envio do vetor junto da mensagem, e `max` posição a posição seguido de incremento da própria posição ao receber. O vetor é protegido por lock, já que o servidor atende requisições em múltiplas threads.

**Transferências atômicas com Two-Phase Commit.** Toda transferência é coordenada pela agência líder. Na fase 1, a coordenadora pede, em paralelo, que a agência da origem prepare o débito e a do destino prepare o crédito. Cada uma verifica se consegue concluir, **reserva** o valor no caso do débito, grava a promessa em disco e só então vota SIM; quem não consegue vota NAO com o motivo, e quem não responde em 2 segundos conta como NAO. Na fase 2, a coordenadora decide COMMIT só se todos votaram SIM, grava a decisão em disco e a comunica. O cliente recebe `200` no COMMIT e `422` com os motivos no ABORT, e o débito nunca acontece sem o crédito.

**Recuperação de falhas.** Cada peça do protocolo sobrevive a quedas. A coordenadora reentrega a cada 3 segundos as decisões ainda não confirmadas e, ao reiniciar, aplica o **aborto presumido** às transações que não chegaram a ser decididas. Um participante que votou SIM e perdeu o contato com a coordenadora fica em dúvida e consulta `GET /2pc/status/<txId>` a cada 3 segundos, sem nunca decidir sozinho. Preparar e decidir são **idempotentes**, então mensagens repetidas não movem dinheiro duas vezes. Quatro pontos de falha podem ser injetados por variável de ambiente, para derrubar uma agência no momento exato do protocolo.

**Persistência com escrita atômica.** As contas, as reservas e o estado do 2PC ficam em um arquivo JSON por agência, gravado em um arquivo temporário, forçado ao disco com `fsync` e renomeado com `os.replace`, que é atômico. Uma queda no meio da gravação deixa o arquivo antigo intacto, nunca um arquivo pela metade. O saldo passa a ter três números: `saldo`, `reservado` e `disponivel`, e saques e transferências só usam o disponível.

**Agências em containers.** O `docker-compose.yml` sobe as três agências a partir da mesma imagem, cada uma com o seu `AGENCIA_ID`, a sua porta e o seu volume nomeado, além de um volume compartilhado com os usuários. Com `restart: on-failure`, o Docker reinicia sozinho a agência que cai, e o estado continua no volume.

**Rotas internas protegidas.** As rotas que só as agências usam entre si, do Bully e do 2PC, exigem o cabeçalho `x-token-interno` com um segredo compartilhado, recusando qualquer outra chamada com `401`. A única exceção é `GET /bully/lider`, mantida pública para o app e o frontend.

**Comprovantes na nuvem, fora do caminho crítico.** Depois de cada decisão, a coordenadora publica o resultado em um tópico SNS. O SNS entrega em uma fila SQS, que dispara a função Lambda `gerar-comprovante`, e ela grava o comprovante no S3 e um índice no DynamoDB, de forma idempotente e com `batchItemFailures`. Uma segunda função, `consultar-comprovante`, devolve o comprovante pelo `txId` através de um API Gateway. Se a nuvem estiver fora do ar, a transferência conclui do mesmo jeito. ⭐ Com o outbox, o comprovante é gerado assim que a nuvem volta.

**Registro de eventos auditável.** Toda operação gera uma linha em `data/eventos-agencia-N.jsonl` com o tipo do evento, o timestamp vetorial, a hora de parede e os detalhes. São registradas as operações bancárias, como `CRIAR_CONTA` e `SINCRONIZACAO_OFFLINE`, as etapas da eleição, de `ELEICAO_INICIADA` a `LIDER_NAO_RESPONDEU`, cada passo do 2PC, de `2PC_INICIO` a `2PC_CONCLUIDA`, incluindo `2PC_ABORTO_PRESUMIDO` e `2PC_BLOQUEADA_AGUARDANDO_COORDENADOR`, e as publicações na nuvem, com `NUVEM_EVENTO_PUBLICADO`, `NUVEM_EVENTO_REPUBLICADO` e `NUVEM_PUBLICACAO_FALHOU`.

**Eleição de líder pelo algoritmo de Bully.** Ao subir, cada agência envia uma mensagem de eleição às agências de id maior. Se nenhuma responder, ela se declara líder e anuncia o resultado a todas; se alguma responder, essa assume a eleição. O resultado é sempre a agência de maior id entre as ativas, e toda mensagem carrega o vetor do relógio vetorial, então a eleição também aparece na linha do tempo causal. A cada 3 segundos, cada agência faz um heartbeat: consulta a líder que conhece e, se ela não responder em 1 segundo, registra `LIDER_NAO_RESPONDEU`, esquece a líder antiga e inicia uma nova eleição. Assim a queda da líder é resolvida sem intervenção manual, e uma agência que volta ao ar com id maior retoma a liderança. Desde o Sprint 4, a líder é quem coordena as transferências entre agências, e um anúncio de líder com id menor que o da própria agência é recusado.

**Mensageria entre agências (Sprint 2).** No Sprint 2, a transferência entre agências passava por uma exchange `topic` do RabbitMQ chamada `iceibank.eventos`, com uma fila durável por agência, e a **confirmação de entrega com estorno automático** aplicava o padrão Saga quando o crédito falhava no destino. No Sprint 4, esse fluxo foi substituído pelo 2PC, que garante a atomicidade que a compensação posterior não garantia. O módulo `mensageria.py` continua no repositório como registro dessa etapa, mas não é mais usado. A comparação entre as duas abordagens está na Parte C do Sprint 4 no [`RESPOSTAS.md`](RESPOSTAS.md).

**Linha do tempo causal.** O script `mesclar_logs.py` lê os logs das três agências, monta uma linha do tempo única por hora de parede e compara os vetores par a par, listando explicitamente os eventos concorrentes e separando-os dos causalmente ordenados.

**Observabilidade das transações.** O script `transacoes.py` consulta `GET /2pc/transacoes` nas três agências e mostra, para cada uma, as transações que ela conhece: quem coordenou, em que estado está cada participante e se o comprovante já foi publicado. É o que permite ver um bloqueio do 2PC acontecendo, com os participantes em `PREPARADO` e a coordenadora fora do ar.

**Sincronização offline-first com detecção de conflito.** A consulta de saldo devolve também o vetor atual da agência, que o app guarda junto da conta. Uma operação feita offline volta depois por `POST /contas/<id>/sincronizar`, levando esse vetor como `vetorConhecido`. A agência compara os dois vetores com a mesma lógica do `mesclar_logs.py`: se forem iguais, nada mudou desde a última leitura e o depósito ou saque é aplicado, registrando `SINCRONIZACAO_OFFLINE`. Se o vetor da agência avançou, ela não aplica a operação às cegas e responde `409` com o estado atual da conta e o vetor novo, para o app decidir o que fazer.

**API REST em arquitetura MVC.** Rotas, controllers e services separados, com CRUD de contas, depósito, saque e transferências.

**Transferências locais e entre agências.** O frontend não precisa saber a diferença: envia origem, destino e valor para a agência da conta de origem, e ela encaminha o pedido para a líder, que coordena o 2PC. A resposta traz o `txId`, o resultado e, no ABORT, os motivos de cada agência.

**Resiliência a agências fora do ar.** Se uma agência envolvida estiver desligada, ela não vota a tempo, e a transferência é abortada sem efeito residual: a reserva é liberada e nenhum saldo muda. Se a líder estiver fora do ar, a agência que recebeu o pedido responde `503`. Os cinco cenários de falha do roteiro foram executados, e em todos a soma dos saldos se manteve e nenhuma reserva ficou presa.

**Autenticação com JWT.** Login com usuário e senha (guardada em hash), token assinado com expiração de uma hora, e todas as rotas de conta protegidas. Token ausente, inválido ou expirado é recusado com HTTP 401.

**Autorização em três camadas.** Além de autenticar, o sistema verifica permissões: papel de gerente para abrir contas e cadastrar correntistas, posse do recurso para movimentar uma conta específica, e um tipo de token separado para as chamadas internas entre agências. Falhas de permissão respondem com HTTP 403, distinguindo "não sei quem você é" de "sei quem você é, mas você não pode".

**Token de serviço para o extrato consolidado.** A chamada HTTP entre agências usada pelo extrato consolidado não reutiliza o token de sessão da pessoa. A agência que chama gera um token próprio, de curtíssima duração e sem identidade de usuário, seguindo o princípio de menor privilégio.

**Frontend web completo.** Internet banking em Vue com login, visão consolidada de saldos, depósito, saque, transferências, cadastro de correntistas e abertura de contas, com tratamento visível de todos os erros retornados pela API. Inclui página inicial pública, tema claro e escuro e uma página de identidade visual (`/identidade-visual`) que documenta o design system: logo, cores, tipografia, mascote, componentes e regras de escrita.

**SEO e compartilhamento.** Cada página tem título, descrição e link canônico próprios, atualizados a cada navegação. As páginas públicas são indexáveis e as autenticadas saem com `noindex`. O build gera o HTML de cada rota já com as tags certas, além de `robots.txt`, `sitemap.xml`, imagem de prévia para redes sociais e ícones do app.

**Roteamento automático de agência.** O frontend e o app descobrem sozinhos qual agência atende cada conta e enviam a requisição para o endereço certo, sem que a pessoa precise escolher. Um controle manual permite fixar uma agência específica para demonstrar o comportamento da partição.

**App mobile em Flutter.** Cliente nativo com visual iOS (Cupertino), que roda no iPhone e no Android: login com JWT guardado no Keychain e no Keystore, saldo, depósito, saque, transferência local e entre agências, cadastro de correntistas e abertura de contas pelo gerente, e tratamento visível dos erros da API, inclusive o aviso de sessão expirada. Se uma agência cai, o app tenta as outras antes de desistir.

**Painel de liderança em tempo real.** A home do app mostra qual agência é a líder, consultando `GET /bully/lider` a cada 3 segundos, sem que a pessoa precise atualizar a tela. Quando a líder muda, o painel anuncia a troca com o horário. ⭐ Com o indicador de agências ativas, ele também mostra o estado de cada agência e se elas concordam sobre a líder.

**Modo offline-first no app.** O saldo e o vetor de cada conta ficam guardados em SQLite, e a home continua funcionando sem conexão, com o último saldo conhecido. Um depósito ou saque feito sem conexão vai para uma fila local, com o vetor conhecido, e aparece na hora como saldo provisório. Quando a agência volta, o app sincroniza sozinho. Se a agência recusar com `409`, o app mostra o saldo real e pergunta à pessoa se aplica a operação mesmo assim ou a descarta.

**Aparência ajustável.** O app segue o tema do aparelho por padrão, e a pessoa pode fixar o tema claro ou escuro só para ele, numa tela de ajustes. A escolha fica salva.

---

## ⭐ Funcionalidades Adicionais

Além do escopo obrigatório, a seção 2.1 de cada roteiro exige pelo menos uma funcionalidade autoral por sprint.

### Sprint 1: extrato consolidado

A funcionalidade escolhida foi o **extrato consolidado**: um endpoint `GET /extrato` que reúne todas as contas do usuário logado nas três agências e devolve o saldo somado em uma única chamada.

A escolha foi deliberada. Consultar o saldo de uma conta é trivial, porque a agência responsável guarda tudo o que precisa em memória. Somar saldos de contas espalhadas por agências diferentes, não: a partição garante que nenhuma agência sozinha tenha essa informação. O endpoint só consegue responder conversando com as outras duas pela rede, o que faz dele uma funcionalidade que depende diretamente do que esta sprint tem de característico.

**Como funciona.** A agência que recebe a chamada separa as contas locais do usuário e, para cada uma das outras agências, faz uma requisição à rota interna `GET /interno/contas/<usuario>`, protegida pelo mesmo token de serviço usado no crédito remoto. O token de sessão da pessoa nunca é repassado adiante. No fim, junta tudo, ordena por número de conta e devolve com o campo `saldoTotal`.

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

Duas decisões de projeto que valem destaque:

1. **A rota interna não confia no papel informado por quem chama.** Ela consulta o repositório de usuários para descobrir se aquele usuário é gerente ou correntista. Se aceitasse um campo enviado pela agência chamadora, bastaria forjá-lo para ler as contas de qualquer pessoa.
2. **A queda de uma agência não derruba o extrato.** Se uma delas estiver fora do ar, o endpoint devolve o que conseguiu reunir e lista as ausentes no campo `agenciasIndisponiveis`, e o frontend avisa que a soma está incompleta.

É esse endpoint que faz a tela inicial funcionar como um internet banking de verdade: a pessoa entra e já vê os cartões de todas as suas contas, sem digitar número de conta nenhum. A documentação completa está no [`RESPOSTAS.md`](RESPOSTAS.md).

### Sprint 2: confirmação de entrega com estorno automático

Com a mensageria, a agência de origem passou a debitar, publicar e nunca mais saber o que aconteceu do outro lado. Se o crédito falhasse no destino, por exemplo porque a conta não existe, o dinheiro simplesmente sumia e só restava uma linha de log na outra agência. A **confirmação de entrega** fecha esse ciclo.

**Como funciona.** Depois de processar o crédito, com sucesso ou não, a agência de destino publica o desfecho em `agencia.<origem>.confirmacao`. A origem consome essa mensagem e decide:

- **Crédito aplicado:** registra `TRANSFERENCIA_CONFIRMADA` e encerra o ciclo.
- **Crédito recusado:** devolve o valor à conta de origem e registra `TRANSFERENCIA_ESTORNADA`, com o motivo informado pelo destino.
- **Conta de origem inexistente:** registra `ESTORNO_FALHOU`, deixando a inconsistência explícita em vez de silenciosa.

```
[agencia-0] TRANSFERENCIA_DEBITO      [5, 3, 0]
[agencia-1] CREDITO_REMOTO_FALHOU     [6, 4, 0]  motivo: conta nao encontrada
[agencia-0] TRANSFERENCIA_ESTORNADA   [7, 5, 0]  motivo: conta nao encontrada
```

É o padrão **Saga com transação compensatória**, apontado no Sprint 1 como alternativa ao 2PC e agora implementado de fato. A soma de dinheiro do sistema é preservada, e o vetor mostra que o estorno é causalmente posterior à falha: o `5` na posição da Agência 1 só pode ter chegado à Agência 0 dentro da mensagem de confirmação.

A infraestrutura não precisou de fila nova: a chave de confirmação é vinculada à mesma `fila-agencia-<id>` que já existia. A limitação conhecida é a falta de idempotência, já que uma confirmação negativa reentregue pelo broker aplicaria o estorno duas vezes. A análise completa está no [`RESPOSTAS.md`](RESPOSTAS.md).

No Sprint 4, a transferência passou a usar o 2PC, que não debita sem creditar e torna o estorno desnecessário. A confirmação de entrega ficou registrada como a solução de compensação daquela etapa.

### Sprint 3: indicador de agências ativas

O painel de liderança do app mostrava a líder segundo uma única agência. O **indicador de agências ativas** consulta as 3 em paralelo a cada ciclo e mostra, para cada uma, se está no ar, o tempo de resposta e qual líder ela reconhece.

**Como funciona.** A líder em destaque continua vindo da primeira agência que responde, na ordem fixa 0 → 1 → 2. Uma faixa abaixo das agências classifica o estado da rede:

- **Consenso:** todas as agências no ar reconhecem a mesma líder.
- **Líder que não responde:** as agências ainda apontam para uma líder que caiu, na janela antes do próximo heartbeat.
- **Divergência:** agências no ar apontam para líderes diferentes, e a que discorda fica destacada.
- **Eleição em andamento:** as agências respondem, mas ainda sem líder.

Cada agência que responde emite um pulso no próprio nó, e as ligações entre agências ativas ficam verdes. É a forma de ver o consenso do Bully acontecendo, inclusive o momento em que ele ainda não existe. A análise completa está no [`RESPOSTAS.md`](RESPOSTAS.md).

### Sprint 4: outbox de comprovantes

**O problema.** Depois de cada decisão do 2PC, a líder publica um evento no SNS para que a nuvem gere o comprovante da transferência. Na versão do roteiro, essa publicação era feita **uma única vez**, e o evento existia **só em memória**. Os testes do próprio Sprint 4 mostraram três situações reais em que o comprovante se perdia para sempre:

1. **A líder caía entre decidir e publicar.** A decisão estava no disco e a transferência era concluída depois da reinicialização, mas o evento sumia junto com a memória do processo.
2. **A transação terminava em aborto presumido.** O `recuperar()` decide ABORT ao reiniciar, mas nunca passava pela publicação. Na evidência `regressao-cenario-3.png`, essa transação não tem nenhum `NUVEM_EVENTO_PUBLICADO`.
3. **A nuvem estava fora do ar no momento da publicação.** A tentativa falhava, o evento era descartado e, depois que o LocalStack voltava, a consulta do comprovante respondia `404` (evidência `nuvem-fora-do-ar.png`).

**Por que isso importa.** O comprovante não é um detalhe cosmético:

- **É a prova do resultado para o cliente.** O 2PC tem respostas ambíguas por natureza: no cenário 4 dos testes de falha, o cliente recebeu `503`, mas a transferência aconteceu. Sem comprovante, a pessoa não tem como saber se o dinheiro saiu, e pode repetir a operação e transferir duas vezes. O comprovante consultável por `txId` é a resposta para essa dúvida.
- **É o registro de auditoria.** Num banco, toda decisão precisa deixar rastro, inclusive as abortadas. Uma decisão sem comprovante é uma lacuna no histórico.
- **Não pode depender da sorte.** Se o comprovante só existe quando nada falha, ele falta justamente nos momentos em que é mais necessário: quedas, reinícios e instabilidades.

**A solução: o padrão outbox** (_transactional outbox_). Em vez de publicar direto, a agência **grava o evento a ser publicado na mesma escrita atômica que grava a decisão**, numa "caixa de saída", e um processo separado se encarrega de entregá-lo, tentando até conseguir.

| Situação                            | Antes do outbox             | Com o outbox                                            |
| ----------------------------------- | --------------------------- | ------------------------------------------------------- |
| Fluxo normal, nuvem no ar           | Comprovante gerado          | Comprovante gerado, na primeira tentativa               |
| Nuvem fora do ar na hora da decisão | Comprovante perdido (`404`) | Fica `PENDENTE` e é publicado quando a nuvem volta      |
| Líder cai entre decidir e publicar  | Comprovante perdido         | O evento está no disco e é publicado depois do reinício |
| Aborto presumido na reinicialização | Nenhum comprovante          | Comprovante gerado, com resultado `ABORT`               |

**Como funciona.**

1. **Gravação junto com a decisão.** No `coordenar`, o `outbox.registrar(coordenacao)` acrescenta à coordenação o campo `evento`, com o payload completo (incluindo o horário da decisão), e `eventoPublicado: false`, **antes** do `salvar()` que grava a decisão. Como o estado é gravado de forma atômica, decisão e evento pendente passam a existir juntos ou não existem. O `recuperar()` faz o mesmo ao aplicar o aborto presumido.
2. **Primeira tentativa imediata.** Logo depois da decisão, a publicação é tentada em segundo plano, sem atrasar o 2PC. Se der certo, o evento é marcado como publicado no disco e o log registra `NUVEM_EVENTO_PUBLICADO`.
3. **Relay com novas tentativas.** Uma tarefa periódica, no mesmo modelo da reentrega de decisões, varre a cada 5 segundos os eventos com `eventoPublicado: false` e tenta publicá-los. Só marca um evento como publicado depois da confirmação do SNS, e então registra `NUVEM_EVENTO_REPUBLICADO`. A falha é registrada uma única vez por transação (`NUVEM_PUBLICACAO_FALHOU`), para o log não ser inundado a cada ciclo.
4. **Entrega só para quem vai receber.** Antes de publicar, a agência confere se o tópico tem pelo menos uma assinatura. Logo depois de o LocalStack voltar vazio, existe um instante em que o tópico já foi criado, mas a fila ainda não foi inscrita: um evento publicado ali seria aceito pelo SNS e descartado, e o outbox o marcaria como entregue sem ninguém ter recebido.

```
agencia-2-1 | 2PC_DECISAO_COMMIT        {'txId': '88ff24b1-...'}
agencia-2-1 | NUVEM_PUBLICACAO_FALHOU   {'txId': '88ff24b1-...', 'erro': 'EndpointConnectionError'}
            (o LocalStack volta e o init.sh recria os recursos)
agencia-2-1 | NUVEM_EVENTO_REPUBLICADO  {'txId': '88ff24b1-...', 'resultado': 'COMMIT'}
```

**Garantias e escolhas.**

- **Entrega "pelo menos uma vez".** O relay pode publicar e cair antes de gravar que publicou, publicando de novo ao voltar. Isso é aceitável porque a Lambda `gerar-comprovante` é idempotente, e o payload fica congelado no disco: a reentrega publica exatamente o mesmo evento, com o mesmo horário de decisão.
- **Continua fora do caminho crítico.** Nenhuma tentativa bloqueia a transferência. Com a nuvem fora do ar, a transferência responde `200` normalmente, e só o comprovante espera.
- **Sem retroatividade.** Só entram no outbox as decisões tomadas depois da implantação. As transações antigas não são republicadas, o que evita uma rajada de eventos na primeira subida.
- **Observável.** O `transacoes.py` mostra `comprovante=PENDENTE` ou `comprovante=PUBLICADO` em cada coordenação, e os três eventos de log contam a história de cada publicação.

A implementação está em `services/outbox.py` e `services/eventos_nuvem.py` no backend Flask, e foi replicada de forma equivalente em `agencia-express/`, para manter as duas versões do coordenador iguais. As três evidências estão na [seção do Sprint 4](#sprint-4), e a análise completa, com horários e `txId` reais, está no [`RESPOSTAS.md`](RESPOSTAS.md).

---

## 🛠 Tecnologias Utilizadas

**Backend**

| Tecnologia    |   Versão    | Papel no projeto                                                       |
| ------------- | :---------: | ---------------------------------------------------------------------- |
| Python        |    3.14     | Linguagem escolhida para a entrega                                     |
| Flask         |    3.1.3    | Framework web que expõe a API REST de cada agência                     |
| PyJWT         |   2.13.0    | Geração e validação dos tokens JWT                                     |
| Requests      |   2.34.2    | Chamadas HTTP entre agências: 2PC, Bully e extrato consolidado         |
| boto3         |   1.44.10   | SDK da AWS: publicação das decisões no SNS e funções Lambda em Python  |
| pika          |    1.4.4    | Cliente do RabbitMQ da mensageria do Sprint 2 (não usado desde o 4)    |
| Flask-Cors    |    6.0.5    | Autoriza o frontend, que roda em outra origem, a consumir a API        |
| python-dotenv |    1.2.3    | Carrega a chave secreta a partir do `.env`, fora do controle de versão |
| Werkzeug      | (via Flask) | Hash das senhas com pbkdf2                                             |

**Infraestrutura (containers)**

| Tecnologia         | Versão | Papel no projeto                                                                              |
| ------------------ | :----: | --------------------------------------------------------------------------------------------- |
| Docker Engine      |  29.7  | Executa as agências e o LocalStack em containers isolados                                     |
| Docker Compose     |  5.3   | Sobe as 3 agências com volumes, rede própria, reinício automático e perfil `nuvem`            |
| `python:3.12-slim` |  3.12  | Imagem base do `Dockerfile` de cada agência                                                   |
| Volumes nomeados   |   -    | `dados-0`, `dados-1` e `dados-2` guardam o estado de cada agência; `usuarios` é compartilhado |

**Nuvem local (serverless, emulada pelo LocalStack)**

| Tecnologia                 |          Versão          | Papel no projeto                                                                   |
| -------------------------- | :----------------------: | ---------------------------------------------------------------------------------- |
| LocalStack                 |        2026.11.2         | Emulador das APIs da AWS em um container, no plano gratuito Hobby                  |
| `awslocal`                 |     (no LocalStack)      | CLI da AWS apontada para o LocalStack, usada pelo `init.sh` para criar os recursos |
| Amazon SNS                 |     (no LocalStack)      | Tópico `iceibank-transferencias-concluidas`, onde a líder publica cada decisão     |
| Amazon SQS                 |     (no LocalStack)      | Fila `comprovantes`, inscrita no tópico, que aciona a Lambda em lotes de até 5     |
| AWS Lambda                 | Node.js 20 e Python 3.12 | `gerar-comprovante` (Node.js) e `consultar-comprovante` (Python)                   |
| Amazon S3                  |     (no LocalStack)      | Bucket `iceibank-comprovantes`, com o comprovante completo em JSON                 |
| Amazon DynamoDB            |     (no LocalStack)      | Tabela `comprovantes`, índice por `txId` com escrita condicional (idempotência)    |
| Amazon API Gateway         |     (no LocalStack)      | API REST com `GET /comprovantes/{txId}`, integrada à Lambda de consulta            |
| AWS IAM                    |     (no LocalStack)      | Papel `lambda-role`, assumido pelas duas funções                                   |
| AWS SDK para JavaScript v3 |     (runtime Lambda)     | `@aws-sdk/client-s3` e `@aws-sdk/lib-dynamodb`, já embutidos no runtime Node.js    |
| boto3 (na Lambda)          |     (runtime Lambda)     | Leitura do DynamoDB e do S3 na função de consulta, já embutido no runtime Python   |

**Frontend**

| Tecnologia   | Versão | Papel no projeto                                               |
| ------------ | :----: | -------------------------------------------------------------- |
| Vue.js       |  3.5   | Framework da interface, com Composition API e `<script setup>` |
| TypeScript   |  6.0   | Tipagem estática em todo o código do frontend                  |
| Vite         |  8.3   | Servidor de desenvolvimento e empacotamento                    |
| Vue Router   |  5.3   | Rotas e guards de autenticação e de papel                      |
| Pinia        |  4.0   | Gerenciamento de estado no padrão Setup Store                  |
| Axios        |  1.20  | Cliente HTTP, com interceptors de token, erro e carregamento   |
| Zod          |  4.6   | Validação dos formulários com tipos inferidos do schema        |
| Tailwind CSS |  4.3   | Estilização, sobre um design system com tokens próprios        |

**Mobile**

| Tecnologia             | Versão | Papel no projeto                                                        |
| ---------------------- | :----: | ----------------------------------------------------------------------- |
| Flutter                |  3.47  | Framework do app, com widgets Cupertino para o visual do iOS            |
| Dart                   |  3.13  | Linguagem do app                                                        |
| http                   |  1.6   | Cliente HTTP oficial do Dart, usado em todas as chamadas às agências    |
| flutter_secure_storage |  11.2  | Guarda o token JWT no Keychain do iOS e no Keystore do Android          |
| sqflite                |  2.4   | SQLite local: cache de saldos e vetores e a fila de operações pendentes |
| shared_preferences     |  2.5   | Preferências simples: agência de destino fixada e tema escolhido        |
| path                   |  1.9   | Monta o caminho do arquivo do banco local                               |
| flutter_localizations  |  SDK   | Textos e formatos do sistema em português                               |

A escolha de **Python com Flask** atende à exigência do roteiro, que permite Java ou Python e proíbe a entrega em Node.js. Na nuvem, a função `gerar-comprovante` usa o código Node.js do roteiro, e a `consultar-comprovante`, autoral, foi escrita em Python, a linguagem do backend, como recomenda a seção 11 do roteiro do Sprint 4. As duas funções não precisam de dependências empacotadas, porque o SDK da AWS já vem no runtime de cada linguagem. O **LocalStack** substitui a AWS real sem conta, sem cartão e sem risco de cobrança, falando a mesma API: o mesmo código funcionaria na AWS trocando apenas o endpoint. O **Vue** foi escolhido no frontend, cuja tecnologia era livre. No app, o **Flutter** é obrigatório pelo roteiro, e a regra foi usar o mínimo de pacotes de terceiros: fora o `flutter_secure_storage` e o `sqflite`, todos são da própria equipe do Flutter e do Dart. Gerenciamento de estado, navegação, injeção de dependências e animações usam só o que o Flutter já oferece.

---

## 🏗 Arquitetura

### Backend: as três agências

O ponto central é que **existe um único código-fonte**, executado três vezes com identidades diferentes. A variável de ambiente `AGENCIA_ID` define quem é quem, e a partir dela cada processo descobre sua porta e sua fatia de contas. Não há nenhum código específico por agência. No Docker Compose, os três containers saem da mesma imagem e escutam nas portas 4000, 4001 e 4002; executadas fora do Docker, as agências usam 4035, 4036 e 4037.

```
cliente ──► agência da conta de origem ──► líder (Bully) coordena o 2PC
                                              │  fase 1: preparar (reserva e voto)
                                              │  fase 2: decidir (COMMIT ou ABORT)
                                              ▼
Agência 0 (4000)            Agência 1 (4001)            Agência 2 (4002, líder)
contas 0, 3, 6, 9...        contas 1, 4, 7, 10...       contas 2, 5, 8, 11...
volume dados-0              volume dados-1              volume dados-2
        │                            │                            │
        └──── HTTP com x-token-interno: Bully e 2PC ──────────────┘
        └──── HTTP com token de serviço: extrato consolidado ─────┘
                                                                  │
                         fora do caminho crítico, com outbox      ▼
              SNS ──► SQS ──► Lambda gerar-comprovante ──► S3 e DynamoDB
                                                                  ▲
cliente ◄── API Gateway ◄── Lambda consultar-comprovante ─────────┘
```

A organização interna segue MVC:

- **`routes.py`** declara as rotas e, junto de cada uma, a proteção que ela exige. A política de acesso do sistema inteiro pode ser lida em um arquivo só.
- **`controllers/`** recebem a requisição, validam a entrada, aplicam a regra de negócio e devolvem a resposta.
- **`services/`** concentram o que não é HTTP: o relógio vetorial, o registro de eventos, a emissão e validação de tokens, o repositório de usuários e, desde o Sprint 4, o estado durável (`armazenamento.py`), o participante e o coordenador do 2PC, o cliente HTTP interno, a injeção de falhas, a publicação na nuvem e o outbox.
- **`middlewares/`** guardam as funções de proteção de rota, com nomes que dizem o que exigem: `requer_autenticacao`, `requer_admin` e `requer_servico`, além de `requer_token_interno`, que protege as rotas do Bully e do 2PC.

Até o Sprint 3, as contas ficavam **em memória**, uma decisão dos roteiros iniciais. Desde o Sprint 4, elas ficam **em disco**, no estado durável de cada agência, junto das reservas e das transações do 2PC, gravado com escrita atômica. No Docker, esse arquivo fica no volume da agência e sobrevive a reinícios e recriações do container. As credenciais ficam em um arquivo compartilhado pelas três agências, porque um correntista cadastrado em uma delas precisa conseguir entrar e receber conta em qualquer outra.

### Fluxo de uma transferência entre agências

Uma transferência de R$ 100 da conta 0 (Agência 0) para a conta 1 (Agência 1), com a Agência 2 como líder, percorre estes passos. Os logs abaixo são da evidência `2pc-commit.png`:

1. O cliente chama `POST /transferencias` na Agência 0, dona da conta de origem. Ela valida o JWT e a posse da conta e encaminha o pedido para a líder em `POST /2pc/coordenar`.
2. A líder cria a transação com um `txId`, grava-a como `PREPARANDO` e pede o voto das duas agências **em paralelo**.
3. Cada participante verifica se consegue concluir. A Agência 0 reserva os R$ 100, grava a promessa como `PREPARADO` e vota SIM; a Agência 1 confirma que a conta existe e vota SIM.
4. Com os dois votos SIM, a líder decide COMMIT, **grava a decisão** e só então a envia às duas agências.
5. Cada participante aplica a decisão: a Agência 0 debita e libera a reserva, a Agência 1 credita. As duas confirmam, e a líder marca a transação como `CONCLUIDA`.

```
agencia-2-1 | [Vetor [4,2,15]] 2PC_INICIO           {'txId': '35c6915d-...', 'idOrigem': 0, 'idDestino': 1, 'valor': 100}
agencia-0-1 | [Vetor [8,2,16]] 2PC_VOTO_SIM         {'txId': '35c6915d-...', 'operacao': {'tipo': 'DEBITO', ...}}
agencia-1-1 | [Vetor [4,8,17]] 2PC_VOTO_SIM         {'txId': '35c6915d-...', 'operacao': {'tipo': 'CREDITO', ...}}
agencia-2-1 | [Vetor [9,9,20]] 2PC_DECISAO_COMMIT   {'txId': '35c6915d-...'}
agencia-0-1 | [Vetor [11,9,21]] 2PC_COMMIT_APLICADO {'txId': '35c6915d-...', 'tipo': 'DEBITO', 'valor': 100}
agencia-1-1 | [Vetor [9,11,22]] 2PC_COMMIT_APLICADO {'txId': '35c6915d-...', 'tipo': 'CREDITO', 'valor': 100}
agencia-2-1 | [Vetor [12,12,25]] 2PC_CONCLUIDA      {'txId': '35c6915d-...', 'decisao': 'COMMIT'}
```

Se qualquer participante votar NAO (saldo insuficiente, conta inexistente) ou não responder em 2 segundos, a líder decide ABORT: a reserva é liberada e nenhum saldo muda. A transferência dentro da mesma agência segue o mesmo protocolo, com a mesma agência nos dois papéis de participante.

### Nuvem: comprovantes no LocalStack

A parte de nuvem segue o modelo **serverless**, ao lado das agências, que seguem o modelo de **containers**. Ela roda no LocalStack, um emulador das APIs da AWS em um container, ativado pelo perfil `nuvem` do compose. O script [`localstack/init.sh`](localstack/init.sh) cria todos os recursos: o tópico SNS `iceibank-transferencias-concluidas`, a fila SQS `comprovantes` inscrita nele, o bucket `iceibank-comprovantes`, a tabela `comprovantes`, as duas funções Lambda e o API Gateway.

- **[`serverless/gerar-comprovante/index.mjs`](serverless/gerar-comprovante/index.mjs)**, em Node.js, é acionada pela fila em lotes de até 5 mensagens. Grava o comprovante no S3 e o índice no DynamoDB com `attribute_not_exists(txId)`, o que a torna idempotente, e devolve `batchItemFailures` para que só a mensagem que falhou volte à fila.
- **[`serverless/consultar-comprovante/index.py`](serverless/consultar-comprovante/index.py)**, em Python, atende `GET /comprovantes/{txId}`: busca o índice no DynamoDB, responde `404` se a transação não existir e, se existir, devolve o comprovante completo lido do S3.

A agência só depende da nuvem para gerar comprovantes, nunca para transferir: a publicação tem timeout curto, roda em segundo plano e, com o outbox, é tentada de novo até dar certo.

### Frontend: o internet banking

O frontend segue arquitetura **baseada em funcionalidades com uma camada compartilhada**:

- **`app/`** concentra a inicialização e o roteador, com os guards que decidem o que cada rota exige.
- **`modules/`** isola cada funcionalidade (`landing`, `auth`, `home`, `accounts`, `transfers` e `brand`, a página de identidade visual), com suas páginas, componentes e serviços. Um módulo nunca importa de outro: o que é usado por mais de um vai para `shared/`. A exceção é `schemas`, que reúne os schemas Zod de validação dos formulários.
- **`shared/`** é a biblioteca interna: componentes reutilizáveis, composables, layout, a instância única do Axios e as stores globais.

Cada componente vive em uma pasta própria, no formato `NomeComponente/index.vue`, e declara o próprio nome com `defineOptions` para continuar identificável no Vue DevTools e nas mensagens de aviso.

Três decisões merecem destaque:

**O token é anexado em um lugar só.** Um interceptor de requisição injeta o cabeçalho `Authorization` antes de qualquer chamada sair. Nenhuma tela precisa saber que o token existe, e não há como esquecer de enviá-lo em uma rota nova.

**O armazenamento é feito no `sessionStorage`, não no `localStorage`.** Assim o token morre junto com a aba, reduzindo a janela de exposição. Junto dele é guardado o instante de expiração, validado a cada leitura, e um interceptor de resposta trata o HTTP 401 avisando a pessoa, limpando a sessão e devolvendo-a ao login.

**A agência é descoberta automaticamente.** Como a regra da partição é conhecida, o frontend calcula qual agência atende cada conta e direciona a requisição sozinho. O controle manual continua disponível para fixar uma agência e demonstrar o comportamento da partição.

**O SEO tem uma única fonte de verdade.** O arquivo `src/app/seo/pages.ts` define caminho, título, descrição e indexação de cada página. O roteador usa esses dados para atualizar as tags a cada navegação, e um plugin do Vite (`vite-plugins/seo.ts`) usa os mesmos dados no build para gerar o HTML de cada rota, o `robots.txt` e o `sitemap.xml`.

### Mobile: o app Flutter

O app segue a **arquitetura recomendada pela documentação oficial do Flutter**, em camadas e no padrão MVVM:

- **`data/services/`** fala com o mundo externo: o `ApiClient` (HTTP, token, failover entre agências), o armazenamento seguro da sessão e o banco SQLite.
- **`data/repositories/`** é a fonte da verdade de cada assunto: autenticação, contas, usuários, liderança, sincronização, agência de destino e tema. Eles nunca dependem uns dos outros.
- **`domain/models/`** guarda os modelos imutáveis, como conta, extrato, operação pendente e estado da liderança.
- **`ui/`** é dividida por funcionalidade (`auth`, `home`, `operations`, `transfers`, `management`, `leadership`, `sync`, `settings`), cada uma com seus view models (`ChangeNotifier`) e widgets. O design system fica em `ui/core`, com as mesmas cores, raios e tipografia do web, em versões clara e escura.

As decisões que mais pesaram:

**O app conversa com as agências do mesmo jeito que o web.** Mesmo contrato, mesmas rotas e a mesma regra `id % 3` para escolher a agência. A diferença é o endereço: no emulador Android, o Mac é `10.0.2.2`; no simulador do iOS, `127.0.0.1`. As configurações nativas liberam HTTP sem criptografia só para a rede local.

**O painel de liderança consulta as 3 agências em paralelo, a cada 3 segundos**, o mesmo intervalo do heartbeat do backend. A líder em destaque vem da primeira agência que responde, sempre na ordem 0 → 1 → 2, o que evita que o painel alterne entre agências que ainda discordam durante uma eleição. As consultas param quando o app vai para segundo plano.

**O modo offline-first usa o vetor como versão da conta.** O vetor vem de `GET /contas/<id>` e é guardado no SQLite junto do saldo. Operações feitas sem conexão entram numa fila, em ordem, cada uma com o vetor conhecido. A reconexão é detectada tentando a fila a cada 4 segundos enquanto houver pendências, e não pelo `connectivity_plus`: ele só informa se o aparelho tem rede, não se a agência responde, e com as agências em `localhost` desligar o Wi-Fi do computador nem chegaria ao simulador. Duas operações seguidas na mesma agência têm o vetor encadeado, já que cada sincronização avança exatamente uma posição, para que a segunda não vire um conflito falso.

**Nada é aplicado às cegas.** No `409`, o app troca o saldo provisório pelo real, marca a operação como "não aplicada" e pede uma decisão. Uma nova tentativa automática poderia sacar duas vezes, se a mudança tivesse sido a mesma operação feita por outro caminho. A justificativa completa está nas Partes E e F do [`RESPOSTAS.md`](RESPOSTAS.md).

### Sobre a pasta `agencia-express`

O roteiro traz o código de referência em **Node.js/Express** apenas como material didático, para que o aluno entenda a lógica com clareza, e proíbe explicitamente a entrega nessa linguagem.

A pasta [`agencia-express/`](agencia-express/) contém essa implementação de referência, que reproduzi primeiro para validar os conceitos antes de partir para a entrega. Ela acompanha o roteiro até o Sprint 4, com relógio vetorial, eleição pelo algoritmo de Bully, sincronização offline-first, estado durável, participante e coordenador do 2PC e publicação no SNS. Das funcionalidades adicionais, que são autorais, só o outbox do Sprint 4 foi replicado nela, para manter as duas versões do coordenador equivalentes. **Ela não faz parte da entrega**: serviu como laboratório de estudo e está mantida no repositório apenas como registro do processo.

A entrega avaliável é a pasta [`agencia/`](agencia/), escrita em Python com Flask, junto do frontend em [`frontend/`](frontend/) e do app em [`app_mobile/`](app_mobile/).

### Limitações conhecidas do Sprint 4

Como nos sprints anteriores, as limitações não foram escondidas. Todas foram observadas nos testes e estão documentadas no [`RESPOSTAS.md`](RESPOSTAS.md):

- **O bloqueio do 2PC.** Se a líder cai depois de os participantes votarem SIM, eles ficam com o valor reservado até ela voltar, porque não podem decidir sozinhos. É o defeito fundamental do protocolo, provocado de propósito na evidência `bloqueio.png`. Protocolos como o 3PC e o Paxos Commit existem para reduzir essa espera.
- **Sem substituta para a coordenação.** Se o Bully elege outra líder, as transações em andamento da líder antiga continuam esperando por ela, porque o log de decisões não é replicado. Isso é o comportamento seguro: a nova líder não conhece essas transações e, pelo aborto presumido, poderia contradizer um COMMIT já aplicado.
- **A resposta `503` pode ser enganosa.** A mensagem "Nada foi aplicado" vem do roteiro, mas a transferência pode se completar depois, se a líder caiu já tendo decidido COMMIT. O comprovante consultável por `txId` resolve a dúvida, mas a mensagem ideal seria "resultado desconhecido".
- **O relógio vetorial não é persistido.** Depois de uma queda, a agência volta com o próprio componente zerado até receber a primeira mensagem de outra agência.
- **O estado das transações só cresce.** Coordenações e participações nunca são removidas; a política de limpeza proposta, com o cuidado necessário por causa do aborto presumido, está na Parte E das respostas.
- **Saque recusado com `400`.** O roteiro espera `422` para o saque que esbarra no valor reservado. O comportamento está correto, só o código HTTP difere, mantido igual ao dos sprints anteriores.
- **O LocalStack não guarda estado.** A cada reinício, os recursos precisam ser recriados com o `init.sh`, e os comprovantes anteriores somem. Na AWS real, os recursos seriam permanentes.

---

## ⚙️ Instalação e Execução

Desde o Sprint 4, a forma recomendada de rodar as agências é o **Docker Compose**: um único comando sobe as três, cada uma em seu container, com o estado em volumes e reinício automático. A nuvem local, com o LocalStack, é opcional e entra com um perfil próprio do compose. Ainda é possível rodar as agências fora do Docker, em três terminais, como nos sprints anteriores.

| Componente            | Como roda                    | Porta no Docker  | Porta sem Docker |
| --------------------- | ---------------------------- | :--------------: | :--------------: |
| Agências 0, 1 e 2     | Containers do Docker Compose | 4000, 4001, 4002 | 4035, 4036, 4037 |
| LocalStack (opcional) | Container, perfil `nuvem`    |       4566       |        -         |
| Frontend (Vite)       | Terminal próprio             |       5173       |       5173       |
| App mobile            | Simulador ou emulador        |        -         |        -         |

### Pré-requisitos

- **Docker Desktop** em execução (`docker --version` e `docker compose version` respondendo)
- **Python 3.10+** (o projeto foi desenvolvido com o 3.14), para os scripts de observação e para rodar fora do Docker
- **Node.js 22.18+ ou 24.12+** e npm, para o frontend
- **Flutter 3.47+**, para o app mobile, com o **Xcode** (simulador do iOS, só no macOS) ou o **Android Studio** (emulador Android). O `flutter doctor` precisa passar sem erros na plataforma escolhida
- Uma **conta no LocalStack** (plano gratuito Hobby) e o seu token de autenticação, só para a parte de nuvem
- **Git**

### 📦 Passo 1: clonar e preparar o backend

```bash
git clone https://github.com/arturbomtempo-learning/iceibank.git
cd iceibank/agencia
```

Crie o ambiente virtual e instale as dependências. Ele é usado pelos scripts de observação (`transacoes.py`, `mesclar_logs.py` e `historico_lideranca.py`) e pela execução sem Docker:

```bash
# macOS e Linux
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

O projeto usa **dois arquivos `.env`**, nenhum deles versionado:

| Arquivo        | Quem lê                                 | O que guarda                                               |
| -------------- | --------------------------------------- | ---------------------------------------------------------- |
| `agencia/.env` | As agências (dentro e fora do Docker)   | `JWT_SECRET_KEY` e `TOKEN_INTERNO`                         |
| `.env` (raiz)  | O Docker Compose, ao montar os serviços | `TOKEN_INTERNO`, `LOCALSTACK_AUTH_TOKEN` e `SNS_TOPIC_ARN` |

Crie os dois a partir dos exemplos:

```bash
# macOS e Linux
cp .env.example .env
cp ../.env.example ../.env
```

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
Copy-Item ..\.env.example ..\.env
```

A `JWT_SECRET_KEY` assina os tokens JWT e o `TOKEN_INTERNO` protege as rotas internas do Bully e do 2PC. Os dois precisam ser **os mesmos nas três agências**, e o `TOKEN_INTERNO` precisa ser **igual nos dois arquivos**. Os valores de exemplo funcionam para uso local, mas para gerar valores fortes:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

No `.env` da raiz, cole o token da sua conta do LocalStack em `LOCALSTACK_AUTH_TOKEN`. O `SNS_TOPIC_ARN` do exemplo já aponta para o tópico criado pelo `init.sh`; deixe-o vazio para desligar a publicação na nuvem.

> A `RABBITMQ_URL` do `agencia/.env.example` pertence à mensageria do Sprint 2. Desde o Sprint 4, as transferências usam o 2PC, e ela deixou de ser obrigatória.

### 🐳 Passo 2: subir as agências com Docker Compose (recomendado)

Da raiz do repositório:

```bash
cd iceibank
docker compose up --build -d
docker compose ps
```

O `ps` deve mostrar `agencia-0`, `agencia-1` e `agencia-2` como `Up`. Em alguns segundos, as três elegem a Agência 2 como líder:

```bash
curl http://localhost:4000/bully/lider
```

```json
{ "idAgencia": 0, "liderAtual": 2 }
```

Para acompanhar os logs das três agências ao mesmo tempo, use `docker compose logs -f`.

### ☁️ Passo 2.1: subir a nuvem local (LocalStack)

Este passo é opcional: sem ele, as transferências funcionam normalmente, só não geram comprovante.

Primeiro, empacote as duas funções Lambda. Cada `.zip` precisa ter o arquivo da função na raiz:

```bash
# macOS e Linux
mkdir -p serverless/build
zip -j serverless/build/gerar-comprovante.zip serverless/gerar-comprovante/index.mjs
zip -j serverless/build/consultar-comprovante.zip serverless/consultar-comprovante/index.py
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path serverless/build
Compress-Archive -Path serverless/gerar-comprovante/index.mjs -DestinationPath serverless/build/gerar-comprovante.zip -Force
Compress-Archive -Path serverless/consultar-comprovante/index.py -DestinationPath serverless/build/consultar-comprovante.zip -Force
```

Depois, suba tudo com o perfil `nuvem` e crie os recursos:

```bash
docker compose --profile nuvem up --build -d
curl http://localhost:4566/_localstack/health
docker compose exec localstack sh /scripts/init.sh
```

O `init.sh` termina imprimindo a URL da API de comprovantes, no formato `http://localhost:4566/restapis/<id>/prod/_user_request_/comprovantes/{txId}`. Basta trocar `{txId}` pelo `txId` devolvido por uma transferência.

O LocalStack **não guarda estado**: toda vez que ele for reiniciado, o `init.sh` precisa rodar de novo. Para garantir que ele volte vazio, recrie o container com `docker compose --profile nuvem up -d --force-recreate localstack` antes do `init.sh`.

### 🏦 Alternativa: subir as três agências sem Docker

Abra **três terminais** e rode um comando em cada um. Todos partem da pasta `agencia`. O que muda entre eles é apenas a variável `AGENCIA_ID`, que define a identidade daquele processo: o mesmo código-fonte, executado três vezes.

**Terminal 1, Agência 0:**

```bash
# macOS e Linux
cd iceibank/agencia
AGENCIA_ID=0 ./.venv/bin/python src/app.py
```

```powershell
# Windows (PowerShell)
cd iceibank\agencia
$env:AGENCIA_ID=0; .\.venv\Scripts\python src\app.py
```

**Terminal 2, Agência 1:**

```bash
# macOS e Linux
cd iceibank/agencia
AGENCIA_ID=1 ./.venv/bin/python src/app.py
```

```powershell
# Windows (PowerShell)
cd iceibank\agencia
$env:AGENCIA_ID=1; .\.venv\Scripts\python src\app.py
```

**Terminal 3, Agência 2:**

```bash
# macOS e Linux
cd iceibank/agencia
AGENCIA_ID=2 ./.venv/bin/python src/app.py
```

```powershell
# Windows (PowerShell)
cd iceibank\agencia
$env:AGENCIA_ID=2; .\.venv\Scripts\python src\app.py
```

Cada terminal deve imprimir a agência e a porta em que está ouvindo, por exemplo `[Agência 0] ouvindo na porta 4035`. Deixe os três abertos: eles precisam ficar rodando ao mesmo tempo para que as transferências entre agências e o extrato consolidado funcionem. Fora do Docker, o estado de cada agência fica em `agencia/data/`.

> No Windows, o Firewall do Windows Defender pode pedir permissão de rede na primeira execução de cada agência. Clique em **Permitir acesso**.

### 💻 Passo 3: subir o frontend

Abra o **quarto terminal**, a partir da raiz do repositório:

```bash
cd iceibank/frontend
npm install
```

```bash
# macOS e Linux
cp .env.example .env
```

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
npm run dev
```

O terminal mostra o endereço da aplicação, normalmente `http://localhost:5173`. Abra no navegador.

O `.env` de exemplo aponta para as portas da execução sem Docker (4035 a 4037). **Com as agências no Docker Compose**, troque as portas no `frontend/.env` antes do `npm run dev`:

```env
VITE_API_URL=http://localhost:4000
VITE_AGENCY_URLS=http://localhost:4000,http://localhost:4001,http://localhost:4002
```

> Se a porta 5173 estiver ocupada, o Vite escolhe outra automaticamente (5174, por exemplo) e avisa no terminal. O backend aceita qualquer porta local, então a aplicação continua funcionando; basta usar o endereço que ele imprimir.

O `.env` do frontend também tem a `SITE_URL`, o endereço público do site. Ela é usada só no build, para gerar o link canônico, a imagem de compartilhamento em redes sociais, o `robots.txt` e o `sitemap.xml`. Para rodar localmente, o valor do exemplo já serve; ao publicar o frontend, troque pelo domínio real (por exemplo, `https://iceibank.com.br`).

### 🛑 Como parar

**No Docker**, use `docker compose stop`, ou `docker compose --profile nuvem stop` se o LocalStack estiver no ar. As contas, as transações e os usuários ficam nos volumes e voltam na próxima subida. O `docker compose down -v` remove também os volumes, e com eles todos os dados: use-o só para começar do zero.

**Sem Docker**, pressione **Ctrl+C** em cada terminal. O estado fica em `agencia/data/` e também volta na próxima execução.

### 🔑 Passo 4: primeiro acesso

O sistema nasce com um único usuário, o gerente:

| Usuário | Senha       | Papel   |
| ------- | ----------- | ------- |
| `admin` | `admin1234` | Gerente |

Em uma instalação nova, o roteiro para começar a usar é:

1. Entrar como `admin`
2. Cadastrar um correntista em **Novo correntista** (escolhendo usuário e senha)
3. Abrir uma conta para ele em **Abrir conta**, informando número, titular e o usuário dono
4. Sair e entrar com o correntista para operar a conta

O número da conta define a agência: **0, 3, 6...** ficam na Agência 0; **1, 4, 7...** na Agência 1; **2, 5, 8...** na Agência 2. A própria tela avisa qual agência receberá o cadastro conforme você digita o número.

> Para ver o extrato consolidado em ação, abra contas do mesmo correntista em agências diferentes, por exemplo as contas 6, 7 e 8. A tela inicial passa a mostrar as três, com o saldo somado.

### 📱 Passo 5: rodar o app mobile

Com as três agências no ar, abra um emulador ou simulador:

- **iOS (macOS):** `open -a Simulator`
- **Android:** no Android Studio, **Device Manager**, crie um aparelho (por exemplo, Pixel 9) e clique em ▶

Depois, no quinto terminal:

```bash
cd iceibank/app_mobile
flutter pub get
flutter run
```

Se houver mais de um aparelho aberto, o Flutter pergunta em qual rodar. A primeira compilação para Android baixa o Gradle e as dependências e leva alguns minutos; as próximas levam segundos. Avisos `WARNING: A restricted method in java.lang.System` durante a compilação vêm do Gradle com Java recente e podem ser ignorados.

O app encontra as agências sozinho: `127.0.0.1` no simulador do iOS e `10.0.2.2` no emulador Android. O projeto foi validado nesses dois ambientes. Por padrão, ele usa as portas da execução sem Docker; **com as agências no Docker Compose**, informe a porta base na execução:

```bash
flutter run --dart-define=API_BASE_PORT=4000
```

Desde o Sprint 4, uma transferência entre agências passa pelo 2PC e pode responder `422`, quando alguma agência vota NAO, ou `503`, quando a líder está fora do ar. O app e o frontend mostram a mensagem de erro devolvida pela API nos dois casos.

O primeiro acesso é igual ao do web: entre como `admin` / `admin1234`, cadastre um correntista e abra uma conta para ele, tudo pelas ações rápidas da home.

**Para testar o modo offline-first**, o app precisa perder o contato com a agência da conta:

- **No emulador Android**, ative o **modo avião** no painel rápido.
- **No simulador do iOS**, que não tem modo avião e acessa as agências por `localhost`, desligar o Wi-Fi não tem efeito. Pare a agência da conta com `Ctrl+C`; o roteiro fala justamente em "sem conexão com a agência responsável".

Os testes automatizados do app rodam com `flutter test`, e a análise estática com `flutter analyze`.

### 🕒 Linha do tempo unificada

Depois de gerar alguns eventos, é possível ver a linha do tempo das três agências juntas, com os pares concorrentes identificados pelo relógio vetorial:

```bash
# macOS e Linux
cd iceibank/agencia
./.venv/bin/python mesclar_logs.py
```

```powershell
# Windows (PowerShell)
cd iceibank\agencia
.\.venv\Scripts\python mesclar_logs.py
```

Para ver só a parte da eleição de líder, o script `historico_lideranca.py` filtra dos mesmos logs os eventos do algoritmo de Bully e termina com a linha do tempo de líderes, mostrando a partir de que momento cada agência assumiu a liderança:

```bash
# macOS e Linux
cd iceibank/agencia
./.venv/bin/python historico_lideranca.py
```

```powershell
# Windows (PowerShell)
cd iceibank\agencia
.\.venv\Scripts\python historico_lideranca.py
```

### 🔍 Estado das transações 2PC

O script `transacoes.py` mostra, para cada agência, as transações que ela conhece e em que estado estão. Na agência líder aparecem as coordenações, com a decisão e a situação do comprovante; nas outras, as participações, com o tipo da operação e o estado.

```bash
# macOS e Linux, com as agências no Docker
cd iceibank/agencia
PORTA_BASE=4000 ./.venv/bin/python transacoes.py
```

```powershell
# Windows (PowerShell), com as agências no Docker
cd iceibank\agencia
$env:PORTA_BASE=4000; .\.venv\Scripts\python transacoes.py
```

```
=== Agência 0 (http://localhost:4000) ===
  [participante] 8593f7e4  DEBITO conta 0 valor 100  estado=COMMITADO

=== Agência 2 (http://localhost:4002) ===
  [coordenador] 8593f7e4  estado=CONCLUIDA  decisao=COMMIT  comprovante=PUBLICADO
```

Sem Docker, rode o mesmo comando sem o `PORTA_BASE`. O token interno é lido do `agencia/.env`.

### 🧪 Testes de falha

Para ver a recuperação do 2PC funcionando, é possível derrubar uma agência em um ponto exato do protocolo. A variável `FALHA_2PC_<id>`, lida pelo compose, ativa um destes pontos na agência `<id>`:

| Ponto                           | Onde a agência cai                               |
| ------------------------------- | ------------------------------------------------ |
| `participante-apos-votar`       | Depois de gravar o voto SIM, antes de responder  |
| `participante-antes-de-aplicar` | Ao receber a decisão, antes de aplicá-la         |
| `coordenador-antes-de-decidir`  | Depois da fase 1, antes de gravar a decisão      |
| `coordenador-apos-decidir`      | Depois de gravar a decisão, antes de comunicá-la |

```bash
# macOS e Linux: derrubar a líder antes de decidir
export FALHA_2PC_2=coordenador-antes-de-decidir
docker compose up -d agencia-2
```

Cada ponto dispara uma única vez, porque grava um arquivo marcador no volume da agência. Para repetir o cenário, apague o marcador com `docker compose exec agencia-2 sh -c 'rm -f /dados/falha-*'`. Ao terminar, limpe a variável (`unset FALHA_2PC_2`) e rode `docker compose up -d` de novo. Os cinco cenários do roteiro, com os logs e a verificação do invariante, estão documentados na Parte D do Sprint 4 no [`RESPOSTAS.md`](RESPOSTAS.md).

### 🧯 Problemas comuns

| Sintoma                                                             | Causa provável                                               | Solução                                                                                       |
| ------------------------------------------------------------------- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| `no configuration file provided: not found` no `docker compose`     | O comando foi rodado fora da raiz do repositório             | Entre na pasta `iceibank`, onde fica o `docker-compose.yml`                                   |
| `defina TOKEN_INTERNO no arquivo .env` ao subir o compose           | O `.env` da raiz não foi criado                              | Copie o `.env.example` da raiz para `.env`                                                    |
| A agência não sobe e reclama de `JWT_SECRET_KEY` ou `TOKEN_INTERNO` | O `agencia/.env` não foi criado ou está incompleto           | Copie o `agencia/.env.example` para `agencia/.env`                                            |
| Rotas internas respondem `401` entre as agências                    | O `TOKEN_INTERNO` difere entre as agências ou os dois `.env` | Use o mesmo valor no `.env` da raiz e no `agencia/.env`                                       |
| Transferência responde `503`                                        | Não há líder eleita, ou a líder está fora do ar              | Aguarde a eleição (`GET /bully/lider`) e tente de novo                                        |
| O frontend ou o app não falam com as agências no Docker             | Os clientes usam por padrão as portas 4035 a 4037            | Aponte o `frontend/.env` para 4000 a 4002 e rode o app com `--dart-define=API_BASE_PORT=4000` |
| O `init.sh` para com `already exists`                               | O LocalStack foi reiniciado, mas não recriado                | Recrie com `docker compose --profile nuvem up -d --force-recreate localstack`                 |
| O comprovante não aparece na API                                    | A Lambda ainda está preparando o ambiente, ou a nuvem caiu   | Aguarde alguns segundos; com o outbox, o comprovante é publicado quando a nuvem volta         |
| `Address already in use` ao subir uma agência                       | A porta já está ocupada por uma execução anterior            | Encerre o processo antigo, ou pare os containers antes de rodar sem Docker                    |
| Todas as telas mostram "não foi possível falar com a agência"       | Alguma agência não está rodando                              | Confira `docker compose ps`, ou os três terminais na execução sem Docker                      |
| "Já existe um usuário com esse nome" após reiniciar                 | Os usuários são salvos em arquivo, e não somem               | Use outro nome, ou comece do zero com `docker compose down -v`                                |
| A sincronização offline sempre volta como conflito                  | Algo mudou na agência depois da última leitura               | Puxe a home para atualizar antes de ficar offline; qualquer evento na agência conta           |
| A primeira compilação Android parece travada                        | O Gradle está baixando as dependências                       | Aguarde alguns minutos; se passar de 15, rode `flutter run -v` para ver a etapa               |

---

## 🔌 Endpoints da API

As rotas públicas da API, exceto o login e a consulta da líder, exigem o cabeçalho `Authorization: Bearer <token>`. As rotas internas, usadas só entre as agências pelo Bully e pelo 2PC, exigem o cabeçalho `x-token-interno` com o segredo compartilhado e recusam qualquer outra chamada com `401`.

| Método | Rota                        | Proteção         | Descrição                                                            |
| :----: | --------------------------- | ---------------- | -------------------------------------------------------------------- |
| `POST` | `/auth/login`               | pública          | Autentica e devolve o token JWT                                      |
| `POST` | `/usuarios`                 | gerente          | Cadastra um novo correntista                                         |
| `POST` | `/contas`                   | gerente          | Abre uma conta na agência responsável pelo número                    |
| `GET`  | `/contas/<id>`              | dono ou gerente  | Consulta saldo, reservado e disponível, com o vetor atual            |
| `POST` | `/contas/<id>/depositar`    | dono ou gerente  | Credita um valor                                                     |
| `POST` | `/contas/<id>/sacar`        | dono ou gerente  | Debita um valor, limitado ao saldo disponível                        |
| `POST` | `/contas/<id>/sincronizar`  | dono ou gerente  | Aplica uma operação feita offline, se o vetor não mudou              |
| `POST` | `/transferencias`           | dono ou gerente  | Transfere pelo 2PC: `200` no COMMIT, `422` no ABORT, `503` sem líder |
| `GET`  | `/extrato`                  | autenticado      | ⭐ Extrato consolidado das três agências                             |
| `GET`  | `/interno/contas/<usuario>` | token de serviço | Rota interna: contas de um usuário nesta agência                     |
| `GET`  | `/bully/lider`              | pública          | Informa qual agência esta agência reconhece como líder               |
| `POST` | `/bully/eleicao`            | token interno    | Recebe uma mensagem de eleição de uma agência de id menor            |
| `POST` | `/bully/coordenador`        | token interno    | Recebe o anúncio da nova líder                                       |
| `POST` | `/2pc/coordenar`            | token interno    | Pedido de transferência encaminhado à líder, que coordena o 2PC      |
| `POST` | `/2pc/preparar`             | token interno    | Fase 1: o participante reserva, grava a promessa e vota              |
| `POST` | `/2pc/decidir`              | token interno    | Fase 2: o participante aplica o COMMIT ou o ABORT                    |
| `GET`  | `/2pc/status/<txId>`        | token interno    | Decisão de uma transação, consultada por participantes em dúvida     |
| `GET`  | `/2pc/transacoes`           | token interno    | Coordenações e participações conhecidas pela agência                 |

A nuvem local expõe uma rota própria, pelo API Gateway do LocalStack:

| Método | Rota                                                                          | Descrição                                             |
| :----: | ----------------------------------------------------------------------------- | ----------------------------------------------------- |
| `GET`  | `http://localhost:4566/restapis/<id>/prod/_user_request_/comprovantes/<txId>` | Comprovante da transferência, ou `404` se não existir |

No Sprint 2, o crédito entre agências trafegava pelo RabbitMQ, na exchange `topic` `iceibank.eventos`, com as routing keys `agencia.<id>.creditar` e `agencia.<id>.confirmacao`. Desde o Sprint 4, esse fluxo foi substituído pelas rotas do 2PC.

---

## 📂 Estrutura de Pastas

```
iceibank/
├── agencia/                          # ✅ Entrega: backend em Python com Flask
│   ├── src/
│   │   ├── app.py                    # Cria a aplicação, recupera o 2PC e sobe a agência
│   │   ├── config.py                 # Partição, portas, URLs, pastas de dados e tokens
│   │   ├── routes.py                 # Rotas e a proteção exigida por cada uma
│   │   ├── controllers/              # Regras de negócio por recurso
│   │   │   ├── auth_controller.py
│   │   │   ├── bully_controller.py   # Rotas de eleição e consulta da líder
│   │   │   ├── contas_controller.py  # Contas com saldo, reservado e disponível
│   │   │   ├── protocolo_controller.py # Rotas internas do 2PC
│   │   │   ├── transferencias_controller.py # Encaminha à líder, que coordena o 2PC
│   │   │   ├── usuarios_controller.py
│   │   │   └── extrato_controller.py # ⭐ Funcionalidade adicional do Sprint 1
│   │   ├── services/
│   │   │   ├── armazenamento.py      # Estado durável com escrita atômica
│   │   │   ├── participante.py       # 2PC: reserva, voto durável, idempotência e dúvida
│   │   │   ├── coordenador.py        # 2PC: decisão durável, reentrega e aborto presumido
│   │   │   ├── outbox.py             # ⭐ Funcionalidade adicional do Sprint 4
│   │   │   ├── eventos_nuvem.py      # Publicação das decisões no SNS
│   │   │   ├── cliente_interno.py    # Cliente HTTP com o token interno
│   │   │   ├── falhas.py             # Injeção de falhas nos pontos do 2PC
│   │   │   ├── saldo.py              # Saldo disponível = saldo - reservado
│   │   │   ├── relogio_vetorial.py   # As três regras do relógio vetorial
│   │   │   ├── comparar_vetores.py   # Relação causal entre dois vetores
│   │   │   ├── registro_eventos.py   # Log de eventos em JSON Lines
│   │   │   ├── bully_service.py      # Algoritmo de Bully: eleição, coordenador e heartbeat
│   │   │   ├── auth_service.py       # Emissão e validação dos tokens
│   │   │   ├── mensageria.py         # RabbitMQ do Sprint 2 (não usado desde o Sprint 4)
│   │   │   └── repositorio_usuarios.py
│   │   └── middlewares/
│   │       ├── auth_middleware.py    # requer_autenticacao, requer_admin, requer_servico
│   │       └── autenticacao_interna.py # requer_token_interno
│   ├── data/                         # Estado, logs e usuários fora do Docker (não versionados)
│   ├── Dockerfile                    # Imagem python:3.12-slim de uma agência
│   ├── .dockerignore
│   ├── .env.example                  # JWT_SECRET_KEY e TOKEN_INTERNO
│   ├── transacoes.py                 # Estado das transações 2PC nas 3 agências
│   ├── mesclar_logs.py               # Linha do tempo causal das 3 agências
│   ├── historico_lideranca.py        # Histórico de eleições e de líderes das 3 agências
│   └── requirements.txt
│
├── serverless/
│   ├── gerar-comprovante/index.mjs   # Lambda (Node.js): comprovante no S3 e no DynamoDB
│   ├── consultar-comprovante/index.py # Lambda (Python): consulta do comprovante pela API
│   └── build/                        # Pacotes .zip das funções (não versionados)
├── localstack/
│   └── init.sh                       # Cria SNS, SQS, S3, DynamoDB, Lambdas e API Gateway
├── docker-compose.yml                # 3 agências, volumes e o LocalStack no perfil nuvem
├── .env.example                      # TOKEN_INTERNO, LOCALSTACK_AUTH_TOKEN e SNS_TOPIC_ARN
│
├── frontend/                         # ✅ Entrega: interface web em Vue
│   ├── src/
│   │   ├── app/                      # Inicialização, rotas, guards e SEO
│   │   ├── modules/                  # landing, auth, home, accounts, transfers, brand, schemas
│   │   ├── shared/                   # Componentes, stores, serviços e layout
│   │   └── style.css                 # Design system com tokens de cor
│   ├── public/                       # Favicon, ícones, imagem de compartilhamento e manifesto
│   ├── vite-plugins/seo.ts           # Gera o HTML de cada rota, robots.txt e sitemap.xml
│   ├── .env.example                  # URLs das agências e SITE_URL
│   └── package.json
│
├── app_mobile/                       # ✅ Entrega: app em Flutter (Sprint 3)
│   ├── lib/
│   │   ├── config/                   # Endereços das agências e montagem das dependências
│   │   ├── data/
│   │   │   ├── services/             # ApiClient, sessão segura e banco SQLite
│   │   │   └── repositories/         # Contas, sessão, liderança, sincronização, tema...
│   │   ├── domain/models/            # Conta, extrato, operação pendente, liderança
│   │   ├── ui/                       # Telas por funcionalidade, cada uma com view models
│   │   └── utils/                    # Moeda, horários e formatadores
│   ├── test/                         # Testes de repositórios, modelos e view models
│   ├── android/ e ios/               # Projetos nativos, ícones e liberação da rede local
│   └── pubspec.yaml
│
├── agencia-express/                  # 📖 Referência em Node.js do roteiro, até o Sprint 4 (não entregue)
├── evidencias/
│   ├── sprint1/                      # Prints dos testes do Sprint 1
│   ├── sprint2/                      # Prints dos testes do Sprint 2
│   ├── sprint3/                      # Prints dos testes do Sprint 3
│   └── sprint4/                      # Prints dos testes do Sprint 4
├── presentations/                    # Slides e vídeos das apresentações (sprint-2-and-3/ e sprint-4/)
├── enunciado/                        # Roteiros das sprints 1 a 4
├── RESPOSTAS.md                      # Respostas conceituais e decisões de design
└── README.md
```

---

## 🖼️ Evidências

Todos os testes foram executados e registrados em [`evidencias/sprint1/`](evidencias/sprint1/), [`evidencias/sprint2/`](evidencias/sprint2/), [`evidencias/sprint3/`](evidencias/sprint3/) e [`evidencias/sprint4/`](evidencias/sprint4/). Nos prints de terminal, a data aparece no próprio terminal ou na barra de menus do macOS. Os roteiros pedem o `Get-Date` do PowerShell, mas o projeto foi executado no macOS, onde a data vem do `date` e da barra de menus. Nos prints do app, aparece o relógio do aparelho, e quando o comportamento depende do backend, o terminal da agência fica ao lado, com o horário de cada requisição. As evidências marcadas com ➕ não foram pedidas pelo roteiro e complementam as obrigatórias.

### Sprint 1

**Backend e conceitos distribuídos**

Os prints do Sprint 1 registram o comportamento da época, com relógio de Lamport e chamada HTTP direta entre agências. O Sprint 2 substituiu os dois, como mostram as evidências da tabela seguinte.

| Evidência                                                                                 | O que demonstra                                               |
| ----------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| [`transferencia-local.png`](evidencias/sprint1/transferencia-local.png)                   | Transferência dentro da mesma agência                         |
| [`transferencia-entre-agencias.png`](evidencias/sprint1/transferencia-entre-agencias.png) | Transferência entre agências, com o crédito remoto            |
| [`falha-conhecida.png`](evidencias/sprint1/falha-conhecida.png)                           | Sprint 1: destino fora do ar, HTTP 502 e débito não revertido |
| [`linha-do-tempo.png`](evidencias/sprint1/linha-do-tempo.png)                             | Eventos das 3 agências ordenados por relógio de Lamport       |

**Autenticação (Parte F)**

| Evidência                                                               | O que demonstra                            |
| ----------------------------------------------------------------------- | ------------------------------------------ |
| [`auth-sem-token.png`](evidencias/sprint1/auth-sem-token.png)           | Requisição sem token recusada com HTTP 401 |
| [`auth-com-token.png`](evidencias/sprint1/auth-com-token.png)           | Operação concluída com token válido        |
| [`auth-token-expirado.png`](evidencias/sprint1/auth-token-expirado.png) | Token expirado recusado com HTTP 401       |

**Frontend (Parte G)**

| Evidência                                                                                 | O que demonstra                                          |
| ----------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| [`frontend-login.png`](evidencias/sprint1/frontend-login.png)                             | Tela de login                                            |
| [`frontend-login-invalido.png`](evidencias/sprint1/frontend-login-invalido.png)           | Credenciais inválidas tratadas na interface              |
| [`frontend-cadastro.png`](evidencias/sprint1/frontend-cadastro.png)                       | Gerente cadastrando um correntista                       |
| [`frontend-abrir-conta.png`](evidencias/sprint1/frontend-abrir-conta.png)                 | Abertura de conta, com a agência responsável indicada    |
| [`frontend-saldo.png`](evidencias/sprint1/frontend-saldo.png)                             | Consulta de saldo na tela inicial                        |
| [`frontend-deposito.png`](evidencias/sprint1/frontend-deposito.png)                       | Depósito via formulário                                  |
| [`frontend-saque.png`](evidencias/sprint1/frontend-saque.png)                             | Saque via formulário                                     |
| [`frontend-transferencia-local.png`](evidencias/sprint1/frontend-transferencia-local.png) | Transferência na mesma agência pela interface            |
| [`frontend-transferencia.png`](evidencias/sprint1/frontend-transferencia.png)             | Transferência entre agências pela interface              |
| [`frontend-erro.png`](evidencias/sprint1/frontend-erro.png)                               | Saldo insuficiente exibido para a pessoa usuária         |
| [`frontend-erro-entre-agencias.png`](evidencias/sprint1/frontend-erro-entre-agencias.png) | Falha de transferência entre agências na interface       |
| [`frontend-sessao-expirada.png`](evidencias/sprint1/frontend-sessao-expirada.png)         | Token expirado encerrando a sessão e devolvendo ao login |

**Funcionalidade adicional do Sprint 1**

| Evidência                                                                         | O que demonstra                                                                                            |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| [`funcionalidade-adicional.png`](evidencias/sprint1/funcionalidade-adicional.png) | Cada agência conhece só a sua partição, e uma única chamada ao `/extrato` reúne as três com o saldo somado |

### Sprint 2

**Mensageria e relógio vetorial**

| Evidência                                                                         | O que demonstra                                                               |
| --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| [`transferencia-assincrona.png`](evidencias/sprint2/transferencia-assincrona.png) | Transferência entre agências concluída pela fila do RabbitMQ                  |
| [`resiliencia-fila.png`](evidencias/sprint2/resiliencia-fila.png)                 | Destino fora do ar: mensagem retida na fila e entregue quando a agência volta |
| [`linha-do-tempo-causal.png`](evidencias/sprint2/linha-do-tempo-causal.png)       | Pares de eventos concorrentes identificados pelo relógio vetorial             |
| [`funcionalidade-adicional.png`](evidencias/sprint2/funcionalidade-adicional.png) | Confirmação de entrega: crédito confirmado e, na falha, estorno automático    |

### Sprint 3

**Partes A, B e C: eleição de líder pelo algoritmo de Bully**

| Evidência                                                               | O que demonstra                                                                             |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| [`eleicao-inicial.png`](evidencias/sprint3/eleicao-inicial.png)         | As 3 agências sobem e convergem para a mesma líder, a Agência 2                             |
| [`failover.png`](evidencias/sprint3/failover.png)                       | A líder é derrubada, o heartbeat detecta a queda e as 2 restantes elegem a Agência 1        |
| [`failover-retorno.png`](evidencias/sprint3/failover-retorno.png)       | ➕ A Agência 2 volta ao ar e retoma a liderança                                             |
| [`historico-lideranca.png`](evidencias/sprint3/historico-lideranca.png) | Saída do `historico_lideranca.py`: líder inicial, queda e nova líder reconstruídas dos logs |

O roteiro pede print apenas da queda da líder, mas o passo 6 da tarefa da Parte B também manda subir de novo a agência derrubada e observar o que acontece. Esse retorno ganhou um print próprio porque mostra o outro lado do failover, que o primeiro print não cobre: a recuperação também é automática. Ao voltar, a Agência 2 inicia a própria eleição, não encontra ninguém de id maior, se declara líder e anuncia o resultado. As agências 0 e 1 aceitam o anúncio e passam a reconhecê-la, mesmo com a Agência 1 liderando normalmente até ali. É exatamente o comportamento de "valentão" que dá nome ao algoritmo, e o mesmo print mostra o seu custo: uma troca de liderança que ninguém pediu, tema da Pergunta 2 da Parte B. Os vetores também deixam uma marca da reinicialização. A Agência 2 volta com o relógio zerado, em `[0, 0, 1]`, porque o vetor fica em memória, e só volta a incorporar o que as outras agências já sabiam quando recebe delas uma mensagem que carrega vetor, como uma eleição ou um crédito remoto. As respostas ao anúncio de coordenador e as consultas do heartbeat não levam vetor.

**Parte D: app Flutter com painel de liderança**

| Evidência                                                                 | O que demonstra                                                                                      |
| ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [`app-lider-atual.png`](evidencias/sprint3/app-lider-atual.png)           | Com as 3 agências no ar, o painel mostra a Agência 2 como líder                                      |
| [`app-failover.png`](evidencias/sprint3/app-failover.png)                 | Antes e depois: a líder cai e o painel passa sozinho para a Agência 1, às 00:01:26, sem nenhum toque |
| [`app-failover-retorno.png`](evidencias/sprint3/app-failover-retorno.png) | ➕ A Agência 2 volta, e o painel registra sozinho a troca da Agência 1 para a 2                      |
| [`app-sem-agencias.png`](evidencias/sprint3/app-sem-agencias.png)         | ➕ As 3 agências fora do ar: o painel mostra "sem sinal", a última líder conhecida e segue tentando  |

O `app-failover.png` reúne as duas capturas, antes e depois, numa imagem só, como o roteiro permite. A troca de 2 para 1 aconteceu às 00:01:24 nos logs das agências e apareceu no app às 00:01:26, dentro do ciclo de 3 segundos de consulta.

**Parte E: sincronização offline-first no backend**

| Evidência                                                                     | O que demonstra                                                                                     |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| [`conflito-sincronizacao.png`](evidencias/sprint3/conflito-sincronizacao.png) | Sincronização com o vetor antigo recusada com `409`, devolvendo o vetor atual e o estado da conta   |
| [`sincronizacao-aplicada.png`](evidencias/sprint3/sincronizacao-aplicada.png) | ➕ Passo 5 da tarefa: a mesma operação, com o `vetorAtual` devolvido no `409`, aplicada com sucesso |
| [`conflito-outra-conta.png`](evidencias/sprint3/conflito-outra-conta.png)     | ➕ `409` causado por uma operação em outra conta da mesma agência                                   |

O roteiro pede print só do conflito, mas o passo 5 da tarefa manda sincronizar de novo com o vetor atualizado, e esse sucesso ganhou um print próprio. O `conflito-outra-conta.png` documenta a simplificação discutida na Pergunta 2 da Parte E: a conta 300 continuava com o mesmo saldo, mas a criação da conta 303 avançou o vetor da agência, e a sincronização foi recusada mesmo assim.

**Parte F: app Flutter no modo offline-first**

| Evidência                                                           | O que demonstra                                                                                                 |
| ------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| [`app-offline.png`](evidencias/sprint3/app-offline.png)             | Em modo avião, o depósito fica guardado como pendente, sem erro, e o saldo aparece como provisório              |
| [`app-sincronizacao.png`](evidencias/sprint3/app-sincronizacao.png) | Antes e depois: ao reconectar, o app envia a operação sozinho, e o terminal da agência registra a sincronização |
| [`app-conflito.png`](evidencias/sprint3/app-conflito.png)           | Tarefa 5: o `409` tratado de forma visível, com o saldo real, a operação "não aplicada" e o pedido de decisão   |

A Parte F foi evidenciada no **emulador Android**, porque o roteiro pede o modo avião, que o simulador do iOS não tem. O `app-sincronizacao.png` também reúne antes e depois numa imagem só. O roteiro não dá nome ao print do conflito, então ele foi salvo como `app-conflito.png`. Para provocar o conflito, um depósito de R$ 20 ficou guardado no app em modo avião enquanto um depósito de R$ 30 era feito na mesma conta por `curl`. Ao reconectar, a agência recusou a sincronização com `409`, e o app trocou o saldo provisório de R$ 170 pelo real, de R$ 180, sem aplicar nada sozinho.

**⭐ Funcionalidade adicional do Sprint 3**

| Evidência                                                                         | O que demonstra                                                                                                     |
| --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| [`funcionalidade-adicional.png`](evidencias/sprint3/funcionalidade-adicional.png) | Indicador de agências ativas: cada agência com o tempo de resposta e a líder que reconhece, antes e depois da queda |

As duas metades foram extraídas da gravação da tela. Às 00:31:07, as 3 agências respondiam em 3 ms e todas reconheciam a Agência 2. Às 00:31:13, a Agência 2 aparecia fora do ar e as outras duas já reconheciam a Agência 1. O indicador também sabe mostrar uma líder que parou de responder antes de ser substituída, mas esse estado não chegou a aparecer na gravação: a agência derrubada recusou a conexão na hora, e a nova líder foi eleita dentro de um único ciclo de consulta do app. Ele aparece quando a detecção demora mais, por exemplo com uma líder travada em vez de desligada, e está coberto pelos testes automatizados do app.

### Sprint 4

O roteiro do Sprint 4 exige **13 prints** (seção 4.2), além do print da funcionalidade adicional. Todos estão na pasta, marcados como **Obrigatório** nas tabelas abaixo. Os prints marcados com ➕ **Opcional** não foram pedidos: cada um registra um passo que o roteiro manda executar, mas não manda fotografar, ou um comportamento que os obrigatórios não cobrem. O motivo de cada um está logo abaixo de cada tabela.

Todos os prints foram capturados no macOS, com as agências no Docker Compose, nas portas 4000 a 4002. A maioria mostra dois terminais lado a lado: os logs das agências à esquerda, filtrados pelos eventos do protocolo, e os comandos à direita, com o `date` no topo, já que o `Get-Date` do roteiro é do PowerShell. Antes de cada bateria de evidências, foi feito o preparo descrito em [Como as evidências foram geradas](#como-as-evidências-do-sprint-4-foram-geradas): login com o token JWT, definição das funções auxiliares e, nos testes da nuvem, recriação dos recursos do LocalStack.

**Parte A: persistência, containers e rotas internas**

| Evidência                                                               | Tipo        | O que demonstra                                                      |
| ----------------------------------------------------------------------- | ----------- | -------------------------------------------------------------------- |
| [`compose-up.png`](evidencias/sprint4/compose-up.png)                   | Obrigatório | `docker compose ps` com as 3 agências no ar                          |
| [`persistencia-volume.png`](evidencias/sprint4/persistencia-volume.png) | Obrigatório | Uma agência reiniciada com `docker compose restart` mantendo o saldo |
| [`token-interno-401.png`](evidencias/sprint4/token-interno-401.png)     | Obrigatório | Uma rota interna recusando a chamada sem o token, com `401`          |

**Parte B: o participante do 2PC**

| Evidência                                                                                       | Tipo        | O que demonstra                                                 |
| ----------------------------------------------------------------------------------------------- | ----------- | --------------------------------------------------------------- |
| [`participante-voto-reserva.png`](evidencias/sprint4/participante-voto-reserva.png)             | ➕ Opcional | O voto SIM reserva o valor: `reservado` sobe e `disponivel` cai |
| [`participante-commit-idempotente.png`](evidencias/sprint4/participante-commit-idempotente.png) | ➕ Opcional | O mesmo COMMIT enviado duas vezes debita uma única vez          |
| [`participante-abort.png`](evidencias/sprint4/participante-abort.png)                           | ➕ Opcional | O ABORT libera a reserva, e o saldo nunca muda                  |

O roteiro não pede prints da Parte B, mas a tarefa 6.5 manda testar o participante isolado, chamando as rotas internas à mão, antes de existir o coordenador. Esses três prints registram esse teste e servem de base às respostas da Parte B: a reserva antes do voto (Questão 4), a idempotência (Questão 2) e a espera do participante em dúvida, visível nos logs do `participante-abort.png` (Questão 3).

**Parte C: o coordenador e a transferência pelo 2PC**

| Evidência                                                                               | Tipo        | O que demonstra                                                           |
| --------------------------------------------------------------------------------------- | ----------- | ------------------------------------------------------------------------- |
| [`2pc-commit.png`](evidencias/sprint4/2pc-commit.png)                                   | Obrigatório | Transferência entre agências concluída, com as duas fases nos logs        |
| [`2pc-abort.png`](evidencias/sprint4/2pc-abort.png)                                     | Obrigatório | Transferência abortada por saldo insuficiente, sem nenhum efeito residual |
| [`2pc-abort-conta-inexistente.png`](evidencias/sprint4/2pc-abort-conta-inexistente.png) | ➕ Opcional | Destino inexistente: a reserva do débito é liberada, sem dinheiro sumindo |

A tarefa 7.3 manda transferir para a conta 99 e comparar com o Sprint 2, em que esse era justamente o caso em que o dinheiro sumia. O print registra essa comparação: a conta 99 pertence à Agência 0, que recebeu o débito e o crédito da mesma transação, votou SIM em um e NAO no outro, e liberou a reserva no ABORT.

**Parte D: testes de falha**

| Evidência                                                                                     | Tipo        | O que demonstra                                                                             |
| --------------------------------------------------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------------- |
| [`falha-timeout.png`](evidencias/sprint4/falha-timeout.png)                                   | ➕ Opcional | Cenário 1: participante fora do ar, ABORT por timeout e reentrega até ele voltar            |
| [`falha-participante.png`](evidencias/sprint4/falha-participante.png)                         | Obrigatório | Cenário 2: participante cai depois de votar e resolve a dúvida consultando a líder          |
| [`falha-coordenador.png`](evidencias/sprint4/falha-coordenador.png)                           | Obrigatório | Cenário 3: líder cai antes de decidir e aplica o aborto presumido ao voltar                 |
| [`falha-coordenador-apos-decidir.png`](evidencias/sprint4/falha-coordenador-apos-decidir.png) | ➕ Opcional | Cenário 4: o cliente recebe `503`, mas a transferência se completa                          |
| [`bloqueio.png`](evidencias/sprint4/bloqueio.png)                                             | Obrigatório | Cenário 5: líder fora do ar, participantes bloqueados e o saque do valor reservado recusado |

A tarefa 8.6 manda executar e documentar **os 5 cenários**, mas só três têm print exigido. Os cenários 1 e 4 ganharam prints próprios para que todos os registros da Parte D no `RESPOSTAS.md` tenham evidência. O cenário 4 é também a base da Pergunta 3 da Parte D, sobre o cliente que recebe um erro para uma transferência que aconteceu.

**Parte E: observabilidade**

| Evidência                                                                               | Tipo        | O que demonstra                                                               |
| --------------------------------------------------------------------------------------- | ----------- | ----------------------------------------------------------------------------- |
| [`transacoes-js.png`](evidencias/sprint4/transacoes-js.png)                             | Obrigatório | Saída do `transacoes.py` durante o bloqueio: participantes em `PREPARADO`     |
| [`transacoes-js-commit.png`](evidencias/sprint4/transacoes-js-commit.png)               | ➕ Opcional | Depois de um COMMIT: a líder como coordenadora e as outras como participantes |
| [`transacoes-js-apos-bloqueio.png`](evidencias/sprint4/transacoes-js-apos-bloqueio.png) | ➕ Opcional | Depois do bloqueio: a mesma transação abortada pelo aborto presumido          |

A tarefa 9.2 faz duas perguntas, uma sobre o estado depois de uma transferência bem-sucedida e outra sobre o estado durante o bloqueio, mas pede um único print. O obrigatório cobre o bloqueio; os dois opcionais cobrem a primeira pergunta e o desfecho do bloqueio. O roteiro dá ao print o nome `transacoes-js.png`, e o nome foi mantido, embora o script do backend Flask seja o `transacoes.py`.

**Parte F: nuvem local com LocalStack**

| Evidência                                                                   | Tipo        | O que demonstra                                                                       |
| --------------------------------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------- |
| [`localstack-saude.png`](evidencias/sprint4/localstack-saude.png)           | Obrigatório | O LocalStack no ar, com os serviços usados em `running`                               |
| [`comprovante-s3-dynamo.png`](evidencias/sprint4/comprovante-s3-dynamo.png) | Obrigatório | Comprovantes de um COMMIT e de um ABORT no S3 e no DynamoDB, gerados pela Lambda      |
| [`api-comprovante.png`](evidencias/sprint4/api-comprovante.png)             | Obrigatório | Consulta pela API: `200` para os dois comprovantes e `404` para um `txId` inexistente |
| [`nuvem-fora-do-ar.png`](evidencias/sprint4/nuvem-fora-do-ar.png)           | Obrigatório | Transferência concluída com o LocalStack parado e `NUVEM_PUBLICACAO_FALHOU` no log    |
| [`regressao-cenario-2.png`](evidencias/sprint4/regressao-cenario-2.png)     | ➕ Opcional | Cenário 2 da Parte D repetido com o SNS ativo, sem regressão                          |
| [`regressao-cenario-3.png`](evidencias/sprint4/regressao-cenario-3.png)     | ➕ Opcional | Cenário 3 da Parte D repetido com o SNS ativo, sem regressão                          |

A tarefa 10.6 manda repetir os cenários 2 e 3 da Parte D com o SNS ativo e confirmar que nada regrediu, sem pedir print. Os dois registram essa confirmação. O `nuvem-fora-do-ar.png` e o `regressao-cenario-3.png` foram capturados antes do outbox e mostram as duas perdas de comprovante daquela versão: o `404` depois de a nuvem voltar e o aborto presumido sem `NUVEM_EVENTO_PUBLICADO`. Elas foram corrigidas pela funcionalidade adicional, como mostram os prints seguintes.

**⭐ Funcionalidade adicional do Sprint 4**

| Evidência                                                                                       | Tipo        | O que demonstra                                                                              |
| ----------------------------------------------------------------------------------------------- | ----------- | -------------------------------------------------------------------------------------------- |
| [`outbox-comprovante-recuperado.png`](evidencias/sprint4/outbox-comprovante-recuperado.png)     | Obrigatório | Transferência com a nuvem fora: o comprovante fica `PENDENTE` e é publicado quando ela volta |
| [`outbox-coordenador-apos-decidir.png`](evidencias/sprint4/outbox-coordenador-apos-decidir.png) | Obrigatório | A líder cai entre decidir e publicar, e o outbox publica o comprovante depois do reinício    |
| [`outbox-aborto-presumido.png`](evidencias/sprint4/outbox-aborto-presumido.png)                 | Obrigatório | O aborto presumido passa a gerar comprovante, com resultado `ABORT`                          |

A seção 2.1 exige um print da funcionalidade adicional; foram feitos três, um para cada perda de comprovante que o outbox corrige. O primeiro repete o teste do `nuvem-fora-do-ar.png`, que antes terminava em `404` e agora termina em `200`. O segundo e o terceiro repetem os cenários 4 e 3 da Parte D, que antes não geravam comprovante.

#### Como as evidências do Sprint 4 foram geradas

Para quem quiser reproduzir os testes, estes são os comandos usados, na ordem. Todos partem da raiz do repositório, com o `.env` da raiz e o `agencia/.env` criados (Passo 1). Os comandos para macOS são exatamente os que foram executados; a versão para Windows é a tradução equivalente em PowerShell, escrita a partir deles, e não foi executada.

**1. Subir o ambiente.** As agências, o LocalStack recriado do zero e os recursos da nuvem:

```bash
# macOS e Linux
mkdir -p serverless/build
zip -jq serverless/build/gerar-comprovante.zip serverless/gerar-comprovante/index.mjs
zip -jq serverless/build/consultar-comprovante.zip serverless/consultar-comprovante/index.py
docker compose --profile nuvem up --build -d
docker compose --profile nuvem up -d --force-recreate localstack
until curl -s http://localhost:4000/bully/lider | grep -q '"liderAtual":2'; do sleep 1; done; echo "líder pronta"
until curl -s http://localhost:4566/_localstack/health >/dev/null; do sleep 2; done; echo "localstack pronto"
docker compose exec localstack sh /scripts/init.sh > /dev/null 2>&1; echo "recursos criados"
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path serverless/build | Out-Null
Compress-Archive -Path serverless/gerar-comprovante/index.mjs -DestinationPath serverless/build/gerar-comprovante.zip -Force
Compress-Archive -Path serverless/consultar-comprovante/index.py -DestinationPath serverless/build/consultar-comprovante.zip -Force
docker compose --profile nuvem up --build -d
docker compose --profile nuvem up -d --force-recreate localstack
do { Start-Sleep 1; try { $l = (Invoke-RestMethod http://localhost:4000/bully/lider).liderAtual } catch { $l = $null } } until ($l -eq 2); "líder pronta"
do { Start-Sleep 2; try { Invoke-RestMethod http://localhost:4566/_localstack/health | Out-Null; $ok = $true } catch { $ok = $false } } until ($ok); "localstack pronto"
docker compose exec localstack sh /scripts/init.sh | Out-Null; "recursos criados"
```

**2. Popular o banco** (só numa instalação nova, ou depois de um `docker compose down -v`). O gerente cadastra a correntista `ana` e abre as contas 0, 1 e 2, uma em cada agência:

```bash
# macOS e Linux
J="Content-Type: application/json"
ADM=$(curl -s -X POST http://localhost:4000/auth/login -H "$J" -d '{"usuario":"admin","senha":"admin1234"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s -X POST http://localhost:4000/usuarios -H "Authorization: Bearer $ADM" -H "$J" -d '{"usuario":"ana","senha":"ana12345"}'; echo
curl -s -X POST http://localhost:4000/contas -H "Authorization: Bearer $ADM" -H "$J" -d '{"id":0,"nomeAluno":"Ana","dono":"ana","saldoInicial":1000}'; echo
curl -s -X POST http://localhost:4001/contas -H "Authorization: Bearer $ADM" -H "$J" -d '{"id":1,"nomeAluno":"Ana","dono":"ana","saldoInicial":500}'; echo
curl -s -X POST http://localhost:4002/contas -H "Authorization: Bearer $ADM" -H "$J" -d '{"id":2,"nomeAluno":"Ana","dono":"ana","saldoInicial":300}'; echo
```

```powershell
# Windows (PowerShell)
$adm = (Invoke-RestMethod -Method Post http://localhost:4000/auth/login -ContentType 'application/json' -Body '{"usuario":"admin","senha":"admin1234"}').token
$HA = @{ Authorization = "Bearer $adm" }
Invoke-RestMethod -Method Post http://localhost:4000/usuarios -Headers $HA -ContentType 'application/json' -Body '{"usuario":"ana","senha":"ana12345"}'
Invoke-RestMethod -Method Post http://localhost:4000/contas -Headers $HA -ContentType 'application/json' -Body '{"id":0,"nomeAluno":"Ana","dono":"ana","saldoInicial":1000}'
Invoke-RestMethod -Method Post http://localhost:4001/contas -Headers $HA -ContentType 'application/json' -Body '{"id":1,"nomeAluno":"Ana","dono":"ana","saldoInicial":500}'
Invoke-RestMethod -Method Post http://localhost:4002/contas -Headers $HA -ContentType 'application/json' -Body '{"id":2,"nomeAluno":"Ana","dono":"ana","saldoInicial":300}'
```

**3. Login e funções auxiliares.** Executados no terminal da direita antes de cada bateria de evidências. O token JWT da `ana` vale 1 hora; quando expira, as chamadas respondem `401` e basta repetir as duas primeiras linhas.

| Função         | O que faz                                                                                 |
| -------------- | ----------------------------------------------------------------------------------------- |
| `contas`       | Mostra saldo, reservado e disponível das contas 0, 1 e 2, e a soma dos saldos             |
| `transferir`   | Transfere o valor informado da conta 0 para a conta 1 e mostra a resposta e o HTTP        |
| `txid`         | Extrai o `txId` da resposta de uma transferência                                          |
| `ultimo_tx`    | Busca o `txId` da última transação coordenada pela líder (útil quando a resposta é `503`) |
| `lider`        | Espera até a Agência 2 ser reconhecida como líder                                         |
| `aws`          | Executa o `awslocal` no LocalStack, filtrando o aviso de descontinuação que ele imprime   |
| `api`          | Consulta um comprovante pelo API Gateway                                                  |
| `comprovantes` | Mostra, pelo `transacoes.py`, as coordenações com a situação do comprovante (outbox)      |

```bash
# macOS e Linux (zsh)
TOKEN=$(curl -s -X POST http://localhost:4000/auth/login -H "Content-Type: application/json" -d '{"usuario":"ana","senha":"ana12345"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
A="Authorization: Bearer $TOKEN"
TI=$(grep '^TOKEN_INTERNO=' .env | cut -d= -f2)

contas() { python3 - "$TOKEN" <<'PY'
import sys, json, urllib.request
token = sys.argv[1]
soma = 0
for i in range(3):
    try:
        req = urllib.request.Request(f"http://localhost:400{i}/contas/{i}", headers={"Authorization": f"Bearer {token}"})
        c = json.load(urllib.request.urlopen(req, timeout=3))
        soma += c["saldo"]
        print(f"conta {i}: saldo {c['saldo']} | reservado {c['reservado']} | disponivel {c['disponivel']}")
    except Exception as e:
        print(f"conta {i}: indisponivel ({e})")
print(f"soma dos saldos: {soma}")
PY
}

transferir() { curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:4000/transferencias -H "$A" -H "Content-Type: application/json" -d "{\"idOrigem\":0,\"idDestino\":1,\"valor\":$1}"; }
txid() { python3 -c 'import sys,json;print(json.loads(sys.stdin.readline()).get("txId",""))'; }
ultimo_tx() { curl -s http://localhost:4002/2pc/transacoes -H "x-token-interno: $TI" | python3 -c 'import sys,json;print(json.load(sys.stdin)["coordenacoes"][-1]["txId"])'; }
lider() { until curl -s http://localhost:4000/bully/lider | grep -q '"liderAtual":2'; do sleep 1; done; echo "líder 2 pronta"; }
aws() { docker compose exec -T localstack awslocal "$@" 2>&1 | grep -vE "^=+$|WARNING: 'awslocal'|no longer receives updates|Get started with|Switch your scripts|docs\.localstack\.cloud|Continuing with 'awslocal'|^[[:space:]]*$"; }
api() { curl -s -w "\nHTTP %{http_code}\n" "http://localhost:4566/restapis/$API_ID/prod/_user_request_/comprovantes/$1"; }
comprovantes() { (cd agencia && PORTA_BASE=4000 .venv/bin/python transacoes.py) | grep "comprovante="; }
API_ID=$(aws apigateway get-rest-apis --query 'items[0].id' --output text | tail -n 1)
```

```powershell
# Windows (PowerShell)
$TOKEN = (Invoke-RestMethod -Method Post http://localhost:4000/auth/login -ContentType 'application/json' -Body '{"usuario":"ana","senha":"ana12345"}').token
$H = @{ Authorization = "Bearer $TOKEN" }
$TI = ((Get-Content .env | Where-Object { $_ -like 'TOKEN_INTERNO=*' }) -replace '^TOKEN_INTERNO=', '').Trim('"')

function contas {
    $soma = 0
    foreach ($i in 0..2) {
        try {
            $c = Invoke-RestMethod "http://localhost:400$i/contas/$i" -Headers $H -TimeoutSec 3
            $soma += $c.saldo
            "conta ${i}: saldo $($c.saldo) | reservado $($c.reservado) | disponivel $($c.disponivel)"
        } catch { "conta ${i}: indisponivel ($($_.Exception.Message))" }
    }
    "soma dos saldos: $soma"
}

function transferir($valor) {
    $corpo = @{ idOrigem = 0; idDestino = 1; valor = $valor } | ConvertTo-Json -Compress
    try {
        $r = Invoke-RestMethod -Method Post http://localhost:4000/transferencias -Headers $H -ContentType 'application/json' -Body $corpo
        $global:TX = $r.txId
        $r | ConvertTo-Json -Compress
        'HTTP 200'
    } catch {
        $corpoErro = $_.ErrorDetails.Message
        try { $global:TX = ($corpoErro | ConvertFrom-Json).txId } catch { $global:TX = $null }
        $corpoErro
        "HTTP $([int]$_.Exception.Response.StatusCode)"
    }
}

function ultimo_tx { (Invoke-RestMethod http://localhost:4002/2pc/transacoes -Headers @{ 'x-token-interno' = $TI }).coordenacoes[-1].txId }
function lider { do { Start-Sleep 1; try { $l = (Invoke-RestMethod http://localhost:4000/bully/lider).liderAtual } catch { $l = $null } } until ($l -eq 2); 'líder 2 pronta' }
function aws { docker compose exec -T localstack awslocal @args 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch "^=+$|WARNING: 'awslocal'|no longer receives updates|Get started with|Switch your scripts|docs\.localstack\.cloud|Continuing with 'awslocal'|^\s*$" } }
function api($txId) {
    try { Invoke-RestMethod "http://localhost:4566/restapis/$API_ID/prod/_user_request_/comprovantes/$txId" | ConvertTo-Json -Compress; 'HTTP 200' }
    catch { $_.ErrorDetails.Message; "HTTP $([int]$_.Exception.Response.StatusCode)" }
}
function comprovantes { Push-Location agencia; $env:PORTA_BASE = 4000; .\.venv\Scripts\python transacoes.py | Select-String 'comprovante='; Pop-Location }
$API_ID = (aws apigateway get-rest-apis --query 'items[0].id' --output text | Select-Object -Last 1).Trim()
```

No PowerShell, a função `transferir` guarda o `txId` da última transferência em `$TX`, que substitui o `TX=$(transferir ... | txid)` do zsh.

**4. Terminal dos logs.** Fica aberto à esquerda durante os testes, mostrando só os eventos do protocolo:

```bash
# macOS e Linux
docker compose logs -f -n 0 agencia-0 agencia-1 agencia-2 | grep -E --line-buffered "2PC_|NUVEM|FALHA"
```

```powershell
# Windows (PowerShell)
docker compose logs -f -n 0 agencia-0 agencia-1 agencia-2 | Select-String '2PC_|NUVEM|FALHA'
```

**5. Comandos de cada evidência** (macOS; no PowerShell, as funções têm os mesmos nomes):

| Evidência                          | Comandos principais                                                                                                                                               |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `compose-up.png`                   | `docker compose ps`                                                                                                                                               |
| `persistencia-volume.png`          | `curl http://localhost:4000/contas/0 -H "Authorization: Bearer $TOKEN"`, `docker compose restart agencia-0`, `sleep 3` e o mesmo `curl` de novo                   |
| `token-interno-401.png`            | `curl http://localhost:4000/2pc/transacoes` sem o cabeçalho (`401`) e com `-H "x-token-interno: $TI"` (`200`)                                                     |
| Parte B (3 prints)                 | `POST /2pc/preparar` e `POST /2pc/decidir` chamados à mão com `-H "x-token-interno: $TI"` e `txId` fixos (`teste-1`, `teste-2`)                                   |
| `2pc-commit.png` e `2pc-abort.png` | `contas`, `transferir 100` ou `transferir 99999`, e `contas` de novo                                                                                              |
| `2pc-abort-conta-inexistente.png`  | Transferência da conta 0 para a conta 99                                                                                                                          |
| Parte D (5 cenários)               | `export FALHA_2PC_<id>=<ponto>`, `docker compose up -d agencia-<id>`, `lider`, `transferir`, `sleep` e `contas`; detalhes em [Testes de falha](#-testes-de-falha) |
| `bloqueio.png`                     | Cenário 3 com `docker update --restart=no iceibank-agencia-2-1`, para a líder não voltar sozinha, e um saque do valor reservado                                   |
| Parte E (3 prints)                 | `transferir` e `PORTA_BASE=4000 .venv/bin/python transacoes.py`, antes, durante e depois do bloqueio                                                              |
| `localstack-saude.png`             | `curl -s http://localhost:4566/_localstack/health`, filtrado pelos serviços usados                                                                                |
| `comprovante-s3-dynamo.png`        | `transferir 100`, `transferir 99999`, `aws s3 ls s3://iceibank-comprovantes/comprovantes/` e `aws dynamodb scan --table-name comprovantes`                        |
| `api-comprovante.png`              | `api <txId do COMMIT>`, `api <txId do ABORT>` e `api nao-existe-123`                                                                                              |
| `nuvem-fora-do-ar.png`             | `docker compose stop localstack`, `transferir 100`, LocalStack recriado, `init.sh` e `api <txId>`                                                                 |
| Prints do outbox                   | Os mesmos testes da nuvem fora do ar e dos cenários 3 e 4, com `comprovantes` e `api` no final                                                                    |

Entre um cenário de falha e outro, a variável `FALHA_2PC_<id>` foi limpa (`unset`), o container foi recriado com `docker compose up -d`, e os marcadores foram apagados com `docker compose exec agencia-<id> sh -c 'rm -f /dados/falha-*'`. A cada recriação do LocalStack, o `init.sh` foi executado de novo e o `API_ID` foi recalculado.

---

## 📖 Referências

- LAMPORT, Leslie. _Time, Clocks, and the Ordering of Events in a Distributed System._ Communications of the ACM, v. 21, n. 7, 1978.
- FIDGE, Colin J. _Timestamps in Message-Passing Systems That Preserve the Partial Ordering._ Proceedings of the 11th Australian Computer Science Conference, 1988.
- MATTERN, Friedemann. _Virtual Time and Global States of Distributed Systems._ Parallel and Distributed Algorithms, North-Holland, 1989.
- GARCIA-MOLINA, Hector. _Elections in a Distributed Computing System._ IEEE Transactions on Computers, v. C-31, n. 1, p. 48-59, 1982.
- GARCIA-MOLINA, Hector; SALEM, Kenneth. _Sagas._ Proceedings of the ACM SIGMOD International Conference on Management of Data, 1987.
- GRAY, Jim. _Notes on Data Base Operating Systems._ Operating Systems: An Advanced Course, Lecture Notes in Computer Science, v. 60, Springer, 1978.
- BERNSTEIN, Philip A.; HADZILACOS, Vassos; GOODMAN, Nathan. _Concurrency Control and Recovery in Database Systems._ Addison-Wesley, 1987.
- RICHARDSON, Chris. _Pattern: Transactional outbox._ microservices.io. Disponível em: <https://microservices.io/patterns/data/transactional-outbox.html>
- Docker. Documentação oficial do Docker Compose. Disponível em: <https://docs.docker.com/compose/>
- LocalStack. Documentação oficial. Disponível em: <https://docs.localstack.cloud/>
- Amazon Web Services. Documentação do AWS Lambda com Amazon SQS. Disponível em: <https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html>
- COULOURIS, George et al. _Distributed Systems: Concepts and Design._ 5th ed. Addison-Wesley, 2011.
- TANENBAUM, A. S.; VAN STEEN, M. _Sistemas Distribuídos: Princípios e Paradigmas._ Tradução da 2ª edição. Pearson, 2007.
- MARTIN, Robert C. _Arquitetura Limpa: o guia do artesão para estrutura e design de software._ Alta Books, 2019.
- JONES, M.; BRADLEY, J.; SAKIMURA, N. _RFC 7519 - JSON Web Token (JWT)._ IETF, 2015. Disponível em: <https://datatracker.ietf.org/doc/html/rfc7519>
- Flask. Documentação oficial. Disponível em: <https://flask.palletsprojects.com/>
- Vue.js. Documentação oficial. Disponível em: <https://vuejs.org/>
- PyJWT. Documentação oficial. Disponível em: <https://pyjwt.readthedocs.io/>
- RabbitMQ. Documentação oficial. Disponível em: <https://www.rabbitmq.com/docs>
- Flutter. Documentação oficial e guia de arquitetura de apps. Disponível em: <https://docs.flutter.dev/app-architecture>
- SQLite. Documentação oficial. Disponível em: <https://www.sqlite.org/docs.html>

---

## 🤖 Uso Responsável de IA

Seguindo a nota de transparência do próprio [`sprint-01.md`](enunciado/sprint-01.md), registro aqui, de forma aberta, como usei ferramentas de inteligência artificial neste trabalho. As ferramentas foram o **Claude Code** (com os modelos **Claude Sonnet 5** e, nos Sprints 3 e 4, **Claude Opus 5.5**) e o **ChatGPT**, no modelo gratuito atualmente disponível (**GPT-5.6 Luna**).

**Onde a IA foi usada.** Diferente de um uso apenas cosmético, ela participou do desenvolvimento em quatro frentes: na implementação da **API em Flask**, na construção do **frontend em Vue** e do **app em Flutter**, e na redação deste `README.md` e do [`RESPOSTAS.md`](RESPOSTAS.md). Nas Sprints 2 e 3, também apoiou a preparação dos slides e do vídeo de demonstração, como detalhado em [Apresentações](#-apresentações). No Sprint 3, ela também montou algumas evidências a partir das minhas próprias capturas: juntou pares de prints de antes e depois numa imagem só e extraiu quadros de uma gravação de tela feita por mim, sem alterar o conteúdo de nenhuma captura.

No Sprint 4, o fluxo de trabalho foi este: eu implementava cada parte do roteiro na referência em `agencia-express/`, e a IA revisava o código, apontava ajustes e portava a mesma lógica para o backend em Flask, mantendo os padrões do projeto. Ela também escreveu a segunda função Lambda (`consultar-comprovante`), a publicação no SNS em Python e o outbox de comprovantes, nas duas versões, a partir das minhas definições. Montou os roteiros de teste passo a passo para cada evidência, revisou os prints que eu capturei, apontando os que precisavam ser refeitos, e redigiu as respostas do Sprint 4 com base nos resultados reais desses testes. Todos os prints do Sprint 4 foram capturados por mim, sem montagem. Prefiro declarar isso com clareza a minimizar o papel que a ferramenta teve.

**Como foi usada.** O que separa um uso responsável de uma cópia irrefletida é o método, e aqui ele foi deliberado:

- **Engenharia de prompt.** Cada solicitação partiu de um contexto construído por mim: o enunciado da sprint, o padrão de arquitetura que eu queria seguir, as restrições do projeto e o comportamento esperado. Não descrevi problemas de forma vaga esperando uma solução pronta.
- **Direção das decisões de projeto.** As escolhas estruturais foram minhas, e várias contrariaram a primeira sugestão da ferramenta. Defini o modelo de credenciais e de papéis, o formato do armazenamento do token, a decisão de não repassar o token de sessão entre agências, o desenho da funcionalidade adicional, a identidade visual do frontend, o uso do SQLite no modo offline e a política de usar o mínimo de pacotes de terceiros no app. Em mais de um momento reverti alterações que extrapolavam o escopo do roteiro, para manter a fidelidade ao que foi pedido.
- **Revisão crítica linha a linha.** Nada entrou no repositório sem leitura e entendimento. Quando o comportamento não fez sentido, questionei e corrigi: bugs de interface, mensagens de erro imprecisas e inconsistências entre o que a tela mostrava e o que a API devolvia foram identificados por mim durante os testes.
- **Validação por evidência.** Todo o comportamento documentado foi executado e comprovado por mim, e está registrado nos prints das pastas [`evidencias/sprint1/`](evidencias/sprint1/), [`evidencias/sprint2/`](evidencias/sprint2/), [`evidencias/sprint3/`](evidencias/sprint3/) e [`evidencias/sprint4/`](evidencias/sprint4/). No Sprint 4, isso incluiu derrubar agências de propósito nos quatro pontos do protocolo e conferir, em cada cenário, que a soma dos saldos não mudou e que nenhuma reserva ficou presa.

**O que continua sendo meu.** A compreensão do problema, as decisões de arquitetura, a validação de cada funcionalidade, a análise dos resultados observados nos logs e o conteúdo conceitual das respostas do [`RESPOSTAS.md`](RESPOSTAS.md), embasado nas referências bibliográficas listadas acima e no próprio roteiro.

Assumo integralmente a autoria e a responsabilidade por este trabalho e **estou apto a explicar e defender qualquer trecho entregue neste repositório**, seja o algoritmo do relógio vetorial, o fluxo de autenticação e autorização, a mensageria entre as agências, a eleição pelo algoritmo de Bully, o modo offline-first do app, as duas fases do 2PC e a sua recuperação, a nuvem local com LocalStack, o outbox de comprovantes ou qualquer decisão tomada no frontend e no app.

---

## 🙏 Agradecimentos

- **Engenharia de Software PUC Minas**, pela estrutura acadêmica e pelo incentivo a boas práticas de engenharia desde os primeiros períodos.
- **Prof. Cristiano de Macêdo Neto**, por lecionar as aulas de Laboratório de Desenvolvimento de Aplicações Móveis e Distribuídas e por propor um roteiro que conecta teoria de Sistemas Distribuídos a um projeto real, evoluído ao longo de todo o semestre.

---

## 👤 Autor

| Nome                 | Foto                                                                                                                  | GitHub                                                                                                                                                                                            | LinkedIn                                                                                                                                                                                                   | Gmail                                                                                                                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Artur Bomtempo Colen | <div align="center"><img src="https://avatars.githubusercontent.com/u/96635074?v=4" width="70px" height="70px"></div> | <div align="center"><a href="https://github.com/arturbomtempo-dev"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/github.png" width="35px" height="35px"></a></div> | <div align="center"><a href="https://www.linkedin.com/in/artur-bomtempo/"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/linkedin.png" width="35px" height="35px"></a></div> | <div align="center"><a href="mailto:arturbcolen@gmail.com"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/gmail.png" width="35px" height="35px"></a></div> |

---

## 📄 Licença

Este projeto é distribuído sob a [Licença MIT](./LICENSE.md).
