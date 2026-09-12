# Data Lakehouse

Projeto 'end-to-end' de um Data Lakehouse demonstrativo contendo dados do mercado financeiro (Ibovespa). O pipeline de dados é construído com arquitetura **Medallion**(Bronze → Silver → Gold), alimentado via automação, orquestrado via **Apache Airflow** e persistido em um **Data Lakehouse** local (MinIO + Apache Iceberg). Inclui ainda **observabilidade** (Prometheus + Grafana), um **dashboard** interativo (Streamlit) e uma **API** de consulta (FastAPI). Um projeto de portfólio focado em demonstrar competências de **Engenharia de Dados, Automação e Engenharia de Software** — rodando **100% localmente** via Docker, usanso tecnologias consolidadas no mercado mas sem depender de serviços de nuvem pagos.

## Sumário

- [Data Lakehouse](#data-lakehouse)
  - [Sumário](#sumário)
  - [Descrição do Projeto](#descrição-do-projeto)
  - [Acesso aos Serviços](#acesso-aos-serviços)
  - [Tecnologias Utilizadas](#tecnologias-utilizadas)
  - [Fases do Projeto](#fases-do-projeto)
  - [Como Reproduzir](#como-reproduzir)
    - [Pré-requisitos](#pré-requisitos)
    - [Passo a passo](#passo-a-passo)
    - [Rodando os testes](#rodando-os-testes)
  - [Problemas Enfrentados](#problemas-enfrentados)
  - [Resultados Obtidos](#resultados-obtidos)
  - [Melhorias Futuras / Próximos Passos](#melhorias-futuras--próximos-passos)
  - [Licença](#licença)
  - [Contribuindo](#contribuindo)

## Descrição do Projeto

![DataLakehouse](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/DataLakehouse.png)

O pipeline baixa diariamente a carteira teórica do índice Ibovespa (via
automação no site da B3) e as cotações históricas/intradiárias dos ativos que
a compõem (via `yfinance`), organizando os dados em um Lakehouse local no
padrão Medallion:

- **Bronze** — dados brutos, com colunas de auditoria (`ingested_at`,
  `source`, `batch_id`) para rastreabilidade.
- **Silver** — dados limpos, tipados e deduplicados, com tratamento explícito
  de anomalias de negócio (ex: ativos com negociação temporariamente
  suspensa na B3).
- **Gold** — métricas de negócio prontas para consumo analítico: retorno
  diário, retorno acumulado e volatilidade móvel por ativo.

Sobre essa base, o projeto oferece três formas de consumo: um **dashboard**
interativo, uma **API** de consulta leve, e **dashboards de observabilidade**
sobre a saúde do próprio pipeline.

Painel do MinIO
![MinIO](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/minio.png)

## Acesso aos Serviços

Depois de subir o ambiente (veja [Como Reproduzir](#como-reproduzir)), os
seguintes serviços ficam disponíveis no navegador:

| Serviço | Endereço | Login |
|---|---|---|
| **Dashboard** (Streamlit) | http://localhost:8501 | — |
| **API** — endpoints | http://localhost:8000 | — |
| **API** — documentação interativa (Swagger) | http://localhost:8000/docs | — |
| **Airflow** (orquestração) | http://localhost:8080 | `admin` / valor de `AIRFLOW_WWW_PASSWORD` no `.env` |
| **MinIO Console** (Lakehouse) | http://localhost:9001 | valores de `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` no `.env` |
| **Grafana** (observabilidade) | http://localhost:3000 | valores de `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` no `.env` |
| **Prometheus** (métricas brutas) | http://localhost:9090 | — |

*(O catálogo REST Iceberg, na porta 8181, também fica exposto, mas é uma API interna sem interface visual — não é feito para acesso via navegador.)*

## Tecnologias Utilizadas

- **Python** — linguagem principal de todo o pipeline, desde a ingestão até a API.

- **PySpark** — motor único de processamento distribuído, usado em todas as camadas (Bronze, Silver, Gold) e no dashboard. Adotado após tentativas com DuckDB e dbt (veja [Problemas Enfrentados](#problemas-enfrentados)).

- **Apache Airflow** — orquestra e agenda todas as cargas (lista de tickers, cotações, transformações Silver/Gold), com DAGs independentes por frequência de atualização.

- **Apache Iceberg** — formato de tabela do Lakehouse, com catálogo REST próprio, garantindo versionamento de schema e transações ACID sobre o armazenamento local.

- **MinIO** — armazenamento de objetos compatível com S3, usado como camada física do Lakehouse.

- **PyIceberg** — biblioteca Python pura (sem JVM) usada exclusivamente pela API, para leituras pontuais de baixa latência — mais leve que o PySpark para esse caso de uso.

- **FastAPI** — expõe os dados da camada Gold/Silver via endpoints REST, com documentação interativa gerada automaticamente.

- **Streamlit + Plotly** — dashboard interativo com visão por ativo (candlestick, retornos), ranking diário e ranking de valorização acumulada.

- **Selenium** — automatiza o download da carteira teórica do Ibovespa direto do site da B3.

- **Yfinance** — fonte das cotações históricas e intradiárias dos ativos.

- **Prometheus + Grafana + StatsD Exporter** — coleta e visualização de métricas customizadas do pipeline (linhas processadas, duração, sucesso/falha) e métricas nativas do Airflow.

- **PostgreSQL** — banco de metadados interno do Airflow.

- **Docker / Docker Compose** — orquestra todos os serviços do projeto em containers, permitindo rodar tudo localmente com um único comando.

- **UV** — gerenciador de dependências e ambientes virtuais do projeto.

- **Pytest** — testes unitários das camadas Bronze, Silver e Gold (lógica de transformação e regras de qualidade de dados).

## Fases do Projeto

- **Fase 0 — Fundamentos do repositório**: estrutura de pastas, configuração do `uv`/`pyproject.toml`, gestão de segredos via `.env`.
- **Fase 1 — Infraestrutura local**: MinIO, catálogo REST Iceberg e Airflow, todos via Docker Compose.
- **Fase 2 — Camada Bronze**: ingestão da lista de tickers (Selenium) e das cotações (yfinance), com carga inicial e incremental, testes unitários e DAGs agendadas.
- **Fase 3 — Camada Silver**: limpeza, tipagem e deduplicação dos dados, com tratamento explícito de negociações suspensas.
- **Fase 4 — Camada Gold**: cálculo de retorno diário, retorno acumulado e volatilidade móvel por ativo.
- **Fase 5 — Observabilidade**: métricas customizadas do pipeline expostas via Prometheus, visualizadas em um dashboard Grafana pré-configurado.
- **Fase 6 — Visualização**: dashboard Streamlit com 3 páginas (visão por ativo, ranking diário, ranking semestral).
- **Fase 7 — Visualização**: *-- Não implementada --*
- **Fase 8 — Visualização**: *-- Não implementada --*
- **Fase 9 — API**: endpoints de consulta REST sobre a camada Gold/Silver, usando PyIceberg.
- **Fase 10 — Documentação**: versão final do README, inclusão de licenças e revisão de comentários de código.

*(As Fases 7 e 8 do roteiro original não foram implementadas — veja [Melhorias Futuras](#melhorias-futuras--próximos-passos).)*

## Como Reproduzir

### Pré-requisitos

| Ferramenta | Linux (Debian/Ubuntu) | Windows |
|---|---|---|
| **Git** | `sudo apt install git` | `winget install Git.Git` |
| **Docker + Docker Compose** | `sudo apt install docker.io docker-compose-plugin` (ou [Docker Engine oficial](https://docs.docker.com/engine/install/)) | [Docker Desktop](https://www.docker.com/products/docker-desktop/) com backend **WSL2** habilitado |
| **UV** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `powershell -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| **Java 17** | `sudo apt install openjdk-17-jdk` — **se não disponível** (ex: Debian 13/Trixie), use o repositório oficial [Eclipse Temurin](https://adoptium.net) (veja abaixo) | `winget install EclipseAdoptium.Temurin.17.JDK` ou instalador em [adoptium.net](https://adoptium.net) |

> [!IMPORTANT]
> **Nota importante sobre o Java:** este projeto usa **PySpark 3.5.x**, testado oficialmente até o **Java 17** — versões mais novas (21+) causaram instabilidades reais durante o desenvolvimento (veja [Problemas Enfrentados](#problemas-enfrentados)). Confirme a versão com `java -version` antes de prosseguir.

```bash
# Instalação em distros Linux que removeram o `jdk-17` dos repositórios padrão (ex: Debian 13/Trixie):

sudo apt update && sudo apt install -y wget gpg
sudo mkdir -p /etc/apt/keyrings
wget -qO - https://packages.adoptium.net/artifactory/api/gpg/key/public | sudo tee /etc/apt/keyrings/adoptium.asc
echo "deb [signed-by=/etc/apt/keyrings/adoptium.asc] https://packages.adoptium.net/artifactory/deb $(awk -F= '/^VERSION_CODENAME/{print $2}' /etc/os-release) main" | sudo tee /etc/apt/sources.list.d/adoptium.list
sudo apt update && sudo apt install -y temurin-17-jdk
```

> **Recomendação para Windows:** rodar o projeto dentro do **WSL2** (Ubuntu) é mais consistente do que no PowerShell nativo — os comandos deste README assumem um shell Unix (`bash`).

### Passo a passo

1. Clone o repositório:
```bash
   git clone https://github.com/thaleswillreis/dw-financial-market.git
   cd dw-financial-market
```

2. Copie o arquivo de variáveis de ambiente e ajuste o `JAVA_HOME` para o caminho da sua instalação:
```bash
   cp .env.example .env
```
  > [!NOTE]
  > Descubra o caminho com `update-alternatives --list java` (Linux) ou localizando a pasta de instalação (Windows/WSL2), e edite a variável `JAVA_HOME` no `.env`.

3. Instale as dependências Python:
```bash
   uv sync --all-extras
```

4. Suba toda a infraestrutura (isso constrói as imagens customizadas do Airflow, Dashboard e API — pode levar alguns minutos na primeira vez):
```bash
   docker compose up -d --build
```

1. Acesse o **Airflow** (http://localhost:8080) e dispare manualmente as DAGs, **nessa ordem**, para popular o Lakehouse pela primeira vez:

      bronze_ibov_list → bronze_ibov_quotes → silver_ibov_list → silver_ibov_quotes → gold_ibov_returns

   A partir daí, cada DAG roda automaticamente conforme seu agendamento.

Painel de DAGs do Airflow
![Airflow](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/airflow.png)

1. Explore o **Dashboard** (http://localhost:8501) e a **API** (http://localhost:8000/docs).

Dashboard
![Dashboard](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/dashboard.png)

Documentação da API
![DocAPI](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/apidoc.png)

### Rodando os testes

```bash
   uv run pytest -v
```

## Problemas Enfrentados

O desenvolvimento envolveu diversas mudanças de tecnologia e depurações não
triviais — documentadas aqui por transparência sobre o processo real de
engenharia por trás do projeto:

- **DuckDB**: a extensão `duckdb-iceberg` ignora o endpoint S3
  customizado em operações de **escrita**, causando falhas de assinatura
  contra o MinIO (issues
  [`duckdb-iceberg#594`](https://github.com/duckdb/duckdb-iceberg/issues/594) e
  [`#971`](https://github.com/duckdb/duckdb-iceberg/issues/971)). A solução adotada foi a substituição do motor de consultas para PySpark que apesar de superdimensionado para o porte do projeto, se saiu muito bem nesta tarefa.
- **dbt**: sem o DuckDB, o adaptador `dbt-spark` seria necessário.
  Em uma pesquisa prévia de compatibilidade entre as ferramentas revelou que o método `session` é experimental e o método
  `thrift` tem uma issue documentada
  ([`apache/iceberg#12804`](https://github.com/apache/iceberg/issues/12804))
  de falha em `SELECT` sobre catálogos REST nomeados — exatamente nosso
  cenário. Todo o processamento foi consolidado em **PySpark** puro.
- **Airflow 3.x — mudanças de arquitetura**: o "webserver" foi renomeado para
  `api-server`, e um novo componente obrigatório (`dag-processor`) passou a
  existir. Foi necessário configurar explicitamente o `FabAuthManager` (o
  padrão mudou para um gerenciador mais simples, incompatível com o comando
  `airflow users create`), a `EXECUTION_API_SERVER_URL` (comunicação
  interna entre containers) e um `JWT_SECRET` fixo (evitando erro de
  assinatura entre scheduler e api-server).
- **Catálogo Iceberg não persistente**: o catálogo REST usava, por padrão,
  um banco SQLite **em memória** — qualquer reinício do ambiente apagava o
  índice de tabelas (os dados físicos no MinIO sobreviviam, mas ficavam
  "invisíveis"). O problema foi facilmente corrigido apontando o SQLite para um arquivo em disco, num volume Docker persistente.
- **Crash de JVM (bug do HotSpot)**: quando testamos um job mais complexo (Window Functions + regex) disparava uma condição de corrida rara e conhecida no HotSpot
  (`Symbol::decrement_refcount`), independente da versão do Java. O problema intermitente foi mitigado desativando o *Whole-Stage Codegen* do Spark.
- **Java 17 indisponível no Debian 13**: a distro removeu o pacote dos
  repositórios padrão — resolvido com o repositório oficial Eclipse Temurin.
- **Imagens Docker duplicadas**: os 4 serviços do Airflow, sem uma tag
  `image:` explícita, geravam builds separados e redundantes (~3GB cada) a
  cada `docker compose up --build`, esgotando espaço em disco. é um problema simples mas que requer cuidado em máquinas com poucos recursos.
- **Escolha do PyIceberg para a API**: apesar de muito robusto o PySpark se mostrou lento como motor de busca para alimentar a API. Em vez de reaproveitar o PySpark (mais pesado e lento para consultas pontuais), a API passou a usar PyIceberg — uma
  biblioteca Python pura, sem JVM, mais adequada a esse caso de uso.

## Resultados Obtidos

- Pipeline de dados completo (Bronze → Silver → Gold) funcionando
  ponta a ponta, 100% local, sem nenhuma dependência de nuvem paga.
- Orquestração automatizada via Airflow, com cargas inicial e incremental,
  agendamentos distintos por frequência de atualização de cada fonte.
- Qualidade de dados garantida por verificações embutidas no próprio código
  (colunas críticas vs. tolerantes a nulo, unicidade, positividade),
  cobertas por testes unitários.
- Observabilidade real do pipeline (métricas de linhas processadas, duração
  e sucesso/falha) visualizada em um dashboard Grafana pronto para uso.
- Duas camadas de consumo dos dados: um dashboard interativo (Streamlit) e
  uma API REST leve (FastAPI + PyIceberg), cada uma usando a ferramenta mais
  adequada ao seu caso de uso.
- Documentação transparente das decisões de arquitetura, incluindo
  reversões de tecnologia justificadas tecnicamente.

Postman
![Postman](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/postman.png)

Grafana
![Grafana](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/grafana.png)

Prometheus
![Prometheus](https://raw.githubusercontent.com/thaleswillreis/dw-financial-market/main/docs/prometheus.png)

## Melhorias Futuras / Próximos Passos

- **Segunda fonte de dados**: ingestão de cotações de câmbio (USD/EUR), cotação de Commodities, derivativos e outros índices Amplos, índices Setoriais e índices de Dividendos provenientes de outras APIs.
  cálculo do Ibovespa Dolarizado, unindo múltiplas fontes na camada Gold.
- **Fase 7 — Deploy didático**: fase inicialmente prevista mas não implementada devido ao grau de dificuldade imposto a possíveis tentativas de reproduzir o projeto por outros usuários. Previa um manifestos Kubernetes e um esboço de GitOps
  (ArgoCD), como demonstração conceitual — não como substituto do Docker
  Compose para uso local.
- **Fase 8 — CI/CD**: pipeline de integração contínua (GitHub Actions) para
  rodar lint e testes automaticamente a cada push. Como é uma funcionalidade mais voltada ao DevOps foi convertida para melhoiras futuras.
- **Testes automatizados para a API**: cobertura via `pytest` +
  `TestClient` do FastAPI (validada manualmente via Postman).
- **Expiração automática de snapshots antigos do Iceberg**, hoje feita via
  script manual (`scripts/expire_snapshots.py`).

## Licença

Este projeto está licenciado sob a Licença MIT — veja abaixo:

MIT License

Copyright (c) 2026 Thales Reis

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


## Contribuindo

Este é um projeto de portfólio pessoal, mas sugestões, correções e ideias são
muito bem-vindas! Sinta-se à vontade para:

- Abrir uma [issue](../../issues) relatando bugs ou sugerindo melhorias.
- Enviar um Pull Request com correções ou novas funcionalidades.
- Usar este projeto como referência para o seu próprio aprendizado.

Qualquer contribuição será revisada com carinho. Obrigado por dar uma olhada no projeto!