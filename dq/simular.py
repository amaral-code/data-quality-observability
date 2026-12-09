"""Os 30 dias de novembro: carga às 5h, contratos às 6h, incidentes nos dias da agenda."""
from pathlib import Path

import pandas as pd

from dq.carga import fim_do_dia
from dq.incidentes import AGENDA
from dq.verificar import gravar, verificar

CARGA, CHECAGEM = pd.Timedelta(hours=5), pd.Timedelta(hours=6)
CRESCIMENTO_MAXIMO = 0.01


def dias(inicio: str = "2026-11-01", fim: str = "2026-11-30") -> list[str]:
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(inicio, fim)]


def com_hora_de_carga(t: dict[str, pd.DataFrame], dia: str) -> dict[str, pd.DataFrame]:
    hora = pd.Timestamp(dia) + pd.Timedelta(days=1) + CARGA
    return {n: d.assign(_carregado_em=hora) for n, d in t.items()}


def limites(boa: dict[str, int]) -> dict[str, dict[str, str]]:
    """Não encolhe nem cresce mais de 1% sobre a última contagem aprovada (a de um dia ruim não vale)."""
    return {t: {"LINHAS_MIN": str(n), "LINHAS_MAX": str(int(n * (1 + CRESCIMENTO_MAXIMO)))} for t, n in boa.items()}


def simular(pasta: Path, lista: list[str] | None = None) -> pd.DataFrame:
    lista = lista or dias()
    agenda = {i.dia: i for i in AGENDA}
    vespera = (pd.Timestamp(lista[0]) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    ontem = com_hora_de_carga(fim_do_dia(vespera), vespera)
    boa = {n: len(d) for n, d in ontem.items()}
    resultados = []
    for dia in lista:
        hoje = com_hora_de_carga(fim_do_dia(dia), dia)
        carregado = agenda[dia].aplicar(hoje, ontem) if dia in agenda else hoje
        variaveis = {t: {"AGORA": str(pd.Timestamp(dia) + pd.Timedelta(days=1) + CHECAGEM)} | v for t, v in limites(boa).items()}
        r = verificar(gravar(carregado, pasta), variaveis).assign(dia=dia)
        resultados.append(r)
        for t, d in carregado.items():
            if ((r["tabela"] == t) & (r["checagem"] == "row_count") & (r["resultado"] == "passed")).any():
                boa[t] = len(d)
        ontem = carregado
    return pd.concat(resultados, ignore_index=True)
