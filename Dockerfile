FROM python:3.12-slim
WORKDIR /app
COPY gridwatch gridwatch
COPY sql sql
ENTRYPOINT ["python","-m","gridwatch.pipeline"]
