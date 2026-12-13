"""Тут хранится просто рабочий документ (в оперативке) - на всех хостах одинаковый благодаря cometbft"""
class Document:
    def __init__(self, text, version):
        self.text = text
        self.version = version

    def asdict(self):
        return {"text": self.text, "version": self.version}


