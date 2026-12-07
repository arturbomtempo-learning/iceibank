const INTERVALO_OUTBOX_MS = 5000;

function criarOutbox({ relogio, registro, estado, eventosNuvem }) {
    const publicando = new Set();
    const falhasAvisadas = new Set();
    let varrendo = false;

    function registrar(coord) {
        if (!eventosNuvem.ativo) {
            return;
        }

        coord.evento = eventosNuvem.montarEvento(coord);
        coord.eventoPublicado = false;
    }

    async function publicar(coord, tipoSucesso) {
        const { txId } = coord;

        if (publicando.has(txId) || coord.eventoPublicado) {
            return;
        }

        publicando.add(txId);

        try {
            await eventosNuvem.publicar(coord.evento);
        } catch (erro) {
            if (!falhasAvisadas.has(txId)) {
                falhasAvisadas.add(txId);
                registro.registrar('NUVEM_PUBLICACAO_FALHOU', relogio.eventoLocal(), {
                    txId,
                    erro: erro.name,
                });
            }
            return;
        } finally {
            publicando.delete(txId);
        }

        coord.eventoPublicado = true;
        estado.salvar();
        falhasAvisadas.delete(txId);

        registro.registrar(tipoSucesso, relogio.eventoLocal(), {
            txId,
            resultado: coord.evento.resultado,
        });
    }

    function publicarAgora(coord) {
        if (!eventosNuvem.ativo || !coord.evento) {
            return;
        }

        publicar(coord, 'NUVEM_EVENTO_PUBLICADO');
    }

    function pendentes() {
        return [...estado.coordenacoes.values()].filter((c) => c.evento && !c.eventoPublicado);
    }

    async function publicarPendentes() {
        if (varrendo) {
            return;
        }

        varrendo = true;

        try {
            for (const coord of pendentes()) {
                await publicar(coord, 'NUVEM_EVENTO_REPUBLICADO');
            }
        } finally {
            varrendo = false;
        }
    }

    function iniciar() {
        if (!eventosNuvem.ativo) {
            return;
        }

        setInterval(publicarPendentes, INTERVALO_OUTBOX_MS);
    }

    return { ativo: eventosNuvem.ativo, registrar, publicarAgora, pendentes, publicarPendentes, iniciar };
}

export default criarOutbox;
