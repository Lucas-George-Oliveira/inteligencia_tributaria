"""Testes automatizados para autenticação institucional e trilha de auditoria."""

from pathlib import Path
from src.painel.auditoria import (
    carregar_decisoes_cobranca,
    carregar_historico_auditoria,
    registrar_decisao_analista,
    registrar_evento_auditoria,
    verificar_integridade_cadeia,
)
from src.painel.auth import autenticar_credencial


def test_autenticacao_valida_e_invalida(tmp_path: Path) -> None:
    db_teste = tmp_path / "auditoria_teste.db"

    auditor = autenticar_credencial("SEFIN-1042", "Sefin@2026", db_path=db_teste)
    assert auditor is not None
    assert auditor["perfil"] == "Auditor Fiscal"

    invalido = autenticar_credencial("SEFIN-1042", "SenhaErrada", db_path=db_teste)
    assert invalido is None


def test_trilha_auditoria_encadeada_e_decisao(tmp_path: Path) -> None:
    db_teste = tmp_path / "auditoria_teste.db"
    usuario = autenticar_credencial("SEFIN-2089", "Analista@2026", db_path=db_teste)
    assert usuario is not None

    registrar_evento_auditoria(
        usuario=usuario,
        acao="LOGIN_SUCESSO",
        entidade_afetada="PAINEL_SEFIN",
        detalhes={"origem": "pytest"},
        db_path=db_teste,
    )
    registrar_decisao_analista(
        usuario=usuario,
        inscricao_pseudonimizada="HASH_IMB_9981",
        score_recuperabilidade=780,
        acao_encaminhada="Notificação Amigável (SMS / Domicílio Eletrônico)",
        justificativa="Contribuinte com histórico recente de adimplência parcial.",
        db_path=db_teste,
    )

    integra, total = verificar_integridade_cadeia(db_path=db_teste)
    assert integra is True
    assert total == 2

    df_logs = carregar_historico_auditoria(db_path=db_teste)
    df_decisoes = carregar_decisoes_cobranca(db_path=db_teste)
    assert len(df_logs) == 2
    assert len(df_decisoes) == 1
    assert df_decisoes.iloc[0]["Contribuinte (Hash)"] == "HASH_IMB_9981"