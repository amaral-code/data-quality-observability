"""Confronta o histórico com a agenda de incidentes, e o contrato de contas com a sujeira do gerador."""
from pathlib import Path

import pandas as pd

from dq.carga import contas_sujas
from dq.incidentes import AGENDA
from dq.verificar import gravar, verificar

FALHA = ("failed", "erro")


def falhas(historico: pd.DataFrame) -> pd.DataFrame:
    return historico[historico["resultado"].isin(FALHA)]


def incidentes(historico: pd.DataFrame) -> pd.DataFrame:
    f = falhas(historico)
    linhas = []
    for i in AGENDA:
        do_dia = f[f["dia"] == i.dia]
        caiu = {(r.tabela, r.checagem, r.coluna) for r in do_dia.itertuples()}
        linhas.append({
            "dia": i.dia, "incidente": i.nome, "no_alcance": bool(i.esperado),
            "pego": bool(i.esperado) and all(e in caiu for e in i.esperado),
            "esperado": "; ".join("/".join(x for x in e if x) for e in i.esperado) or "-",
            "falhas_no_dia": "; ".join(sorted("/".join(x for x in c if x) for c in caiu)) or "-",
            "motivo_fora": i.motivo_fora,
        })
    return pd.DataFrame(linhas)


def alarmes_falsos(historico: pd.DataFrame) -> pd.DataFrame:
    dias_com_incidente = {i.dia for i in AGENDA}
    f = falhas(historico)
    return f[~f["dia"].isin(dias_com_incidente)]


def contra_o_gerador(pasta: Path) -> dict:
    """Contrato de contas sobre a cópia suja do gerador (projeto 01), contado contra o registro dele."""
    bruto, registro = contas_sujas()
    bruto["_carregado_em"] = pd.Timestamp("2026-12-01 05:00")
    r = verificar(gravar({"contas": bruto}, pasta), {"contas": {"AGORA": "2026-12-01 06:00:00"}}, contratos=["contas"])
    achado = {(x.checagem, x.coluna): x.valor for x in r.itertuples()}
    duplicadas = int((registro["issue"] == "duplicate").sum())
    sem_cidade = int(((registro["issue"] == "missing") & (registro["column"] == "city")).sum())
    return {
        "linhas": len(bruto),
        "duplicadas_registradas": duplicadas, "duplicadas_achadas": int(achado[("duplicate", "source_lead_id")]),
        "duplicadas_pela_chave": int(achado[("duplicate", "account_id")]),
        "sem_cidade_registradas": sem_cidade, "sem_cidade_achadas": int(achado[("missing", "city")]),
        # a cópia de uma conta sem cidade também fica sem cidade: o gerador registra só a original
        "sem_cidade_em_copias": int(bruto["city"].isna().sum() - sem_cidade),
        "fora_do_contrato": sorted(set(registro["issue"]) - {"duplicate", "missing"}),
    }
