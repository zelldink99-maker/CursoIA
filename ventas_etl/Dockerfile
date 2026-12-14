FROM node:22-alpine AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --uid 10001 --create-home ventas \
    && mkdir /datos && chown ventas /datos
COPY *.py ./
COPY --from=legado logica.py ./logica.py
COPY --from=legado seguridad.py ./seguridad.py
COPY docs/manual_operacion.md ./docs/manual_operacion.md
COPY migrations/ migrations/
COPY --from=web /web/dist ./static
USER ventas
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8090"]

