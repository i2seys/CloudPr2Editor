import json
from hashlib import sha256

from .models import Document


class Conflict(Exception):
    """версия пользователя не совпадает с текущей версией документа"""


class State:
    """Состояние документа на одном узле"""
    def __init__(self, document=None):
        self.document = document if document is not None else Document("", 1)
        # hash нужен чтобы в случае рассинхрона бекендов cometbft определил проблемный хост
        # при расхождении хешей один из узлов не проголосует за предложенный блок
        # в кластере из 3 cometbft это заблокирует правки документа
        self.app_hash = b"" if document is None else sha256(json.dumps(document.asdict()).encode()).digest()

    def check_version(self, base_version):
        """Если правки идут на устаревшую версию документа - отклоняем"""
        if base_version != self.document.version:
            raise Conflict

    def prepare(self, new_text: str, version_before_change: int) -> dict:
        """Проверить версию и вернуть словарь с исходной версией и новым текстом."""
        self.check_version(version_before_change)
        return {
            "baseVersion": version_before_change,
            "text": new_text,
        }

    def execute(self, tx: bytes) -> "State":
        """Повторно проверить версию при исполнении транзакции и вернуть состояние документа"""
        command = json.loads(tx)
        self.check_version(command["baseVersion"])
        if command["text"] == self.document.text:
            return self
        return State(Document(command["text"], self.document.version + 1))
