FROM apache/airflow:3.3.1-python3.11

USER root

# Java (PySpark) + Chromium (Selenium, usado pelo ibov_list)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        openjdk-17-jdk-headless \
        chromium \
        chromium-driver \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"

USER airflow

WORKDIR /opt/airflow/project

# Copia o código-fonte e os arquivos de manifesto do projeto para dentro
# da imagem (README.md é exigido pelo hatchling, referenciado no
# pyproject.toml).
COPY --chown=airflow:0 pyproject.toml README.md ./
COPY --chown=airflow:0 src ./src

# Instala o pacote market_data e todas as dependências declaradas no
# pyproject.toml (pandas, pyspark, selenium, yfinance, etc.) em um só passo.
RUN pip install --no-cache-dir .
RUN pip install --no-cache-dir "pyspark>=3.5.0,<3.6.0" statsd