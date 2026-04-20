FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python (requirements.txt en raíz del build context)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente desde backend/src/ → /app/
COPY backend/src/ .

# config.json se monta como volumen en runtime en /config.json
# (config_service.py lo busca 4 niveles arriba desde /app/application/ → /)
# Copiamos un config por defecto para el build; el volumen lo sobreescribe en runtime
COPY config.json /config.json

# Crear directorio de logs
RUN mkdir -p /app/logs

EXPOSE 8080

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
