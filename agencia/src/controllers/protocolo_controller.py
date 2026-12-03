from flask import current_app, jsonify


def listar_transacoes():
    estado = current_app.config["ESTADO"]

    with estado.lock:
        coordenacoes = list(estado.coordenacoes.values())
        participacoes = list(estado.participacoes.values())

    return jsonify(
        {
            "coordenacoes": coordenacoes,
            "participacoes": participacoes,
            "vetor": current_app.config["RELOGIO"].obter_vetor_atual(),
        }
    )
