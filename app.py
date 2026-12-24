"""Diário de Lavra: informe diário para WhatsApp com consulta opcional ao Supabase."""
from datetime import date
from urllib.parse import quote
import re
import streamlit as st
from producao_db import buscar_producao
from perfuracao_cliente import buscar_perfuracao

st.set_page_config(page_title="Diário de Lavra", page_icon="📋", layout="centered", initial_sidebar_state="collapsed")
st.markdown('''<style>.block-container{max-width:860px;padding-top:1rem;padding-bottom:3rem}.hero{background:linear-gradient(110deg,#12364a,#226d67);color:white;padding:1.4rem;border-radius:16px;margin-bottom:1rem}.hero h1{color:white;margin:0;font-size:clamp(1.6rem,4vw,2.3rem)}.hero p{color:#e2f5ed;margin:.4rem 0 0}div[data-testid="stFormSubmitButton"] button{min-height:48px;border-radius:10px;font-weight:650}@media(max-width:768px){.block-container{padding-left:.75rem;padding-right:.75rem}.hero{padding:1rem}}</style>''', unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>📋 Diário de Lavra</h1><p>Controle operacional • Produção • Perfuração</p></div>', unsafe_allow_html=True)

EQUIPAMENTOS = ["EH 24", "EH 25", "EH 15", "EH 11", "EH 10"]
SITUACOES = ["Limpeza", "Britador", "Sem operador", "Rompedor", "Manutenção", "Detonação", "Operando", "Parado", "Outro"]

def fmt(valor, casas=1):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")

def chave_operacional(turno, equipamento):
    return f"operacional_{turno}_{equipamento}"

def normalizar_turno(turno):
    texto = str(turno).strip().lower()
    if texto in ("1", "1º", "1°", "1º turno", "1° turno", "turno 1", "primeiro turno"): return 1
    if texto in ("2", "2º", "2°", "2º turno", "2° turno", "turno 2", "segundo turno"): return 2
    return None

def normalizar_equipamento(equipamento):
    return re.sub(r"\s+", " ", str(equipamento).strip().upper())

def normalizar_atividade(atividade):
    texto = str(atividade).strip()
    return next((op for op in SITUACOES if op.casefold() == texto.casefold()), None)

def preencher_operacional(dados):
    avisos = []
    agrupados = {}
    for (equipamento, turno), atividades in dados.get("atividades", {}).items():
        equipamento = normalizar_equipamento(equipamento)
        numero = normalizar_turno(turno)
        if numero is None or equipamento not in EQUIPAMENTOS:
            avisos.append(f"Confira o registro: {equipamento} / {turno}.")
            continue
        agrupados.setdefault(chave_operacional(numero, equipamento), []).extend(atividades)
    for numero in (1, 2):
        for equipamento in EQUIPAMENTOS:
            st.session_state[chave_operacional(numero, equipamento)] = ""
    for chave, atividades in agrupados.items():
        normalizadas = [normalizar_atividade(a) for a in atividades]
        if all(normalizadas) and len(set(normalizadas)) == 1:
            st.session_state[chave] = normalizadas[0]
        else:
            avisos.append(f"Atividades diferentes ou não reconhecidas em {chave}; confira manualmente.")
    return avisos

def montar(dia, turnos, indicadores, observacoes, proximo, quantificacao):
    # Formatação fiel ao modelo fornecido, mantendo os valores dinâmicos.
    sep = "————————————————————————————————————————"
    curto = "——————"
    partes = [sep, f"*DIÁRIO DE LAVRA - ({dia:%d/%m/%Y})*", sep,
              "▶️ *OPERACIONAL*"]
    for numero, estados in enumerate(turnos[:2], 1):
        partes.extend([curto, f"*{numero}° Turno*"])
        for nome, estado in zip(EQUIPAMENTOS, estados):
            if estado.strip():
                partes.append(f"- {nome}: {estado};")
    partes.extend([sep, "▶️ *INDICADORES*", curto,
        f"- Horas de Britagem: {fmt(indicadores['britagem'])} horas",
        f"- Horas de Limpeza: {fmt(indicadores['limpeza'])} horas",
        f"- Horas de Rompedor: {fmt(indicadores['rompedor'])} horas",
        curto,
        f"- Rocha Consumida: {fmt(indicadores['consumida'])} Ton",
        f"- Rocha na Mina: {fmt(indicadores['mina'])} Ton",
        f"- Desmon. Secundário: {fmt(indicadores['secundario'])}%;",
        curto,
        f"- Rocha Perfurada: {fmt(indicadores['perfurada'])} Ton",
        f"- Média da perfuração: {fmt(indicadores['media'], 2)} m/h",
        sep, "▶️ *OBSERVAÇÕES*"])
    partes.extend(f"- {linha.strip()}" for linha in observacoes.splitlines() if linha.strip())
    partes.append(f"- Próximo Tiro: *{proximo.strip()}*" if proximo.strip() else "- Próximo Tiro: *Sem Data*")
    partes.extend([sep, quantificacao.strip() or "Segue quantificação ⬇️", sep])
    return "\n".join(partes)

st.subheader("📅 Data do informe")
dia = st.date_input("Selecione o dia", value=date.today(), format="DD/MM/YYYY")
if st.session_state.get("dia_carregado") != dia:
    st.session_state["dia_carregado"] = dia
    st.session_state.pop("dados_producao", None)
    st.session_state.pop("informe_gerado", None)
    for chave in ("britagem", "consumida", "mina", "limpeza", "rompedor", "secundario", "perfurada", "media"):
        st.session_state.pop(chave, None)
    for numero in (1, 2):
        for equipamento in EQUIPAMENTOS:
            st.session_state.pop(chave_operacional(numero, equipamento), None)

if st.button("🔄 Buscar dados do dia", use_container_width=True, type="primary"):
    try:
        dados = buscar_producao(dia)
        st.session_state["dados_producao"] = dados
        for chave in ("britagem", "consumida", "mina", "limpeza", "rompedor"):
            st.session_state[chave] = max(0.0, float(dados[chave]))
        if dados.get("secundario") is not None:
            st.session_state["secundario"] = min(100.0, max(0.0, float(dados["secundario"])))
        else:
            st.session_state["secundario"] = 0.0
            st.info("Não há carradas de desmonte na data. Confira o percentual antes de gerar o informe.")
        avisos = preencher_operacional(dados)
        st.session_state.pop("informe_gerado", None)
        st.success("Dados consultados. Confira as informações antes de gerar o informe.")
        for aviso in avisos: st.warning(aviso)
        try:
            perf = buscar_perfuracao(dia)
            for campo in ("perfurada", "media"):
                if perf.get(campo) is not None:
                    st.session_state[campo] = max(0.0, float(perf[campo]))
                else:
                    st.session_state.pop(campo, None)
            st.success("Indicadores de Perfuração consultados.")
        except Exception:
            st.warning("Perfuração indisponível. Confira os dois indicadores manualmente.")
    except Exception as e:
        st.error("Não foi possível consultar o Supabase. Verifique os logs.")
        st.error(f"Tipo do erro: {type(e).__name__}")

with st.form("form_informe"):
    st.subheader("▶️ Operacional")
    st.caption("Preenchimento automático quando há um registro compatível. Você pode corrigir os campos.")
    turnos = []
    for numero in (1, 2):
        estados = []
        with st.expander(f"{numero}º Turno", expanded=(numero == 1)):
            for equipamento in EQUIPAMENTOS:
                chave = chave_operacional(numero, equipamento)
                if chave not in st.session_state: st.session_state[chave] = ""
                situacao = st.selectbox(equipamento, options=[""] + SITUACOES, key=chave,
                    format_func=lambda x: "(Não incluir)" if not x else x)
                estados.append(situacao)
        turnos.append(estados)
    st.subheader("▶️ Indicadores")
    a, b = st.columns(2)
    with a:
        britagem = st.number_input("Horas de britagem", min_value=0.0, value=0.0, step=0.1, key="britagem")
        rompedor = st.number_input("Horas de rompedor", min_value=0.0, value=0.0, step=0.1, key="rompedor")
        consumida = st.number_input("Rocha consumida (Ton)", min_value=0.0, value=0.0, step=1.0, key="consumida")
        secundario = st.number_input("Desmonte secundário (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0, key="secundario")
    with b:
        limpeza = st.number_input("Horas de limpeza", min_value=0.0, value=0.0, step=0.1, key="limpeza")
        mina = st.number_input("Rocha na mina (Ton)", min_value=0.0, value=0.0, step=1.0, key="mina")
        perfurada = st.number_input("Rocha perfurada (Ton)", min_value=0.0, value=0.0, step=1.0, key="perfurada")
        media = st.number_input("Média da perfuração (m/h)", min_value=0.0, value=0.0, step=0.01, key="media")
    st.subheader("▶️ Observações")
    observacoes = st.text_area("Observações (uma por linha)", value="", height=100)
    proximo = st.text_input("Próximo tiro", value="")
    quantificacao = st.text_input("Mensagem final", value="Segue quantificação ⬇️")
    gerar = st.form_submit_button("✅ Gerar informe", use_container_width=True, type="primary")

if gerar:
    indicadores = dict(britagem=britagem, limpeza=limpeza, rompedor=rompedor,
        consumida=consumida, mina=mina, secundario=secundario, perfurada=perfurada, media=media)
    st.session_state["informe_gerado"] = montar(dia, turnos, indicadores, observacoes, proximo, quantificacao)

if "informe_gerado" in st.session_state:
    texto = st.session_state["informe_gerado"]
    st.divider()
    st.subheader("📲 Mensagem pronta")
    st.caption("Confira o informe antes de compartilhar. Os asteriscos aplicam negrito no WhatsApp.")
    st.code(texto, language=None, wrap_lines=True)
    st.download_button("📥 Baixar texto (.txt)", data=texto.encode("utf-8"), file_name="diario_de_lavra.txt", mime="text/plain", use_container_width=True)
    st.link_button("📲 Abrir WhatsApp com mensagem", f"https://wa.me/?text={quote(texto)}", use_container_width=True)
    st.caption("Escolha o grupo no WhatsApp e confirme o envio manualmente.")
