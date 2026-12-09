FROM python:3.12-slim
WORKDIR /app
COPY --chown=10001:10001 . .
RUN pip install --no-cache-dir -r requirements.txt     && useradd --uid 10001 --create-home fresherflow
USER fresherflow
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
