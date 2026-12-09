"""Roda os 3 contratos sobre a carga de um dia e devolve uma linha por checagem."""
from pathlib import Path

import duckdb
import pandas as pd
from soda_core.contracts.api.verify_api import verify_contract_locally

RAIZ = Path(__file__).resolve().parent.parent
CONTRATOS = RAIZ / "contratos"
ORDEM = ["contas", "oportunidades", "assinaturas"]  # as referências apontam para contas e oportunidades


def gravar(tabelas: dict[str, pd.DataFrame], pasta: Path) -> Path:
    """Grava as tabelas num lago.duckdb novo: o nome do arquivo é o banco que os contratos citam."""
    pasta.mkdir(parents=True, exist_ok=True)
    banco = pasta / "lago.duckdb"
    banco.unlink(missing_ok=True)
    with duckdb.connect(str(banco)) as c:
        for nome, df in tabelas.items():
            c.register("_df", df)
            c.execute(f"CREATE TABLE {nome} AS SELECT * FROM _df")
            c.unregister("_df")
    (pasta / "fonte.yml").write_text(
        f'name: novatech\ntype: duckdb\nconnection:\n  database: "{banco.as_posix()}"\n', encoding="utf-8")
    return pasta / "fonte.yml"


METRICA = {"missing": "missing_count", "duplicate": "duplicate_count", "invalid": "invalid_count",
           "failed_rows": "failed_rows_count", "freshness": "freshness_in_hours", "schema": "schema_events_count"}


def _valor(resultado) -> float | None:
    """A métrica da própria checagem: o diagnóstico de duplicados também traz missing_count."""
    v = resultado.diagnostic_metric_values or {}
    return v.get(METRICA.get(resultado.check.type, ""), resultado.threshold_value)


def _com_limites(pasta: Path, tabela: str, variaveis: dict[str, dict[str, str]]) -> Path:
    """O Soda só aceita número em limite: a contagem esperada do dia entra numa cópia do contrato."""
    texto = (CONTRATOS / f"{tabela}.yml").read_text(encoding="utf-8")
    for nome in ("LINHAS_MIN", "LINHAS_MAX"):
        texto = texto.replace("${var." + nome + "}", variaveis.get(tabela, {}).get(nome, "0" if nome == "LINHAS_MIN" else "1000000000"))
    destino = pasta / f"{tabela}.yml"
    destino.write_text(texto, encoding="utf-8")
    return destino


def verificar(fonte: Path, variaveis: dict[str, dict[str, str]], contratos: list[str] = ORDEM) -> pd.DataFrame:
    """variaveis: por tabela, AGORA, LINHAS_MIN e LINHAS_MAX (texto)."""
    linhas = []
    for tabela in contratos:
        r = verify_contract_locally(data_source_file_path=str(fonte), contract_file_path=str(_com_limites(fonte.parent, tabela, variaveis)),
                                    variables={k: v for k, v in variaveis.get(tabela, {}).items() if not k.startswith("LINHAS_")})
        if r.has_errors:
            # contrato que nem roda (coluna sumiu, tabela não existe) também é falha, e tem de avisar
            linhas.append({"tabela": tabela, "checagem": "contrato", "coluna": "", "nome": "contrato rodou sem erro",
                           "resultado": "erro", "valor": None, "detalhe": r.get_errors_str()[:300]})
        for cr in r.contract_verification_results:
            for k in cr.check_results:
                linhas.append({"tabela": tabela, "checagem": k.check.type, "coluna": k.check.column_name or "",
                               "nome": k.check.name or "", "resultado": k.outcome.name.lower(), "valor": _valor(k)})
    return pd.DataFrame(linhas)
