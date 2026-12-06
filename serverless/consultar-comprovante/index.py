import json
import os

import boto3
from botocore.config import Config

BUCKET = os.environ.get("BUCKET", "iceibank-comprovantes")
TABELA = os.environ.get("TABELA", "comprovantes")
ENDPOINT = os.environ.get("AWS_ENDPOINT_URL")

s3 = boto3.client("s3", config=Config(s3={"addressing_style": "path"}) if ENDPOINT else None)
dynamo = boto3.client("dynamodb")


def _resposta(status, corpo):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": json.dumps(corpo, ensure_ascii=False),
    }


def handler(event, context):
    tx_id = (event.get("pathParameters") or {}).get("txId")

    if not tx_id:
        return _resposta(400, {"erro": "Informe o txId na rota /comprovantes/{txId}."})

    item = dynamo.get_item(TableName=TABELA, Key={"txId": {"S": tx_id}}).get("Item")

    if item is None:
        return _resposta(404, {"erro": "Comprovante não encontrado.", "txId": tx_id})

    objeto = s3.get_object(Bucket=BUCKET, Key=f"comprovantes/{tx_id}.json")

    return _resposta(200, json.loads(objeto["Body"].read()))
