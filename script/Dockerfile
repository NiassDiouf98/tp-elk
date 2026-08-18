FROM python:3.12-slim

WORKDIR /app

COPY generate_logs.py .

RUN mkdir -p /app/logs

CMD ["python", "generate_logs.py"]