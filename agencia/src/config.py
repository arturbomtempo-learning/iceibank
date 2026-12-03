import os

from dotenv import load_dotenv

load_dotenv()

OFFSET = 35

NUMERO_AGENCIAS = 3
PORTA_BASE = int(os.environ.get("PORTA_BASE", str(4000 + OFFSET)))

HOSTS = os.environ.get("AGENCIAS_HOSTS", "localhost,localhost,localhost").split(",")

DATA_DIR = os.environ.get(
    "DATA_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
)
USUARIOS_DIR = os.environ.get("USUARIOS_DIR", DATA_DIR)

TOKEN_INTERNO = os.environ.get("TOKEN_INTERNO", "")

try:
    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
except KeyError as erro:
    raise RuntimeError(
        "JWT_SECRET_KEY não definido. Copie agencia/.env.example para agencia/.env "
        "(mesmo valor nas 3 agências) antes de subir o servidor."
    ) from erro

AGENCIAS = [
    {
        "id": id_agencia,
        "url": os.environ.get(
            f"AGENCIA_URL_{id_agencia}", f"http://{HOSTS[id_agencia]}:{PORTA_BASE + id_agencia}"
        ),
    }
    for id_agencia in range(NUMERO_AGENCIAS)
]

ORIGENS_PERMITIDAS = os.environ.get(
    "ORIGENS_PERMITIDAS", r"http://localhost:\d+,http://127\.0\.0\.1:\d+"
).split(",")


def agencia_responsavel(id_conta):
    return id_conta % NUMERO_AGENCIAS


def agencia_por_id(id_agencia):
    for agencia in AGENCIAS:
        if agencia["id"] == id_agencia:
            return agencia
    return None
