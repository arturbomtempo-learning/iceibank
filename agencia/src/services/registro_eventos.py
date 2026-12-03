import json
import os
from datetime import datetime, timezone

import config


class RegistroEventos:
    def __init__(self, nome_agencia):
        self.nome_agencia = nome_agencia

        os.makedirs(config.DATA_DIR, exist_ok=True)

        self.caminho_arquivo = os.path.join(config.DATA_DIR, f"eventos-{nome_agencia}.jsonl")

    def registrar(self, tipo, timestamp_vetorial, detalhes):
        evento = {
            "agencia": self.nome_agencia,
            "tipo": tipo,
            "timestampVetorial": timestamp_vetorial,
            "horaParede": datetime.now(timezone.utc).isoformat(),
            "detalhes": detalhes,
        }

        with open(self.caminho_arquivo, "a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(evento, ensure_ascii=False) + "\n")

        vetor = json.dumps(timestamp_vetorial, separators=(",", ":"))
        print(f"[Vetor {vetor}] {tipo} {detalhes}", flush=True)
        return evento
