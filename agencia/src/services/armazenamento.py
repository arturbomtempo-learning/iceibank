import json
import os
import threading

import config


class EstadoDuravel:
    def __init__(self, id_agencia):
        os.makedirs(config.DATA_DIR, exist_ok=True)

        self.caminho = os.path.join(config.DATA_DIR, f"estado-agencia-{id_agencia}.json")
        self.lock = threading.RLock()
        self.contas = {}
        self.coordenacoes = {}
        self.participacoes = {}
        self.carregar()

    def carregar(self):
        if not os.path.exists(self.caminho):
            return

        with open(self.caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        self.contas = dict(dados["contas"])
        self.coordenacoes = dict(dados["coordenacoes"])
        self.participacoes = dict(dados["participacoes"])

    def salvar(self):
        with self.lock:
            dados = {
                "contas": list(self.contas.items()),
                "coordenacoes": list(self.coordenacoes.items()),
                "participacoes": list(self.participacoes.items()),
            }

            temporario = f"{self.caminho}.tmp"

            with open(temporario, "w", encoding="utf-8") as arquivo:
                arquivo.write(json.dumps(dados, ensure_ascii=False))
                arquivo.flush()
                os.fsync(arquivo.fileno())

            os.replace(temporario, self.caminho)
