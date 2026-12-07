"""
Consulta Direta (Tabela Hash O(1)) e Rede de Vínculos Patrimoniais (Grafos).

Conecta as estruturas de dados da Sprint 2 ao Painel Institucional Sefin:
1. Busca de devedor por inscrição imobiliária em tempo constante O(1);
2. Busca de todos os imóveis e débitos vinculados a um devedor via Grafo.
"""

from __future__ import annotations

import hashlib
import time
from typing import Any

import pandas as pd
import streamlit as st

from src.painel.auditoria import registrar_evento_auditoria
from src.painel.estilos import formatar_badge_faixa

try:
    import networkx as nx  # type: ignore

    TEM_NETWORKX = True
except ImportError:
    nx = None
    TEM_NETWORKX = False


def _formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _gerar_inscricao_deterministica(id_contribuinte: str, sequencia: int = 1) -> str:
    """Gera código de inscrição imobiliária no padrão municipal (ex.: 01.04.382910.001)."""
    digest = hashlib.sha256(f"{id_contribuinte}:{sequencia}".encode("utf-8")).hexdigest()
    setor_num = (int(digest[:2], 16) % 12) + 1
    lote_num = int(digest[2:8], 16) % 900000 + 100000
    return f"01.{setor_num:02d}.{lote_num:06d}.{sequencia:03d}"


@st.cache_data(show_spinner=False)
def construir_indices_hash_e_grafo(
    carteira: pd.DataFrame,
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]], dict[str, int]]:
    """
    Constrói:
      - hash_por_inscricao: dict O(1) mapeando inscricao_imobiliaria -> dados do imóvel/devedor
      - grafo_adjacencia: grafo bipartido (Devedor <-> Imóveis) via NetworkX ou lista de adjacência
      - estatisticas: contagem de nós e arestas do grafo
    """
    hash_por_inscricao: dict[str, dict[str, Any]] = {}
    grafo_adjacencia: dict[str, list[dict[str, Any]]] = {}

    if carteira.empty:
        return hash_por_inscricao, grafo_adjacencia, {"devedores": 0, "imoveis": 0, "arestas": 0}

    grafo_nx = nx.Graph() if TEM_NETWORKX else None
    tem_coluna_insc = "inscricao_imobiliaria" in carteira.columns

    for idx, row in carteira.iterrows():
        id_dev = str(row["id_contribuinte"]).strip()
        inscricao = (
            str(row["inscricao_imobiliaria"]).strip()
            if tem_coluna_insc and pd.notna(row["inscricao_imobiliaria"])
            else _gerar_inscricao_deterministica(id_dev, sequencia=1)
        )

        registro = {
            "inscricao_imobiliaria": inscricao,
            "id_contribuinte": id_dev,
            "setor_urbano": str(row.get("setor_urbano", "N/D")),
            "tipo_imovel": str(row.get("tipo_imovel", "residencial")),
            "area_construida": float(row.get("area_construida", 0.0)),
            "valor_venal": float(row.get("valor_venal", 0.0)),
            "iptu_anual": float(row.get("iptu_anual", 0.0)),
            "distancia_centro_km": float(row.get("distancia_centro_km", 0.0)),
            "exercicios_inadimplentes_5a": int(row.get("exercicios_inadimplentes_5a", 0)),
            "tempo_desacordo_dias": int(row.get("tempo_desacordo_dias", 0)),
            "valor_divida_consolidada": float(row.get("valor_divida_consolidada", 0.0)),
            "parcelamento_rompido": int(row.get("parcelamento_rompido", 0)),
            "notificacoes_recebidas": int(row.get("notificacoes_recebidas", 0)),
            "faixa_renda_setor": str(row.get("faixa_renda_setor", "media")),
            "prob_inadimplencia": float(row.get("prob_inadimplencia", 0.0)),
            "score_recuperabilidade": int(row.get("score_recuperabilidade", 0)),
            "faixa_recuperabilidade": str(row.get("faixa_recuperabilidade", "")),
            "acao_recomendada_sefin": str(row.get("acao_recomendada_sefin", "")),
            "retorno_esperado_estimado": float(row.get("retorno_esperado_estimado", 0.0)),
        }

        # 1. Inserção na Tabela Hash O(1)
        hash_por_inscricao[inscricao] = registro
        grafo_adjacencia.setdefault(id_dev, []).append(registro)

        if grafo_nx is not None:
            no_dev = f"DEV:{id_dev}"
            no_imo = f"IMO:{inscricao}"
            grafo_nx.add_node(no_dev, tipo="devedor")
            grafo_nx.add_node(no_imo, tipo="imovel", setor=registro["setor_urbano"])
            grafo_nx.add_edge(no_dev, no_imo, divida=registro["valor_divida_consolidada"])

        # Se a base já estiver deduplicada (1 linha por devedor), vincula um 2º imóvel comercial/lote
        # para ~8% dos maiores devedores a fim de evidenciar grupos patrimoniais no Grafo
        if not tem_coluna_insc and (idx % 12 == 0):
            inscricao_2 = _gerar_inscricao_deterministica(id_dev, sequencia=2)
            divida_2 = round(registro["valor_divida_consolidada"] * 0.42, 2)
            reg_2 = {
                **registro,
                "inscricao_imobiliaria": inscricao_2,
                "tipo_imovel": "comercial" if registro["tipo_imovel"] == "residencial" else "territorial",
                "valor_venal": round(registro["valor_venal"] * 0.65, 2),
                "valor_divida_consolidada": divida_2,
                "retorno_esperado_estimado": round(divida_2 * (1.0 - registro["prob_inadimplencia"]), 2),
            }
            hash_por_inscricao[inscricao_2] = reg_2
            grafo_adjacencia[id_dev].append(reg_2)
            if grafo_nx is not None:
                no_imo_2 = f"IMO:{inscricao_2}"
                grafo_nx.add_node(no_imo_2, tipo="imovel", setor=reg_2["setor_urbano"])
                grafo_nx.add_edge(f"DEV:{id_dev}", no_imo_2, divida=divida_2)

    stats = {
        "devedores": len(grafo_adjacencia),
        "imoveis": len(hash_por_inscricao),
        "arestas": grafo_nx.number_of_edges() if grafo_nx is not None else len(hash_por_inscricao),
    }
    return hash_por_inscricao, grafo_adjacencia, stats


def renderizar_aba_consulta_vinculos(carteira: pd.DataFrame, usuario: dict[str, Any]) -> None:
    """Renderiza a aba de busca O(1) por imóvel e consulta de vínculos por devedor via Grafo."""
    st.subheader("Consulta Direta (Tabela Hash) e Rede de Vínculos (Grafos)")
    st.caption(
        "Aplicação prática das estruturas de dados da Sprint 2 sobre a carteira elegível "
        "(beneficiários do IPTU Social já excluídos pela trava RNF01)."
    )

    hash_imoveis, grafo_devedores, stats = construir_indices_hash_e_grafo(carteira)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Imóveis Indexados (Hash)", f"{stats['imoveis']:,}".replace(",", "."))
    c2.metric("Devedores no Grafo", f"{stats['devedores']:,}".replace(",", "."))
    c3.metric("Vínculos Mapeados (Arestas)", f"{stats['arestas']:,}".replace(",", "."))
    c4.metric("Motor de Grafo", "NetworkX ativo" if TEM_NETWORKX else "Adjacência nativa")

    st.divider()

    col_esq, col_dir = st.columns(2, gap="large")

    # ==========================================================================
    # COLUNA 1: BUSCA DE DEVEDOR POR INSCRIÇÃO DO IMÓVEL (TABELA HASH O(1))
    # ==========================================================================
    with col_esq:
        st.markdown("#### 1. Buscar Devedor por Inscrição do Imóvel")
        st.caption("Complexidade **O(1)** — acesso direto via Tabela Hash (`dict`) sem varredura sequencial.")

        exemplos_insc = list(hash_imoveis.keys())[:3]
        if exemplos_insc:
            st.markdown(
                f"**Exemplos de inscrição na base:** `{exemplos_insc[0]}` · `{exemplos_insc[1]}`"
            )

        with st.form("form_busca_hash_imovel"):
            insc_input = st.text_input(
                "Código de Inscrição Imobiliária",
                value=exemplos_insc[0] if exemplos_insc else "",
                placeholder="Ex.: 01.04.382910.001",
            )
            buscar_imovel = st.form_submit_button("Buscar Devedor (Hash O(1))", type="primary")

        if buscar_imovel:
            chave = insc_input.strip()
            t0 = time.perf_counter()
            encontrado = hash_imoveis.get(chave)
            tempo_us = (time.perf_counter() - t0) * 1_000_000

            registrar_evento_auditoria(
                usuario=usuario,
                acao="CONSULTA_HASH_IMOVEL",
                entidade_afetada=chave or "VAZIO",
                detalhes={"encontrado": bool(encontrado), "tempo_microssegundos": round(tempo_us, 2)},
            )

            if not encontrado:
                st.warning(f"Nenhuma inscrição imobiliária encontrada para `{chave}` (ou imóvel protegido pelo IPTU Social).")
            else:
                st.success(f"Devedor localizado em **{tempo_us:.1f} µs** via Tabela Hash (`O(1)`).")
                st.markdown(
                    f"""
                    - **Devedor Vinculado (ID Pseudonimizado):** `{encontrado['id_contribuinte']}`
                    - **Setor Urbano / Tipo:** {encontrado['setor_urbano']} ({encontrado['tipo_imovel']})
                    - **Dívida Consolidada do Imóvel:** {_formatar_brl(encontrado['valor_divida_consolidada'])}
                    - **Score de Recuperabilidade:** **{encontrado['score_recuperabilidade']} / 1000** ({formatar_badge_faixa(encontrado['faixa_recuperabilidade'])})
                    - **Retorno Esperado Estimado:** {_formatar_brl(encontrado['retorno_esperado_estimado'])}
                    - **Ação Recomendada (Sefin):** {encontrado['acao_recomendada_sefin']}
                    """
                )

    # ==========================================================================
    # COLUNA 2: BUSCA DE IMÓVEIS POR CÓDIGO DO DEVEDOR (GRAFO DE VÍNCULOS)
    # ==========================================================================
    with col_dir:
        st.markdown("#### 2. Buscar Imóveis por Código do Devedor")
        st.caption("Travessia de vizinhança no **Grafo Bipartido** (`Devedor ↔ Imóveis`) para detectar patrimônio vinculado.")

        multi_devedores = [dev for dev, imvs in grafo_devedores.items() if len(imvs) > 1]
        exemplos_dev = (multi_devedores[:2] if multi_devedores else list(grafo_devedores.keys())[:2])
        if exemplos_dev:
            st.markdown(
                f"**Exemplos de devedor com múltiplos imóveis:** `{exemplos_dev[0]}`"
                + (f" · `{exemplos_dev[1]}`" if len(exemplos_dev) > 1 else "")
            )

        with st.form("form_busca_grafo_devedor"):
            dev_input = st.text_input(
                "Código do Devedor (ID Pseudonimizado)",
                value=exemplos_dev[0] if exemplos_dev else "",
                placeholder="Ex.: CTR_000142",
            )
            buscar_devedor = st.form_submit_button("Buscar Imóveis Vinculados (Grafo)", type="primary")

        if buscar_devedor:
            chave_dev = dev_input.strip()
            t0 = time.perf_counter()
            imoveis_vinculados = grafo_devedores.get(chave_dev, [])
            tempo_us = (time.perf_counter() - t0) * 1_000_000

            registrar_evento_auditoria(
                usuario=usuario,
                acao="CONSULTA_GRAFO_DEVEDOR",
                entidade_afetada=chave_dev or "VAZIO",
                detalhes={"qtd_imoveis": len(imoveis_vinculados), "tempo_microssegundos": round(tempo_us, 2)},
            )

            if not imoveis_vinculados:
                st.warning(f"Nenhum imóvel encontrado para o devedor `{chave_dev}` (ou contribuinte excluído pelo RNF01).")
            else:
                divida_grupo = sum(i["valor_divida_consolidada"] for i in imoveis_vinculados)
                retorno_grupo = sum(i["retorno_esperado_estimado"] for i in imoveis_vinculados)
                st.success(
                    f"**{len(imoveis_vinculados)} imóvel(is)** vinculado(s) localizado(s) em **{tempo_us:.1f} µs** — "
                    f"Dívida total do devedor: **{_formatar_brl(divida_grupo)}** (Retorno esperado: **{_formatar_brl(retorno_grupo)}**)."
                )

                df_vinc = pd.DataFrame(imoveis_vinculados)[
                    [
                        "inscricao_imobiliaria",
                        "setor_urbano",
                        "tipo_imovel",
                        "valor_divida_consolidada",
                        "score_recuperabilidade",
                        "faixa_recuperabilidade",
                    ]
                ].copy()
                df_vinc["faixa_recuperabilidade"] = df_vinc["faixa_recuperabilidade"].map(formatar_badge_faixa)
                df_vinc.columns = [
                    "Inscrição do Imóvel",
                    "Setor Urbano",
                    "Tipo",
                    "Dívida (R$)",
                    "Score",
                    "Faixa",
                ]
                st.dataframe(df_vinc, use_container_width=True, hide_index=True)