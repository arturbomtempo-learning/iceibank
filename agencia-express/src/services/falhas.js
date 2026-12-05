import fs from 'fs';
import path from 'path';
import * as config from '../config.js';

function falhar(ponto) {
    if (process.env.FALHA_2PC !== ponto) {
        return;
    }

    const idAgencia = process.env.AGENCIA_ID || '0';
    const marcador = path.join(config.DATA_DIR, `falha-${idAgencia}-${ponto}.consumida`);

    if (fs.existsSync(marcador)) {
        return;
    }

    fs.writeFileSync(marcador, new Date().toISOString());
    console.error(`[FALHA INJETADA] ${ponto}: derrubando a agência ${idAgencia} agora`);

    process.exit(1);
}

export { falhar };
