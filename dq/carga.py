"""O que o sistema mostraria no fim de um dia, para as 3 tabelas dos contratos.

Mesma regra do projeto 08 (airflow-revops-pipeline): nada do futuro aparece, a oportunidade
aberta volta para a etapa em que estava e a assinatura cancelada depois volta a ser ativa.
"""
from functools import lru_cache

import pandas as pd
from novatech.config import Config
from novatech.dirty import dirty
from novatech.generate import generate

TABELAS = {"oportunidades": "opportunities", "contas": "accounts", "assinaturas": "subscriptions"}
DATAS = {"opportunities": ["created_date", "expected_close_date", "closed_date"], "accounts": ["created_date"],
         "subscriptions": ["start_date", "end_date"]}


@lru_cache(maxsize=1)
def _gerado() -> dict[str, pd.DataFrame]:
    return generate(Config())  # 40 s: gera uma vez por processo


def _base() -> dict[str, pd.DataFrame]:
    return _gerado()


def _tipos(nome: str, df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in DATAS[nome]:
        df[c] = pd.to_datetime(df[c]).dt.date
    return df.reset_index(drop=True)


def fim_do_dia(dia: str) -> dict[str, pd.DataFrame]:
    """As 3 tabelas como estavam às 23h59 de `dia`, com os nomes dos contratos."""
    noite = pd.Timestamp(dia) + pd.Timedelta(days=1)
    b = _base()
    o = b["opportunities"][pd.to_datetime(b["opportunities"]["created_date"]) < noite].copy()
    a = b["accounts"][pd.to_datetime(b["accounts"]["created_date"]) < noite].copy()
    s = b["subscriptions"][pd.to_datetime(b["subscriptions"]["start_date"]) < noite].copy()

    h = b["opportunity_stage_history"]
    etapa = h[pd.to_datetime(h["entered_date"]) < noite].groupby("opportunity_id")["stage"].last()
    futuro = pd.to_datetime(o["closed_date"]) >= noite
    o["stage"] = o["opportunity_id"].map(etapa)
    o.loc[futuro, "closed_date"], o.loc[futuro, "loss_reason"] = pd.NaT, None
    futuro = pd.to_datetime(s["end_date"]) >= noite
    s.loc[futuro, "end_date"], s.loc[futuro, "status"] = pd.NaT, "ativa"

    return {"oportunidades": _tipos("opportunities", o), "contas": _tipos("accounts", a), "assinaturas": _tipos("subscriptions", s)}


def contas_sujas() -> tuple[pd.DataFrame, pd.DataFrame]:
    """A cópia bruta de contas que o gerador suja, e o registro do que ele sujou."""
    bruto, registro = dirty(Config(), _gerado())
    return _tipos("accounts", bruto["accounts"]), registro[registro["table"] == "accounts"].reset_index(drop=True)
