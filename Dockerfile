FROM eclipse-temurin:17-jdk-jammy

# --- Python 3.10 ---
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10 \
        python3.10-dev \
        python3-pip \
        procps \
    && ln -sf /usr/bin/python3.10 /usr/bin/python3 \
    && ln -sf /usr/bin/python3.10 /usr/bin/python \
    && rm -rf /var/lib/apt/lists/*

# --- Variáveis de ambiente do Spark ---
ENV PYSPARK_PYTHON=python3
ENV PYSPARK_DRIVER_PYTHON=python3
# Sem rede: força Spark a usar 127.0.0.1 como endereço do driver,
# evitando que o Hadoop tente resolver o hostname do container via DNS externo.
ENV SPARK_LOCAL_IP=127.0.0.1
ENV SPARK_LOCAL_HOSTNAME=localhost

WORKDIR /app

# --- Dependências Python ---
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Código da aplicação ---
COPY . .

RUN chmod +x run.sh

# Ponto de entrada: adiciona "127.0.0.1 <hostname>" ao /etc/hosts em tempo de execução
# para que o Hadoop/log4j resolva o hostname sem DNS externo, e então roda o run.sh.
ENTRYPOINT ["/bin/bash", "-c", "echo \"127.0.0.1 $(hostname)\" >> /etc/hosts && exec ./run.sh \"$@\"", "--"]
