import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import requests

import config
from services.cliente_interno import cliente_interno
from services.falhas import falhar

TIMEOUT_SEGUNDOS = 2
INTERVALO_REENTREGA_SEGUNDOS = 3


class Coordenador:
    def __init__(self, id_agencia, relogio, registro, estado, outbox=None):
        self.id_agencia = id_agencia
        self.relogio = relogio
        self.registro = registro
        self.estado = estado
        self.outbox = outbox

    def _url_de(self, id_agencia):
        return config.agencia_por_id(id_agencia)["url"]

    def _em_paralelo(self, funcao, participantes):
        if not participantes:
            return

        with ThreadPoolExecutor(max_workers=len(participantes)) as executor:
            list(executor.map(funcao, participantes))

    def _pedir_voto(self, tx_id, participante):
        try:
            vetor_envio = self.relogio.ao_enviar()
            self.registro.registrar(
                "2PC_PREPARAR_ENVIADO",
                vetor_envio,
                {
                    "txId": tx_id,
                    "para": participante["agencia"],
                    "operacao": participante["operacao"],
                },
            )

            resposta = cliente_interno.post(
                f"{self._url_de(participante['agencia'])}/2pc/preparar",
                json={
                    "txId": tx_id,
                    "operacao": participante["operacao"],
                    "coordenador": self.id_agencia,
                    "vetorEnvio": vetor_envio,
                },
                timeout=TIMEOUT_SEGUNDOS,
            )
            resposta.raise_for_status()
            dados = resposta.json()

            self.relogio.ao_receber(dados["vetorEnvio"])

            with self.estado.lock:
                participante["voto"] = dados["voto"]
                participante["motivo"] = dados.get("motivo")
        except (requests.RequestException, ValueError, KeyError):
            with self.estado.lock:
                participante["voto"] = "NAO"
                participante["motivo"] = "Agência não respondeu a tempo."

            self.registro.registrar(
                "2PC_VOTO_TIMEOUT",
                self.relogio.evento_local(),
                {"txId": tx_id, "agencia": participante["agencia"]},
            )

    def _entregar_decisao(self, coordenacao, participante):
        if participante["confirmou"]:
            return

        tx_id = coordenacao["txId"]

        try:
            vetor_envio = self.relogio.ao_enviar()
            self.registro.registrar(
                "2PC_DECISAO_ENVIADA",
                vetor_envio,
                {"txId": tx_id, "para": participante["agencia"], "decisao": coordenacao["decisao"]},
            )

            resposta = cliente_interno.post(
                f"{self._url_de(participante['agencia'])}/2pc/decidir",
                json={"txId": tx_id, "decisao": coordenacao["decisao"], "vetorEnvio": vetor_envio},
                timeout=TIMEOUT_SEGUNDOS,
            )
            resposta.raise_for_status()
            dados = resposta.json()

            if dados.get("vetorEnvio"):
                self.relogio.ao_receber(dados["vetorEnvio"])

            with self.estado.lock:
                participante["confirmou"] = True
        except (requests.RequestException, ValueError):
            pass

    def _concluir_se_tudo_confirmado(self, coordenacao):
        with self.estado.lock:
            if coordenacao["estado"] != "DECIDIDA" or not all(
                participante["confirmou"] for participante in coordenacao["participantes"]
            ):
                return

            coordenacao["estado"] = "CONCLUIDA"
            self.estado.salvar()

        self.registro.registrar(
            "2PC_CONCLUIDA",
            self.relogio.evento_local(),
            {"txId": coordenacao["txId"], "decisao": coordenacao["decisao"]},
        )

    def _resumo(self, coordenacao):
        participantes = coordenacao["participantes"]

        return {
            "txId": coordenacao["txId"],
            "resultado": coordenacao["decisao"],
            "motivos": [p["motivo"] for p in participantes if p["voto"] != "SIM"],
            "pendentesDeConfirmacao": [p["agencia"] for p in participantes if not p["confirmou"]],
        }

    def _novo_participante(self, id_conta, tipo, valor):
        return {
            "agencia": config.agencia_responsavel(id_conta),
            "operacao": {"tipo": tipo, "idConta": id_conta, "valor": valor},
            "voto": None,
            "motivo": None,
            "confirmou": False,
        }

    def coordenar(self, id_origem, id_destino, valor):
        tx_id = str(uuid.uuid4())
        coordenacao = {
            "txId": tx_id,
            "estado": "PREPARANDO",
            "decisao": None,
            "participantes": [
                self._novo_participante(id_origem, "DEBITO", valor),
                self._novo_participante(id_destino, "CREDITO", valor),
            ],
        }

        with self.estado.lock:
            self.estado.coordenacoes[tx_id] = coordenacao
            self.estado.salvar()

        self.registro.registrar(
            "2PC_INICIO",
            self.relogio.evento_local(),
            {"txId": tx_id, "idOrigem": id_origem, "idDestino": id_destino, "valor": valor},
        )

        self._em_paralelo(
            lambda participante: self._pedir_voto(tx_id, participante),
            coordenacao["participantes"],
        )
        falhar("coordenador-antes-de-decidir")

        with self.estado.lock:
            todos_sim = all(p["voto"] == "SIM" for p in coordenacao["participantes"])
            coordenacao["decisao"] = "COMMIT" if todos_sim else "ABORT"
            coordenacao["estado"] = "DECIDIDA"

            if self.outbox is not None:
                self.outbox.registrar(coordenacao)

            self.estado.salvar()

        self.registro.registrar(
            f"2PC_DECISAO_{coordenacao['decisao']}", self.relogio.evento_local(), {"txId": tx_id}
        )
        falhar("coordenador-apos-decidir")

        if self.outbox is not None:
            self.outbox.publicar_agora(coordenacao)

        self._em_paralelo(
            lambda participante: self._entregar_decisao(coordenacao, participante),
            coordenacao["participantes"],
        )
        self._concluir_se_tudo_confirmado(coordenacao)

        return self._resumo(coordenacao)

    def reentregar_pendentes(self):
        with self.estado.lock:
            decididas = [
                c for c in self.estado.coordenacoes.values() if c["estado"] == "DECIDIDA"
            ]

        for coordenacao in decididas:
            pendentes = [p for p in coordenacao["participantes"] if not p["confirmou"]]

            self._em_paralelo(
                lambda participante: self._entregar_decisao(coordenacao, participante),
                pendentes,
            )
            self._concluir_se_tudo_confirmado(coordenacao)

    def recuperar(self):
        mudou = False

        with self.estado.lock:
            for coordenacao in self.estado.coordenacoes.values():
                if coordenacao["estado"] != "PREPARANDO":
                    continue

                coordenacao["decisao"] = "ABORT"
                coordenacao["estado"] = "DECIDIDA"
                mudou = True

                if self.outbox is not None:
                    self.outbox.registrar(coordenacao)

                self.registro.registrar(
                    "2PC_ABORTO_PRESUMIDO",
                    self.relogio.evento_local(),
                    {"txId": coordenacao["txId"]},
                )

            if mudou:
                self.estado.salvar()

    def status_de(self, tx_id):
        with self.estado.lock:
            coordenacao = self.estado.coordenacoes.get(tx_id)

            if coordenacao is None:
                return {
                    "decisao": "ABORT",
                    "observacao": "transação desconhecida (aborto presumido)",
                }

            if coordenacao["decisao"]:
                return {"decisao": coordenacao["decisao"]}

            return {"decisao": "EM_ANDAMENTO"}

    def _executar_reentrega(self, intervalo_segundos):
        while True:
            time.sleep(intervalo_segundos)

            try:
                self.reentregar_pendentes()
            except Exception as erro:
                print(f"[2pc] falha na reentrega de decisões: {erro!r}", flush=True)

    def iniciar_reentrega(self, intervalo_segundos=INTERVALO_REENTREGA_SEGUNDOS):
        threading.Thread(
            target=self._executar_reentrega,
            args=(intervalo_segundos,),
            name=f"reentrega-2pc-agencia-{self.id_agencia}",
            daemon=True,
        ).start()
