FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt     && useradd --uid 10001 --create-home fresherflow
COPY app app
COPY alembic alembic
COPY alembic.ini .
USER fresherflow
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
