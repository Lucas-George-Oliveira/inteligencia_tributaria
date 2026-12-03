"""
Estilos institucionais, cabeçalho RBAC e acessibilidade WCAG 2.1 AA/AAA
para o Painel Sefin — Palmas/TO.
"""

import html
import streamlit as st


def formatar_badge_faixa(faixa: str) -> str:
    """Adiciona indicador visual + texto à faixa de recuperabilidade (WCAG 1.4.1)."""
    texto = str(faixa or "").strip()
    chave = texto.lower()
    if "alta" in chave:
        return f"🟢 {texto}"
    if "média" in chave or "media" in chave:
        return f"🟡 {texto}"
    if "baixa" in chave:
        return f"🔴 {texto}"
    return f"⚪ {texto}" if texto else "—"


def aplicar_tema_sefin(alto_contraste: bool = False) -> None:
    """Aplica o tema institucional da Sefin ou o modo de Alto Contraste (WCAG AA/AAA)."""
    st.session_state["_sefin_alto_contraste"] = bool(alto_contraste)

    if alto_contraste:
        css = """
        <style>
        /* ===== MODO ALTO CONTRASTE (WCAG AAA — PRETO E BRANCO PURO) ===== */
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"] {
            background-color: #FFFFFF !important;
            color: #000000 !important;
        }

        /* Textos gerais da área principal */
        [data-testid="stMain"] h1,
        [data-testid="stMain"] h2,
        [data-testid="stMain"] h3,
        [data-testid="stMain"] h4,
        [data-testid="stMain"] p,
        [data-testid="stMain"] span,
        [data-testid="stMain"] label,
        [data-testid="stMain"] small,
        [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"] {
            color: #000000 !important;
        }

        /* Barra lateral em alto contraste */
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div:first-child {
            background-color: #FFFFFF !important;
            border-right: 3px solid #000000 !important;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] h4,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] small,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {
            color: #000000 !important;
        }

        /* Campos de formulário e filtros (sidebar e área principal) */
        input,
        textarea,
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div {
            background-color: #FFFFFF !important;
            color: #000000 !important;
            border: 2px solid #000000 !important;
        }

        /* Chips selecionados no multiselect */
        [data-baseweb="tag"] {
            background-color: #000000 !important;
            border: 1px solid #000000 !important;
        }
        [data-baseweb="tag"] span,
        [data-baseweb="tag"] svg {
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }

        /* Menus suspensos (portais BaseWeb) */
        [data-baseweb="popover"],
        [role="listbox"],
        [role="option"] {
            background-color: #FFFFFF !important;
            color: #000000 !important;
        }
        [role="option"]:hover {
            background-color: #E5E7EB !important;
            color: #000000 !important;
        }

        /* Todos os botões (incluindo Encerrar Sessão na barra lateral) */
        .stButton > button,
        [data-testid="stFormSubmitButton"] > button,
        [data-testid="stDownloadButton"] > button,
        [data-testid="stSidebar"] .stButton > button {
            background-color: #000000 !important;
            color: #FFFFFF !important;
            border: 2px solid #000000 !important;
            font-weight: 700 !important;
        }

        .stButton > button *,
        [data-testid="stFormSubmitButton"] > button *,
        [data-testid="stDownloadButton"] > button *,
        [data-testid="stSidebar"] .stButton > button * {
            color: #FFFFFF !important;
        }

        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover,
        [data-testid="stDownloadButton"] > button:hover,
        [data-testid="stSidebar"] .stButton > button:hover {
            background-color: #FFFFFF !important;
            color: #000000 !important;
            border: 3px solid #000000 !important;
        }

        .stButton > button:hover *,
        [data-testid="stFormSubmitButton"] > button:hover *,
        [data-testid="stDownloadButton"] > button:hover *,
        [data-testid="stSidebar"] .stButton > button:hover * {
            color: #000000 !important;
        }

        /* Cartões de métricas, abas e alertas */
        [data-testid="stMetric"] {
            background-color: #FFFFFF !important;
            border: 2px solid #000000 !important;
            border-radius: 8px !important;
            padding: 12px 16px !important;
        }

        [data-baseweb="tab-list"] {
            border-bottom: 2px solid #000000 !important;
        }

        [data-baseweb="tab"] {
            color: #000000 !important;
            font-weight: 700 !important;
        }

        [data-testid="stAlert"] {
            background-color: #FFFFFF !important;
            color: #000000 !important;
            border: 2px solid #000000 !important;
        }
        </style>
        """
    else:
        css = """
        <style>
        /* ===== TEMA INSTITUCIONAL SEFIN PALMAS ===== */
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {
            background-color: #F4F7FB !important;
            color: #0F172A !important;
        }

        [data-testid="stHeader"] {
            background-color: rgba(244, 247, 251, 0.9) !important;
        }

        /* Barra lateral azul-marinho institucional */
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div:first-child {
            background-color: #0D2B52 !important;
            border-right: 1px solid #1E3A5F !important;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] h4,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] small,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {
            color: #F8FAFC !important;
        }

        /* Campos de entrada na barra lateral com fundo branco e texto escuro */
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="input"] > div {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #93C5FD !important;
            border-radius: 6px !important;
        }

        [data-testid="stSidebar"] input {
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
        }

        /* Botões +/- do number_input na barra lateral */
        [data-testid="stSidebar"] [data-testid="stNumberInput"] button {
            background-color: #E2E8F0 !important;
            color: #0F172A !important;
            border: none !important;
        }
        [data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {
            fill: #0F172A !important;
        }

        /* Chips do multiselect na barra lateral */
        [data-testid="stSidebar"] [data-baseweb="tag"] {
            background-color: #1D4ED8 !important;
            border-radius: 4px !important;
        }
        [data-testid="stSidebar"] [data-baseweb="tag"] span,
        [data-testid="stSidebar"] [data-baseweb="tag"] svg {
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }

        /* Menus suspensos (portais BaseWeb) */
        [data-baseweb="popover"],
        [role="listbox"],
        [role="option"] {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
        }
        [role="option"]:hover {
            background-color: #EFF6FF !important;
            color: #0D2B52 !important;
        }

        /* Botão Encerrar Sessão (e demais botões na barra lateral): alto contraste legível */
        [data-testid="stSidebar"] .stButton > button {
            background-color: #FFFFFF !important;
            color: #0D2B52 !important;
            border: 1.5px solid #93C5FD !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2) !important;
            transition: all 0.15s ease-in-out !important;
        }

        [data-testid="stSidebar"] .stButton > button p,
        [data-testid="stSidebar"] .stButton > button span,
        [data-testid="stSidebar"] .stButton > button div {
            color: #0D2B52 !important;
            font-weight: 700 !important;
        }

        [data-testid="stSidebar"] .stButton > button:hover {
            background-color: #FEE2E2 !important;
            color: #991B1B !important;
            border-color: #FCA5A5 !important;
        }

        [data-testid="stSidebar"] .stButton > button:hover p,
        [data-testid="stSidebar"] .stButton > button:hover span,
        [data-testid="stSidebar"] .stButton > button:hover div {
            color: #991B1B !important;
        }

        /* Botões da área principal */
        [data-testid="stMain"] [data-testid="stFormSubmitButton"] > button[kind="primary"],
        [data-testid="stMain"] .stButton > button[kind="primary"] {
            background-color: #104281 !important;
            color: #FFFFFF !important;
            border: 1px solid #104281 !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }

        [data-testid="stMain"] [data-testid="stFormSubmitButton"] > button[kind="primary"] *,
        [data-testid="stMain"] .stButton > button[kind="primary"] * {
            color: #FFFFFF !important;
        }

        [data-testid="stMain"] [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
        [data-testid="stMain"] .stButton > button[kind="primary"]:hover {
            background-color: #0D366B !important;
            border-color: #0D366B !important;
        }

        [data-testid="stMain"] [data-testid="stDownloadButton"] > button,
        [data-testid="stMain"] .stButton > button[kind="secondary"] {
            background-color: #FFFFFF !important;
            color: #104281 !important;
            border: 1.5px solid #104281 !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }

        [data-testid="stMain"] [data-testid="stDownloadButton"] > button *,
        [data-testid="stMain"] .stButton > button[kind="secondary"] * {
            color: #104281 !important;
        }

        [data-testid="stMain"] [data-testid="stDownloadButton"] > button:hover,
        [data-testid="stMain"] .stButton > button[kind="secondary"]:hover {
            background-color: #EFF6FF !important;
        }

        /* Cartões de métricas (KPIs) */
        [data-testid="stMetric"] {
            background-color: #FFFFFF !important;
            border: 1px solid #DBEAFE !important;
            border-left: 4px solid #2A78D6 !important;
            border-radius: 10px !important;
            padding: 14px 18px !important;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05) !important;
        }

        [data-testid="stMetricLabel"] * {
            color: #475569 !important;
            font-weight: 600 !important;
        }

        [data-testid="stMetricValue"] * {
            color: #0D2B52 !important;
            font-weight: 700 !important;
        }

        /* Abas de navegação */
        [data-baseweb="tab-list"] {
            background-color: #FFFFFF !important;
            padding: 4px 8px !important;
            border-radius: 10px !important;
            border: 1px solid #E2E8F0 !important;
            gap: 4px !important;
        }

        [data-baseweb="tab"] {
            border-radius: 6px !important;
            font-weight: 600 !important;
            color: #334155 !important;
        }

        [aria-selected="true"][data-baseweb="tab"] {
            background-color: #EFF6FF !important;
            color: #104281 !important;
        }
        </style>
        """

    st.markdown(css, unsafe_allow_html=True)


def renderizar_cabecalho_institucional(usuario_logado: dict) -> None:
    """Renderiza a barra superior institucional com identificação do servidor autenticado."""
    alto_contraste = bool(st.session_state.get("_sefin_alto_contraste", False))
    nome = html.escape(str(usuario_logado.get("nome", "Servidor Autenticado")))
    matricula = html.escape(str(usuario_logado.get("matricula", "—")))
    perfil = html.escape(str(usuario_logado.get("perfil", "Analista")))

    if alto_contraste:
        estilo_box = (
            "background:#FFFFFF;color:#000000;border:3px solid #000000;"
            "border-radius:8px;padding:16px 22px;margin-bottom:16px;"
            "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;"
        )
        estilo_sub = "color:#000000;font-size:0.88rem;margin-top:4px;font-weight:600;"
        estilo_badge = (
            "background:#000000;color:#FFFFFF;padding:6px 12px;border-radius:6px;"
            "font-size:0.85rem;font-weight:700;"
        )
    else:
        estilo_box = (
            "background:linear-gradient(135deg,#0D2B52 0%,#104281 60%,#1C5CAB 100%);"
            "color:#FFFFFF;border-radius:12px;padding:18px 24px;margin-bottom:16px;"
            "box-shadow:0 4px 12px rgba(13,43,82,0.16);"
            "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;"
        )
        estilo_sub = "color:#DBEAFE;font-size:0.88rem;margin-top:4px;"
        estilo_badge = (
            "background:rgba(255,255,255,0.16);color:#FFFFFF;border:1px solid rgba(255,255,255,0.35);"
            "padding:7px 14px;border-radius:8px;font-size:0.85rem;font-weight:600;"
        )

    st.markdown(
        f"""
        <div style="{estilo_box}">
            <div>
                <div style="font-size:0.78rem;letter-spacing:0.06em;text-transform:uppercase;opacity:0.9;">
                    Prefeitura Municipal de Palmas · Secretaria Municipal da Fazenda (Sefin)
                </div>
                <div style="font-size:1.35rem;font-weight:700;margin-top:2px;">
                    Painel de Recuperabilidade da Dívida Ativa
                </div>
                <div style="{estilo_sub}">
                    Priorização Preditiva, Governança LGPD e Proteção Social (RNF01)
                </div>
            </div>
            <div style="{estilo_badge}">
                👤 {nome} · Matrícula {matricula} ({perfil})
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )