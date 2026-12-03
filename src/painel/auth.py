"""Autenticação institucional com PBKDF2-HMAC-SHA256 e RBAC para servidores da Sefin."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

from src.painel.auditoria import (
    CAMINHO_SQLITE_PADRAO,
    _obter_conexao_sqlite,
    inicializar_banco_auditoria,
    registrar_evento_auditoria,
)

MAX_TENTATIVAS_LOGIN = 5

# Perfis de homologação semeados na primeira inicialização
USUARIOS_HOMOLOGACAO = [
    {
        "matricula": "SEFIN-1042",
        "nome": "Dr. Jacinto ADM",
        "email": "auditor.sefin@palmas.to.gov.br",
        "unidade": "Diretoria de Dívida Ativa",
        "perfil": "Auditor Fiscal",
        "senha_inicial": "Sefin@2026",
    },
    {
        "matricula": "SEFIN-2089",
        "nome": "Fulano Fulanete",
        "email": "cobranca.sefin@palmas.to.gov.br",
        "unidade": "Núcleo de Recuperação de Créditos",
        "perfil": "Analista de Cobrança",
        "senha_inicial": "Analista@2026",
    },
    {
        "matricula": "SEFIN-0015",
        "nome": "Ciclano Ciclanete",
        "email": "gestor.sefin@palmas.to.gov.br",
        "unidade": "Superintendência da Receita Municipal",
        "perfil": "Gestor Sefin",
        "senha_inicial": "Gestor@2026",
    },
]


def gerar_hash_senha(senha: str, salt: str | None = None) -> tuple[str, str]:
    """Gera hash PBKDF2-HMAC-SHA256 com salt aleatório."""
    salt_usado = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt_usado.encode("utf-8"),
        200_000,
    )
    return dk.hex(), salt_usado


def verificar_senha(senha_informada: str, senha_hash: str, salt: str) -> bool:
    """Compara hashes em tempo constante contra ataques de temporização."""
    calculado, _ = gerar_hash_senha(senha_informada, salt)
    return hmac.compare_digest(calculado, senha_hash)


def semear_analistas_homologacao(db_path: Path = CAMINHO_SQLITE_PADRAO) -> None:
    """Garante que os perfis institucionais de homologação existam no banco."""
    inicializar_banco_auditoria(db_path)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _obter_conexao_sqlite(db_path) as conn:
        for u in USUARIOS_HOMOLOGACAO:
            existe = conn.execute(
                "SELECT 1 FROM analista_fiscal WHERE matricula = ?",
                (u["matricula"],),
            ).fetchone()
            if not existe:
                senha_hash, salt = gerar_hash_senha(u["senha_inicial"])
                conn.execute(
                    """
                    INSERT INTO analista_fiscal (
                        matricula, nome, email, unidade, perfil, senha_hash, salt, ativo, criado_em
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        u["matricula"],
                        u["nome"],
                        u["email"],
                        u["unidade"],
                        u["perfil"],
                        senha_hash,
                        salt,
                        ts,
                    ),
                )
        conn.commit()


def autenticar_credencial(
    identificador: str,
    senha: str,
    db_path: Path = CAMINHO_SQLITE_PADRAO,
) -> dict[str, Any] | None:
    """Valida matrícula ou e-mail institucional + senha."""
    semear_analistas_homologacao(db_path)
    ident_limpo = identificador.strip().lower()
    with _obter_conexao_sqlite(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM analista_fiscal
            WHERE (lower(matricula) = ? OR lower(email) = ?) AND ativo = 1
            """,
            (ident_limpo, ident_limpo),
        ).fetchone()

    if not row:
        return None
    if not verificar_senha(senha, row["senha_hash"], row["salt"]):
        return None

    return {
        "matricula": row["matricula"],
        "nome": row["nome"],
        "email": row["email"],
        "unidade": row["unidade"],
        "perfil": row["perfil"],
    }


def exigir_autenticacao(db_path: Path = CAMINHO_SQLITE_PADRAO) -> dict[str, Any]:
    """Bloqueia a renderização do painel até o analista autenticar com sucesso."""
    semear_analistas_homologacao(db_path)

    if "tentativas_login" not in st.session_state:
        st.session_state["tentativas_login"] = 0

    usuario = st.session_state.get("usuario_autenticado")
    if usuario:
        return usuario

    _, col_central, _ = st.columns([1, 1.6, 1])
    with col_central:
        st.markdown(
            """
            <div class="sefin-login-card" role="region" aria-label="Acesso Restrito Sefin Palmas">
                <h2 style="margin-top:0; color:#0F2942;">Acesso Restrito • Sefin Palmas</h2>
                <p style="color:#334E68; margin-bottom:1rem;">
                    Sistema de Inteligência Tributária e Priorização da Dívida Ativa.<br/>
                    Identifique-se com sua <strong>matrícula funcional</strong> ou <strong>e-mail institucional</strong>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state["tentativas_login"] >= MAX_TENTATIVAS_LOGIN:
            st.error(
                "Acesso temporariamente bloqueado por excesso de tentativas inválidas. "
                "Contate a Superintendência de TI da Sefin."
            )
            st.stop()

        with st.form("form_login_sefin", clear_on_submit=False):
            identificador = st.text_input(
                "Matrícula ou E-mail Institucional",
                placeholder="Ex.: SEFIN-1042 ou auditor.sefin@palmas.to.gov.br",
            )
            senha = st.text_input(
                "Senha de Acesso",
                type="password",
                placeholder="Digite sua credencial",
            )
            submetido = st.form_submit_button(
                "Entrar no Sistema",
                use_container_width=True,
                type="primary",
            )

        if submetido:
            analista = autenticar_credencial(identificador, senha, db_path=db_path)
            if analista:
                st.session_state["usuario_autenticado"] = analista
                st.session_state["tentativas_login"] = 0
                registrar_evento_auditoria(
                    usuario=analista,
                    acao="LOGIN_SUCESSO",
                    entidade_afetada="PAINEL_SEFIN",
                    detalhes={"unidade": analista["unidade"]},
                    db_path=db_path,
                )
                st.rerun()
            else:
                st.session_state["tentativas_login"] += 1
                restantes = MAX_TENTATIVAS_LOGIN - st.session_state["tentativas_login"]
                registrar_evento_auditoria(
                    usuario={"matricula": identificador.strip() or "DESCONHECIDO", "nome": "Tentativa Inválida", "perfil": "N/A"},
                    acao="LOGIN_FALHA",
                    entidade_afetada="PAINEL_SEFIN",
                    detalhes={"tentativas_restantes": restantes},
                    db_path=db_path,
                )
                st.error(f"Credenciais inválidas. Tentativas restantes: {restantes}.")

        with st.expander("Credenciais de Homologação (Ambiente de Demonstração)"):
            st.markdown(
                """
                * **Auditor Fiscal:** `SEFIN-1042` | Senha: `Sefin@2026` *(acesso total + auditoria + exportação)*
                * **Analista de Cobrança:** `SEFIN-2089` | Senha: `Analista@2026` *(ranking, mapa, simulador e encaminhamento)*
                * **Gestor Sefin:** `SEFIN-0015` | Senha: `Gestor@2026` *(visão gerencial, projeção e integridade de logs)*
                """
            )

    st.stop()


def encerrar_sessao(db_path: Path = CAMINHO_SQLITE_PADRAO) -> None:
    """Registra logout na trilha de auditoria e limpa a sessão."""
    usuario = st.session_state.get("usuario_autenticado")
    if usuario:
        registrar_evento_auditoria(
            usuario=usuario,
            acao="LOGOUT",
            entidade_afetada="PAINEL_SEFIN",
            detalhes={},
            db_path=db_path,
        )
    st.session_state.pop("usuario_autenticado", None)
    st.rerun()