import { ListSubscriptionsByTopicCommand, PublishCommand, SNSClient } from '@aws-sdk/client-sns';

const TIMEOUT_MS = 2000;
const TOPICO = process.env.SNS_TOPIC_ARN || '';
const cliente = TOPICO ? new SNSClient({ maxAttempts: 1 }) : null;

function criarEventosNuvem({ idAgencia }) {
    function montarEvento(coord) {
        const debito = coord.participantes.find((p) => p.operacao.tipo === 'DEBITO').operacao;
        const credito = coord.participantes.find((p) => p.operacao.tipo === 'CREDITO').operacao;

        return {
            txId: coord.txId,
            resultado: coord.decisao,
            idOrigem: debito.idConta,
            idDestino: credito.idConta,
            valor: debito.valor,
            coordenador: idAgencia,
            decididaEm: new Date().toISOString(),
        };
    }

    async function publicar(evento) {
        const { Subscriptions: assinaturas = [] } = await cliente.send(
            new ListSubscriptionsByTopicCommand({ TopicArn: TOPICO }),
            { abortSignal: AbortSignal.timeout(TIMEOUT_MS) }
        );

        if (assinaturas.length === 0) {
            const erro = new Error('O tópico ainda não tem assinantes.');
            erro.name = 'TopicoSemAssinantes';
            throw erro;
        }

        await cliente.send(new PublishCommand({ TopicArn: TOPICO, Message: JSON.stringify(evento) }), {
            abortSignal: AbortSignal.timeout(TIMEOUT_MS),
        });
    }

    return { ativo: Boolean(cliente), montarEvento, publicar };
}

export default criarEventosNuvem;
