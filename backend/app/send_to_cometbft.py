import json
import os
from base64 import b64encode
from urllib.request import Request, urlopen


def send_to_cometbft(tx: dict) -> int:
    """
    :param tx: Транзакция с полным текстом и исходной версией
    :return: Код исполнения транзакции
    """
    encoded_tx = b64encode(json.dumps(tx).encode()).decode()
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        # готовим транзакцию для Cometbft и ждем, пока он согласует её с остальными узлами и сообщит, когда её выполнять
        "method": "broadcast_tx_commit",
        "params": {"tx": encoded_tx},
    }
    request = Request(os.environ["COMET_RPC"], json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    # После этого вызова ждем ответ в методе CheckTx
    with urlopen(request, timeout=15) as response:
        result = json.load(response)["result"]
    return result["tx_result"].get("code", 0)
