from concurrent.futures import ThreadPoolExecutor

import grpc
import abci_pb2 as pb
import abci_pb2_grpc as rpc

from .service import Conflict, State


# Эти методы дергает CometBFT
class Application(rpc.ABCIServicer):
    def __init__(self):
        """Инициализировать пустой документ на высоте 0."""
        self.committed = (0, State())

    # --- 1 ---
    def CheckTx(self, request, context):
        # дополнительная проверка перед добавлением в mempool и распространением транзакции на все узлы cometbft
        # Mempool (Memory Pool) — локальная очередь транзакций, ожидающих включения в блок
        # отвечает на вопрос "можно ли добавить конкретную транзакцию в очередь?"
        return pb.Result()

    # --- 2. ---
    def PrepareProposal(self, request, context):
        # отвечает на вопрос "какие транзакции из очереди мы хотим предложить остальным узлам для выполнения и в каком порядке?"
        # когда накапливаются изменения в mempool - выбирается какой-то узел cometbft - он становится proposer (он предлагает proposal - блок) -
        # берет свой блок накопленных транзакций из mempool и отправляет на свой узел с бизнес логикой запрос на упорядочивание операций
        # у нас может быть логика: выполнения в определенном порядке, выполнения батчами, выполнения по другим критериям и т.п
        # (учитывая, что накопленные транзакции могут между узлами отличаться в количестве и в порядке - гарантий нет)
        # при текущем лимите размера блока CometBFT уже отобрал подходящие транзакции
        return pb.Transactions(txs=request.txs)
        # после отправки узлы cometbft проверяют блок еще раз на валидность внутри себя

    # --- 3. ---
    def ProcessProposal(self, request, context):
        # cometbft спрашивает "мне предложили выполнить транзакции в таком порядке - это ок для тебя?"
        # каждый узел cometbft через этот метод опрашивает свой python хост с бизнес логикой
        # если все статусы ок - начинается обработка, если нет - отклонение и всё снова по кругу
        return pb.Decision(status=1)
        # после получения всеми узлами ОК начинается голосование валидаторов за предложенный блок

    # --- 4. ---
    def FinalizeBlock(self, request, context):
        # тут приложение должно выполнить все транзакции блока в порядке, в котором их передал cometbft, и вычислить новое состояние приложения
        # отвечает на вопрос "какое состояние документа получится, если выполнить все согласованные транзакции?"
        # при этом сами данные не применяются - аналог [start transaction; update; commit;]
        #                                                                         ^
        #                                                                         мы тут - не коммитим
        # это надо для дополнительной согласованности чтобы избежать неконсистентности после выполнения коммита
        state = self.state
        results = []
        for tx in request.txs:
            try:
                state = state.execute(tx)
                code = 0
            except Conflict:
                code = 409
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
                code = 500
            results.append(pb.Result(code=code))
        self.pending = (request.height, state)
        return pb.BlockResult(tx_results=results, app_hash=state.app_hash)

    # --- 5. ---
    def Commit(self, request, context):
        # наконец-то коммит записи
        self.committed = self.pending
        return pb.Empty()

    def Echo(self, request, context):
        return pb.EchoMessage(message=request.message)

    def Flush(self, request, context):
        return pb.Empty()

    def Info(self, request, context):
        height, state = self.committed
        return pb.InfoResult(last_block_height=height, last_block_app_hash=state.app_hash)

    def InitChain(self, request, context):
        return pb.Empty()


    @property
    def state(self):
        """Вернуть состояние последнего зафиксированного блока."""
        return self.committed[1]



def start_abci(application: Application):
    """Подключить приложение к gRPC на порту 26658 и вернуть запущенный сервер."""
    server = grpc.server(ThreadPoolExecutor(), options=[("grpc.max_receive_message_length", 32 << 20)])
    rpc.add_ABCIServicer_to_server(application, server)
    server.add_insecure_port("0.0.0.0:26658")
    server.start()
    return server
