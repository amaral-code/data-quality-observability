"""Todo dia às 6h30 de Brasília, depois da carga do projeto 08: contratos, aviso e grade do relatório."""
import pendulum
from airflow.sdk import dag, task

FUSO = pendulum.timezone("America/Sao_Paulo")


@dag(
    schedule="30 6 * * *",
    start_date=pendulum.datetime(2026, 11, 1, tz=FUSO),
    catchup=False,
    max_active_runs=1,  # dois dias ao mesmo tempo reescreveriam o mesmo histórico
    tags=["novatech", "qualidade"],
    default_args={"retries": 2, "retry_delay": pendulum.duration(minutes=5)},
)
def qualidade_diaria():
    @task
    def verificar_contratos(ds=None) -> str:
        from dq.__main__ import verificar_dia
        vespera = pendulum.parse(ds).subtract(days=1).to_date_string()
        print(f"{vespera}: {verificar_dia(vespera)} checagem(ns) sem aprovação")
        return vespera

    @task(retries=0)  # aviso repetido é pior que aviso atrasado
    def avisar(dia: str) -> int:
        from dq.__main__ import avisar_dia
        return avisar_dia(dia)

    @task
    def atualizar_relatorio(_: int) -> None:
        from dq.__main__ import atualizar_grade
        atualizar_grade()

    atualizar_relatorio(avisar(verificar_contratos()))


dag_qualidade = qualidade_diaria()
