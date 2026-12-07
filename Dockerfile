FROM python:3.10-slim

# --- Dependências de sistema: JDK 17 e utilitários ---
RUN apt-get update && apt-get install -y --no-install-recommends \
        openjdk-17-jdk-headless \
        procps \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="$JAVA_HOME/bin:$PATH"

# --- Variáveis de ambiente do Spark ---
ENV PYSPARK_PYTHON=python3
ENV PYSPARK_DRIVER_PYTHON=python3

WORKDIR /app

# --- Dependências Python ---
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Código da aplicação ---
COPY . .

RUN chmod +x run.sh

ENTRYPOINT ["./run.sh"]
