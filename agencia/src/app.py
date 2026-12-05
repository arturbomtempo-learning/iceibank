import os
import sys
from urllib.parse import urlparse

from flask import Flask
from flask_cors import CORS
from werkzeug.serving import make_server

import config
from controllers import transferencias_controller
from routes import rotas
from services.armazenamento import EstadoDuravel
from services.bully_service import ServicoBully
from services.mensageria import assinar
from services.participante import Participante
from services.registro_eventos import RegistroEventos
from services.relogio_vetorial import RelogioVetorial


def criar_app(id_agencia):
    app = Flask(__name__)

    CORS(app, origins=config.ORIGENS_PERMITIDAS)

    app.json.ensure_ascii = False

    app.config["ID_AGENCIA"] = id_agencia
    app.config["RELOGIO"] = RelogioVetorial(id_agencia, config.NUMERO_AGENCIAS)
    app.config["REGISTRO"] = RegistroEventos(f"agencia-{id_agencia}")
    app.config["ESTADO"] = EstadoDuravel(id_agencia)
    app.config["BULLY"] = ServicoBully(
        id_agencia, app.config["RELOGIO"], app.config["REGISTRO"]
    )
    app.config["PARTICIPANTE"] = Participante(
        id_agencia, app.config["RELOGIO"], app.config["REGISTRO"], app.config["ESTADO"]
    )

    app.register_blueprint(rotas)

    assinar(
        id_agencia,
        {
            "creditar": lambda mensagem: transferencias_controller.aplicar_credito_remoto(
                app.config["ESTADO"],
                app.config["RELOGIO"],
                app.config["REGISTRO"],
                mensagem,
                id_agencia,
            ),
            "confirmacao": lambda mensagem: transferencias_controller.aplicar_confirmacao(
                app.config["ESTADO"],
                app.config["RELOGIO"],
                app.config["REGISTRO"],
                mensagem,
            ),
        },
    )

    return app


if __name__ == "__main__":
    id_agencia = int(os.environ.get("AGENCIA_ID", "0"))
    agencia_config = config.agencia_por_id(id_agencia)

    if agencia_config is None:
        print(f"Agência {id_agencia} não configurada em config.py")
        sys.exit(1)

    if not config.TOKEN_INTERNO:
        print("Defina TOKEN_INTERNO (segredo compartilhado entre as agências).")
        sys.exit(1)

    porta = urlparse(agencia_config["url"]).port

    if config.JWT_SECRET_KEY == "chave-de-desenvolvimento-nao-use-em-producao":
        print("[aviso] JWT_SECRET_KEY está com o valor padrão de .env.example - troque antes de ir além do ambiente local.", flush=True)

    app = criar_app(id_agencia)
    servidor = make_server(os.environ.get("HOST", "127.0.0.1"), porta, app, threaded=True)
    print(f"[Agência {id_agencia}] ouvindo na porta {porta}", flush=True)

    app.config["PARTICIPANTE"].iniciar_resolucao()
    app.config["BULLY"].iniciar_eleicao_em_segundo_plano()
    app.config["BULLY"].iniciar_heartbeat()

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        servidor.server_close()

