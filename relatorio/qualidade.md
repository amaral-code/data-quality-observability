# Relatório de qualidade · 01 a 30/11/2026

Gerado por `python -m dq simular`. Histórico completo em [`historico/resultados.csv`](../historico/resultados.csv).

## Resumo

| | |
| --- | --- |
| checagens no período | 1321 (30 dias × 3 contratos) |
| incidentes no alcance pegos no próprio dia | **11 de 11** |
| alarmes falsos nos 17 dias limpos | **0** |
| incidentes fora do alcance | 2, não pegos (de propósito) |
| aprovação média | contas 99.1% · oportunidades 95.5% · assinaturas 98.6% |

![grade](grade.png)

## Incidentes

| dia | incidente | esperado | pego | falhas_no_dia |
| --- | --- | --- | --- | --- |
| 03/11 | carga não chegou até as 6h | contas/freshness; oportunidades/freshness; assinaturas/freshness | sim | assinaturas/freshness; contas/freshness; oportunidades/freshness |
| 06/11 | oportunidades pela metade (1º dia) | oportunidades/row_count | sim | assinaturas/invalid/opportunity_id; oportunidades/row_count |
| 07/11 | oportunidades pela metade (2º dia) | oportunidades/row_count | sim | assinaturas/invalid/opportunity_id; oportunidades/row_count |
| 09/11 | 20 contas repetidas com chave nova | contas/duplicate/source_lead_id | sim | contas/duplicate/source_lead_id; contas/row_count |
| 11/11 | 15 oportunidades sem valor | oportunidades/missing/amount | sim | oportunidades/missing/amount |
| 13/11 | MRR das assinaturas novas em centavos | assinaturas/invalid/mrr | sim | assinaturas/invalid/mrr |
| 16/11 | etapa 'Em Pausa' sem aviso | oportunidades/invalid/stage | sim | oportunidades/invalid/stage |
| 18/11 | 12 assinaturas de conta que não existe | assinaturas/invalid/account_id | sim | assinaturas/invalid/account_id |
| 20/11 | coluna amount renomeada para valor | oportunidades/schema | sim | oportunidades/contrato; oportunidades/schema |
| 23/11 | 30 contas sem cidade | contas/missing/city | sim | contas/missing/city |
| 25/11 | 10 assinaturas canceladas sem data de fim | assinaturas/failed_rows | sim | assinaturas/failed_rows |
| 27/11 | MRR trocado entre duas assinaturas | - | fora do alcance | - |
| 29/11 | carga de ontem republicada com horário de hoje | - | fora do alcance | - |

Fora do alcance:
- **MRR trocado entre duas assinaturas**: os dois valores continuam válidos; só a conciliação com o faturamento (projeto 07) pega.
- **carga de ontem republicada com horário de hoje**: o frescor olha a hora da carga, e o volume aceita dia sem venda nova.

## Contrato de contas sobre a cópia suja do gerador

O gerador (projeto 01) suja 1736 contas e registra o que sujou. Contagem contra esse registro:

| defeito | registrado pelo gerador | achado pelo contrato |
| --- | --- | --- |
| conta duplicada com chave nova | 83 | 83 pelo lead de origem · 0 pela chave |
| cidade em branco | 66 | 68 (2 são cópias de contas sem cidade) |

Fora do contrato: casing, whitespace (formatação do nome, que é limpeza, não contrato).

## Aprovação por dia (% das checagens)

| dia | contas | oportunidades | assinaturas |
| --- | --- | --- | --- |
| 01/11 | 100.0 | 100.0 | 100.0 |
| 02/11 | 100.0 | 100.0 | 100.0 |
| 03/11 | 93.3 | 93.3 | 92.9 |
| 04/11 | 100.0 | 100.0 | 100.0 |
| 05/11 | 100.0 | 100.0 | 100.0 |
| 06/11 | 100.0 | 93.3 | 92.9 |
| 07/11 | 100.0 | 93.3 | 92.9 |
| 08/11 | 100.0 | 100.0 | 100.0 |
| 09/11 | 86.7 | 100.0 | 100.0 |
| 10/11 | 100.0 | 100.0 | 100.0 |
| 11/11 | 100.0 | 93.3 | 100.0 |
| 12/11 | 100.0 | 100.0 | 100.0 |
| 13/11 | 100.0 | 100.0 | 92.9 |
| 14/11 | 100.0 | 100.0 | 100.0 |
| 15/11 | 100.0 | 100.0 | 100.0 |
| 16/11 | 100.0 | 93.3 | 100.0 |
| 17/11 | 100.0 | 100.0 | 100.0 |
| 18/11 | 100.0 | 100.0 | 92.9 |
| 19/11 | 100.0 | 100.0 | 100.0 |
| 20/11 | 100.0 | 0.0 | 100.0 |
| 21/11 | 100.0 | 100.0 | 100.0 |
| 22/11 | 100.0 | 100.0 | 100.0 |
| 23/11 | 93.3 | 100.0 | 100.0 |
| 24/11 | 100.0 | 100.0 | 100.0 |
| 25/11 | 100.0 | 100.0 | 92.9 |
| 26/11 | 100.0 | 100.0 | 100.0 |
| 27/11 | 100.0 | 100.0 | 100.0 |
| 28/11 | 100.0 | 100.0 | 100.0 |
| 29/11 | 100.0 | 100.0 | 100.0 |
| 30/11 | 100.0 | 100.0 | 100.0 |
