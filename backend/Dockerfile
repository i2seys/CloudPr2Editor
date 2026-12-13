FROM python:3.12-slim
WORKDIR /app
# т.к только одна зависимость - можно без requirements.txt
RUN pip install --no-cache-dir grpcio-tools==1.71.0
COPY . .
# Запускает генератор Python-кода из файла abci.proto
#В результате создаются два файла:
# abci_pb2.py
# abci_pb2_grpc.py
# grpc_tools.protoc запускатор для генерации
RUN python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. abci.proto
CMD ["python", "-m", "app.main"]
