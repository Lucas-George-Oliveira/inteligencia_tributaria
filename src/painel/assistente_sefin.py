"""
Assistente Virtual Institucional da Sefin Palmas.

Responde UNICAMENTE a dúvidas sobre o Sistema de Inteligência Tributária,
regras de negócio (IPTU/ISS, RNF01), métricas do modelo, LGPD e operação do painel.
Bloqueia automaticamente qualquer solicitação fora do escopo do sistema.
"""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.ml.protecao_iptu_social import FUNDAMENTO_LEGAL
from src.painel.auditoria import registrar_evento_auditoria

MENSAGEM_BOAS_VINDAS = (
    "Olá! Sou o **Assistente Institucional do Sistema de Inteligência Tributária (Sefin Palmas)**. "
    "Posso ajudar exclusivamente com dúvidas sobre:\n"
    "- Funcionamento das abas do painel (**Ranking, Mapa, Projeção, Simulador, Métricas e Auditoria**);\n"
    "- Cálculo do **Score de Recuperabilidade (0–1000)**, faixas A–D e ações recomendadas;\n"
    "- Regras legais e éticas (**RNF01 / IPTU Social**, **LGPD Arts. 20 e 37**, **Fairlearn** e **SHAP**);\n"
    "- Interpretação das métricas do modelo (**ROC AUC, Recall, Precisão, F1 e limiar**) e dos números da carteira filtrada."
)

MENSAGEM_FORA_ESCOPO = (
    "⛔ **Solicitação fora do escopo do sistema.**\n\n"
    "Sou um assistente restrito exclusivamente ao **Sistema de Inteligência Tributária da Sefin Palmas**. "
    "Não respondo sobre assuntos gerais, externos ou não relacionados a esta plataforma.\n\n"
    "Posso ajudar com dúvidas sobre **métricas do modelo, cálculo do score, proteção do IPTU Social (RNF01), "
    "governança LGPD, perfis de acesso ou interpretação dos dados exibidos neste painel**."
)

# Vocabulário permitido (normalizado sem acentos e em minúsculas)
TERMOS_DOMINIO = {
    # Identidade e negócio tributário
    "sefin", "palmas", "tocantins", "prefeitura", "tributo", "tributario", "tributaria",
    "iptu", "iss", "divida", "ativa", "arrecadacao", "cobranca", "contribuinte",
    "imovel", "imobiliaria", "setor", "urbano", "parcelamento", "refis", "venal",
    "inadimplencia", "inadimplente", "adimplencia", "recuperabilidade", "recuperar",
    "retorno", "esperado", "carteira", "cadastro", "inscricao",
    # Funcionalidades e abas do painel
    "painel", "sistema", "plataforma", "aba", "abas", "ranking", "mapa", "calor",
    "projecao", "curva", "capacidade", "simulador", "simular", "metrica", "metricas",
    "auditoria", "historico", "log", "logs", "parecer", "encaminhamento",
    "filtro", "filtros", "exportar", "exportacao", "csv", "tabela", "grafico",
    # Segurança, RBAC e Acessibilidade
    "login", "credencial", "senha", "matricula", "acesso", "perfil", "perfis",
    "rbac", "auditor", "analista", "gestor", "sessao", "contraste", "wcag", "acessibilidade",
    # Modelagem, Ética e LGPD
    "modelo", "algoritmo", "ia", "inteligencia", "artificial", "predicao", "preditivo",
    "score", "nota", "faixa", "faixas", "limiar", "threshold", "probabilidade",
    "auc", "roc", "recall", "precisao", "f1", "acuracia", "ks",
    "regressao", "logistica", "temporal", "split", "vazamento",
    "shap", "explicabilidade", "explicacao", "fairlearn", "fairness", "vies", "paridade",
    "lgpd", "rnf01", "iptu social", "social", "idoso", "aposentado", "pensionista", "pcd",
    "pseudonimizacao", "pseudonimizado", "sha256", "sha-256", "hash", "integridade",
    "sintetico", "sinteticos", "sintetica", "etl", "nucleogov", "ibge", "banco", "postgresql",
    # Intenções diretas de ajuda sobre o próprio sistema
    "como usar", "como funciona", "o que significa", "o que e", "ajuda", "tutorial", "guia",
}


def _normalizar_texto(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sem_acento).strip()


def verificar_escopo_sistema(pergunta: str) -> bool:
    """Retorna True somente se a pergunta estiver ligada ao domínio do sistema Sefin."""
    norm = _normalizar_texto(pergunta)
    if not norm or len(norm) < 2:
        return False
    return any(termo in norm for termo in TERMOS_DOMINIO)


def _formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _construir_resumo_contexto(df: pd.DataFrame, meta: dict[str, Any]) -> dict[str, str]:
    """Extrai métricas atualizadas da carteira filtrada e dos metadados do modelo."""
    m = meta.get("metricas_teste", {})
    setor_critico = "N/D"
    prob_critica = "0,0%"
    if not df.empty and "setor_urbano" in df.columns:
        grp = df.groupby("setor_urbano")["prob_inadimplencia"].mean().sort_values(ascending=False)
        if not grp.empty:
            setor_critico = str(grp.index[0])
            prob_critica = f"{grp.iloc[0]:.1%}".replace(".", ",")

    return {
        "qtd_contribuintes": f"{len(df):,}".replace(",", "."),
        "divida_total": _formatar_brl(float(df["valor_divida_consolidada"].sum())) if not df.empty else "R$ 0,00",
        "retorno_total": _formatar_brl(float(df["retorno_esperado_estimado"].sum())) if not df.empty else "R$ 0,00",
        "score_medio": f"{df['score_recuperabilidade'].mean():.0f}" if not df.empty else "0",
        "setor_critico": setor_critico,
        "prob_critica": prob_critica,
        "modelo_campeao": str(meta.get("modelo_campeao", "Regressao_Logistica_Temporal")),
        "limiar": f"{float(meta.get('limiar_decisao_f1', 0.23)):.2f}".replace(".", ","),
        "roc_auc": f"{float(m.get('ROC_AUC_Teste', 0.617)):.3f}".replace(".", ","),
        "recall": f"{float(m.get('Recall_Teste', 0.739)):.3f}".replace(".", ","),
        "precisao": f"{float(m.get('Precisao_Teste', 0.294)):.3f}".replace(".", ","),
        "f1": f"{float(m.get('F1_Teste', 0.421)):.3f}".replace(".", ","),
    }


RAIZ_PROJETO = Path(__file__).resolve().parents[2]


MODELOS_GEMINI_PRIORIDADE = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite",
]


def _consultar_llm_opcional(pergunta: str, ctx: dict[str, str]) -> str | None:
    """Usa Gemini com failover automático entre modelos; recorre ao motor local se todos falharem."""
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(dotenv_path=RAIZ_PROJETO / ".env", override=True)
        load_dotenv(override=False)
    except Exception:
        pass

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
        except Exception:
            api_key = None

    if not api_key:
        st.session_state["_status_llm"] = f"Chave GEMINI_API_KEY não encontrada em {RAIZ_PROJETO / '.env'}"
        return None

    try:
        from google import genai  # type: ignore
    except ImportError:
        st.session_state["_status_llm"] = "Pacote 'google-genai' não instalado neste ambiente Python (.venv)."
        return None

    prompt_sistema = (
        "Você é o Assistente Institucional do Sistema de Inteligência Tributária da Sefin Palmas/TO. "
        "REGRA INVIOLÁVEL: Responda UNICAMENTE sobre este sistema, suas telas, regras de negócio (IPTU/ISS), "
        "métricas do modelo preditivo, LGPD, proteção RNF01 (IPTU Social) e os indicadores da carteira abaixo. "
        "Você pode explicar coisas relacionadas a esses tópicos, por exemplo: a diferença entre as métricas, "
        "como os indicadores são calculados, ou quais são os critérios para classificação de risco, dentre outros. "
        "Se o usuário perguntar qualquer coisa fora do sistema, recuse educadamente em 2 linhas.\n\n"
        f"DADOS ATUAIS DO SISTEMA:\n"
        f"- Modelo campeão: {ctx['modelo_campeao']} (Limiar: {ctx['limiar']}, ROC AUC: {ctx['roc_auc']}, "
        f"Recall: {ctx['recall']}, Precisão: {ctx['precisao']}, F1: {ctx['f1']})\n"
        f"- Carteira filtrada atual: {ctx['qtd_contribuintes']} contribuintes, Dívida total: {ctx['divida_total']}, "
        f"Retorno esperado: {ctx['retorno_total']}, Score médio: {ctx['score_medio']}/1000\n"
        f"- Setor de maior risco previsto no filtro: {ctx['setor_critico']} ({ctx['prob_critica']})\n"
        "- Regra RNF01: Beneficiários do IPTU Social (LC nº 285/2013, art. 20, II) são 100% excluídos da cobrança preditiva.\n"
        "- LGPD: Art. 20 (explicabilidade via SHAP) e Art. 37 (trilha de auditoria encadeada SHA-256)."
    )

    client = genai.Client(api_key=str(api_key).strip().strip('"').strip("'"))
    ultimo_erro = ""

    for modelo in MODELOS_GEMINI_PRIORIDADE:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=f"{prompt_sistema}\n\nPergunta do analista: {pergunta}",
            )
            if resp and resp.text:
                st.session_state["_status_llm"] = f"Conectado ao {modelo}"
                return resp.text
        except Exception as erro:
            ultimo_erro = f"[{modelo}] {erro}"
            msg_erro = str(erro)
            # Pula para o próximo modelo se houver sobrecarga (503), cota (429) ou modelo indisponível (404)
            if any(cod in msg_erro for cod in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "404", "NOT_FOUND")):
                continue
            # Interrompe imediatamente se for erro de chave inválida (400/401/403)
            break

    st.session_state["_status_llm"] = f"Motor local ativo (instabilidade temporária na API: {ultimo_erro})"
    return None


def responder_duvida_sistema(
    pergunta: str,
    df: pd.DataFrame,
    meta: dict[str, Any],
    usuario: dict[str, Any],
) -> str:
    """Gera resposta fundamentada nas regras e métricas do sistema após validar o escopo."""
    if not verificar_escopo_sistema(pergunta):
        return MENSAGEM_FORA_ESCOPO

    ctx = _construir_resumo_contexto(df, meta)

    # Tenta LLM externo se houver chave configurada; senão usa o motor determinístico local
    resposta_llm = _consultar_llm_opcional(pergunta, ctx)
    if resposta_llm:
        return resposta_llm

    norm = _normalizar_texto(pergunta)

    # 1. IPTU Social / RNF01
    if any(k in norm for k in ("iptu social", "rnf01", "idoso", "aposentado", "pensionista", "pcd", "protegido", "lei")):
        return (
            "### Proteção Social Obrigatória — RNF01 (IPTU Social)\n"
            f"- **Base Legal:** {FUNDAMENTO_LEGAL} (isenção para idosos, aposentados, pensionistas e PcD de baixa renda).\n"
            "- **Defesa em Profundidade:** Os **1.393 beneficiários** identificados no cadastro são removidos "
            "antes do treinamento, no carregamento da carteira do painel e bloqueados ao vivo no **Simulador** (`0` expostos à cobrança).\n"
            "- **Privacidade (LGPD, Art. 11):** Após o filtro, o indicador de grupo vulnerável é descartado para não expor dado sensível de saúde."
        )

    # 2. Score, Faixas e Retorno Esperado
    if any(k in norm for k in ("score", "faixa", "retorno", "calculo", "calcular", "pontuacao", "nota")):
        return (
            "### Como o Score e o Retorno Esperado são Calculados\n"
            "- **Score de Recuperabilidade (0 a 1000):** Calculado por `round((1 - P_inadimplencia) × 1000)`. "
            "Quanto maior o score, maior a probabilidade de o contribuinte regularizar o débito.\n"
            "- **Retorno Esperado (R$):** Produto `P(recuperar) × Valor da Dívida Consolidada`, usado para ordenar o ranking financeiro.\n"
            "- **Faixas Operacionais (A a D):** Classificam o devedor para ações proporcionais (notificação amigável, "
            "parcelamento incentivado/Refis, revisão cadastral ou monitoramento), **sem punição automática**."
        )

    # 3. Métricas do Modelo, Limiar e Limitações
    if any(k in norm for k in ("metrica", "auc", "roc", "recall", "precisao", "f1", "limiar", "modelo", "regressao", "sintetico")):
        return (
            f"### Desempenho e Regras do Modelo Campeão (`{ctx['modelo_campeao']}`)\n"
            f"- **Limiar Calibrado:** `{ctx['limiar']}` (definido na validação temporal de ago–set/2024).\n"
            f"- **Métricas no Teste (out–dez/2024):** ROC AUC = **`{ctx['roc_auc']}`** | Recall = **`{ctx['recall']}`** | "
            f"Precisão = **`{ctx['precisao']}`** | F1-Score = **`{ctx['f1']}`**.\n"
            "- **Leitura Prática:** O modelo captura cerca de **3 de cada 4 inadimplentes reais**, mas gera falsos positivos "
            "elevados (~7 em cada 10 sinalizados pagariam em dia), razão pela qual exige revisão humana e abordagem amigável.\n"
            "- **Aviso de Dados:** A carteira individual atual é **sintética**, servindo para homologação do fluxo ponta a ponta."
        )

    # 4. LGPD, Fairness, SHAP e Ética
    if any(k in norm for k in ("lgpd", "fairness", "vies", "paridade", "shap", "explicabilidade", "etica", "pseudonimizacao")):
        return (
            "### Governança Ética, Fairness e Conformidade LGPD\n"
            "- **Explicabilidade Individual (LGPD, Art. 20):** O pipeline utiliza **SHAP (`LinearExplainer`)** para detalhar "
            "quais fatores aumentaram ou reduziram o risco de cada contribuinte.\n"
            "- **Mitigação de Viés (`Fairlearn`):** O modelo bruto amplificava em ~5× a diferença entre baixa e alta renda; "
            "após calibrar limiares por grupo, a razão de paridade demográfica subiu de **0,81 para 0,94** (renda) e **0,74 para 0,87** (setor).\n"
            "- **Proteção de Dados:** Chaves diretas (CPF/CNPJ) são substituídas por identificadores pseudonimizados e todas as ações "
            "são registradas em trilha imutável (LGPD, Art. 37)."
        )

    # 5. Perfis de Acesso (RBAC) e Auditoria
    if any(k in norm for k in ("auditoria", "historico", "perfil", "rbac", "login", "sha256", "sha-256", "exportar", "csv", "parecer")):
        return (
            "### Controle de Acesso (RBAC) e Trilha de Auditoria\n"
            f"- **Sessão Atual:** Você está autenticado como **{usuario.get('nome')}** (`{usuario.get('matricula')}` — perfil **{usuario.get('perfil')}**).\n"
            "- **Permissões por Perfil:**\n"
            "  - **Auditor Fiscal / Gestor Sefin:** Acesso completo, incluindo exportação de CSV no Ranking e verificação de integridade.\n"
            "  - **Analista de Cobrança:** Consulta ao Ranking, Mapa, Projeção, Simulador e registro de pareceres técnicos.\n"
            "- **Integridade SHA-256:** Cada movimentação (login, exportação, simulação e parecer) gera um hash encadeado ao registro anterior "
            "na aba **Histórico & Auditoria**, impedindo adulteração silenciosa."
        )

    # 6. Números atuais da carteira filtrada / Mapa / Projeção
    if any(k in norm for k in ("carteira", "atual", "resumo", "setor", "mapa", "projecao", "divida", "quantos")):
        return (
            "### Panorama da Carteira Filtrada Neste Momento\n"
            f"- **Contribuintes Elegíveis Exibidos:** `{ctx['qtd_contribuintes']}` (já excluídos os beneficiários do IPTU Social).\n"
            f"- **Dívida Consolidada Filtrada:** `{ctx['divida_total']}`.\n"
            f"- **Arrecadação Potencial Esperada:** `{ctx['retorno_total']}` (score médio de **`{ctx['score_medio']} / 1000`**).\n"
            f"- **Setor com Maior Risco Previsto no Filtro:** **{ctx['setor_critico']}** (probabilidade média de `{ctx['prob_critica']}`).\n"
            "- Você pode ajustar os filtros na barra lateral esquerda para recalcular todos os painéis em tempo real."
        )

    # 7. Guia geral de navegação nas abas
    return (
        "### Guia Rápido das Funcionalidades do Painel Sefin\n"
        "1. **🏆 Ranking:** Ordena contribuintes por retorno esperado (R$) ou score e permite exportação auditada (CSV).\n"
        "2. **🗺️ Mapa por setor:** Exibe a distribuição geográfica da inadimplência prevista nos 8 setores urbanos de Palmas e a matriz `Setor × Tipo de Imóvel`.\n"
        "3. **💰 Projeção de arrecadação:** Simula quanto a Sefin recupera conforme a capacidade de atendimento da equipe.\n"
        "4. **🧮 Simulador:** Calcula o score ao vivo, aplica a trava legal do **IPTU Social (RNF01)** e grava o **Parecer Técnico do Analista**.\n"
        "5. **📈 Métricas do modelo:** Apresenta indicadores globais e desagregados por renda e setor urbano.\n"
        "6. **🛡️ Histórico & Auditoria:** Exibe pareceres salvos e verifica a integridade criptográfica SHA-256 dos logs."
    )


def renderizar_aba_assistente(
    df: pd.DataFrame,
    meta: dict[str, Any],
    usuario: dict[str, Any],
) -> None:
    """Renderiza a aba de chat institucional com perguntas rápidas e histórico de sessão."""
    st.subheader("Assistente Institucional Sefin (Escopo Restrito ao Sistema)")
    st.caption(
        "Tire dúvidas sobre regras de negócio (IPTU/ISS, RNF01), métricas do modelo, LGPD, "
        "perfis de acesso ou os indicadores da carteira filtrada. Perguntas fora do sistema são bloqueadas."
    )

    if "_status_llm" in st.session_state:
        st.caption(f"Status do motor de IA: `{st.session_state['_status_llm']}`")

    if "mensagens_assistente" not in st.session_state:
        st.session_state["mensagens_assistente"] = [
            {"role": "assistant", "content": MENSAGEM_BOAS_VINDAS}
        ]

    # Perguntas rápidas para facilitar a demonstração e o dia a dia do analista
    st.markdown("**Perguntas rápidas sobre o sistema:**")
    sugestoes = [
        "Qual o panorama da carteira filtrada agora?",
        "Como funciona a proteção do IPTU Social (RNF01)?",
        "Como o score e o retorno esperado são calculados?",
        "Quais são as métricas e limitações do modelo?",
        "Como funciona a auditoria SHA-256 e a LGPD?",
    ]
    cols_sug = st.columns(len(sugestoes))
    pergunta_clicada: str | None = None
    for col, texto_sug in zip(cols_sug, sugestoes):
        if col.button(texto_sug, use_container_width=True):
            pergunta_clicada = texto_sug

    col_limpar, _ = st.columns([1, 4])
    if col_limpar.button("Limpar conversa", use_container_width=True):
        st.session_state["mensagens_assistente"] = [
            {"role": "assistant", "content": MENSAGEM_BOAS_VINDAS}
        ]
        st.rerun()

    # Histórico da conversa
    for msg in st.session_state["mensagens_assistente"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    pergunta_digitada = st.chat_input(
        "Pergunte algo sobre o Painel Sefin, métricas, LGPD ou regras da Dívida Ativa..."
    )
    pergunta_final = pergunta_clicada or pergunta_digitada

    if pergunta_final:
        st.session_state["mensagens_assistente"].append({"role": "user", "content": pergunta_final})
        escopo_ok = verificar_escopo_sistema(pergunta_final)
        resposta = responder_duvida_sistema(
            pergunta=pergunta_final,
            df=df,
            meta=meta,
            usuario=usuario,
        )
        st.session_state["mensagens_assistente"].append({"role": "assistant", "content": resposta})

        registrar_evento_auditoria(
            usuario=usuario,
            acao="CONSULTA_ASSISTENTE_IA" if escopo_ok else "ASSISTENTE_BLOQUEIO_ESCOPO",
            entidade_afetada="ASSISTENTE_SEFIN",
            detalhes={"escopo_valido": escopo_ok, "pergunta": pergunta_final[:120]},
        )
        st.rerun()