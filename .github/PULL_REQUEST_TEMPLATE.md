## 📋 Descrição da Alteração

<!-- Descreva de forma clara e objetiva o que foi desenvolvido, corrigido ou aprimorado neste Pull Request. -->

- **Issue / Card no Kanban (GitHub Projects):** `#`
- **Sprint:** <!-- Ex.: Sprint 4 / Sprint 5 / Consolidação Final -->
- **Branch de origem:** <!-- Ex.: feature/consulta-vinculos -->

### Tipo de Mudança
- [ ] `feat`: Nova funcionalidade no painel, pipeline, estruturas de dados ou modelagem
- [ ] `fix`: Correção de bug, importação circular, falha de API ou ajuste de layout
- [ ] `docs`: Atualização de documentação técnica (`docs/`, `README.md`, Model Card, guias)
- [ ] `test`: Criação ou ampliação da suíte de testes automatizados (`pytest`)
- [ ] `refactor`: Refatoração de código sem alteração de regra de negócio

---

## 🎯 Rastreabilidade de Requisitos (`docs/requisitos.md`)

Marque todos os requisitos atendidos, impactados ou validados por este PR:

### Requisitos Funcionais (RF01 – RF10)
- [ ] **RF01** — Ranking de recuperabilidade da Dívida Ativa (IPTU/ISS) e Mapa geoespacial por setor urbano
- [ ] **RF02** — Explicabilidade individual do score (SHAP — LGPD, Art. 20)
- [ ] **RF03** — Projeção de arrecadação esperada acumulada conforme capacidade operacional da equipe
- [ ] **RF04** — Simulador interativo (score 0–1000), régua de cobrança Sefin e parecer técnico humano obrigatório
- [ ] **RF05** — Consulta direta por inscrição imobiliária via Tabela Hash ($O(1)$) e vínculos patrimoniais via Grafo (`NetworkX`)
- [ ] **RF06** — Painel de métricas do modelo preditivo e auditoria de equidade (*Fairness* por subgrupo)
- [ ] **RF07** — Histórico de análises e trilha de auditoria encadeada criptograficamente (`SHA-256` — LGPD, Art. 37)
- [ ] **RF08** — Assistente Institucional Sefin (Gemini com *failover* automático + fallback local) restrito ao domínio do sistema
- [ ] **RF09** — Autenticação e controle de acesso por perfil (**RBAC**: Auditor Fiscal, Analista e Gestor Sefin)
- [ ] **RF10** — Coleta pública, pipeline ETL idempotente (`src/etl_sefin.py`) e persistência normalizada (3FN / SQLite)

### Requisitos Não Funcionais (RNF01 – RNF05)
- [ ] **RNF01 (Proteção Social Fail-Safe)** — Exclusão integral (100%) de beneficiários do IPTU Social (LC nº 285/2013, art. 20, II)
- [ ] **RNF02 (Privacidade & LGPD)** — Pseudonimização de CPF/CNPJ, minimização de dados, transparência (Art. 20) e rastreabilidade imutável (Art. 37)
- [ ] **RNF03 (Ética & Fairness)** — Monitoramento/mitigação de viés socioeconômico (*Fairlearn*) e documentação via Model Card
- [ ] **RNF04 (Acessibilidade)** — Conformidade com WCAG 2.1 AA/AAA, Modo Alto Contraste e badges textuais independentes de cor
- [ ] **RNF05 (Desempenho & Segurança)** — Complexidade $O(1)$/$O(\log n)$, validação temporal sem vazamento, isolamento de segredos (`.env`/`st.secrets`) e testes `pytest`

---

## 🧩 Módulos e Camadas Impactados

- [ ] Coleta & ETL Idempotente (`src/etl_sefin.py`, `src/coleta_ibge.py`)
- [ ] Estruturas de Dados (`src/heap_hash.py`, `src/core/grafo_vinculos.py`, `src/painel/consulta_vinculos.py`)
- [ ] Banco de Dados & Auditoria (`docs/DER.md`, `src/painel/auditoria.py`)
- [ ] Modelagem Preditiva, Fairness & SHAP (`docs/model_card.md`)
- [ ] Painel Institucional, RBAC & Acessibilidade (`src/painel/painel_sefin.py`, `src/painel/auth.py`, `src/painel/estilos.py`)
- [ ] Assistente Virtual Sefin (`src/painel/assistente_sefin.py`)
- [ ] Testes Automatizados (`tests/`)

---

## 🧪 Como Testar e Evidências

1. **Executar a suíte de testes automatizados:**
   ```bash
   pytest -v


## 🛡️ Checklist Obrigatório de Governança, Ética e Segurança (CODEOWNERS)
- [ ] Trava RNF01 verificada: Nenhum beneficiário do IPTU Social é exibido, simulado ou encaminhado para cobrança.

- [ ] Decisão assistida por humanos: Nenhuma ação coercitiva automática foi criada; pareceres exigem revisão de analista/auditor.

- [ ] LGPD & Sigilo Fiscal: Nenhum CPF, CNPJ ou dado pessoal real está exposto em tela, logs ou CSVs exportados.

- [ ] Segurança de Credenciais: Nenhum arquivo .env, chave GEMINI_API_KEY ou senha foi incluído neste commit.

- [ ] Resiliência & Fallback: O painel funciona integralmente mesmo sem conexão com a API externa do Gemini ou sem internet.

- [ ] Qualidade de Código: Sem importações circulares entre src/ e tests/; suíte pytest passando 100%.

- [ ] Acessibilidade: Elementos visuais testados no tema padrão e no Modo Alto Contraste (WCAG 2.1 AA/AAA).
