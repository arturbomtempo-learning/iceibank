from flask import current_app, jsonify, request

import config
from services import auth_service, repositorio_usuarios
from services.comparar_vetores import comparar_vetores
from services.relogio_vetorial import vetor_valido
from services.saldo import saldo_disponivel


def _estado():
    return (
        current_app.config["ESTADO"],
        current_app.config["RELOGIO"],
        current_app.config["REGISTRO"],
        current_app.config["ID_AGENCIA"],
    )


def _numero_valido(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _visao(conta):
    return {**conta, "reservado": conta.get("reservado", 0), "disponivel": saldo_disponivel(conta)}


def _sem_permissao():
    return jsonify({"erro": "Você não tem permissão para operar esta conta."}), 403


def criar_conta():
    corpo = request.get_json(silent=True) or {}
    id_conta = corpo.get("id")
    nome_aluno = corpo.get("nomeAluno")
    dono = corpo.get("dono")
    saldo_inicial = corpo.get("saldoInicial", 0)

    estado, relogio, registro, id_agencia = _estado()

    if not isinstance(id_conta, int) or isinstance(id_conta, bool):
        return jsonify({"erro": "O campo 'id' é obrigatório e deve ser um número inteiro."}), 400
    if not _numero_valido(saldo_inicial):
        return jsonify({"erro": "O campo 'saldoInicial' deve ser um número."}), 400
    if not repositorio_usuarios.existe(dono):
        return jsonify({"erro": "O campo 'dono' deve ser um usuário existente."}), 400

    if config.agencia_responsavel(id_conta) != id_agencia:
        return jsonify({"erro": f"Conta {id_conta} não pertence a esta agência."}), 400

    with estado.lock:
        if id_conta in estado.contas:
            return jsonify({"erro": "Conta já existe."}), 409

        conta = {
            "id": id_conta,
            "nomeAluno": nome_aluno,
            "dono": dono,
            "saldo": saldo_inicial,
            "reservado": 0,
        }
        estado.contas[id_conta] = conta
        estado.salvar()

    vetor = relogio.evento_local()
    registro.registrar(
        "CRIAR_CONTA",
        vetor,
        {"id": id_conta, "nomeAluno": nome_aluno, "dono": dono, "saldoInicial": saldo_inicial},
    )

    return jsonify(_visao(conta)), 201


def consultar_saldo(id_conta):
    estado, relogio, _, _ = _estado()

    conta = estado.contas.get(id_conta)
    if conta is None:
        return jsonify({"erro": "Conta não encontrada nesta agência."}), 404
    if not auth_service.pode_operar_conta(request.token_payload, conta):
        return _sem_permissao()

    return jsonify({**_visao(conta), "vetorAtual": relogio.obter_vetor_atual()})


def depositar(id_conta):
    corpo = request.get_json(silent=True) or {}
    valor = corpo.get("valor")

    estado, relogio, registro, _ = _estado()

    conta = estado.contas.get(id_conta)
    if conta is None:
        return jsonify({"erro": "Conta não encontrada nesta agência."}), 404
    if not auth_service.pode_operar_conta(request.token_payload, conta):
        return _sem_permissao()
    if not _numero_valido(valor) or valor <= 0:
        return jsonify({"erro": "O campo 'valor' deve ser um número positivo."}), 400

    with estado.lock:
        conta["saldo"] += valor
        estado.salvar()

    vetor = relogio.evento_local()
    registro.registrar("DEPOSITO", vetor, {"id": id_conta, "valor": valor, "novoSaldo": conta["saldo"]})

    return jsonify(_visao(conta))


def sacar(id_conta):
    corpo = request.get_json(silent=True) or {}
    valor = corpo.get("valor")

    estado, relogio, registro, _ = _estado()

    conta = estado.contas.get(id_conta)
    if conta is None:
        return jsonify({"erro": "Conta não encontrada nesta agência."}), 404
    if not auth_service.pode_operar_conta(request.token_payload, conta):
        return _sem_permissao()
    if not _numero_valido(valor) or valor <= 0:
        return jsonify({"erro": "O campo 'valor' deve ser um número positivo."}), 400

    with estado.lock:
        if saldo_disponivel(conta) < valor:
            return jsonify({"erro": "Saldo insuficiente."}), 400

        conta["saldo"] -= valor
        estado.salvar()

    vetor = relogio.evento_local()
    registro.registrar("SAQUE", vetor, {"id": id_conta, "valor": valor, "novoSaldo": conta["saldo"]})

    return jsonify(_visao(conta))


def sincronizar_operacao_pendente(id_conta):
    corpo = request.get_json(silent=True) or {}
    tipo = corpo.get("tipo")
    valor = corpo.get("valor")
    vetor_conhecido = corpo.get("vetorConhecido")

    estado, relogio, registro, _ = _estado()

    conta = estado.contas.get(id_conta)
    if conta is None:
        return jsonify({"erro": "Conta não encontrada nesta agência."}), 404
    if not auth_service.pode_operar_conta(request.token_payload, conta):
        return _sem_permissao()
    if not vetor_valido(vetor_conhecido, config.NUMERO_AGENCIAS):
        return jsonify({"erro": "O campo 'vetorConhecido' deve ser um vetor válido."}), 400
    if not _numero_valido(valor) or valor <= 0:
        return jsonify({"erro": "O campo 'valor' deve ser um número positivo."}), 400

    vetor_atual = relogio.obter_vetor_atual()
    relacao = comparar_vetores(vetor_conhecido, vetor_atual)

    if relacao != "IGUAIS":
        return (
            jsonify(
                {
                    "erro": "Conflito detectado: o estado da conta mudou desde a última sincronização do app.",
                    "vetorConhecido": vetor_conhecido,
                    "vetorAtual": vetor_atual,
                    "contaAtual": _visao(conta),
                }
            ),
            409,
        )

    if tipo not in ("DEPOSITO", "SAQUE"):
        return jsonify({"erro": "Tipo de operação pendente não suportado."}), 400

    with estado.lock:
        if tipo == "SAQUE" and saldo_disponivel(conta) < valor:
            return jsonify({"erro": "Saldo insuficiente."}), 400

        conta["saldo"] += valor if tipo == "DEPOSITO" else -valor
        estado.salvar()

    vetor = relogio.evento_local()
    registro.registrar(
        "SINCRONIZACAO_OFFLINE", vetor, {"id": id_conta, "tipo": tipo, "valor": valor}
    )

    return jsonify(_visao(conta))
