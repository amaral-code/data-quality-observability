# data-quality-observability

[![CI](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml)

**PT** · [EN](#english)

Contratos de dados para as 3 tabelas que sustentam a receita da NovaTech (oportunidades, contas e assinaturas). As validações rodam todo dia, avisam no Slack ou por e-mail quando algo quebra e guardam um histórico de qualidade. Os dados são sintéticos, do [gerador](https://github.com/amaral-code/novatech-data-generator) (projeto 01).

## Problema

- O [warehouse em dbt](https://github.com/amaral-code/dbt-novatech-warehouse) (07) testa linha a linha o que foi construído.
- O [pipeline Airflow](https://github.com/amaral-code/airflow-revops-pipeline) (08) recusa tabela vazia.

Mas ninguém respondia: **a carga de hoje chegou? veio inteira? está igual ao que se combinou? como estava na semana passada?** O erro só aparecia quando alguém estranhava o painel.

## Solução

```mermaid
flowchart LR
    C[carga 5h] --> V[3 contratos Soda<br/>44 validações] --> H[histórico]
    V -->|falhou| A[aviso Slack / e-mail<br/>nova ou continua]
    H --> R[relatório de 30 dias]
```

| Contrato | Dono | Validações |
| --- | --- | --- |
| [`oportunidades`](contratos/oportunidades.yml) | RevOps | 15: schema, volume, frescor, chave, conta existe, etapa e tipo, valor de R$ 1 a R$ 500 mil, fechada com data |
| [`contas`](contratos/contas.yml) | Vendas | 15: schema, volume, frescor, chave, **uma conta por lead**, setor, porte, UF, funcionários |
| [`assinaturas`](contratos/assinaturas.yml) | Financeiro | 14: schema, volume, frescor, chave, conta e oportunidade existem, MRR de R$ 1 a R$ 10 mil, cancelada com fim |

- **Frescor:** a carga tem menos de 2 h quando a checagem roda às 6h.
- **Volume:** a tabela não encolhe e não cresce mais de 1% sobre a última contagem aprovada.
- **Aviso:** um por dia, só com o que falhou. O que já falhava ontem aparece como "continua". Só envia com `SLACK_WEBHOOK_URL` ou `SMTP_*` no ambiente; sem eles, grava em [`alertas/`](alertas).
- **Agenda:** a [DAG](dags/qualidade_diaria.py) roda às 6h30, depois da carga do projeto 08: `verificar → avisar → relatório`.

Ferramenta: **Soda Core 4** (contratos em YAML) sobre DuckDB, sem Soda Cloud. Os testes dbt continuam no projeto 07; aqui não se refaz o que ele já faz. Detalhes em [docs/decisoes.md](docs/decisoes.md).

## Resultado

Novembro de 2026 foi reproduzido dia a dia, com o estado de cada fim de dia, e 13 incidentes foram plantados em dias fixos ([`dq/incidentes.py`](dq/incidentes.py)). Relatório completo: [relatorio/qualidade.md](relatorio/qualidade.md).

![grade](relatorio/grade.png)

| | |
| --- | --- |
| incidentes no alcance pegos no próprio dia | **11 de 11** |
| alarmes falsos nos 17 dias limpos | **0** |
| checagens no histórico | 1.321 |
| avisos enviados | 11 (o 2º dia da carga pela metade saiu como "continua") |
| tempo dos 3 contratos num dia | 1,2 s |

**Os contratos pegaram** carga que não chegou, tabela pela metade, conta duplicada, valor em branco, MRR em centavos, etapa nova sem aviso, assinatura de conta inexistente, coluna renomeada, cidade em branco e cancelada sem data de fim.

**Dois incidentes foram plantados para escapar, e escaparam:**
- **MRR trocado entre duas assinaturas:** os dois valores continuam válidos. Só a conciliação com o faturamento, no projeto 07, pega.
- **Carga de ontem republicada com o horário de hoje:** o frescor olha a hora da carga, e o volume aceita dia sem venda nova.

**Contra uma sujeira que não fui eu que plantei.** O gerador suja 1.736 contas e registra o que sujou:

| Defeito | Registrado | Achado |
| --- | --- | --- |
| conta duplicada | 83 | **83 pelo lead de origem, 0 pela chave** (a cópia ganha chave nova) |
| cidade em branco | 66 | 68 (2 são cópias de contas sem cidade) |

Uma regra de "chave única" sozinha teria deixado passar as 83.

### Por que o limite de volume é 1%

[`dq/volume.py`](dq/volume.py) mede o crescimento natural das 3 tabelas em novembro e testa limites candidatos ([`relatorio/volume.csv`](relatorio/volume.csv)):

| Limite ao dia | Dias limpos com alarme falso | Carga extra que passa sem alarme |
| ---: | ---: | ---: |
| 0,25% | 4 de 30 | até 0,25% |
| 0,5% | 1 de 30 | até 0,5% |
| **1%** | **0 de 30** | **até 1%** (cerca de 19 oportunidades) |
| 2% | 0 de 30 | até 2% |

O maior crescimento natural de um dia foi 0,56%. 1% é o menor limite sem alarme falso, e o preço dele está na última coluna.

## Como rodar

```bash
pip install -r requirements.txt
python -m dq simular            # 30 dias: histórico, avisos e relatório
python -m dq dia 2026-11-30     # um dia (o que a DAG chama)
pytest -q
```

## Limites

- **Os dias são reproduzidos, não vividos.** Não há produção da NovaTech.
- **Os incidentes foram escolhidos por quem escreveu os contratos.** Os 2 fora do alcance e a sujeira do gerador servem de contrapeso, mas não provam cobertura total.
- **A DAG só é testada carregando** (CI com Airflow 3). Ela não rodou agendada.
- **Nenhum aviso foi enviado de verdade:** não há webhook nem SMTP configurado.
- **Uma carga extra pequena passa.** Até 1% de linhas a mais não dispara o volume. Linhas repetidas com chave igual são pegas pela checagem de duplicados; com chave nova, só pelo lead de origem, e só nas contas.

O que fazer com cada alerta está no [runbook](docs/runbook.md).

---

<a id="english"></a>

## English

Data contracts for the 3 tables behind NovaTech's revenue (opportunities, accounts, subscriptions). They run daily, alert on Slack or e-mail when something breaks, and keep a quality history.

**Problem.** Project 07 (dbt) tests rows and project 08 (Airflow) rejects empty tables. Nobody checked whether today's load arrived, arrived complete, matched what was agreed, or how it compared to last week.

**Solution.**
- **3 Soda Core 4 contracts** with 44 checks (schema, volume, freshness, keys, references, allowed values and ranges) on DuckDB.
- **Volume** never shrinks and grows at most 1% over the last approved count. **Freshness** requires the load to be under 2 hours old at the 6 a.m. check.
- **One alert a day,** with failures that persist from yesterday marked "continua".
- **An Airflow DAG** runs it after project 08's load.

**Result.** November 2026 replayed day by day, with 13 planted incidents:
- **11 of 11** in-scope incidents caught on the same day, and **0 false alarms** in 17 clean days.
- The 2 incidents planted to slip through did slip through (swapped MRR, yesterday's data with today's timestamp).
- On the generator's own dirty copy, the contract found **83 of 83 duplicate accounts through the source lead, and 0 through the key**.

**Volume threshold.** November's largest natural daily growth was 0.56%. A 1% threshold is the lowest candidate with 0 false alarms in 30 days (0.5% gives 1, 0.25% gives 4); the cost is that an extra load of up to 1% gets through.

**Limits.** The days are replayed, not lived; the incidents were chosen by the contracts' author; the DAG is only load-tested; no alert was actually sent. See the [runbook](docs/runbook.md).
