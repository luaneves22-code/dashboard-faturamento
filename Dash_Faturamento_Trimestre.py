import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from io import BytesIO

# =====================================
# CONFIGURAÇÃO DA PÁGINA
# =====================================
st.set_page_config(
    page_title="Dashboard Faturamento Trimestral",
    layout="wide"
)

st.title("📊 Faturamento por Trimestre")

# =====================================
# CONFIGURAÇÃO DO GOOGLE DRIVE
# =====================================
# ID do arquivo do Google Drive
GOOGLE_DRIVE_FILE_ID = "1yCiRoY-N7i3SviqxRMQIDzlONG-MtWjOqk3a0BCGRso"

# =====================================
# CARREGAR DADOS DO GOOGLE DRIVE
# =====================================
@st.cache_data(ttl=3600)  # Cache por 1 hora
def carregar_dados_google_drive(file_id):
    """Carrega dados direto do Google Drive"""
    nome_da_aba = "MATRIZ"
    
    try:
        # URL para download direto do Google Drive
        url = f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx"
        
        # Lê o arquivo Excel direto da URL
        df = pd.read_excel(
            url,
            sheet_name=nome_da_aba,
            header=1,
            engine='openpyxl'
        )
        return df, None
    except ValueError:
        erro = f"ERRO: A aba '{nome_da_aba}' não foi encontrada no arquivo Excel."
        return pd.DataFrame(), erro
    except Exception as e:
        erro = f"Erro ao carregar dados do Google Drive: {str(e)}"
        return pd.DataFrame(), erro

# Carrega os dados
with st.spinner("📥 Carregando dados do Google Drive..."):
    df, erro = carregar_dados_google_drive(GOOGLE_DRIVE_FILE_ID)

if erro:
    st.error(erro)
    st.info("💡 Verifique se o link do Google Drive está com permissão de visualização pública.")
    st.stop()

if df.empty:
    st.warning("Nenhum dado foi carregado. O aplicativo não pode continuar.")
    st.stop()

if df.empty:
    st.warning("Nenhum dado foi carregado. O aplicativo não pode continuar.")
    st.stop()

# =====================================
# FORMATAÇÃO DO CNPJ COM 14 DÍGITOS
# =====================================
# Corrige o CNPJ para sempre ter 14 dígitos com zeros à esquerda
if 'CNPJ' in df.columns:
    # Remove pontos, barras e hífens se houver
    df['CNPJ'] = df['CNPJ'].astype(str).str.replace(r'[.\-/]', '', regex=True)
    # Completa com zeros à esquerda até 14 dígitos
    df['CNPJ'] = df['CNPJ'].str.zfill(14)
    # Formata com máscara XX.XXX.XXX/XXXX-XX
    df['CNPJ_Formatado'] = df['CNPJ'].apply(
        lambda x: f"{x[:2]}.{x[2:5]}.{x[5:8]}/{x[8:12]}-{x[12:14]}" if len(x) == 14 else x
    )

# =====================================
# ABAS
# =====================================
aba1, aba2 = st.tabs(["📊 Dashboard", "📋 Lista Completa"])

# =====================================
# ABA DASHBOARD
# =====================================
with aba1:
    st.sidebar.header("🔎 Filtro")
    pesquisa = st.sidebar.text_input("Pesquisar (Nome, CNPJ, Código ou Regime)")

    df_filtrado = df
    if pesquisa:
        # Remove formatação da pesquisa para buscar apenas números no CNPJ
        pesquisa_limpa = pesquisa.replace(".", "").replace("-", "").replace("/", "").lower()
        
        # Busca em todas as colunas, incluindo CNPJ sem formatação
        df_filtrado = df[
            df.astype(str).apply(
                lambda row: (
                    pesquisa_limpa in ' '.join(row).replace(".", "").replace("-", "").replace("/", "").lower()
                ), 
                axis=1
            )
        ]

    empresas_disponiveis = df_filtrado["Razão Social"].unique()
    if len(empresas_disponiveis) > 0:
        empresa_selecionada = st.selectbox("Selecione a Empresa:", empresas_disponiveis)
        df_empresa = df_filtrado[df_filtrado["Razão Social"] == empresa_selecionada]

        if not df_empresa.empty:
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Ano", f"R$ {df_empresa['Total Total'].iloc[0]:,.2f}")
            col2.metric("Saídas Total", f"R$ {df_empresa['Saídas Total'].iloc[0]:,.2f}")
            col3.metric("Serviços Total", f"R$ {df_empresa['Servicos Total'].iloc[0]:,.2f}")

            trimestres = ["1º Trim.", "2º Trim.", "3º Trim.", "4º Trim."]
            valores = [
                df_empresa["Total 1º"].iloc[0], df_empresa["Total 2º"].iloc[0],
                df_empresa["Total 3º"].iloc[0], df_empresa["Total 4º"].iloc[0],
            ]

            # GRÁFICO COM COR AZUL MÉDIO ESCURO E TEXTO EM NEGRITO
            fig = go.Figure()

            # Adiciona a linha principal com marcadores
            fig.add_trace(go.Scatter(
                x=trimestres,
                y=valores,
                mode='lines+markers+text',
                text=[f"<b>R$ {v:,.0f}</b>" for v in valores],  # NEGRITO aplicado
                textposition="top center",
                textfont=dict(color='white', size=14),
                line=dict(width=3, color='#1E5A8E'),  # AZUL MÉDIO ESCURO
                marker=dict(size=10, color='#1E5A8E', line=dict(width=2, color='white')),
                hoverinfo='skip'
            ))

            # Configura o layout do gráfico
            fig.update_layout(
                template="plotly_dark",
                title=dict(
                    text="<b>Evolução do Faturamento por Trimestre</b>",  # TÍTULO EM NEGRITO
                    x=0.5, 
                    font_size=22
                ),
                xaxis_title="<b>Trimestre</b>",  # NEGRITO
                yaxis_title="<b>Faturamento (R$)</b>",  # NEGRITO
                showlegend=False,
                plot_bgcolor='rgba(0, 0, 0, 0.3)',
                paper_bgcolor='rgba(0, 0, 0, 0)',
                yaxis=dict(gridcolor='rgba(255, 255, 255, 0.1)'),
                xaxis=dict(showgrid=False)
            )

            st.plotly_chart(fig, use_container_width=True, theme=None)
    else:
        st.warning("Nenhuma empresa encontrada com o critério de pesquisa.")

# =====================================
# ABA LISTA COMPLETA
# =====================================
with aba2:
    st.subheader("📋 Dados Completos")

    # Cria uma cópia do dataframe para exibição
    df_exibir = df.copy()
    
    # Se existe CNPJ_Formatado, substitui a coluna CNPJ original
    if 'CNPJ_Formatado' in df_exibir.columns:
        df_exibir['CNPJ'] = df_exibir['CNPJ_Formatado']
        df_exibir = df_exibir.drop(columns=['CNPJ_Formatado'])

    @st.cache_data
    def gerar_excel(dataframe):
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            dataframe.to_excel(writer, index=False, sheet_name='Dados Completos')
        return output.getvalue()

    excel_bytes = gerar_excel(df_exibir)

    st.download_button(
        label="⬇️ Baixar Lista Completa em Excel",
        data=excel_bytes,
        file_name="Lista_Faturamento_Trimestre.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    
    st.dataframe(df_exibir, use_container_width=True)