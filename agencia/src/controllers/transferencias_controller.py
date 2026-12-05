import requests
from flask import current_app, jsonify, request

import config
from services import auth_service
from services.cliente_interno import cliente_interno

TIMEOUT_ENCAMINHAMENTO_SEGUNDOS = 15


def _estado():
    return (
        current_app.config["ESTADO"],
        current_app.config["BULLY"],
        current_app.config["COORDENADOR"],
        current_app.config["ID_AGENCIA"],
    )


def _inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _numero_positivo(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and valor > 0


def _validar_pedido(id_origem, id_destino, valor):
    if not _inteiro(id_origem) or not _inteiro(id_destino):
        return "Os campos 'idOrigem' e 'idDestino' devem ser números inteiros."
    if not _numero_positivo(valor):
        return "O campo 'valor' deve ser um número positivo."
    if id_origem == id_destino:
        return "Origem e destino devem ser diferentes."
    return None


def _resposta_da_coordenacao(resumo):
    if resumo["resultado"] == "COMMIT":
        return jsonify({**resumo, "mensagem": "Transferência concluída."}), 200

    motivos = "; ".join(motivo for motivo in resumo["motivos"] if motivo)
    return jsonify({**resumo, "erro": f"Transferência não realizada: {motivos}"}), 422


def transferir():
    corpo = request.get_json(silent=True) or {}
    id_origem = corpo.get("idOrigem")
    id_destino = corpo.get("idDestino")
    valor = corpo.get("valor")

    estado, bully, coordenador, id_agencia = _estado()

    erro = _validar_pedido(id_origem, id_destino, valor)
    if erro is not None:
        return jsonify({"erro": erro}), 400

    conta_origem = estado.contas.get(id_origem)
    if conta_origem is None:
        return jsonify({"erro": "Conta de origem não encontrada nesta agência."}), 404
    if not auth_service.pode_operar_conta(request.token_payload, conta_origem):
        return jsonify({"erro": "Você não tem permissão para transferir desta conta."}), 403

    lider = bully.obter_lider_atual()
    if lider is None:
        return jsonify({"erro": "Sem líder eleito no momento. Tente novamente."}), 503

    if lider == id_agencia:
        return _resposta_da_coordenacao(coordenador.coordenar(id_origem, id_destino, valor))

    try:
        resposta = cliente_interno.post(
            f"{config.agencia_por_id(lider)['url']}/2pc/coordenar",
            json={"idOrigem": id_origem, "idDestino": id_destino, "valor": valor},
            timeout=TIMEOUT_ENCAMINHAMENTO_SEGUNDOS,
        )
        return jsonify(resposta.json()), resposta.status_code
    except (requests.RequestException, ValueError):
        return (
            jsonify({"erro": "Coordenador indisponível. Nada foi aplicado; tente novamente."}),
            503,
        )


def coordenar_a_requisicao():
    corpo = request.get_json(silent=True) or {}
    id_origem = corpo.get("idOrigem")
    id_destino = corpo.get("idDestino")
    valor = corpo.get("valor")

    _, bully, coordenador, id_agencia = _estado()

    if bully.obter_lider_atual() != id_agencia:
        return jsonify({"erro": "Esta agência não é a líder."}), 409

    erro = _validar_pedido(id_origem, id_destino, valor)
    if erro is not None:
        return jsonify({"erro": erro}), 400

    return _resposta_da_coordenacao(coordenador.coordenar(id_origem, id_destino, valor))
