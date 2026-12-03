import axios from 'axios';
import * as config from '../config.js';

const clienteInterno = axios.create({
    headers: { 'x-token-interno': config.TOKEN_INTERNO },
});

export default clienteInterno;
