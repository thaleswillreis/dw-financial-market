# dw-financial-market

Pipeline de dados de mercado (Ibovespa) construído com arquitetura **Medallion**
(Bronze → Silver → Gold), orquestrado via **Apache Airflow** e persistido em um
**Data Lakehouse local** (MinIO + Apache Iceberg). Projeto de portfólio focado em
demonstrar competências de **Engenharia de Dados**: ingestão, orquestração,
qualidade de dados, versionamento de esquema e arquitetura de plataforma —
rodando **100% localmente**, sem depender de serviços de nuvem pagos.

> Status: em desenvolvimento ativo. A camada Bronze está completa e validada;
> Silver e Gold estão em construção (veja [Roadmap](#roadmap)).

## Visão geral

O pipeline baixa diariamente a carteira teórica do índice Ibovespa (via
automação no site da B3) e as cotações históricas/intradiárias dos ativos que
a compõem (via `yfinance`), organizando os dados em um Lakehouse local no
padrão Medallion:

- **Bronze** — dados brutos, com colunas de auditoria (`ingested_at`,
  `source`, `batch_id`) para rastreabilidade.
- **Silver** — dados limpos, tipados e deduplicados *(em construção)*.
- **Gold** — métricas de negócio prontas para consumo analítico, como
  retorno diário/acumulado e volatilidade *(em construção)*.

## Arquitetura e stack

| Camada | Ferramenta |
|---|---|
| Ingestão | Python (Selenium para a lista de tickers, `yfinance` para cotações) |
| Processamento | PySpark |
| Orquestração | Apache Airflow (LocalExecutor) |
| Lakehouse | MinIO (armazenamento S3-compatible) + Apache Iceberg (formato de tabela) |
| Catálogo | Iceberg REST Catalog (`apache/iceberg-rest-fixture`) |
| Testes | Pytest |
| Gerenciamento de dependências | [uv](https://docs.astral.sh/uv/) |
| Containers | Docker / Docker Compose |

Todos os serviços rodam via `docker-compose.yml`, permitindo que qualquer
pessoa suba o ambiente completo localmente com um único comando.


## Pré-requisitos

- Docker e Docker Compose
- [uv](https://docs.astral.sh/uv/) (gerenciador de dependências Python)
- Java 17+ instalado localmente (necessário para rodar PySpark fora dos containers)

## Como rodar

1. Clone o repositório e copie o arquivo de variáveis de ambiente:
```bash
   git clone https://github.com/thaleswillreis/dw-financial-market.git
   cd dw-financial-market
   cp .env.example .env
```
2. Ajuste as credenciais no `.env` se desejar (os valores padrão funcionam para
   uso local).
3. Instale as dependências Python:
```bash
   uv sync
```
4. Suba toda a infraestrutura (MinIO, catálogo Iceberg, Airflow):
```bash
   docker compose up -d --build
```
5. Acesse:
   - **Airflow**: http://localhost:8080 (usuário/senha definidos no `.env`)
   - **Console do MinIO**: http://localhost:9001
6. Na interface do Airflow, dispare manualmente as DAGs `bronze_ibov_list` e,
   em seguida, `bronze_ibov_quotes` para popular a camada Bronze pela primeira
   vez. A partir daí, elas rodam automaticamente conforme o agendamento
   configurado (lista 1x/dia; cotações a cada 30 min durante o pregão).

### Rodando os testes

```bash
uv run pytest -v
```

## Decisão de Arquitetura: PySpark como Motor Único de Processamento

O planejamento original deste projeto previa **DuckDB** (para consultas
analíticas rápidas sobre o Lakehouse) e **dbt** (para orquestrar as
transformações de Silver/Gold em SQL declarativo). Ao longo do
desenvolvimento, ambas as escolhas foram revisadas e substituídas por
**PySpark** como motor único, pelos motivos abaixo — documentados aqui para
transparência sobre o processo real de engenharia por trás do projeto.

### Por que o DuckDB foi abandonado

A extensão `duckdb-iceberg` possui uma limitação documentada e, até o
momento, não corrigida: operações de **escrita** em tabelas Iceberg ignoram
o endpoint S3 customizado configurado, tentando construir a URL de destino
seguindo a convenção padrão da AWS (`https://bucket.s3.<região>.amazonaws.com/...`)
mesmo quando o armazenamento é um serviço S3-compatible self-hosted, como o
MinIO usado neste projeto. Isso resulta em falhas de assinatura
(`SignatureDoesNotMatch`) especificamente na escrita de dados — leitura e
operações de catálogo funcionam normalmente. O problema está registrado
publicamente nas issues
[`duckdb/duckdb-iceberg#594`](https://github.com/duckdb/duckdb-iceberg/issues/594)
e [`duckdb/duckdb-iceberg#971`](https://github.com/duckdb/duckdb-iceberg/issues/971)
do repositório oficial.

### Por que o dbt foi abandonado

Sem o DuckDB, a alternativa natural para o dbt seria o adaptador
`dbt-spark`. Antes de investir tempo de implementação, uma pesquisa de
compatibilidade revelou dois riscos relevantes para esta stack específica
(Spark 3.5 + catálogo REST Iceberg nomeado, não-padrão, sobre MinIO):

- O método de conexão `session` do `dbt-spark` (SparkSession local embutida)
  é classificado como **experimental** pelo próprio projeto, com pouca
  documentação/uso real registrado para essa combinação de catálogo.
- O método de conexão `thrift` (via Spark Thrift Server) possui uma issue
  documentada no repositório oficial do Apache Iceberg
  ([`apache/iceberg#12804`](https://github.com/apache/iceberg/issues/12804))
  relatando falha em consultas `SELECT` sobre tabelas Iceberg de um catálogo
  REST nomeado quando executadas via Thrift/JDBC — exatamente o cenário
  deste projeto — mesmo que a mesma consulta funcione normalmente via
  `spark-sql` direto.

### Decisão final

Diante desses riscos concretos, e priorizando a confiabilidade e
reprodutibilidade do projeto (critério essencial para um projeto de
portfólio que precisa rodar de forma consistente na máquina de qualquer
pessoa que clone o repositório), optou-se por consolidar todo o
processamento — ingestão (Bronze), transformação (Silver) e agregação
(Gold) — em **PySpark puro**, eliminando camadas adicionais de
tradução/conectividade (DuckDB, dbt) que introduziam pontos de falha não
plenamente maduros para esta combinação específica de ferramentas.

## Roadmap

- [x] Fase 0 — Fundamentos do repositório
- [x] Fase 1 — Infraestrutura local (MinIO, Iceberg, Airflow)
- [x] Fase 2 — Camada Bronze (ingestão inicial e incremental, testes, DAGs)
- [ ] Fase 3 — Camada Silver (limpeza/transformação via PySpark)
- [ ] Fase 4 — Camada Gold (métricas de negócio)
- [ ] Observabilidade (Prometheus + Grafana)
- [ ] Dashboard (Streamlit)

## Licença

*(a definir)*

## Autor

Thales Reis