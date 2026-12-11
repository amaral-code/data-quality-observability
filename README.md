# Qualidade e observabilidade de dados · NovaTech

[![CI](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/data-quality-observability)](https://github.com/amaral-code/data-quality-observability/releases)

[English](README.en.md)

Contratos de dados para as 3 tabelas que sustentam a receita da NovaTech (oportunidades, contas e assinaturas). As validações rodam todo dia, avisam no Slack ou por e-mail quando algo quebra e guardam um histórico de qualidade. Os dados são sintéticos, do [gerador](https://github.com/amaral-code/novatech-data-generator) (projeto 01). É o projeto 24 da série.

## Como explicar em 1 minuto

1. **Problema:** o dbt (07) testa linha a linha e o Airflow (08) recusa tabela vazia, mas ninguém respondia se a carga de hoje chegou, veio inteira e está como combinado. O erro aparecia quando alguém estranhava o painel.
2. **Decisão:** contratos de dados em YAML (Soda Core 4 sobre DuckDB, sem Soda Cloud), um por tabela e com dono; um aviso por dia, separando o que é novo do que continua. Alternativas e custo em [docs/decisoes.md](docs/decisoes.md).
3. **Engenharia:** novembro de 2026 reproduzido dia a dia com 13 incidentes plantados; o limite de volume escolhido medindo o crescimento natural; a DAG carregada no CI com Airflow 3; o CI refaz os 30 dias e exige saída igual.
4. **Prova:** 11 de 11 incidentes no alcance pegos no próprio dia; 0 alarmes falsos em 17 dias limpos; 83 de 83 contas duplicadas do gerador achadas pelo lead de origem.
5. **O que deu errado:** a regra de chave única achou 0 das 83 duplicadas, porque a cópia ganha chave nova. E 2 incidentes plantados para escapar escaparam: MRR trocado entre assinaturas e carga velha com horário novo.

## Onde ele entra

```mermaid
flowchart LR
    G["01 gerador"] --> P08["08 Airflow<br/>carga às 5h"]
    P08 --> T["oportunidades, contas,<br/>assinaturas"]
    T --> P24["24 contratos Soda<br/>6h30"]
    P07["07 dbt<br/>testes por linha"] -.-> T
    P24 --> A["aviso Slack / e-mail"]
    P24 --> H["histórico de 30 dias"]
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Contratos | Soda Core 4, YAML | local e CI, sobre DuckDB | validação declarada, com dono, sem serviço pago |
| Simulação de 30 dias | Python (`python -m dq simular`) | local e CI | o CI exige histórico, avisos e relatório iguais |
| Agenda | Airflow 3 (DAG) | carregada no CI; não rodou agendada | depois da carga do projeto 08 |
| Avisos | webhook do Slack ou SMTP | nenhum configurado: gravados em `alertas/` | sem credencial no repositório |
| Relatório | Markdown e matplotlib | local e CI | grade de 30 dias por contrato |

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

## Falhas e achados

| O que aconteceu | Como apareceu | O que mudou |
| --- | --- | --- |
| Chave única achou 0 de 83 contas duplicadas | sujeira registrada pelo gerador | checagem de uma conta por lead de origem: 83 de 83 |
| 68 cidades em branco contra 66 registradas | sujeira do gerador | as 2 a mais são cópias de contas sem cidade; o número está certo |
| Limite de volume de 0,5% daria 1 alarme falso em 30 dias | crescimento natural medido | limite de 1%, com o custo dito: carga extra de até 1% passa |
| MRR trocado e carga velha com horário novo escapam | plantados para escapar | ficam nos limites; o MRR é conciliado no projeto 07 |

## Como rodar

```bash
pip install -r requirements.txt
python -m dq simular            # 30 dias: histórico, avisos e relatório
python -m dq dia 2026-11-30     # um dia (o que a DAG chama)
pytest -q
```

O que fazer com cada alerta: [docs/runbook.md](docs/runbook.md).

## Limites

- **Os dias são reproduzidos, não vividos.** Não há produção da NovaTech.
- **Os incidentes foram escolhidos por quem escreveu os contratos.** Os 2 fora do alcance e a sujeira do gerador servem de contrapeso, mas não provam cobertura total.
- **A DAG só é testada carregando** (CI com Airflow 3). Ela não rodou agendada.
- **Nenhum aviso foi enviado de verdade:** não há webhook nem SMTP configurado.
- **Uma carga extra pequena passa.** Até 1% de linhas a mais não dispara o volume. Linhas repetidas com chave igual são pegas pela checagem de duplicados; com chave nova, só pelo lead de origem, e só nas contas.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI | push e pull request | ruff, testes, os 30 dias refeitos e iguais, e a DAG carregada com Airflow 3 |
| Release | tag `v*` | refaz tudo e publica os contratos, a DAG e o relatório |
| Dependabot | todo mês | actions e pip |

## Licença

MIT
