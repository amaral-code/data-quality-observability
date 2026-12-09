"""python -m dq simular   # 30 dias, histórico, alertas e relatório
python -m dq dia AAAA-MM-DD   # um dia: contratos, histórico e aviso (o que a DAG chama)"""
import json
import sys
from pathlib import Path

import pandas as pd

from dq import alertas, avaliar, relatorio
from dq.simular import simular

RAIZ = Path(__file__).resolve().parent.parent
HISTORICO = RAIZ / "historico" / "resultados.csv"
TRABALHO = RAIZ / "saida"


def _gravar_historico(h: pd.DataFrame) -> None:
    HISTORICO.parent.mkdir(exist_ok=True)
    cols = ["dia", "tabela", "checagem", "coluna", "nome", "resultado", "valor"]
    h[cols].sort_values(["dia", "tabela", "checagem", "coluna"]).to_csv(HISTORICO, index=False, lineterminator="\n")


def _avisar(h: pd.DataFrame, dias: list[str]) -> int:
    pasta = RAIZ / "alertas"
    pasta.mkdir(exist_ok=True)
    n = 0
    for d in dias:
        if aviso := alertas.montar(h, d):
            (pasta / f"{d}.json").write_text(json.dumps(aviso, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            alertas.enviar(aviso)
            n += 1
    return n


def cmd_simular() -> None:
    h = simular(TRABALHO / "dias")
    h["valor"] = h["valor"].astype(float).round(2)
    _gravar_historico(h)
    avisos = _avisar(h, sorted(h["dia"].unique()))
    inc, falsos = avaliar.incidentes(h), avaliar.alarmes_falsos(h)
    gerador = avaliar.contra_o_gerador(TRABALHO / "gerador")
    relatorio.escrever(h, inc, falsos, gerador, RAIZ)
    resumo = {"checagens": len(h), "dias": int(h["dia"].nunique()), "avisos": avisos,
              "no_alcance": int(inc["no_alcance"].sum()), "pegos": int(inc["pego"].sum()), "alarmes_falsos": len(falsos),
              "gerador": gerador}
    (RAIZ / "relatorio" / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


def verificar_dia(dia: str) -> int:
    """Contratos do dia, gravados no histórico (rodar de novo troca o dia, não duplica)."""
    h = simular(TRABALHO / "dias", [dia])
    h["valor"] = h["valor"].astype(float).round(2)
    anterior = pd.read_csv(HISTORICO, keep_default_na=False) if HISTORICO.exists() else pd.DataFrame(columns=h.columns)
    _gravar_historico(pd.concat([anterior[anterior["dia"] != dia], h], ignore_index=True))
    return int((h["resultado"] != "passed").sum())


def avisar_dia(dia: str) -> int:
    return _avisar(pd.read_csv(HISTORICO, keep_default_na=False), [dia])


def atualizar_grade() -> None:
    relatorio.grade(pd.read_csv(HISTORICO, keep_default_na=False), RAIZ / "relatorio" / "grade.png")


if __name__ == "__main__":
    if sys.argv[1] == "simular":
        cmd_simular()
    else:  # dia AAAA-MM-DD
        print(f"{sys.argv[2]}: {verificar_dia(sys.argv[2])} checagem(ns) sem aprovação; avisos: {avisar_dia(sys.argv[2])}")
