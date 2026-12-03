def saldo_disponivel(conta):
    return conta["saldo"] - conta.get("reservado", 0)
