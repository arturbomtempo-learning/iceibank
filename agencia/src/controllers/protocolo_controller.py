from flask import current_app, jsonify, request

import config
from services.relogio_vetorial import vetor_valido

TIPOS_OPERACAO = ("DEBITO", "CREDITO")
DECISOES = ("COMMIT", "ABORT")


def _inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _numero_positivo(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and valor > 0


def _tx_id_valido(valor):
    return isinstance(valor, str) and valor.strip() != ""


def _vetor_opcional_valido(vetor):
    return vetor is None or vetor_valido(vetor, config.NUMERO_AGENCIAS)


def _participante():
    return current_app.config["PARTICIPANTE"]


def preparar():
    corpo = request.get_json(silent=True) or {}
    tx_id = corpo.get("txId")
    operacao = corpo.get("operacao")
    coordenador = corpo.get("coordenador")
    vetor_envio = corpo.get("vetorEnvio")

    if not _tx_id_valido(tx_id):
        return jsonify({"erro": "O campo 'txId' é obrigatório."}), 400
    if (
        not isinstance(operacao, dict)
        or operacao.get("tipo") not in TIPOS_OPERACAO
        or not _inteiro(operacao.get("idConta"))
        or not _numero_positivo(operacao.get("valor"))
    ):
        mensagem = (
            "O campo 'operacao' deve ter 'tipo' (DEBITO ou CREDITO), 'idConta' e 'valor' positivo."
        )
        return jsonify({"erro": mensagem}), 400
    if config.agencia_por_id(coordenador) is None:
        return jsonify({"erro": "O campo 'coordenador' deve ser o id de uma agência."}), 400
    if not _vetor_opcional_valido(vetor_envio):
        return jsonify({"erro": "O campo 'vetorEnvio' deve ser um vetor válido."}), 400

    operacao = {
        "tipo": operacao["tipo"],
        "idConta": operacao["idConta"],
        "valor": operacao["valor"],
    }

    return jsonify(_participante().preparar(tx_id, operacao, coordenador, vetor_envio))


def decidir():
    corpo = request.get_json(silent=True) or {}
    tx_id = corpo.get("txId")
    decisao = corpo.get("decisao")
    vetor_envio = corpo.get("vetorEnvio")

    if not _tx_id_valido(tx_id):
        return jsonify({"erro": "O campo 'txId' é obrigatório."}), 400
    if decisao not in DECISOES:
        return jsonify({"erro": "O campo 'decisao' deve ser COMMIT ou ABORT."}), 400
    if not _vetor_opcional_valido(vetor_envio):
        return jsonify({"erro": "O campo 'vetorEnvio' deve ser um vetor válido."}), 400

    resultado = _participante().decidir(tx_id, decisao, vetor_envio)

    return jsonify(resultado), 409 if "erro" in resultado else 200


def consultar_status(tx_id):
    return jsonify(current_app.config["COORDENADOR"].status_de(tx_id))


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
