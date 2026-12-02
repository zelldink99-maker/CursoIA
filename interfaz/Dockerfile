FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY main.py interfaz/main.py

RUN useradd --no-create-home --uid 10001 app
USER app
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud', timeout=2)" || exit 1

CMD ["uvicorn", "interfaz.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
