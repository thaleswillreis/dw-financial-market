FROM apache/airflow:3.3.1

USER root

# Java é necessário para o PySpark (JVM). openjdk-17 é compatível com Spark 3.5.
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jdk-headless \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"

USER airflow

# Versão travada para bater com o que já validamos localmente (Tarefa 6).
RUN pip install --no-cache-dir "pyspark>=3.5.0,<3.6.0"