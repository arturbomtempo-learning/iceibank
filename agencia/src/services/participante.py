import threading
import time

import requests

import config
from services.cliente_interno import cliente_interno
from services.falhas import falhar
from services.saldo import saldo_disponivel

TIMEOUT_SEGUNDOS = 2
INTERVALO_RESOLUCAO_SEGUNDOS = 3


class Participante:
    def __init__(self, id_agencia, relogio, registro, estado):
        self.id_agencia = id_agencia
        self.relogio = relogio
        self.registro = registro
        self.estado = estado
        self._avisou_bloqueio = set()

    def preparar(self, tx_id, operacao, coordenador, vetor_envio=None):
        if vetor_envio is not None:
            self.relogio.ao_receber(vetor_envio)

        chave = f"{tx_id}:{operacao['tipo']}"

        with self.estado.lock:
            existente = self.estado.participacoes.get(chave)

            if existente is not None:
                return {
                    "voto": "NAO" if existente["estado"] == "ABORTADO" else "SIM",
                    "vetorEnvio": self.relogio.ao_enviar(),
                }

            conta = self.estado.contas.get(operacao["idConta"])
            motivo = None

            if conta is None:
                motivo = "Conta não encontrada nesta agência."
            elif operacao["tipo"] == "DEBITO" and saldo_disponivel(conta) < operacao["valor"]:
                motivo = "Saldo insuficiente."

            if motivo is not None:
                self.estado.participacoes[chave] = {
                    "txId": tx_id,
                    "coordenador": coordenador,
                    "operacao": operacao,
                    "estado": "ABORTADO",
                    "motivo": motivo,
                }
                self.estado.salvar()
                self.registro.registrar(
                    "2PC_VOTO_NAO", self.relogio.evento_local(), {"txId": tx_id, "motivo": motivo}
                )

                return {"voto": "NAO", "motivo": motivo, "vetorEnvio": self.relogio.ao_enviar()}

            if operacao["tipo"] == "DEBITO":
                conta["reservado"] = conta.get("reservado", 0) + operacao["valor"]

            self.estado.participacoes[chave] = {
                "txId": tx_id,
                "coordenador": coordenador,
                "operacao": operacao,
                "estado": "PREPARADO",
            }
            self.estado.salvar()
            self.registro.registrar(
                "2PC_VOTO_SIM", self.relogio.evento_local(), {"txId": tx_id, "operacao": operacao}
            )
            falhar("participante-apos-votar")

            return {"voto": "SIM", "vetorEnvio": self.relogio.ao_enviar()}

    def decidir(self, tx_id, decisao, vetor_envio=None):
        if vetor_envio is not None:
            self.relogio.ao_receber(vetor_envio)

        with self.estado.lock:
            minhas = [p for p in self.estado.participacoes.values() if p["txId"] == tx_id]

            if not minhas:
                if decisao == "ABORT":
                    return {"ok": True, "vetorEnvio": self.relogio.ao_enviar()}

                return {"erro": "Transação desconhecida por este participante."}

            falhar("participante-antes-de-aplicar")

            for participacao in minhas:
                if participacao["estado"] != "PREPARADO":
                    continue

                operacao = participacao["operacao"]
                conta = self.estado.contas[operacao["idConta"]]
                tipo = operacao["tipo"]
                valor = operacao["valor"]

                if decisao == "COMMIT":
                    if tipo == "DEBITO":
                        conta["saldo"] -= valor
                        conta["reservado"] -= valor
                    else:
                        conta["saldo"] += valor
                    participacao["estado"] = "COMMITADO"
                else:
                    if tipo == "DEBITO":
                        conta["reservado"] -= valor
                    participacao["estado"] = "ABORTADO"

                self.registro.registrar(
                    f"2PC_{decisao}_APLICADO",
                    self.relogio.evento_local(),
                    {"txId": tx_id, "tipo": tipo, "valor": valor},
                )

            self.estado.salvar()

            return {"ok": True, "vetorEnvio": self.relogio.ao_enviar()}

    def resolver_em_duvida(self):
        with self.estado.lock:
            em_duvida = [
                dict(p) for p in self.estado.participacoes.values() if p["estado"] == "PREPARADO"
            ]

        for participacao in em_duvida:
            tx_id = participacao["txId"]
            coordenador = config.agencia_por_id(participacao["coordenador"])

            try:
                resposta = cliente_interno.get(
                    f"{coordenador['url']}/2pc/status/{tx_id}", timeout=TIMEOUT_SEGUNDOS
                )
                resposta.raise_for_status()
                decisao = resposta.json().get("decisao")
            except (requests.RequestException, ValueError):
                if tx_id not in self._avisou_bloqueio:
                    self._avisou_bloqueio.add(tx_id)
                    self.registro.registrar(
                        "2PC_BLOQUEADA_AGUARDANDO_COORDENADOR",
                        self.relogio.evento_local(),
                        {"txId": tx_id, "coordenador": participacao["coordenador"]},
                    )
                continue

            if decisao in ("COMMIT", "ABORT"):
                self.registro.registrar(
                    "2PC_RESOLVIDA_POR_CONSULTA",
                    self.relogio.evento_local(),
                    {"txId": tx_id, "decisao": decisao},
                )
                self.decidir(tx_id, decisao)
                self._avisou_bloqueio.discard(tx_id)

    def _executar_resolucao(self, intervalo_segundos):
        while True:
            try:
                self.resolver_em_duvida()
            except Exception as erro:
                print(f"[2pc] falha ao resolver transações em dúvida: {erro!r}", flush=True)

            time.sleep(intervalo_segundos)

    def iniciar_resolucao(self, intervalo_segundos=INTERVALO_RESOLUCAO_SEGUNDOS):
        threading.Thread(
            target=self._executar_resolucao,
            args=(intervalo_segundos,),
            name=f"resolucao-2pc-agencia-{self.id_agencia}",
            daemon=True,
        ).start()
