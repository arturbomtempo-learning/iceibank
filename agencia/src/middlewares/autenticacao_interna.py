from functools import wraps

from flask import jsonify, request

import config


def requer_token_interno(view_func):
    @wraps(view_func)
    def rota_interna(*args, **kwargs):
        if request.headers.get("x-token-interno") != config.TOKEN_INTERNO:
            return jsonify({"erro": "Token interno ausente ou inválido."}), 401

        return view_func(*args, **kwargs)

    return rota_interna
