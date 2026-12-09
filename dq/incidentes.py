"""Incidentes plantados nos 30 dias de novembro, com o que cada um deveria derrubar.

`esperado` lista (tabela, checagem, coluna) que tem de falhar no próprio dia.
Vazio quer dizer fora do alcance do contrato: está aqui para medir o limite, não para passar.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd

Tabelas = dict[str, pd.DataFrame]


@dataclass
class Incidente:
    dia: str
    nome: str
    aplicar: Callable[[Tabelas, Tabelas], Tabelas]  # (hoje, ontem) -> hoje com o defeito
    esperado: list[tuple[str, str, str]] = field(default_factory=list)
    motivo_fora: str = ""


def _copia(t: Tabelas) -> Tabelas:
    return {n: d.copy() for n, d in t.items()}


def carga_nao_chegou(hoje, ontem):
    # às 6h só existe a carga de ontem, carregada às 5h de ontem
    return _copia(ontem)


def metade_das_oportunidades(hoje, ontem):
    t = _copia(hoje)
    t["oportunidades"] = t["oportunidades"].iloc[: len(t["oportunidades"]) // 2]
    return t


def conta_repetida_com_outra_chave(hoje, ontem, n=20):
    # como o gerador faz na cópia bruta: a mesma empresa entra de novo, com chave nova
    t = _copia(hoje)
    c = t["contas"]
    copias = c.sample(n, random_state=9).copy()
    copias["account_id"] = [f"ACC-9{i:05d}" for i in range(n)]
    t["contas"] = pd.concat([c, copias], ignore_index=True)
    return t


def valor_em_branco(hoje, ontem, n=15):
    t = _copia(hoje)
    o = t["oportunidades"]
    o.loc[o.sample(n, random_state=11).index, "amount"] = None
    return t


def mrr_em_centavos(hoje, ontem):
    # a integração nova manda centavos: as assinaturas que entraram no mês vêm x100
    t = _copia(hoje)
    s = t["assinaturas"]
    novas = pd.to_datetime(s["start_date"]) >= "2026-11-01"
    s.loc[novas, "mrr"] = s.loc[novas, "mrr"] * 100
    return t


def etapa_nova(hoje, ontem, n=5):
    t = _copia(hoje)
    o = t["oportunidades"]
    abertas = o[~o["stage"].str.startswith("Fechada")]
    o.loc[abertas.sample(n, random_state=13).index, "stage"] = "Em Pausa"
    return t


def assinatura_sem_conta(hoje, ontem, n=12):
    t = _copia(hoje)
    s = t["assinaturas"]
    s.loc[s.sample(n, random_state=17).index, "account_id"] = [f"ACC-8{i:05d}" for i in range(n)]
    return t


def coluna_renomeada(hoje, ontem):
    t = _copia(hoje)
    t["oportunidades"] = t["oportunidades"].rename(columns={"amount": "valor"})
    return t


def cidade_em_branco(hoje, ontem, n=30):
    t = _copia(hoje)
    c = t["contas"]
    c.loc[c.sample(n, random_state=19).index, "city"] = None
    return t


def cancelada_sem_fim(hoje, ontem, n=10):
    t = _copia(hoje)
    s = t["assinaturas"]
    ativas = s[s["status"] == "ativa"]
    s.loc[ativas.sample(n, random_state=23).index, "status"] = "cancelada"
    return t


def mrr_trocado(hoje, ontem):
    t = _copia(hoje)
    s = t["assinaturas"]
    i = s["mrr"].idxmax(), s["mrr"].idxmin()
    s.loc[list(i), "mrr"] = s.loc[list(i[::-1]), "mrr"].to_numpy()
    return t


def ontem_com_horario_de_hoje(hoje, ontem):
    t = _copia(ontem)
    for d in t.values():
        d["_carregado_em"] = hoje["contas"]["_carregado_em"].iloc[0]
    return t


FRESCOR = [(t, "freshness", "") for t in ("contas", "oportunidades", "assinaturas")]

AGENDA = [
    Incidente("2026-11-03", "carga não chegou até as 6h", carga_nao_chegou, FRESCOR),
    Incidente("2026-11-06", "oportunidades pela metade (1º dia)", metade_das_oportunidades, [("oportunidades", "row_count", "")]),
    Incidente("2026-11-07", "oportunidades pela metade (2º dia)", metade_das_oportunidades, [("oportunidades", "row_count", "")]),
    Incidente("2026-11-09", "20 contas repetidas com chave nova", conta_repetida_com_outra_chave,
              [("contas", "duplicate", "source_lead_id")]),
    Incidente("2026-11-11", "15 oportunidades sem valor", valor_em_branco, [("oportunidades", "missing", "amount")]),
    Incidente("2026-11-13", "MRR das assinaturas novas em centavos", mrr_em_centavos, [("assinaturas", "invalid", "mrr")]),
    Incidente("2026-11-16", "etapa 'Em Pausa' sem aviso", etapa_nova, [("oportunidades", "invalid", "stage")]),
    Incidente("2026-11-18", "12 assinaturas de conta que não existe", assinatura_sem_conta, [("assinaturas", "invalid", "account_id")]),
    Incidente("2026-11-20", "coluna amount renomeada para valor", coluna_renomeada, [("oportunidades", "schema", "")]),
    Incidente("2026-11-23", "30 contas sem cidade", cidade_em_branco, [("contas", "missing", "city")]),
    Incidente("2026-11-25", "10 assinaturas canceladas sem data de fim", cancelada_sem_fim, [("assinaturas", "failed_rows", "")]),
    Incidente("2026-11-27", "MRR trocado entre duas assinaturas", mrr_trocado,
              motivo_fora="os dois valores continuam válidos; só a conciliação com o faturamento (projeto 07) pega"),
    Incidente("2026-11-29", "carga de ontem republicada com horário de hoje", ontem_com_horario_de_hoje,
              motivo_fora="o frescor olha a hora da carga, e o volume aceita dia sem venda nova"),
]
