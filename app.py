"""Gerador responsivo de Diário de Lavra para mensagens de WhatsApp."""
from datetime import date
from urllib.parse import quote
import streamlit as st

st.set_page_config(page_title="Diário de Lavra", page_icon="📋", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""<style>
.block-container {max-width: 860px; padding-top: 1rem; padding-bottom: 3rem;}
.hero {background:linear-gradient(110deg,#12364a,#226d67); color:#fff; padding:1.4rem; border-radius:16px; margin-bottom:1rem}
.hero h1 {color:white; margin:0; font-size:clamp(1.6rem,4vw,2.3rem)}
.hero p {margin:.4rem 0 0;color:#e2f5ed}
div[data-testid="stFormSubmitButton"] button,div[data-testid="stDownloadButton"] button {min-height:48px; border-radius:10px; font-weight:650;}
@media(max-width:768px){.block-container{padding-left:.75rem;padding-right:.75rem}.hero{padding:1rem}}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>📋 Diário de Lavra</h1><p>Preencha, confira e compartilhe seu informe diário.</p></div>', unsafe_allow_html=True)

EQUIPAMENTOS = ["EH 24", "EH 25", "EH 15", "EH 11", "EH 10", "Perfuratriz"]
SITUACOES = ["Limpeza", "Britador", "Sem operador", "Rompedor", "Manutenção", "Detonação", "Operando", "Parado", "Outro"]
EXEMPLOS = [
    ["Limpeza", "Britador", "Sem operador", "Rompedor", "Manutenção", "Detonação"],
    ["Limpeza", "Britador", "Sem operador", "Rompedor", "Manutenção", ""],
]

def fmt(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")

def linha_equipamento(nome, estado):
    return f"• {nome}: {estado};" if estado.strip() else ""

def montar(dia, turnos, indicadores, observacoes, proximo, quantificacao):
    sep = "────────────────────"
    partes = [sep, f"*DIÁRIO DE LAVRA - ({dia:%d/%m/%Y})*", sep, "▶️ *OPERACIONAL*"]
    for i, estados in enumerate(turnos, 1):
        partes.extend([sep, f"*{i}º Turno*"])
        partes.extend(linha_equipamento(nome, estado) for nome, estado in zip(EQUIPAMENTOS, estados) if estado.strip())
    partes.extend([sep, "▶️ *INDICADORES*", sep,
        f"• Horas de Britagem: {fmt(indicadores['britagem'])} horas",
        f"• Horas de Limpeza: {fmt(indicadores['limpeza'])} horas",
        f"• Horas do Rompedor: {fmt(indicadores['rompedor'])} horas", sep,
        f"• Rocha Consumida: {fmt(indicadores['consumida'], 0)} Ton",
        f"• Rocha na Mina: {fmt(indicadores['mina'], 0)} Ton",
        f"• Desmon. Secundário: {fmt(indicadores['secundario'], 0)}%;", sep,
        f"• Rocha Perfurada: {fmt(indicadores['perfurada'], 0)} Ton",
        f"• Média da perfuração: {fmt(indicadores['media'])} m/h", sep,
        "▶️ *OBSERVAÇÕES*"])
    partes.extend(f"• {linha.strip()}" for linha in observacoes.splitlines() if linha.strip())
    if proximo.strip():
        partes.append(f"• Próximo Tiro: *{proximo.strip()}*")
    partes.extend([sep, quantificacao.strip() or "Segue quantificação ⬇️", sep])
    return "\n".join(partes)

with st.form("form_informe"):
    dia = st.date_input("📅 Data do informe", value=date.today(), format="DD/MM/YYYY")
    st.subheader("▶️ Operacional")
    st.caption("Selecione a situação de cada equipamento em cada turno. Deixe em branco se não quiser incluí-lo.")
    turnos = []
    for i in range(2):
        with st.expander(f"{i+1}º Turno", expanded=(i == 0)):
            estados = []
            for j, equipamento in enumerate(EQUIPAMENTOS):
                opcoes = ["(Não incluir)"] + SITUACOES
                padrao = EXEMPLOS[i][j]
                escolhido = st.selectbox(equipamento, opcoes, index=opcoes.index(padrao) if padrao else 0, key=f"t{i}_{j}")
                if escolhido == "Outro":
                    escolhido = st.text_input(f"Situação de {equipamento}", key=f"outro_{i}_{j}")
                estados.append("" if escolhido == "(Não incluir)" else escolhido)
            turnos.append(estados)
    st.subheader("▶️ Indicadores")
    a, b = st.columns(2)
    with a:
        britagem = st.number_input("Horas de britagem", min_value=0.0, value=21.1, step=0.1)
        rompedor = st.number_input("Horas do rompedor", min_value=0.0, value=10.5, step=0.1)
        consumida = st.number_input("Rocha consumida (Ton)", min_value=0.0, value=5080.0, step=1.0)
        secundario = st.number_input("Desmonte secundário (%)", min_value=0.0, max_value=100.0, value=14.0, step=1.0)
    with b:
        limpeza = st.number_input("Horas de limpeza", min_value=0.0, value=9.8, step=0.1)
        mina = st.number_input("Rocha na mina (Ton)", min_value=0.0, value=38821.0, step=1.0)
        perfurada = st.number_input("Rocha perfurada (Ton)", min_value=0.0, value=3480.0, step=1.0)
        media = st.number_input("Média da perfuração (m/h)", min_value=0.0, value=15.95, step=0.01)
    st.subheader("▶️ Observações")
    observacoes = st.text_area("Observações (uma por linha)", value="Estamos avançando na limpeza do Tiro 143", height=100)
    proximo = st.text_input("Próximo tiro", value="Sem Data")
    quantificacao = st.text_input("Mensagem final", value="Segue quantificação ⬇️")
    gerar = st.form_submit_button("✅ Gerar informe", use_container_width=True, type="primary")

if gerar:
    indicadores = dict(britagem=britagem, limpeza=limpeza, rompedor=rompedor, consumida=consumida,
                      mina=mina, secundario=secundario, perfurada=perfurada, media=media)
    st.session_state["informe_gerado"] = montar(dia, turnos, indicadores, observacoes, proximo, quantificacao)

if "informe_gerado" in st.session_state:
    texto = st.session_state["informe_gerado"]
    st.divider()
    st.subheader("📲 Mensagem pronta")
    st.caption("Use o botão de copiar do bloco abaixo. Os asteriscos aplicam negrito no WhatsApp.")
    st.code(texto, language=None, wrap_lines=True)
    st.download_button("📥 Baixar texto (.txt)", data=texto.encode("utf-8"),
                       file_name="diario_de_lavra.txt", mime="text/plain", use_container_width=True)
    st.link_button("📲 Abrir WhatsApp com mensagem", f"https://wa.me/?text={quote(texto)}", use_container_width=True)
    st.caption("O WhatsApp abrirá com a mensagem preenchida. Escolha o grupo e confirme o envio manualmente.")
