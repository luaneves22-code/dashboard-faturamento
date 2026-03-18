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
GOOGLE_DRIVE_FILE_ID = "1yCiRoY-N7i3SviqxRMQIDzlONG-MtWjOqk3a0BCGRso"

# ⚙️ AJUSTE AQUI se os nomes das colunas forem diferentes na sua planilha
COL_REGIME = "REGIME TRIBUTÁRIO"   # nome do cabeçalho da coluna D
COL_GRUPO  = "GRUPO"               # nome do cabeçalho da coluna E

# =====================================
# CARREGAR DADOS DO GOOGLE DRIVE
# =====================================
@st.cache_data(ttl=3600)
def carregar_dados_google_drive(file_id):
    """Carrega dados direto do Google Drive"""
    nome_da_aba = "MATRIZ"
    try:
        url = f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx"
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

with st.spinner("📥 Carregando dados do Google Drive..."):
    df, erro = carregar_dados_google_drive(GOOGLE_DRIVE_FILE_ID)

if erro:
    st.error(erro)
    st.info("💡 Verifique se o link do Google Drive está com permissão de visualização pública.")
    st.stop()

if df.empty:
    st.warning("Nenhum dado foi carregado. O aplicativo não pode continuar.")
    st.stop()

# =====================================
# FORMATAÇÃO DO CNPJ COM 14 DÍGITOS
# =====================================
if 'CNPJ' in df.columns:
    df['CNPJ'] = df['CNPJ'].fillna('').astype(str).str.strip()
    df['CNPJ'] = df['CNPJ'].str.replace(r'[.\-/]', '', regex=True)
    df['CNPJ'] = df['CNPJ'].str.replace(r'[^0-9]', '', regex=True)  # remove "nan" e outros não-números
    df['CNPJ'] = df['CNPJ'].str.zfill(14)
    df['CNPJ_Formatado'] = df['CNPJ'].apply(
        lambda x: f"{x[:2]}.{x[2:5]}.{x[5:8]}/{x[8:12]}-{x[12:14]}" if isinstance(x, str) and len(x) == 14 else x
    )

# =====================================
# CONVERSÃO NUMÉRICA GLOBAL
# =====================================
def limpar_numero(valor):
    """Converte R$ 58.739,18 para 58739.18"""
    try:
        if pd.isna(valor):
            return 0.0
        s = str(valor).strip()
        s = s.replace('R$', '').strip()
        s = s.replace('.', '')
        s = s.replace(',', '.')
        return float(s)
    except:
        return 0.0

colunas_numericas = [
    "Saídas 1º", "Servicos 1º", "Total 1º",
    "Saídas 2º", "Servicos 2º", "Total 2º",
    "Saídas 3º", "Servicos 3º", "Total 3º",
    "Saídas 4º", "Servicos 4º", "Total 4º",
    "Saídas Total", "Servicos Total", "Total Total"
]
for col in colunas_numericas:
    if col in df.columns:
        df[col] = df[col].apply(limpar_numero)

# =====================================
# ABAS
# =====================================
aba1, aba2, aba3 = st.tabs(["📊 Dashboard", "📋 Lista Completa", "🌳 Organograma"])

# =====================================
# ABA DASHBOARD
# =====================================
with aba1:

    st.sidebar.header("🔎 Filtros")

    # ── Pesquisa por texto livre ──────────────────────────────────────────────
    pesquisa = st.sidebar.text_input("Pesquisar (Nome, CNPJ, Código...)")

    # ── Filtro dinâmico: Grupo ────────────────────────────────────────────────
    if COL_GRUPO in df.columns:
        grupos_disponiveis = sorted(df[COL_GRUPO].dropna().astype(str).unique())
        grupos_selecionados = st.sidebar.multiselect(
            "Grupo",
            options=grupos_disponiveis,
            default=[],          # vazio = todos
            placeholder="Todos os grupos"
        )
    else:
        grupos_selecionados = []
        st.sidebar.warning(f"Coluna '{COL_GRUPO}' não encontrada.")

    # ── Filtro dinâmico: Regime Tributário ────────────────────────────────────
    if COL_REGIME in df.columns:
        regimes_disponiveis = sorted(df[COL_REGIME].dropna().astype(str).unique())
        regimes_selecionados = st.sidebar.multiselect(
            "Regime Tributário",
            options=regimes_disponiveis,
            default=[],          # vazio = todos
            placeholder="Todos os regimes"
        )
    else:
        regimes_selecionados = []
        st.sidebar.warning(f"Coluna '{COL_REGIME}' não encontrada.")

    # ── Aplicar filtros em sequência ──────────────────────────────────────────
    df_filtrado = df.copy()

    # 1. Pesquisa por texto livre
    if pesquisa:
        pesquisa_limpa = pesquisa.replace(".", "").replace("-", "").replace("/", "").lower()
        df_filtrado = df_filtrado[
            df_filtrado.astype(str).apply(
                lambda row: (
                    pesquisa_limpa in ' '.join(row)
                    .replace(".", "").replace("-", "").replace("/", "").lower()
                ),
                axis=1
            )
        ]

    # 2. Filtro de Grupo (multiselect — vazio significa "todos")
    if grupos_selecionados:
        df_filtrado = df_filtrado[
            df_filtrado[COL_GRUPO].astype(str).isin(grupos_selecionados)
        ]

    # 3. Filtro de Regime Tributário (multiselect — vazio significa "todos")
    if regimes_selecionados:
        df_filtrado = df_filtrado[
            df_filtrado[COL_REGIME].astype(str).isin(regimes_selecionados)
        ]

    # ── Contador de resultados ────────────────────────────────────────────────
    st.sidebar.markdown(f"**{len(df_filtrado)} empresa(s) encontrada(s)**")

    empresas_disponiveis = df_filtrado["Razão Social"].unique()

    if len(empresas_disponiveis) > 0:

        # ── CONSOLIDADO: soma de todas as empresas filtradas ──────────────────
        st.markdown("### 📊 Consolidado das empresas filtradas")

        total_ano      = df_filtrado["Total Total"].sum()
        total_saidas   = df_filtrado["Saídas Total"].sum()
        total_servicos = df_filtrado["Servicos Total"].sum()

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Ano (consolidado)",      f"R$ {total_ano:,.2f}")
        col2.metric("Saídas Total (consolidado)",   f"R$ {total_saidas:,.2f}")
        col3.metric("Serviços Total (consolidado)", f"R$ {total_servicos:,.2f}")

        trimestres = ["1º Trim.", "2º Trim.", "3º Trim.", "4º Trim."]
        valores_consolidado = [
            df_filtrado["Total 1º"].sum(),
            df_filtrado["Total 2º"].sum(),
            df_filtrado["Total 3º"].sum(),
            df_filtrado["Total 4º"].sum(),
        ]

        fig_cons = go.Figure()
        fig_cons.add_trace(go.Scatter(
            x=trimestres,
            y=valores_consolidado,
            mode="lines+markers+text",
            text=[f"<b>R$ {v:,.0f}</b>" for v in valores_consolidado],
            textposition="top center",
            textfont=dict(color="white", size=14),
            line=dict(width=3, color="#1E8E3E"),
            marker=dict(size=10, color="#1E8E3E", line=dict(width=2, color="white")),
            hoverinfo="skip"
        ))
        fig_cons.update_layout(
            template="plotly_dark",
            title=dict(text="<b>Faturamento Consolidado por Trimestre</b>", x=0.5, font_size=20),
            xaxis_title="<b>Trimestre</b>",
            yaxis_title="<b>Faturamento (R$)</b>",
            showlegend=False,
            plot_bgcolor="rgba(0,0,0,0.3)",
            paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="rgba(255,255,255,0.1)"),
            xaxis=dict(showgrid=False)
        )
        st.plotly_chart(fig_cons, use_container_width=True, theme=None)

        st.divider()

        # ── INDIVIDUAL: detalhe por empresa ──────────────────────────────────
        st.markdown("### 🏢 Detalhe por Empresa")
        empresa_selecionada = st.selectbox("Selecione a Empresa:", empresas_disponiveis)
        df_empresa = df_filtrado[df_filtrado["Razão Social"] == empresa_selecionada]

        if not df_empresa.empty:

            info_cols = st.columns(2)
            if COL_GRUPO in df_empresa.columns:
                info_cols[0].caption(f"🏢 Grupo: **{df_empresa[COL_GRUPO].iloc[0]}**")
            if COL_REGIME in df_empresa.columns:
                info_cols[1].caption(f"📑 Regime: **{df_empresa[COL_REGIME].iloc[0]}**")

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Ano",      f"R$ {df_empresa['Total Total'].iloc[0]:,.2f}")
            col2.metric("Saídas Total",   f"R$ {df_empresa['Saídas Total'].iloc[0]:,.2f}")
            col3.metric("Serviços Total", f"R$ {df_empresa['Servicos Total'].iloc[0]:,.2f}")

            trimestres = ["1º Trim.", "2º Trim.", "3º Trim.", "4º Trim."]
            valores = [
                df_empresa["Total 1º"].iloc[0],
                df_empresa["Total 2º"].iloc[0],
                df_empresa["Total 3º"].iloc[0],
                df_empresa["Total 4º"].iloc[0],
            ]

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=trimestres,
                y=valores,
                mode='lines+markers+text',
                text=[f"<b>R$ {v:,.0f}</b>" for v in valores],
                textposition="top center",
                textfont=dict(color='white', size=14),
                line=dict(width=3, color='#1E5A8E'),
                marker=dict(size=10, color='#1E5A8E', line=dict(width=2, color='white')),
                hoverinfo='skip'
            ))

            fig.update_layout(
                template="plotly_dark",
                title=dict(
                    text="<b>Evolução do Faturamento por Trimestre</b>",
                    x=0.5,
                    font_size=22
                ),
                xaxis_title="<b>Trimestre</b>",
                yaxis_title="<b>Faturamento (R$)</b>",
                showlegend=False,
                plot_bgcolor='rgba(0, 0, 0, 0.3)',
                paper_bgcolor='rgba(0, 0, 0, 0)',
                yaxis=dict(gridcolor='rgba(255, 255, 255, 0.1)'),
                xaxis=dict(showgrid=False)
            )

            st.plotly_chart(fig, use_container_width=True, theme=None)
    else:
        st.warning("Nenhuma empresa encontrada com os filtros aplicados.")

# =====================================
# ABA LISTA COMPLETA
# =====================================
with aba2:
    st.subheader("📋 Dados Completos")

    df_exibir = df.copy()

    if 'CNPJ_Formatado' in df_exibir.columns:
        df_exibir['CNPJ'] = df_exibir['CNPJ_Formatado']
        df_exibir = df_exibir.drop(columns=['CNPJ_Formatado'])

    @st.cache_data
    def gerar_excel(_dataframe):
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            _dataframe.to_excel(writer, index=False, sheet_name='Dados Completos')
        return output.getvalue()

    excel_bytes = gerar_excel(df_exibir)

    st.download_button(
        label="⬇️ Baixar Lista Completa em Excel",
        data=excel_bytes,
        file_name="Lista_Faturamento_Trimestre.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    st.dataframe(df_exibir, use_container_width=True)




# =====================================
# ABA ORGANOGRAMA
# =====================================
with aba3:
    st.subheader("🌳 Organograma — Grupos e Empresas")

    if COL_GRUPO not in df.columns:
        st.warning(f"Coluna '{COL_GRUPO}' não encontrada.")
    else:
        # ── Filtro lateral igual ao Dashboard ────────────────────────────────
        grupos_org = sorted(df[COL_GRUPO].dropna().astype(str).unique())
        grupos_org = [g for g in grupos_org if g.strip().lower() != 'nan']
        grupos_org_sel = st.sidebar.multiselect(
            "Grupo (Organograma)",
            options=grupos_org,
            default=[],
            placeholder="Todos os grupos",
            key="org_grupos"
        )

        df_org = df.copy()
        if grupos_org_sel:
            df_org = df_org[df_org[COL_GRUPO].astype(str).isin(grupos_org_sel)]

        # Separa grupos reais dos sem grupo / grupo sozinho
        todos_grupos = df_org[COL_GRUPO].dropna().astype(str)
        todos_grupos = todos_grupos[todos_grupos.str.strip().str.lower() != 'nan']
        contagem_grupos = todos_grupos.value_counts()

        grupos_principais = sorted([g for g in contagem_grupos[contagem_grupos > 1].index if g.strip() != '0'])
        grupos_secundarios = sorted([g for g in contagem_grupos[contagem_grupos == 1].index if g.strip() != '0'])
        grupos_zero        = sorted([g for g in contagem_grupos.index if g.strip() == '0'])
        grupos_sem_grupo   = df_org[
            df_org[COL_GRUPO].isna() | df_org[COL_GRUPO].astype(str).str.strip().str.lower().isin(['nan', ''])
        ]["Razão Social"].tolist()

        grupos_para_exibir = grupos_principais + grupos_secundarios + grupos_zero

        total_exibir = len(df_org)
        total_grupos = len(grupos_para_exibir)
        st.markdown(f"**{total_exibir} empresa(s) em {total_grupos} grupo(s)**")

        # ── Função auxiliar para renderizar empresas de um grupo ─────────────
        def renderizar_empresas(df_grupo):
            # Cabeçalho das colunas
            h1, h2, h3, h4 = st.columns([4, 3, 3, 2])
            h1.markdown("<span style='color:#888;font-size:0.8em'>EMPRESA</span>", unsafe_allow_html=True)
            h2.markdown("<span style='color:#888;font-size:0.8em'>CNPJ</span>", unsafe_allow_html=True)
            h3.markdown("<span style='color:#888;font-size:0.8em'>REGIME TRIBUTÁRIO</span>", unsafe_allow_html=True)
            h4.markdown("<span style='color:#888;font-size:0.8em'>FATURAMENTO</span>", unsafe_allow_html=True)

            for _, row in df_grupo.sort_values("Razão Social").iterrows():
                empresa = str(row["Razão Social"])
                cnpj    = str(row.get("CNPJ_Formatado", row.get("CNPJ", "")))
                regime  = str(row.get(COL_REGIME, ""))
                total   = row["Total Total"]

                c1, c2, c3, c4 = st.columns([4, 3, 3, 2])
                c1.markdown(f"🏢 &nbsp;**{empresa}**")
                c2.markdown(f"<span style='color:#e0e0e0;font-size:0.9em'>{cnpj}</span>", unsafe_allow_html=True)
                c3.markdown(f"<span style='color:#f0c040;font-size:0.9em'>{regime}</span>", unsafe_allow_html=True)
                c4.markdown(f"<span style='color:#4cffb0;font-size:0.95em;font-weight:bold'>R$ {total:,.2f}</span>", unsafe_allow_html=True)

        # ── Renderiza grupos principais e secundários ─────────────────────────
        for grupo in grupos_para_exibir:
            df_grupo = df_org[df_org[COL_GRUPO].astype(str) == grupo].copy()
            total_grupo = df_grupo["Total Total"].sum()
            qtd = len(df_grupo)

            st.markdown(
                f"""<div style="
                    background: linear-gradient(90deg, #1a3a5c 0%, #0d2137 100%);
                    border-left: 5px solid #2e9cff;
                    border-radius: 8px;
                    padding: 12px 18px;
                    margin-top: 24px;
                    margin-bottom: 8px;
                ">
                    <span style="color:#2e9cff;font-size:1.15em;font-weight:bold">📁 {grupo}</span>
                    &nbsp;&nbsp;
                    <span style="color:#aaa;font-size:0.9em">{qtd} empresa(s)</span>
                    &nbsp;&nbsp;|&nbsp;&nbsp;
                    <span style="color:#4cffb0;font-size:0.95em;font-weight:bold">R$ {total_grupo:,.2f}</span>
                </div>""",
                unsafe_allow_html=True
            )

            renderizar_empresas(df_grupo)

        # ── Empresas sem grupo no final ───────────────────────────────────────
        df_sem_grupo = df_org[
            df_org[COL_GRUPO].isna() | df_org[COL_GRUPO].astype(str).str.strip().str.lower().isin(['nan', ''])
        ]
        if not df_sem_grupo.empty:
            total_sg = df_sem_grupo["Total Total"].sum()
            qtd_sg   = len(df_sem_grupo)

            st.markdown(
                f"""<div style="
                    background: linear-gradient(90deg, #2a2a2a 0%, #1a1a1a 100%);
                    border-left: 5px solid #888;
                    border-radius: 8px;
                    padding: 12px 18px;
                    margin-top: 32px;
                    margin-bottom: 8px;
                ">
                    <span style="color:#aaa;font-size:1.15em;font-weight:bold">📂 Sem Grupo</span>
                    &nbsp;&nbsp;
                    <span style="color:#888;font-size:0.9em">{qtd_sg} empresa(s)</span>
                    &nbsp;&nbsp;|&nbsp;&nbsp;
                    <span style="color:#4cffb0;font-size:0.95em;font-weight:bold">R$ {total_sg:,.2f}</span>
                </div>""",
                unsafe_allow_html=True
            )
            renderizar_empresas(df_sem_grupo)

        st.markdown("<br>", unsafe_allow_html=True)