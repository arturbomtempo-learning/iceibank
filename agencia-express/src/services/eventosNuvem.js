import { SNSClient, PublishCommand } from '@aws-sdk/client-sns';

const TOPICO = process.env.SNS_TOPIC_ARN || '';
const cliente = TOPICO ? new SNSClient({}) : null;

function criarEventosNuvem({ idAgencia, relogio, registro }) {
    function publicarDecisao(coord) {
        if (!cliente) {
            return;
        }

        const debito = coord.participantes.find((p) => p.operacao.tipo === 'DEBITO').operacao;
        const credito = coord.participantes.find((p) => p.operacao.tipo === 'CREDITO').operacao;
        const evento = {
            txId: coord.txId,
            resultado: coord.decisao,
            idOrigem: debito.idConta,
            idDestino: credito.idConta,
            valor: debito.valor,
            coordenador: idAgencia,
            decididaEm: new Date().toISOString(),
        };

        cliente
            .send(new PublishCommand({ TopicArn: TOPICO, Message: JSON.stringify(evento) }), {
                abortSignal: AbortSignal.timeout(2000),
            })
            .then(() =>
                registro.registrar('NUVEM_EVENTO_PUBLICADO', relogio.eventoLocal(), {
                    txId: coord.txId,
                })
            )
            .catch((erro) =>
                registro.registrar('NUVEM_PUBLICACAO_FALHOU', relogio.eventoLocal(), {
                    txId: coord.txId,
                    erro: erro.name,
                })
            );
    }

    return { publicarDecisao };
}

export default criarEventosNuvem;
