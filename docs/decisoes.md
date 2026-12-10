# Decisões do projeto 24

Escritas antes do código. O que desviar fica registrado no fim.

## O que já existe, e o que falta

- **Projeto 07 (dbt):** 93 testes linha a linha no warehouse. Pegou 12 de 12 defeitos plantados. Mas só olha o conteúdo de uma construção: não sabe se a carga atrasou, se veio pela metade nem como estava ontem.
- **Projeto 08 (Airflow):** recusa tabela vazia ou que encolheu mais de 1% antes da carga. Só isso, e só em volume.

Falta o que faz alguém confiar no dado todo dia: **um contrato por tabela, com dono e prazo; frescor; volume comparado com o dia anterior; histórico; e aviso quando quebra.** Este projeto não refaz os testes do 07.

## D1. Ferramenta

**Soda Core 4 com DuckDB.** A versão 4 é organizada em contratos de dados YAML, um por tabela, que é o que o PDF pede. Ela tem checagem de nulos, duplicados, faixa, lista de valores, referência entre tabelas, schema, contagem de linhas e frescor.

- Roda local e sem conta: Soda Cloud não é usado.
- Great Expectations faria o mesmo com mais código por checagem.
- Os testes dbt continuam no projeto 07.

## D2. Tabelas e contratos

| Contrato | Tabela de origem | Por quê |
| --- | --- | --- |
| `oportunidades` | opportunities | base do pipeline e da previsão |
| `contas` | accounts | todo o resto aponta para ela |
| `assinaturas` | subscriptions | é o MRR |

Cada contrato tem:
- **schema** (nomes e tipos);
- **volume**: a tabela não encolhe e cresce no máximo 1% por dia sobre a contagem de ontem, que vem do histórico;
- **frescor**: a carga tem menos de 2 h quando a checagem roda às 6h;
- **chave** sem nulo e sem repetição;
- **referências** para contas e oportunidades;
- **valores** dentro das listas e faixas do negócio.

Os limites saem do negócio e do perfil dos dados:
- oportunidade de R$ 1 a R$ 500 mil (hoje vai de R$ 4.284 a R$ 84.720);
- MRR de R$ 1 a R$ 10 mil (hoje de R$ 357 a R$ 3.900);
- 6 etapas, 2 tipos, 8 setores, 5 portes e 27 UFs;
- assinatura cancelada precisa de data de fim, e o fim não vem antes do início.

## D3. 30 dias reproduzidos

Não há produção. Então os dias de 1 a 30/11/2026 são reproduzidos com o estado de cada fim de dia, como no projeto 08: nada do futuro aparece, oportunidade aberta volta para a etapa em que estava e assinatura cancelada depois volta a ser ativa.

- A carga de cada dia chega às 5h do dia seguinte. A checagem roda às 6h.
- **Incidentes plantados em dias fixos**, em [`dq/incidentes.py`](../dq/incidentes.py), com o que se espera de cada um.
- **Dois incidentes são escolhidos para o contrato não pegar** (troca de MRR entre assinaturas, e dado de ontem carregado no horário), para medir também o limite.

Medidas:
- incidentes pegos / plantados;
- alarmes falsos nos dias limpos;
- em que dia cada incidente foi pego.

## D4. Uma referência que não é minha

O gerador (projeto 01) suja a cópia bruta de contas e registra o que sujou em `quality_issues.csv` (83 duplicadas, 66 campos em branco). O contrato de contas roda sobre essa cópia. A conta de quantos ele acha é feita contra o registro do gerador, não contra o que eu planto.

## D5. Alertas

- **Um aviso por dia**, só com o que falhou, agrupado por tabela.
- Checagem que continua quebrada no dia seguinte aparece como "continua", não como novidade.
- O formato é o do Slack (Block Kit), mais um texto para e-mail.
- **Só envia se houver `SLACK_WEBHOOK_URL` ou `SMTP_*` no ambiente.** Sem eles, grava em `alertas/` (nenhuma URL ou senha fica no repositório).

## D6. Histórico e relatório

- Cada resultado vira uma linha: dia, tabela, checagem, coluna, resultado e valor medido.
- O histórico fica em [`historico/resultados.csv`](../historico/resultados.csv).
- O relatório de 30 dias ([`relatorio/qualidade.md`](../relatorio/qualidade.md)) traz a % de checagens aprovadas por tabela e por dia, um mapa de calor e os incidentes.

## D7. Agenda

Uma DAG do Airflow roda depois da carga do projeto 08 (`verificar → avisar → relatório`) e chama as mesmas funções da linha de comando.

## Alternativas consideradas

Acrescentado na revisão de 10/12/2026. As escolhas não mudaram; o que faltava era o registro do que foi descartado e do custo de cada escolha.

| Decisão | Escolhida | Descartada | Por quê | Custo da escolha |
| --- | --- | --- | --- | --- |
| Ferramenta | Soda Core 4, contratos YAML | Great Expectations; só testes dbt | GE pede mais código por checagem; os testes dbt do projeto 07 rodam dentro da transformação, e o contrato precisa olhar a carga antes dela | o Soda não aceita variável em limite numérico (desvio 2): o verificador reescreve o contrato a cada dia |
| Volume | limite fixo de 1% ao dia sobre a última contagem aprovada | detecção de anomalia (desvio-padrão móvel); limite por dia da semana | com 30 dias de histórico, um desvio-padrão móvel não tem dado para estimar; o limite fixo é explicável a quem recebe o alerta | uma carga extra de até 1% passa sem alarme ([`relatorio/volume.csv`](../relatorio/volume.csv)) |
| Duplicidade de contas | pelo lead de origem | só pela chave | a cópia do gerador ganha chave nova: pela chave, 0 de 83 | depende de o lead de origem vir preenchido |
| Onde avisar | um aviso por dia, agrupado, com "continua" | um alerta por checagem | 14 checagens quebram juntas quando uma coluna é renomeada; 14 mensagens viram ruído | um problema novo no mesmo dia de um antigo chega na mesma mensagem |
| Agenda | DAG do Airflow chamando a linha de comando | Soda Cloud agendado; cron | Airflow já orquestra a carga do projeto 08; Soda Cloud é pago | a DAG só foi testada carregando |

## Critérios de acerto

1. Todo incidente que o contrato promete pegar é pego no próprio dia.
2. Nenhum alarme falso nos dias limpos.
3. Na cópia suja do gerador, as 83 duplicadas e os campos em branco das colunas do contrato são achados.
4. Os dois incidentes fora do alcance são registrados como não pegos, com o motivo.

## Desvios

- **Endereço dos datasets com um prefixo só** (`novatech/main/contas`). Com dois prefixos (`lago/main`), o Soda 4.34 procurava o schema `lago`, e a checagem de schema ficava "não avaliada" sem dar erro.
- **Limite de volume escrito numa cópia do contrato.** O Soda não aceita variável em limite numérico. O contrato traz `${var.LINHAS_MIN}` e `${var.LINHAS_MAX}`, e o verificador troca pelos números do dia antes de rodar.
- **O volume compara com a última contagem aprovada, não com a de ontem.** Com a de ontem, o dia seguinte a uma carga pela metade dobraria e daria alarme falso.
- **Duplicidade de contas pelo lead de origem.** As 83 cópias do gerador têm chave nova: pela chave, o contrato acha 0. Foi a checagem do `source_lead_id` que achou as 83.
- **Cidade em branco: 68 achadas para 66 registradas.** As 2 a mais são cópias de contas que já estavam sem cidade; o gerador registra só a original.
- **Contrato que não roda vira falha.** Com a coluna renomeada, 14 checagens de oportunidades ficaram sem avaliação. O histórico grava uma linha "erro", e o aviso diz quantas não foram avaliadas.
- **Um bug meu, achado pelo critério 3.** O valor de cada checagem era lido pela primeira métrica do diagnóstico. Como o diagnóstico de duplicados também traz `missing_count`, as duplicadas saíam 0. Agora a métrica é escolhida pelo tipo da checagem.
- **13 incidentes, não 12:** a carga pela metade dura 2 dias, para testar o "continua" do aviso.

- **O limite de volume medido depois (revisão de 10/12/2026).** Em novembro, a tabela que mais cresceu num dia cresceu 0,56% (assinaturas). Com o limite em 0,5%, 1 dos 30 dias daria alarme falso; com 0,25%, 4. Com 1%, nenhum. O preço é que uma carga extra de até 1% passa sem alarme no dia em que a tabela não cresce.

## Resultado contra os critérios

1. Atendido: 11 de 11 incidentes no alcance pegos no próprio dia.
2. Atendido: 0 alarme falso em 17 dias limpos.
3. Atendido: 83 de 83 duplicadas e 66 de 66 cidades em branco (mais 2 cópias).
4. Atendido: os 2 incidentes fora do alcance passaram sem alarme, com o motivo registrado.
