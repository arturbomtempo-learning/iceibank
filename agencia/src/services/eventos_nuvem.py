import json
import os
from datetime import datetime, timezone

import boto3
from botocore.config import Config

TIMEOUT_SEGUNDOS = 2

TOPICO = os.environ.get("SNS_TOPIC_ARN", "")


class TopicoSemAssinantes(Exception):
    pass


class EventosNuvem:
    def __init__(self, id_agencia):
        self.id_agencia = id_agencia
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

    @property
    def ativo(self):
        return self.cliente is not None

    def montar_evento(self, coordenacao):
        debito = next(
            p["operacao"] for p in coordenacao["participantes"] if p["operacao"]["tipo"] == "DEBITO"
        )
        credito = next(
            p["operacao"] for p in coordenacao["participantes"] if p["operacao"]["tipo"] == "CREDITO"
        )

        return {
            "txId": coordenacao["txId"],
            "resultado": coordenacao["decisao"],
            "idOrigem": debito["idConta"],
            "idDestino": credito["idConta"],
            "valor": debito["valor"],
            "coordenador": self.id_agencia,
            "decididaEm": datetime.now(timezone.utc).isoformat(),
        }

    def publicar(self, evento):
        assinaturas = self.cliente.list_subscriptions_by_topic(TopicArn=TOPICO)["Subscriptions"]

        if not assinaturas:
            raise TopicoSemAssinantes()

        self.cliente.publish(TopicArn=TOPICO, Message=json.dumps(evento))
