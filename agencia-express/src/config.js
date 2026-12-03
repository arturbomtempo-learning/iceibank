import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const OFFSET = 35;

const NUMERO_AGENCIAS = 3;
const PORTA_BASE = parseInt(process.env.PORTA_BASE || String(4000 + OFFSET), 10);

const HOSTS = (process.env.AGENCIAS_HOSTS || 'localhost,localhost,localhost').split(',');
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, '..', 'data');
const TOKEN_INTERNO = process.env.TOKEN_INTERNO || '';

const AGENCIAS = [0, 1, 2].map((id) => ({
    id,
    url: process.env[`AGENCIA_URL_${id}`] || `http://${HOSTS[id]}:${PORTA_BASE + id}`,
}));

function agenciaResponsavel(idConta) {
    return idConta % NUMERO_AGENCIAS;
}

export { agenciaResponsavel, AGENCIAS, DATA_DIR, NUMERO_AGENCIAS, OFFSET, TOKEN_INTERNO };

