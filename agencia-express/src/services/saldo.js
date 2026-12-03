function saldoDisponivel(conta) {
    return conta.saldo - (conta.reservado || 0);
}

export { saldoDisponivel };
