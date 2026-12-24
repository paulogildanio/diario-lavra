"""Consulta autenticada de indicadores da Perfuração por HTTPS."""
import os
from datetime import date
import requests

def buscar_perfuracao(dia: date):
    base = os.getenv("PERFURACAO_API_URL", "").rstrip("/")
    chave = os.getenv("PERFURACAO_API_KEY", "")
    if not base or not chave:
        try:
            import streamlit as st
            base = base or str(st.secrets.get("PERFURACAO_API_URL", "")).rstrip("/")
            chave = chave or str(st.secrets.get("PERFURACAO_API_KEY", ""))
        except (ImportError, FileNotFoundError, KeyError):
            pass
    if not base.startswith("https://") or not chave:
        raise RuntimeError("Configure PERFURACAO_API_URL e PERFURACAO_API_KEY")
    resposta = requests.get(base + "/api/indicadores/perfuracao", params={"data": dia.isoformat()}, headers={"X-API-Key": chave}, timeout=12)
    resposta.raise_for_status()
    dados = resposta.json()
    if dados.get("data") != dia.isoformat():
        raise ValueError("Data divergente")
    return {"perfurada": dados.get("perfurada"), "media": dados.get("media")}
