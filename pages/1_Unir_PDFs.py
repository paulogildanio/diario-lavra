"""Página adicional do Diário de Lavra: união local de dois PDFs."""
from io import BytesIO
import re
import streamlit as st
from pypdf import PdfReader, PdfWriter

st.set_page_config(page_title='Unir PDFs | Diário de Lavra', page_icon='📎', layout='centered')
st.markdown('''<style>
.block-container{max-width:860px;padding-top:1rem}
.hero{background:linear-gradient(110deg,#12364a,#226d67);color:white;padding:1.4rem;border-radius:16px;margin-bottom:1rem}
.hero h1{color:white;margin:0;font-size:clamp(1.6rem,4vw,2.3rem)}
.hero p{color:#e2f5ed;margin:.4rem 0 0}
div[data-testid="stDownloadButton"] button{min-height:48px;border-radius:10px;font-weight:650}
</style>''', unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>📎 Unir arquivos PDF</h1><p>Diário de Lavra • Preparar documento para WhatsApp</p></div>', unsafe_allow_html=True)
st.caption('Escolha dois PDFs na ordem em que as páginas devem aparecer. O processamento é feito em memória.')

primeiro = st.file_uploader('1º PDF', type='pdf', key='pdf_primeiro')
segundo = st.file_uploader('2º PDF', type='pdf', key='pdf_segundo')
nome = st.text_input('Nome do arquivo final', value='Diario_de_Lavra_Anexos')
nome = re.sub(r'[^\w .-]', '_', nome.strip(), flags=re.UNICODE)
if nome.lower().endswith('.pdf'):
    nome = nome[:-4]
nome = nome.strip(' .')[:100]

if not nome:
    st.warning('Informe um nome para o arquivo final.')
elif primeiro is None or segundo is None:
    st.info('Selecione os dois PDFs para preparar o arquivo unificado.')
else:
    try:
        escritor = PdfWriter()
        paginas = 0
        for arquivo in (primeiro, segundo):
            leitor = PdfReader(BytesIO(arquivo.getvalue()))
            if leitor.is_encrypted:
                raise ValueError('PDF protegido por senha')
            if len(leitor.pages) == 0:
                raise ValueError('PDF sem páginas')
            paginas += len(leitor.pages)
            escritor.append(leitor, import_outline=False)
        saida = BytesIO()
        escritor.write(saida)
        escritor.close()
        st.success(f'PDF pronto: {paginas} páginas reunidas.')
        st.download_button('📥 Baixar PDF unificado', data=saida.getvalue(),
                           file_name=f'{nome}.pdf', mime='application/pdf',
                           use_container_width=True)
        st.caption('Após baixar, abra o WhatsApp e anexe o PDF na conversa ou grupo desejado.')
    except Exception:
        st.error('Não foi possível unir os PDFs. Confira se são arquivos válidos e sem senha.')
