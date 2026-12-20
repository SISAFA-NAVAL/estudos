import re
import uuid
from datetime import date, datetime, timedelta

import gspread
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from google import genai
from google.oauth2.service_account import Credentials

# ==============================================================================
# 1. CONFIGURAÇÃO DA PÁGINA E VISUAL (CARDS 3D + GLASSMORPHISM)
# ==============================================================================
st.set_page_config(
    page_title="QG de Estudos",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


def aplicar_css():
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            background: radial-gradient(circle at top left, #172033 0%, #0d111a 55%, #090c12 100%);
            color: #e6ecf5;
        }
        [data-testid="stSidebar"] {
            background: rgba(15, 21, 34, 0.92);
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        .card-3d {
            background: linear-gradient(145deg, rgba(30, 41, 59, 0.78), rgba(15, 23, 42, 0.88));
            border: 1px solid rgba(99, 102, 241, 0.25);
            border-top: 1px solid rgba(148, 163, 184, 0.28);
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 14px 28px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.08);
            transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
            margin-bottom: 12px;
        }
        .card-3d:hover {
            transform: translateY(-4px);
            box-shadow: 0 22px 36px rgba(0, 0, 0, 0.55), 0 0 18px rgba(99, 102, 241, 0.22);
            border-color: rgba(129, 140, 248, 0.6);
        }
        .card-label {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #94a3b8;
            margin-bottom: 4px;
        }
        .card-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #f8fafc;
            line-height: 1.15;
        }
        .card-sub {
            font-size: 0.84rem;
            color: #cbd5e1;
            margin-top: 6px;
        }
        .badge-meta {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            background: rgba(56, 189, 248, 0.16);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
            margin-bottom: 6px;
        }
        .badge-done {
            background: rgba(34, 197, 94, 0.16);
            color: #86efac;
            border: 1px solid rgba(34, 197, 94, 0.35);
        }
        .stTabs [data-baseweb="tab"] {
            font-weight: 600;
            padding: 10px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_card(label: str, valor: str, sub: str = ""):
    sub_html = f'<div class="card-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="card-3d">
            <div class="card-label">{label}</div>
            <div class="card-value">{valor}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 2. UTILITÁRIOS DE DADOS E CONEXÃO SEGURA
# ==============================================================================
def limpar_cpf(val) -> str:
    s = str(val or "").strip()
    if s.endswith(".0"):
        s = s[:-2]
    digitos = re.sub(r"\D", "", s)
    return digitos.zfill(11) if digitos else ""


def para_bool(val) -> bool:
    return str(val or "").strip().upper() in {"TRUE", "VERDADEIRO", "SIM", "1", "S", "YES"}


def para_int(val, padrao: int = 0) -> int:
    try:
        return int(float(str(val).replace(",", ".").strip()))
    except (TypeError, ValueError):
        return padrao


def col_para_letra(n: int) -> str:
    res = ""
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def parse_data(val) -> date | None:
    s = str(val or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def segunda_da_semana(d: date | None = None) -> str:
    ref = d or date.today()
    return (ref - timedelta(days=ref.weekday())).isoformat()


def novo_id(prefixo: str) -> str:
    return f"{prefixo}_{uuid.uuid4().hex[:8]}"


def validar_secrets_basicos() -> list[str]:
    faltando = []
    for chave in ("SHEET_ID", "gcp_service_account"):
        if chave not in st.secrets:
            faltando.append(chave)
    return faltando


@st.cache_resource(show_spinner=False)
def abrir_planilha() -> gspread.Spreadsheet:
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=scopes,
    )
    gc = gspread.authorize(creds)
    return gc.open_by_key(str(st.secrets["SHEET_ID"]).strip())


@st.cache_data(ttl=600, show_spinner=False)
def mapa_abas() -> dict[str, str]:
    sh = abrir_planilha()
    return {ws.title.strip().lower(): ws.title for ws in sh.worksheets()}


def obter_worksheet(sh: gspread.Spreadsheet, nome_alvo: str) -> gspread.Worksheet:
    mapa = mapa_abas()
    nome_real = mapa.get(nome_alvo.strip().lower())
    if not nome_real:
        mapa_abas.clear()
        mapa = mapa_abas()
        nome_real = mapa.get(nome_alvo.strip().lower())
    if not nome_real:
        raise ValueError(f"Aba '{nome_alvo}' não encontrada na planilha.")
    return sh.worksheet(nome_real)


def versao_aba(nome_aba: str) -> int:
    return st.session_state.setdefault("cache_versoes", {}).get(nome_aba.lower(), 0)


def invalidar_aba(nome_aba: str):
    mapa = st.session_state.setdefault("cache_versoes", {})
    chave = nome_aba.lower()
    mapa[chave] = mapa.get(chave, 0) + 1


@st.cache_data(ttl=300, show_spinner=False)
def _ler_aba_cached(nome_aba: str, versao: int) -> pd.DataFrame:
    sh = abrir_planilha()
    ws = obter_worksheet(sh, nome_aba)
    # get_all_values preserva zeros à esquerda e evita o bug do ".0"
    valores = ws.get_all_values()
    if not valores:
        return pd.DataFrame()
    cabecalhos = [str(c).strip() for c in valores[0]]
    linhas = valores[1:]
    if not linhas:
        return pd.DataFrame(columns=cabecalhos)
    n_cols = len(cabecalhos)
    ajustadas = [r[:n_cols] + [""] * max(0, n_cols - len(r)) for r in linhas]
    df = pd.DataFrame(ajustadas, columns=cabecalhos)
    # Remove linhas completamente vazias
    mascara_vazia = df.apply(lambda row: all(str(v).strip() == "" for v in row), axis=1)
    return df[~mascara_vazia].reset_index(drop=True)


def ler_aba(nome_aba: str) -> pd.DataFrame:
    return _ler_aba_cached(nome_aba.strip().lower(), versao_aba(nome_aba)).copy()


def anexar_linhas(nome_aba: str, registros: list[dict]):
    if not registros:
        return
    sh = abrir_planilha()
    ws = obter_worksheet(sh, nome_aba)
    cabecalhos = [str(c).strip() for c in ws.row_values(1)]
    linhas = [[reg.get(col, "") for col in cabecalhos] for reg in registros]
    ws.append_rows(linhas, value_input_option="RAW")
    invalidar_aba(nome_aba)


def upsert_por_chave(
    nome_aba: str,
    col_chave: str,
    valor_chave: str,
    registro: dict,
    is_cpf: bool = False,
):
    sh = abrir_planilha()
    ws = obter_worksheet(sh, nome_aba)
    valores = ws.get_all_values()
    if not valores:
        raise ValueError(f"Aba '{nome_aba}' sem cabeçalho na linha 1.")
    cabecalhos = [str(c).strip() for c in valores[0]]
    if col_chave not in cabecalhos:
        raise ValueError(f"Coluna '{col_chave}' não encontrada em '{nome_aba}'.")

    idx_chave = cabecalhos.index(col_chave)
    alvo = limpar_cpf(valor_chave) if is_cpf else str(valor_chave).strip()
    nova_linha = [registro.get(col, "") for col in cabecalhos]

    for num_linha, row in enumerate(valores[1:], start=2):
        atual = row[idx_chave] if idx_chave < len(row) else ""
        atual_norm = limpar_cpf(atual) if is_cpf else str(atual).strip()
        if atual_norm == alvo:
            fim_col = col_para_letra(len(cabecalhos))
            ws.update(
                range_name=f"A{num_linha}:{fim_col}{num_linha}",
                values=[nova_linha],
                value_input_option="RAW",
            )
            invalidar_aba(nome_aba)
            return

    ws.append_rows([nova_linha], value_input_option="RAW")
    invalidar_aba(nome_aba)


def salvar_progresso_lote(id_usuario: str, tipo_item: str, alteracoes: list[dict]):
    """Atualiza e insere progresso de teoria/lei seca em lote (poucas requisições)."""
    if not alteracoes:
        return
    sh = abrir_planilha()
    ws = obter_worksheet(sh, "progresso_checklist")
    valores = ws.get_all_values()
    cabecalhos = [str(c).strip() for c in valores[0]]
    fim_col = col_para_letra(len(cabecalhos))
    hoje = date.today().isoformat()

    mapa_linhas = {}
    for num_linha, row in enumerate(valores[1:], start=2):
        row_dict = {
            cabecalhos[i]: (row[i] if i < len(row) else "")
            for i in range(len(cabecalhos))
        }
        if (
            limpar_cpf(row_dict.get("id_usuario", "")) == limpar_cpf(id_usuario)
            and str(row_dict.get("tipo_item", "")).strip() == tipo_item
        ):
            mapa_linhas[str(row_dict.get("id_item", "")).strip()] = (num_linha, row_dict)

    updates = []
    novos = []

    for alt in alteracoes:
        id_item = str(alt["id_item"]).strip()
        concluido = bool(alt["concluido"])

        if id_item in mapa_linhas:
            num_linha, reg = mapa_linhas[id_item]
            status_atual = str(reg.get("status", "")).strip()
            qtd_atual = para_int(reg.get("qtd_conclusoes", 0), 0)
            novo_status = "concluido" if concluido else "pendente"

            if concluido and status_atual != "concluido":
                reg["qtd_conclusoes"] = qtd_atual + 1
                if not reg.get("data_primeira_conclusao"):
                    reg["data_primeira_conclusao"] = hoje
                reg["data_ultima_conclusao"] = hoje
            elif concluido and tipo_item == "lei_seca" and alt.get("nova_leitura"):
                reg["qtd_conclusoes"] = qtd_atual + 1
                reg["data_ultima_conclusao"] = hoje

            reg["status"] = novo_status
            updates.append(
                {
                    "range": f"A{num_linha}:{fim_col}{num_linha}",
                    "values": [[reg.get(col, "") for col in cabecalhos]],
                }
            )
        elif concluido:
            reg_novo = {
                "id_progresso": novo_id("PRG"),
                "id_usuario": limpar_cpf(id_usuario),
                "tipo_item": tipo_item,
                "id_item": id_item,
                "status": "concluido",
                "qtd_conclusoes": 1,
                "data_primeira_conclusao": hoje,
                "data_ultima_conclusao": hoje,
            }
            novos.append([reg_novo.get(col, "") for col in cabecalhos])

    if updates:
        ws.batch_update(updates, value_input_option="RAW")
    if novos:
        ws.append_rows(novos, value_input_option="RAW")
    invalidar_aba("progresso_checklist")


def ler_disciplinas_norm() -> pd.DataFrame:
    df = ler_aba("disciplinas")
    if df.empty:
        return df
    if "disciplina" not in df.columns and "disciplina_objetivo" in df.columns:
        df["disciplina"] = df["disciplina_objetivo"]
    for col in ("id_assunto", "id_concurso", "nome_completo", "disciplina", "assunto_titulo"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    return df


# ==============================================================================
# 3. CONEXÃO COM A IA (GOOGLE-GENAI)
# ==============================================================================
def chamar_gemini(prompt: str) -> str:
    if "GEMINI_API_KEY" not in st.secrets or "GEMINI_MODEL" not in st.secrets:
        raise RuntimeError(
            "Configure GEMINI_API_KEY e GEMINI_MODEL em Settings → Secrets no Streamlit Cloud."
        )
    client = genai.Client(api_key=str(st.secrets["GEMINI_API_KEY"]).strip())
    resp = client.models.generate_content(
        model=str(st.secrets["GEMINI_MODEL"]).strip(),
        contents=prompt,
    )
    return (resp.text or "").strip()


# ==============================================================================
# 4. TELA DE LOGIN
# ==============================================================================
def tela_login():
    _, col_centro, _ = st.columns([1, 1.3, 1])
    with col_centro:
        st.markdown(
            """
            <div class="card-3d" style="text-align:center; margin-top:40px;">
                <div class="card-label">Planejamento Inteligente</div>
                <div style="font-size:2.1rem; font-weight:800; color:#f8fafc;">🎯 QG de Estudos</div>
                <div class="card-sub">Bruno · Milena · Silvania</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("form_login"):
            cpf_in = st.text_input("CPF", placeholder="Somente números")
            senha_in = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar", width="stretch", type="primary")

        if entrar:
            try:
                df_u = ler_aba("usuarios")
                if df_u.empty:
                    st.error("A aba 'usuarios' está vazia.")
                    return

                col_id = "id_usuario" if "id_usuario" in df_u.columns else "cpf"
                col_senha = "senha" if "senha" in df_u.columns else "senha_hash"

                cpf_alvo = limpar_cpf(cpf_in)
                df_u["_cpf_norm"] = df_u[col_id].apply(limpar_cpf)
                df_u["_senha_norm"] = df_u[col_senha].astype(str).str.strip()

                match = df_u[
                    (df_u["_cpf_norm"] == cpf_alvo)
                    & (df_u["_senha_norm"] == senha_in.strip())
                ]
                if match.empty:
                    st.error("CPF ou senha inválidos.")
                    return

                row = match.iloc[0]
                st.session_state["user"] = {
                    "id_usuario": row["_cpf_norm"],
                    "nome": str(row.get("nome_usuario", "")).strip(),
                    "id_concurso": str(row.get("id_concurso", "")).strip(),
                    "is_admin": para_bool(row.get("is_admin", False)),
                }
                st.rerun()
            except Exception as exc:
                st.error(f"Erro ao conectar na planilha: {exc}")


# ==============================================================================
# 5. ABAS INTERNAS DO SISTEMA
# ==============================================================================
def aba_metas(user: dict):
    st.subheader("Metas da Semana")
    semana_atual = segunda_da_semana()
    st.caption(f"Semana iniciada em: **{semana_atual}**")

    df_metas = ler_aba("metas_semanais")
    if df_metas.empty:
        st.info(
            "Nenhuma meta cadastrada ainda. Na próxima etapa (v2) vamos ligar o gerador "
            "automático de metas semanais com o Gemini."
        )
        return

    df_metas["_u"] = df_metas["id_usuario"].apply(limpar_cpf)
    minhas = df_metas[df_metas["_u"] == user["id_usuario"]].copy()
    if minhas.empty:
        st.info("Você ainda não tem metas geradas para esta semana.")
        return

    for _, row in minhas.iterrows():
        status = str(row.get("status", "pendente")).strip().lower()
        badge_cls = "badge-meta badge-done" if status == "concluida" else "badge-meta"
        st.markdown(
            f"""
            <div class="card-3d">
                <span class="{badge_cls}">{row.get("tipo_meta", "meta").upper()} · {status.upper()}</span>
                <div style="font-size:1.1rem; font-weight:700; color:#f8fafc;">
                    {row.get("disciplina", "")} — {row.get("titulo_meta", "")}
                </div>
                <div class="card-sub">{row.get("instrucao_ia", "")}</div>
                <div class="card-sub">⏱ Previsto: {row.get("tempo_previsto_min", 0)} min</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def aba_teoria_lei(user: dict):
    st.subheader("Checklist de Estudo Teórico e Lei Seca")

    df_disc = ler_disciplinas_norm()
    df_prog = ler_aba("progresso_checklist")

    prog_map = {}
    if not df_prog.empty:
        df_prog["_u"] = df_prog["id_usuario"].apply(limpar_cpf)
        meu_prog = df_prog[df_prog["_u"] == user["id_usuario"]]
        for _, r in meu_prog.iterrows():
            chave = (str(r.get("tipo_item", "")).strip(), str(r.get("id_item", "")).strip())
            prog_map[chave] = {
                "concluido": str(r.get("status", "")).strip().lower() == "concluido",
                "qtd": para_int(r.get("qtd_conclusoes", 0), 0),
                "ultima": str(r.get("data_ultima_conclusao", "")).strip(),
            }

    sub_teoria, sub_lei, sub_tempo = st.tabs(
        ["📘 Aulas (Teoria)", "⚖️ Lei Seca", "⏱ Registrar Tempo Livre"]
    )

    with sub_teoria:
        minhas_disc = (
            df_disc[df_disc["id_concurso"] == user["id_concurso"]].copy()
            if not df_disc.empty
            else pd.DataFrame()
        )
        if minhas_disc.empty:
            st.warning("Nenhuma aula encontrada para o seu concurso na aba 'disciplinas'.")
        else:
            lista_mat = sorted(minhas_disc["disciplina"].dropna().unique().tolist())
            mat_sel = st.selectbox("Disciplina:", lista_mat, key="sel_mat_teoria")
            df_mat = minhas_disc[minhas_disc["disciplina"] == mat_sel].copy()
            df_mat["Concluído"] = df_mat["id_assunto"].apply(
                lambda x: prog_map.get(("teoria", x), {}).get("concluido", False)
            )
            df_mat["Última conclusão"] = df_mat["id_assunto"].apply(
                lambda x: prog_map.get(("teoria", x), {}).get("ultima", "")
            )

            col_exibir = ["id_assunto", "Concluído", "assunto_titulo", "Última conclusão"]
            editado = st.data_editor(
                df_mat[col_exibir],
                hide_index=True,
                width="stretch",
                disabled=["id_assunto", "assunto_titulo", "Última conclusão"],
                key=f"ed_teoria_{mat_sel}",
            )

            if st.button("💾 Salvar progresso desta disciplina", type="primary"):
                orig = dict(zip(df_mat["id_assunto"], df_mat["Concluído"]))
                alteracoes = [
                    {"id_item": r["id_assunto"], "concluido": bool(r["Concluído"])}
                    for _, r in editado.iterrows()
                    if bool(r["Concluído"]) != bool(orig.get(r["id_assunto"], False))
                ]
                if not alteracoes:
                    st.info("Nenhuma alteração pendente.")
                else:
                    try:
                        with st.spinner("Salvando em lote na planilha..."):
                            salvar_progresso_lote(user["id_usuario"], "teoria", alteracoes)
                        st.success(f"{len(alteracoes)} item(ns) salvo(s)!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao salvar checklist: {exc}")

    with sub_lei:
        df_lei = ler_aba("lei_seca")
        if df_lei.empty:
            st.info(
                "A aba 'lei_seca' ainda está vazia. Assim que você cadastrar as normas lá, "
                "o checklist aparecerá aqui."
            )
        else:
            df_lei["id_concurso"] = df_lei["id_concurso"].astype(str).str.strip()
            minhas_leis = df_lei[df_lei["id_concurso"] == user["id_concurso"]].copy()
            if minhas_leis.empty:
                st.info("Nenhuma lei seca cadastrada para o seu concurso ainda.")
            else:
                minhas_leis["Concluído"] = minhas_leis["id_lei"].apply(
                    lambda x: prog_map.get(("lei_seca", str(x).strip()), {}).get("concluido", False)
                )
                minhas_leis["Releituras"] = minhas_leis["id_lei"].apply(
                    lambda x: prog_map.get(("lei_seca", str(x).strip()), {}).get("qtd", 0)
                )
                cols_lei = ["id_lei", "Concluído", "disciplina", "norma", "escopo_artigos", "Releituras", "link_norma"]
                cols_ok = [c for c in cols_lei if c in minhas_leis.columns]
                ed_lei = st.data_editor(
                    minhas_leis[cols_ok],
                    hide_index=True,
                    width="stretch",
                    disabled=[c for c in cols_ok if c != "Concluído"],
                    key="ed_lei_seca",
                )
                if st.button("💾 Salvar progresso de Lei Seca", type="primary"):
                    orig = dict(zip(minhas_leis["id_lei"], minhas_leis["Concluído"]))
                    alteracoes = [
                        {"id_item": r["id_lei"], "concluido": bool(r["Concluído"])}
                        for _, r in ed_lei.iterrows()
                        if bool(r["Concluído"]) != bool(orig.get(r["id_lei"], False))
                    ]
                    if not alteracoes:
                        st.info("Nenhuma alteração pendente.")
                    else:
                        try:
                            with st.spinner("Salvando em lote..."):
                                salvar_progresso_lote(user["id_usuario"], "lei_seca", alteracoes)
                            st.success(f"{len(alteracoes)} item(ns) atualizado(s)!")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Erro ao salvar lei seca: {exc}")

    with sub_tempo:
        st.caption("Registre aqui sessões avulsas (sempre em minutos inteiros).")
        lista_mat_t = (
            sorted(
                df_disc[df_disc["id_concurso"] == user["id_concurso"]]["disciplina"]
                .dropna()
                .unique()
                .tolist()
            )
            if not df_disc.empty
            else ["Geral"]
        )
        with st.form("form_tempo_avulso", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns(4)
            dt_est = c1.date_input("Data", value=date.today())
            disc_t = c2.selectbox("Disciplina", lista_mat_t)
            tipo_t = c3.selectbox(
                "Atividade",
                ["teoria", "lei_seca", "questoes", "revisao", "flashcards", "discursiva", "simulado"],
            )
            mins_t = c4.number_input("Minutos", min_value=1, max_value=720, value=50, step=5)
            salvar_t = st.form_submit_button("Registrar tempo", type="primary")
        if salvar_t:
            try:
                anexar_linhas(
                    "evolucao_tempo",
                    [
                        {
                            "id_tempo": novo_id("TMP"),
                            "data_execucao": dt_est.isoformat(),
                            "id_usuario": user["id_usuario"],
                            "id_concurso": user["id_concurso"],
                            "disciplina": disc_t,
                            "id_assunto": "",
                            "tipo_atividade": tipo_t,
                            "tempo_min": int(mins_t),
                            "id_meta": "",
                            "id_referencia": "",
                        }
                    ],
                )
                st.success(f"{int(mins_t)} min registrados em {disc_t}!")
            except Exception as exc:
                st.error(f"Erro ao registrar tempo: {exc}")


def aba_desempenho(user: dict):
    st.subheader("Painel de Desempenho")

    df_disc = ler_disciplinas_norm()
    df_prog = ler_aba("progresso_checklist")
    df_tempo = ler_aba("evolucao_tempo")

    minhas_disc = (
        df_disc[df_disc["id_concurso"] == user["id_concurso"]].copy()
        if not df_disc.empty
        else pd.DataFrame()
    )

    concluidos_ids = set()
    if not df_prog.empty:
        df_prog["_u"] = df_prog["id_usuario"].apply(limpar_cpf)
        ok = df_prog[
            (df_prog["_u"] == user["id_usuario"])
            & (df_prog["tipo_item"].astype(str).str.strip() == "teoria")
            & (df_prog["status"].astype(str).str.strip().str.lower() == "concluido")
        ]
        concluidos_ids = set(ok["id_item"].astype(str).str.strip())

    total_aulas = len(minhas_disc)
    aulas_ok = (
        int(minhas_disc["id_assunto"].isin(concluidos_ids).sum()) if total_aulas else 0
    )
    pct_teoria = (aulas_ok / total_aulas * 100) if total_aulas else 0.0

    minutos_total = 0
    horas_por_disc = {}
    if not df_tempo.empty:
        df_tempo["_u"] = df_tempo["id_usuario"].apply(limpar_cpf)
        meu_t = df_tempo[df_tempo["_u"] == user["id_usuario"]].copy()
        if not meu_t.empty:
            meu_t["_min"] = meu_t["tempo_min"].apply(lambda v: para_int(v, 0))
            minutos_total = int(meu_t["_min"].sum())
            horas_por_disc = (meu_t.groupby("disciplina")["_min"].sum() / 60.0).to_dict()

    k1, k2, k3 = st.columns(3)
    with k1:
        render_card("Teoria concluída", f"{pct_teoria:.1f}%", f"{aulas_ok} de {total_aulas} aulas")
    with k2:
        render_card("Tempo acumulado", f"{minutos_total / 60:.1f} h", f"{minutos_total} min registrados")
    with k3:
        render_card("Disciplinas ativas", str(minhas_disc["disciplina"].nunique() if total_aulas else 0))

    if total_aulas == 0:
        st.info("Cadastre as aulas do seu concurso na aba 'disciplinas' para gerar o gráfico 3D.")
        return

    resumo = (
        minhas_disc.assign(feito=minhas_disc["id_assunto"].isin(concluidos_ids).astype(int))
        .groupby("disciplina", as_index=False)
        .agg(total_aulas=("id_assunto", "count"), aulas_ok=("feito", "sum"))
    )
    resumo["pct_teoria"] = (resumo["aulas_ok"] / resumo["total_aulas"] * 100).round(1)
    resumo["horas"] = resumo["disciplina"].map(lambda d: round(horas_por_disc.get(d, 0.0), 2))
    resumo["restantes"] = resumo["total_aulas"] - resumo["aulas_ok"]

    st.markdown("#### Visão 3D — Progresso Teórico × Horas Estudadas × Aulas Restantes")
    fig = go.Figure(
        data=[
            go.Scatter3d(
                x=resumo["pct_teoria"],
                y=resumo["horas"],
                z=resumo["restantes"],
                text=resumo["disciplina"],
                mode="markers+text",
                textposition="top center",
                textfont=dict(size=10, color="#cbd5e1"),
                marker=dict(
                    size=10,
                    color=resumo["pct_teoria"],
                    colorscale="Viridis",
                    opacity=0.9,
                    showscale=True,
                    colorbar=dict(title="% Teoria"),
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Teoria: %{x:.1f}%<br>"
                    "Horas: %{y:.2f} h<br>"
                    "Aulas restantes: %{z}<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0"),
        height=520,
        margin=dict(l=0, r=0, t=20, b=0),
        scene=dict(
            xaxis=dict(title="% Teoria", backgroundcolor="rgba(15,23,42,0.5)", gridcolor="#334155"),
            yaxis=dict(title="Horas", backgroundcolor="rgba(15,23,42,0.5)", gridcolor="#334155"),
            zaxis=dict(title="Aulas restantes", backgroundcolor="rgba(15,23,42,0.5)", gridcolor="#334155"),
        ),
    )
    st.plotly_chart(fig, width="stretch")


def aba_mentor_ia(user: dict):
    st.subheader("Mentor IA (Gemini)")
    st.caption(
        "Converse sobre sua rotina, matérias que quer pausar ou priorizar. "
        "O histórico fica salvo na aba 'conversas_ia'."
    )

    df_conv = ler_aba("conversas_ia")
    minhas_msgs = pd.DataFrame()
    if not df_conv.empty:
        df_conv["_u"] = df_conv["id_usuario"].apply(limpar_cpf)
        minhas_msgs = df_conv[df_conv["_u"] == user["id_usuario"]].tail(16)
        for _, m in minhas_msgs.iterrows():
            papel = "user" if str(m.get("role", "")).strip() == "user" else "assistant"
            with st.chat_message(papel):
                st.write(m.get("mensagem", ""))

    with st.form("form_chat_mentor", clear_on_submit=True):
        msg_user = st.text_area(
            "Sua mensagem para o Mentor:",
            placeholder="Ex.: Por enquanto quero pausar uma disciplina e focar 50 min nas matérias mais cobradas.",
            height=90,
        )
        enviar = st.form_submit_button("Enviar", type="primary")

    if enviar and msg_user.strip():
        try:
            df_disc = ler_disciplinas_norm()
            minhas_d = (
                df_disc[df_disc["id_concurso"] == user["id_concurso"]]
                if not df_disc.empty
                else pd.DataFrame()
            )
            lista_disc = sorted(minhas_d["disciplina"].unique().tolist()) if not minhas_d.empty else []

            hist_txt = "\n".join(
                f"{r.get('role')}: {r.get('mensagem')}" for _, r in minhas_msgs.tail(8).iterrows()
            )
            prompt = (
                f"Você é o mentor de estudos de concurso de {user['nome']}. "
                f"Disciplinas cadastradas do concurso: {', '.join(lista_disc) or 'nenhuma ainda'}.\n"
                "Responda de forma prática, acolhedora e objetiva. "
                "Quando o usuário pedir para pausar/priorizar algo, acolha a preferência "
                "mas lembre de forma transparente o que segue pendente.\n\n"
                f"Histórico recente:\n{hist_txt}\n\n"
                f"Nova mensagem do usuário: {msg_user.strip()}"
            )
            with st.spinner("Consultando o Gemini..."):
                resposta = chamar_gemini(prompt)

            agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            anexar_linhas(
                "conversas_ia",
                [
                    {
                        "id_msg": novo_id("MSG"),
                        "timestamp": agora,
                        "id_usuario": user["id_usuario"],
                        "role": "user",
                        "mensagem": msg_user.strip(),
                        "contexto_acao": "chat",
                    },
                    {
                        "id_msg": novo_id("MSG"),
                        "timestamp": agora,
                        "id_usuario": user["id_usuario"],
                        "role": "assistant",
                        "mensagem": resposta,
                        "contexto_acao": "chat",
                    },
                ],
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Erro ao conversar com o Gemini: {exc}")


def aba_admin():
    st.subheader("Painel do Administrador")

    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔌 Testar conexão Google Sheets", width="stretch"):
            try:
                abas = list(mapa_abas().values())
                st.success(f"Conectado! {len(abas)} abas encontradas: {', '.join(abas)}")
            except Exception as exc:
                st.error(f"Falha no Sheets: {exc}")
    with c2:
        if st.button("✨ Testar conexão Gemini", width="stretch"):
            try:
                out = chamar_gemini("Responda apenas: Conexão Gemini OK.")
                st.success(out)
            except Exception as exc:
                st.error(f"Falha no Gemini: {exc}")

    st.divider()
    st.markdown("#### Editais / Contagem Regressiva (`concursos`)")
    df_c = ler_aba("concursos")
    if not df_c.empty:
        escolha_c = st.selectbox(
            "Selecione o concurso:",
            df_c["id_concurso"].tolist(),
            format_func=lambda cid: f"{cid} — {df_c.loc[df_c['id_concurso'] == cid, 'nome_completo'].iloc[0]}",
        )
        row_c = df_c[df_c["id_concurso"] == escolha_c].iloc[0]
        dt_atual = parse_data(row_c.get("data_prova", ""))
        with st.form("form_admin_concurso"):
            banca = st.text_input("Banca", value=str(row_c.get("banca", "")))
            tem_data = st.checkbox("Definir data da prova", value=dt_atual is not None)
            data_prova = st.date_input("Data da prova", value=dt_atual or date.today())
            pos_edital = st.checkbox("Pós-edital", value=para_bool(row_c.get("pos_edital", False)))
            salvar_c = st.form_submit_button("Salvar concurso", type="primary")
        if salvar_c:
            try:
                upsert_por_chave(
                    "concursos",
                    "id_concurso",
                    escolha_c,
                    {
                        "id_concurso": escolha_c,
                        "nome_completo": str(row_c.get("nome_completo", "")).strip(),
                        "banca": banca.strip(),
                        "data_prova": data_prova.isoformat() if tem_data else "",
                        "pos_edital": pos_edital,
                    },
                )
                st.success("Concurso atualizado!")
                st.rerun()
            except Exception as exc:
                st.error(f"Erro ao atualizar concurso: {exc}")

    st.divider()
    st.markdown("#### Configuração de Metas por Usuário (`config_metas`)")
    df_u = ler_aba("usuarios")
    df_cfg = ler_aba("config_metas")
    if not df_u.empty:
        col_id = "id_usuario" if "id_usuario" in df_u.columns else "cpf"
        opcoes_u = {
            f"{r['nome_usuario']} ({limpar_cpf(r[col_id])})": limpar_cpf(r[col_id])
            for _, r in df_u.iterrows()
        }
        lbl_u = st.selectbox("Usuário:", list(opcoes_u.keys()))
        uid = opcoes_u[lbl_u]

        cfg_atual = {}
        if not df_cfg.empty:
            df_cfg["_u"] = df_cfg["id_usuario"].apply(limpar_cpf)
            m = df_cfg[df_cfg["_u"] == uid]
            if not m.empty:
                cfg_atual = m.iloc[0].to_dict()

        with st.form("form_admin_cfg"):
            k1, k2, k3 = st.columns(3)
            qtd_metas = k1.number_input("Metas/semana", 1, 50, para_int(cfg_atual.get("qtd_metas_semana", 10), 10))
            faz_disc = k2.checkbox("Faz discursiva?", value=para_bool(cfg_atual.get("faz_discursiva", False)))
            qtd_disc = k3.number_input("Discursivas/semana", 0, 10, para_int(cfg_atual.get("qtd_discursivas_semana", 1), 1))

            k4, k5, k6 = st.columns(3)
            faz_sim = k4.checkbox("Faz simulado?", value=para_bool(cfg_atual.get("faz_simulado", False)))
            freq_sim = k5.number_input("Simulado a cada (semanas)", 1, 8, max(1, para_int(cfg_atual.get("freq_simulado_semanas", 2), 2)))
            prazo_rev = k6.number_input("Prazo revisão erros (dias)", 1, 14, min(14, max(1, para_int(cfg_atual.get("prazo_revisao_erros_dias", 14), 14))))

            foco_obs = st.text_input("Observação da semana", value=str(cfg_atual.get("foco_semana_obs", "")))
            salvar_cfg = st.form_submit_button("Salvar configuração", type="primary")

        if salvar_cfg:
            try:
                upsert_por_chave(
                    "config_metas",
                    "id_usuario",
                    uid,
                    {
                        "id_usuario": uid,
                        "qtd_metas_semana": int(qtd_metas),
                        "faz_discursiva": bool(faz_disc),
                        "qtd_discursivas_semana": int(qtd_disc),
                        "faz_simulado": bool(faz_sim),
                        "freq_simulado_semanas": int(freq_sim),
                        "prazo_revisao_erros_dias": int(prazo_rev),
                        "foco_semana_obs": foco_obs.strip(),
                        "atualizado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    },
                    is_cpf=True,
                )
                st.success("Configuração salva!")
                st.rerun()
            except Exception as exc:
                st.error(f"Erro ao salvar configuração: {exc}")


# ==============================================================================
# 6. FLUXO PRINCIPAL
# ==============================================================================
def main():
    aplicar_css()
    faltando = validar_secrets_basicos()
    if faltando:
        st.error(
            f"Secrets ausentes: **{', '.join(faltando)}**. "
            "Configure-os em **Settings → Secrets** no Streamlit Cloud (ou em `.streamlit/secrets.toml`)."
        )
        st.stop()

    if "user" not in st.session_state:
        tela_login()
        return

    user = st.session_state["user"]
    df_c = ler_aba("concursos")
    nome_concurso = f"Concurso {user['id_concurso']}"
    banca_txt = ""
    dias_restantes_txt = "Pré-edital"

    if not df_c.empty:
        m = df_c[df_c["id_concurso"].astype(str).str.strip() == user["id_concurso"]]
        if not m.empty:
            rc = m.iloc[0]
            nome_concurso = str(rc.get("nome_completo", nome_concurso)).strip()
            banca_txt = str(rc.get("banca", "")).strip()
            dt_p = parse_data(rc.get("data_prova", ""))
            if dt_p:
                diff = (dt_p - date.today()).days
                dias_restantes_txt = f"{diff} dias" if diff >= 0 else "Prova realizada"

    with st.sidebar:
        st.markdown(f"### 👋 {user['nome']}")
        st.caption(nome_concurso + (f" · {banca_txt}" if banca_txt else ""))
        render_card("Contagem regressiva", dias_restantes_txt)
        if st.button("🔄 Atualizar dados", width="stretch"):
            st.session_state["cache_versoes"] = {}
            mapa_abas.clear()
            st.rerun()
        if st.button("Sair", width="stretch"):
            st.session_state.pop("user", None)
            st.rerun()

    titulos_tabs = ["🎯 Metas", "📚 Teoria & Lei Seca", "📊 Desempenho 3D", "🤖 Mentor IA"]
    if user["is_admin"]:
        titulos_tabs.append("⚙️ Admin")

    tabs = st.tabs(titulos_tabs)
    with tabs[0]:
        aba_metas(user)
    with tabs[1]:
        aba_teoria_lei(user)
    with tabs[2]:
        aba_desempenho(user)
    with tabs[3]:
        aba_mentor_ia(user)
    if user["is_admin"]:
        with tabs[4]:
            aba_admin()


if __name__ == "__main__":
    main()