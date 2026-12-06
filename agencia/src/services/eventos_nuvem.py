import json
import os
import threading
from datetime import datetime, timezone

import boto3
from botocore.config import Config

TIMEOUT_SEGUNDOS = 2

TOPICO = os.environ.get("SNS_TOPIC_ARN", "")


class EventosNuvem:
    def __init__(self, id_agencia, relogio, registro):
        self.id_agencia = id_agencia
        self.relogio = relogio
        self.registro = registro
        self.cliente = (
            boto3.client(
                "sns",
                region_name=os.environ.get("AWS_REGION", "us-east-1"),
                config=Config(
                    connect_timeout=TIMEOUT_SEGUNDOS,
                    read_timeout=TIMEOUT_SEGUNDOS,
                    retries={"total_max_attempts": 1},
                ),
            )
            if TOPICO
            else None
        )

    def publicar_decisao(self, coordenacao):
        if self.cliente is None:
            return

        debito = next(
            p["operacao"] for p in coordenacao["participantes"] if p["operacao"]["tipo"] == "DEBITO"
        )
        credito = next(
            p["operacao"] for p in coordenacao["participantes"] if p["operacao"]["tipo"] == "CREDITO"
        )
        evento = {
            "txId": coordenacao["txId"],
            "resultado": coordenacao["decisao"],
            "idOrigem": debito["idConta"],
            "idDestino": credito["idConta"],
            "valor": debito["valor"],
            "coordenador": self.id_agencia,
            "decididaEm": datetime.now(timezone.utc).isoformat(),
        }

        threading.Thread(target=self._enviar, args=(evento,), daemon=True).start()

    def _enviar(self, evento):
        try:
            self.cliente.publish(TopicArn=TOPICO, Message=json.dumps(evento))
            self.registro.registrar(
                "NUVEM_EVENTO_PUBLICADO", self.relogio.evento_local(), {"txId": evento["txId"]}
            )
        except Exception as erro:
            self.registro.registrar(
                "NUVEM_PUBLICACAO_FALHOU",
                self.relogio.evento_local(),
                {"txId": evento["txId"], "erro": type(erro).__name__},
            )
