import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

import config

for agencia in config.AGENCIAS:
    print(f"\n=== Agência {agencia['id']} ({agencia['url']}) ===")

    try:
        resposta = requests.get(
            f"{agencia['url']}/2pc/transacoes",
            headers={"x-token-interno": config.TOKEN_INTERNO},
            timeout=2,
        )

        if not resposta.ok:
            print(f"  resposta {resposta.status_code} (token interno correto?)")
            continue

        dados = resposta.json()
        coordenacoes = dados["coordenacoes"]
        participacoes = dados["participacoes"]

        for c in coordenacoes:
            outbox = ""
            if "evento" in c:
                outbox = "  comprovante=" + ("PUBLICADO" if c.get("eventoPublicado") else "PENDENTE")
            print(f"  [coordenador] {c['txId'][:8]}  estado={c['estado']}  decisao={c['decisao']}{outbox}")

        for p in participacoes:
            operacao = p["operacao"]
            print(
                f"  [participante] {p['txId'][:8]}  {operacao['tipo']} conta {operacao['idConta']} "
                f"valor {operacao['valor']}  estado={p['estado']}"
            )

        if len(coordenacoes) + len(participacoes) == 0:
            print("  (nenhuma transação)")
    except (requests.RequestException, ValueError):
        print("  fora do ar")
