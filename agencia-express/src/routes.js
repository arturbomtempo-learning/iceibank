import express from 'express';
import autenticacaoInterna from './middlewares/autenticacaoInterna.js';

function criarRotas({ contas, transferencias, protocolo }) {
    const r = express.Router();

    r.post('/contas', contas.criar);
    r.get('/contas/:id', contas.obter);
    r.post('/contas/:id/depositar', contas.depositar);
    r.post('/contas/:id/sacar', contas.sacar);
    r.post('/transferencias', transferencias.transferir);
    r.get('/bully/lider', protocolo.lider);

    r.post('/bully/eleicao', autenticacaoInterna, protocolo.eleicao);
    r.post('/bully/coordenador', autenticacaoInterna, protocolo.coordenadorAnunciado);
    r.post('/2pc/coordenar', autenticacaoInterna, transferencias.coordenarARequisicao);
    r.post('/2pc/preparar', autenticacaoInterna, protocolo.preparar);
    r.post('/2pc/decidir', autenticacaoInterna, protocolo.decidir);
    r.get('/2pc/status/:txId', autenticacaoInterna, protocolo.status);
    r.get('/2pc/transacoes', autenticacaoInterna, protocolo.transacoes);

    return r;
}

export default criarRotas;
