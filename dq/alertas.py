"""Um aviso por dia, só com o que falhou. O que já falhava ontem aparece como "continua"."""
import json
import os
import smtplib
import urllib.request
from email.message import EmailMessage

import pandas as pd

from dq.avaliar import falhas


def _chave(r) -> str:
    return f"{r.tabela}/{r.checagem}/{r.coluna}".rstrip("/")


def montar(historico: pd.DataFrame, dia: str) -> dict | None:
    f = falhas(historico)
    hoje = f[f["dia"] == dia]
    if hoje.empty:
        return None
    anterior = (pd.Timestamp(dia) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    ontem = {_chave(r) for r in f[f["dia"] == anterior].itertuples()}
    nao_avaliadas = int(((historico["dia"] == dia) & (historico["resultado"] == "not_evaluated")).sum())
    itens = [{"tabela": r.tabela, "checagem": _chave(r), "o_que": r.nome, "valor": None if pd.isna(r.valor) else r.valor,
              "situacao": "continua" if _chave(r) in ontem else "nova"} for r in hoje.itertuples()]
    novas = sum(i["situacao"] == "nova" for i in itens)
    titulo = f"Qualidade de dados {pd.Timestamp(dia):%d/%m}: {len(itens)} falha(s), {novas} nova(s)"
    def linha(i: dict, slack: bool) -> str:
        valor = "-" if i["valor"] is None else i["valor"]
        if slack:
            return f"*{i['tabela']}* · {i['o_que']} (`{i['checagem']}`) · valor {valor} · _{i['situacao']}_"
        return f"{i['tabela']} · {i['o_que']} ({i['checagem']}) · valor {valor} · {i['situacao']}"

    extra = [f"{nao_avaliadas} checagem(ns) não avaliada(s): o contrato não rodou inteiro"] if nao_avaliadas else []
    return {
        "dia": dia, "titulo": titulo, "itens": itens, "nao_avaliadas": nao_avaliadas,
        "slack": {"text": titulo, "blocks": [
            {"type": "header", "text": {"type": "plain_text", "text": titulo}},
            {"type": "section", "text": {"type": "mrkdwn", "text": "\n".join([linha(i, True) for i in itens] + extra)}},
        ]},
        "email": titulo + "\n\n" + "\n".join([linha(i, False) for i in itens] + extra),
    }


def enviar(aviso: dict) -> list[str]:
    """Só envia o que estiver configurado no ambiente; nada de endereço ou senha no repositório."""
    enviados = []
    if url := os.environ.get("SLACK_WEBHOOK_URL"):
        req = urllib.request.Request(url, data=json.dumps(aviso["slack"]).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10).close()
        enviados.append("slack")
    if host := os.environ.get("SMTP_HOST"):
        m = EmailMessage()
        m["Subject"], m["From"], m["To"] = aviso["titulo"], os.environ["SMTP_DE"], os.environ["SMTP_PARA"]
        m.set_content(aviso["email"])
        with smtplib.SMTP(host, int(os.environ.get("SMTP_PORTA", "587"))) as s:
            if os.environ.get("SMTP_USUARIO"):
                s.starttls()
                s.login(os.environ["SMTP_USUARIO"], os.environ["SMTP_SENHA"])
            s.send_message(m)
        enviados.append("email")
    return enviados
