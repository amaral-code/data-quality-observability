"""Relatório de 30 dias: aprovação por tabela e por dia, grade de falhas e incidentes."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle

from dq.avaliar import FALHA
from dq.incidentes import AGENDA

TABELAS = ["contas", "oportunidades", "assinaturas"]
OK, CRITICO, TINTA, TINTA_2 = "#e9e9e9", "#dc3c3d", "#191919", "#666666"


def aprovacao(historico: pd.DataFrame) -> pd.DataFrame:
    """% de checagens aprovadas por dia e tabela; checagem não avaliada conta como não aprovada."""
    h = historico[historico["checagem"] != "contrato"]
    return (h.assign(ok=h["resultado"] == "passed").groupby(["dia", "tabela"])["ok"].mean().mul(100)
            .unstack()[TABELAS].round(1))


def grade(historico: pd.DataFrame, destino: Path) -> None:
    dias = sorted(historico["dia"].unique())
    n = (historico[historico["resultado"].isin(FALHA)].groupby(["tabela", "dia"]).size())
    fora = {i.dia for i in AGENDA if not i.esperado}
    fig, ax = plt.subplots(figsize=(13, 3.3), dpi=150)
    for y, t in enumerate(TABELAS):
        for x, d in enumerate(dias):
            k = int(n.get((t, d), 0))
            ax.add_patch(Rectangle((x + 0.04, y + 0.06), 0.92, 0.88, facecolor=CRITICO if k else OK, edgecolor="none"))
            if k:
                ax.text(x + 0.5, y + 0.5, f"✕{k}", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
    for d in fora:
        x = dias.index(d)
        ax.add_patch(Rectangle((x + 0.02, 0.02), 0.96, len(TABELAS) - 0.04, fill=False, edgecolor=TINTA, linestyle=(0, (2, 2)), lw=1))
        ax.text(x + 0.5, -0.08, "fora do\nalcance", ha="center", va="bottom", fontsize=6.5, color=TINTA_2)
    ax.set_xlim(0, len(dias))
    ax.set_ylim(len(TABELAS), -0.75)
    ax.set_yticks([i + 0.5 for i in range(len(TABELAS))], TABELAS, color=TINTA, fontsize=9)
    ax.set_xticks([i + 0.5 for i in range(len(dias))], [d[-2:] for d in dias], color=TINTA_2, fontsize=7)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("dia de novembro de 2026 (checagem às 6h do dia seguinte)", color=TINTA_2, fontsize=8)
    fig.suptitle("Checagens que falharam por tabela e dia", x=0.01, ha="left", color=TINTA, fontsize=11, fontweight="bold")
    fig.text(0.01, 0.86, "✕n = n checagens falharam · cinza = todas passaram · tracejado = incidente plantado que o contrato não alcança",
             ha="left", color=TINTA_2, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino)
    plt.close(fig)


def _tabela_md(df: pd.DataFrame) -> str:
    cab = "| " + " | ".join(df.columns) + " |\n| " + " | ".join("---" for _ in df.columns) + " |\n"
    return cab + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False))


def escrever(historico: pd.DataFrame, incidentes: pd.DataFrame, falsos: pd.DataFrame, gerador: dict, raiz: Path) -> str:
    grade(historico, raiz / "relatorio" / "grade.png")
    ap = aprovacao(historico)
    no_alcance = incidentes[incidentes["no_alcance"]]
    dias_limpos = historico["dia"].nunique() - incidentes["dia"].nunique()
    por_dia = ap.reset_index().rename(columns={"dia": "dia"})
    por_dia["dia"] = pd.to_datetime(por_dia["dia"]).dt.strftime("%d/%m")
    inc = incidentes.assign(dia=pd.to_datetime(incidentes["dia"]).dt.strftime("%d/%m"),
                            pego=incidentes.apply(lambda r: ("sim" if r.pego else "NÃO") if r.no_alcance else "fora do alcance", axis=1))
    texto = f"""# Relatório de qualidade · 01 a 30/11/2026

Gerado por `python -m dq simular`. Histórico completo em [`historico/resultados.csv`](../historico/resultados.csv).

## Resumo

| | |
| --- | --- |
| checagens no período | {len(historico)} ({historico['dia'].nunique()} dias × 3 contratos) |
| incidentes no alcance pegos no próprio dia | **{int(no_alcance['pego'].sum())} de {len(no_alcance)}** |
| alarmes falsos nos {dias_limpos} dias limpos | **{len(falsos)}** |
| incidentes fora do alcance | {int((~incidentes['no_alcance']).sum())}, não pegos (de propósito) |
| aprovação média | contas {ap['contas'].mean():.1f}% · oportunidades {ap['oportunidades'].mean():.1f}% · assinaturas {ap['assinaturas'].mean():.1f}% |

![grade](grade.png)

## Incidentes

{_tabela_md(inc[['dia', 'incidente', 'esperado', 'pego', 'falhas_no_dia']])}

Fora do alcance:
{chr(10).join(f"- **{r.incidente}**: {r.motivo_fora}." for r in incidentes[~incidentes['no_alcance']].itertuples())}

## Contrato de contas sobre a cópia suja do gerador

O gerador (projeto 01) suja {gerador['linhas']} contas e registra o que sujou. Contagem contra esse registro:

| defeito | registrado pelo gerador | achado pelo contrato |
| --- | --- | --- |
| conta duplicada com chave nova | {gerador['duplicadas_registradas']} | {gerador['duplicadas_achadas']} pelo lead de origem · {gerador['duplicadas_pela_chave']} pela chave |
| cidade em branco | {gerador['sem_cidade_registradas']} | {gerador['sem_cidade_achadas']} ({gerador['sem_cidade_em_copias']} são cópias de contas sem cidade) |

Fora do contrato: {', '.join(gerador['fora_do_contrato'])} (formatação do nome, que é limpeza, não contrato).

## Aprovação por dia (% das checagens)

{_tabela_md(por_dia)}
"""
    (raiz / "relatorio" / "qualidade.md").write_text(texto, encoding="utf-8")
    return texto
