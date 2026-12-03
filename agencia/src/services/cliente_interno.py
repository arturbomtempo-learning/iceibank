import requests

import config

cliente_interno = requests.Session()
cliente_interno.headers.update({"x-token-interno": config.TOKEN_INTERNO})
