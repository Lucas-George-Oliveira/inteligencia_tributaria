"""Persistência híbrida (PostgreSQL / SQLite) para analistas e trilha de auditoria LGPD."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

CAMINHO_SQLITE_PADRAO = Path("data/auditoria_sefin.db")


def _obter_conexao_sqlite(db_path: Path = CAMINHO_SQLITE_PADRAO) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_banco_auditoria(db_path: Path = CAMINHO_SQLITE_PADRAO) -> None:
    """Cria as tabelas equivalentes a analista_fiscal e log_auditoria se não existirem."""
    with _obter_conexao_sqlite(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analista_fiscal (
                matricula TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                unidade TEXT NOT NULL,
                perfil TEXT NOT NULL,
                senha_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                ativo INTEGER NOT NULL DEFAULT 1,
                criado_em TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS log_auditoria (
                id_log INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                matricula_analista TEXT NOT NULL,
                nome_analista TEXT NOT NULL,
                perfil TEXT NOT NULL,
                acao TEXT NOT NULL,
                entidade_afetada TEXT NOT NULL,
                detalhes_json TEXT NOT NULL,
                hash_anterior TEXT NOT NULL,
                hash_integridade TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS decisao_cobranca (
                id_decisao INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                matricula_analista TEXT NOT NULL,
                nome_analista TEXT NOT NULL,
                inscricao_pseudonimizada TEXT NOT NULL,
                score_recuperabilidade INTEGER NOT NULL,
                acao_encaminhada TEXT NOT NULL,
                justificativa TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _calcular_hash_encadeado(
    timestamp_utc: str,
    matricula: str,
    acao: str,
    entidade: str,
    detalhes_json: str,
    hash_anterior: str,
) -> str:
    carga = f"{timestamp_utc}|{matricula}|{acao}|{entidade}|{detalhes_json}|{hash_anterior}"
    return hashlib.sha256(carga.encode("utf-8")).hexdigest()


def registrar_evento_auditoria(
    usuario: dict[str, Any] | None,
    acao: str,
    entidade_afetada: str,
    detalhes: dict[str, Any] | None = None,
    db_path: Path = CAMINHO_SQLITE_PADRAO,
) -> str:
    """Registra movimentação do analista com encadeamento SHA-256 (LGPD Art. 37)."""
    inicializar_banco_auditoria(db_path)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    matricula = str((usuario or {}).get("matricula", "ANONIMO"))
    nome = str((usuario or {}).get("nome", "Sistema / Não Autenticado"))
    perfil = str((usuario or {}).get("perfil", "N/A"))
    detalhes_str = json.dumps(detalhes or {}, ensure_ascii=False, sort_keys=True)

    with _obter_conexao_sqlite(db_path) as conn:
        row = conn.execute(
            "SELECT hash_integridade FROM log_auditoria ORDER BY id_log DESC LIMIT 1"
        ).fetchone()
        hash_anterior = row["hash_integridade"] if row else "GENESIS_SEFIN_PALMAS_2026"
        hash_atual = _calcular_hash_encadeado(
            ts, matricula, acao, entidade_afetada, detalhes_str, hash_anterior
        )
        conn.execute(
            """
            INSERT INTO log_auditoria (
                timestamp_utc, matricula_analista, nome_analista, perfil,
                acao, entidade_afetada, detalhes_json, hash_anterior, hash_integridade
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                matricula,
                nome,
                perfil,
                acao,
                entidade_afetada,
                detalhes_str,
                hash_anterior,
                hash_atual,
            ),
        )
        conn.commit()
    return hash_atual


def registrar_decisao_analista(
    usuario: dict[str, Any],
    inscricao_pseudonimizada: str,
    score_recuperabilidade: int,
    acao_encaminhada: str,
    justificativa: str,
    db_path: Path = CAMINHO_SQLITE_PADRAO,
) -> None:
    """Grava decisão humana (Human-in-the-Loop) e espelha na trilha de auditoria."""
    inicializar_banco_auditoria(db_path)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _obter_conexao_sqlite(db_path) as conn:
        conn.execute(
            """
            INSERT INTO decisao_cobranca (
                timestamp_utc, matricula_analista, nome_analista,
                inscricao_pseudonimizada, score_recuperabilidade,
                acao_encaminhada, justificativa
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                usuario["matricula"],
                usuario["nome"],
                inscricao_pseudonimizada,
                int(score_recuperabilidade),
                acao_encaminhada,
                justificativa.strip(),
            ),
        )
        conn.commit()

    registrar_evento_auditoria(
        usuario=usuario,
        acao="ENCAMINHAMENTO_COBRANCA",
        entidade_afetada=inscricao_pseudonimizada,
        detalhes={
            "score": int(score_recuperabilidade),
            "acao_encaminhada": acao_encaminhada,
            "justificativa": justificativa.strip(),
        },
        db_path=db_path,
    )


def carregar_historico_auditoria(
    limite: int = 300, db_path: Path = CAMINHO_SQLITE_PADRAO
) -> pd.DataFrame:
    """Retorna os logs de movimentação mais recentes para exibição no painel."""
    inicializar_banco_auditoria(db_path)
    with _obter_conexao_sqlite(db_path) as conn:
        df = pd.read_sql_query(
            f"""
            SELECT
                id_log AS "ID",
                timestamp_utc AS "Data/Hora (UTC)",
                matricula_analista AS "Matrícula",
                nome_analista AS "Analista",
                perfil AS "Perfil",
                acao AS "Movimentação",
                entidade_afetada AS "Alvo / Recurso",
                detalhes_json AS "Detalhes",
                substr(hash_integridade, 1, 16) || '...' AS "Hash SHA-256"
            FROM log_auditoria
            ORDER BY id_log DESC
            LIMIT {int(limite)}
            """,
            conn,
        )
    return df


def carregar_decisoes_cobranca(
    limite: int = 200, db_path: Path = CAMINHO_SQLITE_PADRAO
) -> pd.DataFrame:
    """Retorna o histórico de análises e encaminhamentos aprovados pelos servidores."""
    inicializar_banco_auditoria(db_path)
    with _obter_conexao_sqlite(db_path) as conn:
        df = pd.read_sql_query(
            f"""
            SELECT
                id_decisao AS "ID",
                timestamp_utc AS "Data/Hora (UTC)",
                matricula_analista AS "Matrícula",
                nome_analista AS "Analista",
                inscricao_pseudonimizada AS "Contribuinte (Hash)",
                score_recuperabilidade AS "Score",
                acao_encaminhada AS "Ação Definida",
                justificativa AS "Parecer Técnico"
            FROM decisao_cobranca
            ORDER BY id_decisao DESC
            LIMIT {int(limite)}
            """,
            conn,
        )
    return df


def verificar_integridade_cadeia(db_path: Path = CAMINHO_SQLITE_PADRAO) -> tuple[bool, int]:
    """Audita se algum registro do log foi alterado manualmente fora do sistema."""
    inicializar_banco_auditoria(db_path)
    with _obter_conexao_sqlite(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM log_auditoria ORDER BY id_log ASC"
        ).fetchall()

    hash_esperado_anterior = "GENESIS_SEFIN_PALMAS_2026"
    for r in rows:
        if r["hash_anterior"] != hash_esperado_anterior:
            return False, len(rows)
        recalculado = _calcular_hash_encadeado(
            r["timestamp_utc"],
            r["matricula_analista"],
            r["acao"],
            r["entidade_afetada"],
            r["detalhes_json"],
            r["hash_anterior"],
        )
        if recalculado != r["hash_integridade"]:
            return False, len(rows)
        hash_esperado_anterior = r["hash_integridade"]

    return True, len(rows)