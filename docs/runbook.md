# Runbook

Um aviso por dia chega com as checagens que falharam, cada uma marcada como **nova** ou **continua**. Comece pelas novas. A primeira pergunta é sempre a mesma: **os painéis de hoje já leram esse dado?** Se sim, avise quem usa os painéis antes de consertar.

## Por tipo de checagem

| Checagem | O que quer dizer | O que fazer |
| --- | --- | --- |
| `freshness` | a carga de hoje não chegou até a hora da checagem | veja se a carga do projeto 08 rodou; se rodou e falhou, rode de novo. Não conserte o dado à mão |
| `row_count` abaixo | a tabela encolheu: carga pela metade ou apagamento | compare com a contagem de ontem no [histórico](../historico/resultados.csv); recarregue o dia. Enquanto isso, os painéis mostram o dia anterior |
| `row_count` acima | entrou mais de 1% de linhas num dia; o crescimento natural nunca passou de 0,56% | procure carga repetida (mesmo lote duas vezes). Se o crescimento for real (campanha, migração), aprove e registre: a contagem nova vira a base |
| `duplicate` | chave ou lead de origem repetido | na chave: carga repetida. No `source_lead_id` das contas: conta criada duas vezes para o mesmo lead, que precisa de fusão no CRM |
| `missing` | campo obrigatório em branco | quem preenche o campo é o CRM: abra chamado para quem mantém a origem |
| `invalid` | valor fora da lista ou da faixa (etapa nova, MRR em centavos, UF errada) | se é valor novo legítimo, como uma etapa nova no funil, atualize o contrato **no mesmo PR** que avisa os consumidores. Se é erro, corrija na origem |
| `failed_rows` | regra de negócio quebrada (cancelada sem fim, referência para conta inexistente) | ache as linhas com a consulta do contrato e corrija na origem |
| `schema` | coluna renomeada, apagada ou com tipo novo | é quebra de contrato: as outras checagens da tabela ficam sem avaliação. Volte a coluna ou publique uma versão nova do contrato |
| linha `erro` / "não avaliada" | o contrato não rodou inteiro | quase sempre é `schema`. Veja quantas checagens ficaram sem avaliação no próprio aviso |

## "Continua" por mais de 2 dias

Ninguém está cuidando. Escale para o dono da tabela. Um aviso que continua sempre igual ensina a ignorar o aviso.

## Rodar um dia à mão

```bash
python -m dq dia 2026-11-06     # contratos, histórico e aviso do dia (o mesmo que a DAG faz)
```

Rodar o mesmo dia de novo troca as linhas daquele dia no histórico, sem duplicar.

## Ligar o envio

Sem configuração, os avisos só vão para `alertas/`. Para enviar, defina no ambiente da DAG (nunca no repositório):

- `SLACK_WEBHOOK_URL`, para o Slack;
- `SMTP_HOST`, `SMTP_DE`, `SMTP_PARA` e, se o servidor pedir, `SMTP_PORTA` (padrão 587), `SMTP_USUARIO` e `SMTP_SENHA`, para e-mail.

## Mudar um limite

Mude o contrato em `contratos/`, rode `python -m dq simular` e confira no relatório se apareceu alarme falso nos dias limpos ou se algum incidente deixou de ser pego. Para o volume, rode `python -m dq.volume` antes de mexer.
