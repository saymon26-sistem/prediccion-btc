# Etapa 1: compila el frontend (Vue) a archivos estáticos
FROM node:22-alpine AS web
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build            # deja el resultado en /app/static

# Etapa 2: imagen final con Python, la API y el modelo
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /proyecto
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

COPY config/ config/
COPY src/ src/
COPY app/ app/
COPY models/modelo_btc.json models/metadatos.json models/
COPY reports/figures/ reports/figures/
COPY --from=web /app/static app/static

ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
