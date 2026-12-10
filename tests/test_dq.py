from pathlib import Path

import pandas as pd
import pytest

from dq import alertas
from dq.avaliar import incidentes
from dq.incidentes import AGENDA
from dq.simular import limites, simular

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def tres_dias(tmp_path_factory):
    # 02 limpo, 03 carga não chegou, 06 metade das oportunidades (gera os dados uma vez: ~40 s)
    return simular(tmp_path_factory.mktemp("sim"), ["2026-11-02", "2026-11-03", "2026-11-06"])


def test_dia_limpo_passa_tudo(tres_dias):
    d = tres_dias[tres_dias["dia"] == "2026-11-02"]
    assert len(d) == 44 and (d["resultado"] == "passed").all()


def test_carga_atrasada_derruba_o_frescor_das_3_tabelas(tres_dias):
    f = tres_dias[(tres_dias["dia"] == "2026-11-03") & (tres_dias["resultado"] == "failed")]
    assert set(zip(f["tabela"], f["checagem"])) == {(t, "freshness") for t in ("contas", "oportunidades", "assinaturas")}


def test_metade_das_oportunidades_derruba_o_volume(tres_dias):
    f = tres_dias[(tres_dias["dia"] == "2026-11-06") & (tres_dias["resultado"] == "failed")]
    assert ("oportunidades", "row_count") in set(zip(f["tabela"], f["checagem"]))


def test_volume_aceita_ate_1_por_cento_sobre_a_ultima_contagem_boa():
    assert limites({"contas": 1600}) == {"contas": {"LINHAS_MIN": "1600", "LINHAS_MAX": "1616"}}


def _historico(*linhas):
    return pd.DataFrame(linhas, columns=["dia", "tabela", "checagem", "coluna", "nome", "resultado", "valor"])


def test_aviso_marca_o_que_ja_falhava_ontem_como_continua():
    h = _historico(("2026-11-06", "oportunidades", "row_count", "", "volume", "failed", 900),
                   ("2026-11-07", "oportunidades", "row_count", "", "volume", "failed", 922),
                   ("2026-11-07", "contas", "missing", "city", "cidade", "failed", 3))
    a = alertas.montar(h, "2026-11-07")
    assert {i["checagem"]: i["situacao"] for i in a["itens"]} == {"oportunidades/row_count": "continua", "contas/missing/city": "nova"}
    assert a["titulo"].endswith("2 falha(s), 1 nova(s)")


def test_dia_sem_falha_nao_gera_aviso():
    assert alertas.montar(_historico(("2026-11-02", "contas", "missing", "city", "cidade", "passed", 0)), "2026-11-02") is None


def test_historico_registrado_bate_com_a_agenda():
    h = pd.read_csv(RAIZ / "historico" / "resultados.csv", keep_default_na=False)
    inc = incidentes(h)
    assert inc[inc["no_alcance"]]["pego"].all()
    assert not inc[~inc["no_alcance"]]["pego"].any()
    assert len(inc) == len(AGENDA)


def test_limite_de_volume_de_1_porcento_nao_da_alarme_falso_em_novembro():
    from dq.volume import tabela
    t = tabela().set_index("limite_pct")
    assert t.loc[1.0, "dias_com_alarme_falso"] == 0
    assert t.loc[0.5, "dias_com_alarme_falso"] > 0  # 1% é o menor limite candidato sem alarme falso
