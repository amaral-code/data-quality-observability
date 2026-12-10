"""O limite de volume de 1% ao dia, contra o crescimento natural de novembro.

Para cada limite candidato: quantos dias limpos dariam alarme falso, e a menor carga extra
(linhas a mais, em % da tabela) que passaria sem alarme no dia em que a tabela cresce mais.

python -m dq.volume   ->  relatorio/volume.csv
"""
from pathlib import Path

import pandas as pd

from dq.carga import fim_do_dia
from dq.simular import dias

LIMITES = [0.0025, 0.005, 0.01, 0.02, 0.05]


def crescimento() -> pd.DataFrame:
    lista = ["2026-10-31", *dias()]
    contagem = pd.DataFrame({d: {t: len(x) for t, x in fim_do_dia(d).items()} for d in lista}).T
    return contagem.pct_change().iloc[1:]


def tabela() -> pd.DataFrame:
    g = crescimento()
    linhas = []
    for lim in LIMITES:
        linhas.append({"limite_pct": lim * 100,
                       "dias_com_alarme_falso": int((g > lim).any(axis=1).sum()),
                       "crescimento_natural_max_pct": round(g.max().max() * 100, 2),
                       # no dia de menor crescimento, uma carga extra só é pega acima do limite inteiro
                       "carga_extra_que_passa_ate_pct": round(lim * 100 - g.min().min() * 100, 2)})
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    t = tabela()
    t.to_csv(Path(__file__).resolve().parent.parent / "relatorio" / "volume.csv", index=False, lineterminator="\n")
    print(t.to_string(index=False))
    g = crescimento()
    print((g.describe(percentiles=[0.5, 0.95]) * 100).round(2).to_string())
