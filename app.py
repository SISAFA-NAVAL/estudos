import base64
import html
import os
import re
import textwrap
import uuid
from datetime import date, datetime, timedelta

import gspread
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from google import genai
from google.oauth2.service_account import Credentials

# ==============================================================================
# 1. CONFIGURAÇÃO DA PÁGINA E VISUAL (MODERNO, LIMPO E ALTO CONTRASTE)
# ==============================================================================

def fundo_login(caminho="familia.jpeg"):
    if os.path.exists(caminho):
        with open(caminho, "rb") as f:
            img = base64.b64encode(f.read()).decode()
        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: linear-gradient(rgba(0,0,0,0.45), rgba(0,0,0,0.45)),
                                  url("data:image/jpeg;base64,{img}");
                background-size: cover;
                background-position: center;
                background-repeat: no-repeat;
            }}
            [data-testid="stAppViewContainer"] {{
                background: transparent !important;
            }}
            header[data-testid="stHeader"] {{
                background: transparent !important;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )
        
st.set_page_config(
    page_title="QG de Estudos",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


def aplicar_css():
    st.markdown(
        textwrap.dedent(
            """
            <style>
            [data-testid="stAppViewContainer"] {
                background: linear-gradient(180deg, #0f172a 0%, #0b1120 100%);
                color: #e2e8f0;
            }
            [data-testid="stHeader"] {
                background: rgba(15, 23, 42, 0.85);
            }
            [data-testid="stSidebar"] {
                background: #0d1526;
                border-right: 1px solid rgba(148, 163, 184, 0.16);
            }
            /* Alto contraste em rótulos mesmo se o tema base do Streamlit Cloud estiver em Light */
            [data-testid="stAppViewContainer"] h1,
            [data-testid="stAppViewContainer"] h2,
            [data-testid="stAppViewContainer"] h3,
            [data-testid="stAppViewContainer"] h4,
            [data-testid="stAppViewContainer"] h5,
            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3,
            [data-testid="stSidebar"] label,
            [data-testid="stWidgetLabel"] label,
            [data-testid="stWidgetLabel"] p,
            [data-testid="stCheckbox"] label,
            [data-testid="stCheckbox"] p,
            [data-testid="stRadio"] label,
            [data-testid="stRadio"] p,
            [data-testid="stExpander"] summary p {
                color: #e2e8f0 !important;
            }
            [data-testid="stCaptionContainer"],
            [data-testid="stCaptionContainer"] p {
                color: #94a3b8 !important;
            }
            .stTabs [data-baseweb="tab"] {
                color: #94a3b8 !important;
                font-weight: 600;
                padding: 10px 16px;
            }
            .stTabs [aria-selected="true"] {
                color: #38bdf8 !important;
            }
            .kpi-card {
                background: rgba(30, 41, 59, 0.68);
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-radius: 14px;
                padding: 18px 20px;
                margin-bottom: 12px;
                transition: border-color 0.2s ease, transform 0.2s ease;
            }
            .kpi-card:hover {
                border-color: rgba(56, 189, 248, 0.5);
                transform: translateY(-2px);
            }
            .kpi-label {
                font-size: 0.76rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #94a3b8;
                margin-bottom: 6px;
            }
            .kpi-value {
                font-size: 1.75rem;
                font-weight: 700;
                color: #f8fafc;
                line-height: 1.15;
            }
            .kpi-sub {
                font-size: 0.82rem;
                color: #cbd5e1;
                margin-top: 6px;
            }
            .meta-card {
                background: rgba(30, 41, 59, 0.60);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-left: 4px solid #38bdf8;
                border-radius: 12px;
                padding: 16px 18px;
                margin-bottom: 8px;
            }
            .meta-card.done {
                border-left-color: #10b981;
                opacity: 0.92;
            }
            .badge-meta {
                display: inline-block;
                padding: 2px 10px;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 600;
                background: rgba(56, 189, 248, 0.14);
                color: #7dd3fc;
                border: 1px solid rgba(56, 189, 248, 0.35);
                margin-bottom: 6px;
            }
            .badge-done {
                background: rgba(16, 185, 129, 0.14);
                color: #6ee7b7;
                border: 1px solid rgba(16, 185, 129, 0.35);
            }
            .checklist-title {
                color: #f1f5f9;
                font-size: 0.95rem;
                line-height: 1.45;
                padding-top: 2px;
            }
            .checklist-title.done {
                color: #94a3b8;
                text-decoration: line-through;
            }
            .checklist-meta {
                color: #6ee7b7;
                font-size: 0.78rem;
                margin-top: 2px;
            }
            .checklist-link {
                color: #38bdf8 !important;
                font-size: 0.84rem;
                text-decoration: none;
            }
            .prog-label {
                color: #e2e8f0;
                font-weight: 700;
                font-size: 0.92rem;
                padding-top: 2px;
                text-align: right;
            }
            </style>
            """
        ).strip(),
        unsafe_allow_html=True,
    )


def esc(val) -> str:
    return html.escape(str(val or ""), quote=True)


def url_segura(url: str) -> str:
    u = str(url or "").strip()
    if u.lower().startswith(("https://", "http://")):
        return html.escape(u, quote=True)
    return ""


def render_card(label: str, valor: str, sub: str = ""):
    sub_html = f'<div class="kpi-sub">{esc(sub)}</div>' if sub else ""
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{esc(label)}</div>'
        f'<div class="kpi-value">{esc(valor)}</div>'
        f"{sub_html}"
        f"</div>",
        unsafe_allow_html=True,
    )

# 
# ==============================================================================
# 2. UTILITÁRIOS DE DADOS E CONEXÃO SEGURA
# ==============================================================================
def limpar_cpf(val) -> str:
    s = str(val or "").strip()
    if s.endswith(".0"):
        s = s[:-2]
    digitos = re.sub(r"\D", "", s)
    return digitos.zfill(11) if digitos else ""


def limpar_id(val) -> str:
    s = str(val or "").strip()
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return s


def norm_str_series(serie: pd.Series) -> pd.Series:
    return serie.fillna("").astype(str).str.strip()


def col_series(df: pd.DataFrame, nome_col: str, default: str = "") -> pd.Series:
    if nome_col in df.columns:
        return norm_str_series(df[nome_col])
    return pd.Series([default] * len(df), index=df.index, dtype="object")


def clamp_int(val: int, minimo: int, maximo: int) -> int:
    return max(minimo, min(maximo, int(val)))


def para_bool(val) -> bool:
    return str(val or "").strip().upper() in {
        "TRUE",
        "VERDADEIRO",
        "SIM",
        "1",
        "S",
        "YES",
    }


def esta_concluido(val) -> bool:
    return str(val or "").strip().lower() in {
        "concluido",
        "concluído",
        "concluida",
        "concluída",
        "true",
        "1",
        "sim",
    }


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


def parse_datas_series(serie: pd.Series) -> pd.Series:
    """Converte série de datas aceitando ISO (YYYY-MM-DD[ HH:MM:SS]) e BR (DD/MM/YYYY)."""
    s = norm_str_series(serie)
    dt = pd.to_datetime(s, errors="coerce", format="ISO8601")
    faltando = dt.isna() & (s != "")
    if faltando.any():
        dt.loc[faltando] = pd.to_datetime(
            s.loc[faltando], errors="coerce", dayfirst=True
        )
    return dt.dt.normalize()


def fmt_horas(minutos: float) -> str:
    minutos_int = int(round(max(0.0, float(minutos))))
    h, m = divmod(minutos_int, 60)
    if h == 0:
        return f"{m} min"
    if m == 0:
        return f"{h}h"
    return f"{h}h {m:02d}min"


def segunda_da_semana(d: date | None = None) -> str:
    ref = d or date.today()
    return (ref - timedelta(days=ref.weekday())).isoformat()


def novo_id(prefixo: str) -> str:
    return f"{prefixo}_{uuid.uuid4().hex[:8]}"


def validar_secrets_basicos() -> list[str]:
    return [c for c in ("SHEET_ID", "gcp_service_account") if c not in st.secrets]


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
    if not cabecalhos:
        raise ValueError(f"Aba '{nome_aba}' sem cabeçalho na linha 1.")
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
    alvo = limpar_cpf(valor_chave) if is_cpf else limpar_id(valor_chave)
    nova_linha = [registro.get(col, "") for col in cabecalhos]

    for num_linha, row in enumerate(valores[1:], start=2):
        atual = row[idx_chave] if idx_chave < len(row) else ""
        atual_norm = limpar_cpf(atual) if is_cpf else limpar_id(atual)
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
    if not valores:
        raise ValueError("Aba 'progresso_checklist' sem cabeçalho na linha 1.")
    cabecalhos = [str(c).strip() for c in valores[0]]
    fim_col = col_para_letra(len(cabecalhos))
    hoje = date.today().isoformat()
    tipo_norm = tipo_item.strip().lower()
    cpf_norm = limpar_cpf(id_usuario)

    mapa_linhas = {}
    for num_linha, row in enumerate(valores[1:], start=2):
        row_dict = {
            cabecalhos[i]: (row[i] if i < len(row) else "")
            for i in range(len(cabecalhos))
        }
        if (
            limpar_cpf(row_dict.get("id_usuario", "")) == cpf_norm
            and str(row_dict.get("tipo_item", "")).strip().lower() == tipo_norm
        ):
            item_k = limpar_id(row_dict.get("id_item", ""))
            if item_k:
                mapa_linhas[item_k] = (num_linha, row_dict)

    updates = []
    novos = []

    for alt in alteracoes:
        id_item = limpar_id(alt["id_item"])
        concluido = bool(alt["concluido"])
        if not id_item:
            continue

        if id_item in mapa_linhas:
            num_linha, reg = mapa_linhas[id_item]
            ja_estava_ok = esta_concluido(reg.get("status", ""))
            qtd_atual = para_int(reg.get("qtd_conclusoes", 0), 0)
            novo_status = "concluido" if concluido else "pendente"

            if concluido and not ja_estava_ok:
                reg["qtd_conclusoes"] = qtd_atual + 1
                if not str(reg.get("data_primeira_conclusao", "")).strip():
                    reg["data_primeira_conclusao"] = hoje
                reg["data_ultima_conclusao"] = hoje
            elif concluido and tipo_norm == "lei_seca" and alt.get("nova_leitura"):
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
                "id_usuario": cpf_norm,
                "tipo_item": tipo_norm,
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
            fn = limpar_id if col in ("id_assunto", "id_concurso") else (lambda v: str(v or "").strip())
            df[col] = df[col].apply(fn)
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
    _, col_centro, _ = st.columns([1, 1.25, 1])
    with col_centro:
        st.markdown(
            '<div class="kpi-card" style="text-align:center; margin-top:44px;">'
            '<div class="kpi-label">Planejamento Inteligente</div>'
            '<div style="font-size:2.1rem; font-weight:800; color:#f8fafc;">🎯 QG de Estudos</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        with st.form("form_login"):
            fundo_login("familia.jpeg")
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
                if col_id not in df_u.columns or col_senha not in df_u.columns:
                    st.error("Colunas de identificação/senha não encontradas na aba 'usuarios'.")
                    return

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
                    "id_concurso": limpar_id(row.get("id_concurso", "")),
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
    st.caption(
        f"Semana iniciada em **{semana_atual}** · "
        "Todo registro de tempo de estudo acontece aqui nas metas."
    )

    df_disc = ler_disciplinas_norm()
    lista_mat = (
        sorted(
            df_disc[df_disc["id_concurso"] == user["id_concurso"]]["disciplina"]
            .replace("", pd.NA)
            .dropna()
            .unique()
            .tolist()
        )
        if not df_disc.empty and "disciplina" in df_disc.columns and "id_concurso" in df_disc.columns
        else []
    )
    opcoes_mat = lista_mat if lista_mat else ["Geral"]

    # Carrega cadernos do concurso (id_usuario lá é curto: 1, 2..., por isso filtra por id_concurso)
    df_cadernos = ler_aba("caderno_questoes")
    mapa_cadernos: dict[str, dict] = {}
    cadernos_lista: list[tuple[str, str]] = []
    if not df_cadernos.empty and "id_caderno" in df_cadernos.columns:
        df_c_filt = df_cadernos.copy()
        if "id_concurso" in df_c_filt.columns:
            df_c_filt = df_c_filt[
                df_c_filt["id_concurso"].apply(limpar_id) == limpar_id(user["id_concurso"])
            ]
        for _, rc in df_c_filt.iterrows():
            cid = limpar_id(rc.get("id_caderno", ""))
            if not cid:
                continue
            disc_c = str(rc.get("disciplina", "")).strip()
            ass_c = str(rc.get("id_assunto", "")).strip()
            link_c = url_segura(str(rc.get("link_tec", "")).strip())
            mapa_cadernos[cid] = {
                "disciplina": disc_c,
                "assunto": ass_c,
                "link": link_c,
            }
            cadernos_lista.append((cid, f"{cid} — {disc_c} ({ass_c})" if ass_c else f"{cid} — {disc_c}"))
    cadernos_lista.sort(key=lambda x: x[0])

    # Carrega leis secas do concurso para exibir link clicável também em metas de lei seca
    df_leis = ler_aba("lei_seca")
    mapa_leis: dict[str, dict] = {}
    if not df_leis.empty and "id_lei" in df_leis.columns:
        df_l_filt = df_leis.copy()
        if "id_concurso" in df_l_filt.columns:
            df_l_filt = df_l_filt[
                df_l_filt["id_concurso"].apply(limpar_id) == limpar_id(user["id_concurso"])
            ]
        for _, rl in df_l_filt.iterrows():
            lid = limpar_id(rl.get("id_lei", ""))
            if lid:
                mapa_leis[lid] = {
                    "norma": str(rl.get("norma", "")).strip(),
                    "link": url_segura(str(rl.get("link_norma", "")).strip()),
                }

    # Prazo de revisão de erros vindo de config_metas (padrão: 14 dias)
    prazo_revisao_dias = 14
    df_cfg = ler_aba("config_metas")
    if not df_cfg.empty and "id_usuario" in df_cfg.columns:
        m_cfg = df_cfg[df_cfg["id_usuario"].apply(limpar_cpf) == user["id_usuario"]]
        if not m_cfg.empty and "prazo_revisao_erros_dias" in m_cfg.columns:
            prazo_revisao_dias = clamp_int(
                para_int(m_cfg.iloc[0].get("prazo_revisao_erros_dias", 14), 14),
                1,
                90,
            )

    # Criação manual de meta
    with st.expander("➕ Adicionar meta manual"):
        with st.form("form_nova_meta", clear_on_submit=True):
            c1, c2, c3 = st.columns([2, 1.3, 1])
            disc_m = c1.selectbox("Disciplina", opcoes_mat)
            tipo_m = c2.selectbox(
                "Tipo de tarefa",
                ["teoria", "lei_seca", "questoes", "revisao", "flashcards", "discursiva", "simulado"],
            )
            prev_m = c3.number_input("Previsto (min)", min_value=5, max_value=480, value=50, step=5)
            alvo_m = st.text_input(
                "ID alvo (opcional — ex.: C1-0151, DCON01 ou L1-0013)",
                placeholder="Deixe em branco ou informe o ID para habilitar o link direto",
            )
            titulo_m = st.text_input("Título da meta", placeholder="Ex.: Aula 01 — Princípios orçamentários")
            instr_m = st.text_input("Observação / foco (opcional)")
            criar_m = st.form_submit_button("Criar meta", type="primary", width="stretch")

        if criar_m:
            if not titulo_m.strip():
                st.warning("Informe um título para a meta.")
            else:
                try:
                    anexar_linhas(
                        "metas_semanais",
                        [
                            {
                                "id_meta": novo_id("META"),
                                "id_usuario": user["id_usuario"],
                                "semana_inicio": semana_atual,
                                "tipo_meta": tipo_m,
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_m,
                                "id_alvo": limpar_id(alvo_m),
                                "titulo_meta": titulo_m.strip(),
                                "instrucao_ia": instr_m.strip(),
                                "tempo_previsto_min": int(prev_m),
                                "status": "pendente",
                                "data_conclusao": "",
                            }
                        ],
                    )
                    st.success("Meta criada!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao criar meta: {exc}")

    df_metas = ler_aba("metas_semanais")
    if df_metas.empty or "id_usuario" not in df_metas.columns:
        st.info("Nenhuma meta cadastrada ainda. Use **Adicionar meta manual** acima para começar.")
        return

    df_metas["_u"] = df_metas["id_usuario"].apply(limpar_cpf)
    minhas = df_metas[df_metas["_u"] == user["id_usuario"]].copy()
    if minhas.empty:
        st.info("Você ainda não tem metas registradas. Crie a primeira acima!")
        return

    filtro_metas = st.radio(
        "Mostrar",
        ["Pendentes", "Todas", "Concluídas"],
        horizontal=True,
        label_visibility="collapsed",
        key="radio_filtro_metas",
    )

    minhas["_done"] = col_series(minhas, "status").apply(esta_concluido)
    if filtro_metas == "Pendentes":
        minhas = minhas[~minhas["_done"]]
    elif filtro_metas == "Concluídas":
        minhas = minhas[minhas["_done"]]

    if minhas.empty:
        st.info(f"Nenhuma meta em **{filtro_metas.lower()}** no momento.")
        return

    df_tempo = ler_aba("evolucao_tempo")
    tempo_por_meta: dict[str, int] = {}
    if not df_tempo.empty and "id_usuario" in df_tempo.columns and "id_meta" in df_tempo.columns:
        df_t_u = df_tempo[df_tempo["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_t_u.empty:
            df_t_u["_m"] = df_t_u["id_meta"].apply(limpar_id)
            df_t_u["_min"] = col_series(df_t_u, "tempo_min").apply(lambda v: para_int(v, 0))
            tempo_por_meta = df_t_u[df_t_u["_m"] != ""].groupby("_m")["_min"].sum().to_dict()

    # Histórico de questões do usuário (resumo por meta + pendentes de revisão por caderno)
    df_questoes = ler_aba("evolucao_questoes")
    q_por_meta: dict[str, tuple[int, int]] = {}
    pend_revisao_por_caderno: dict[str, list[dict]] = {}
    if not df_questoes.empty and "id_usuario" in df_questoes.columns:
        df_q_u = df_questoes[df_questoes["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_q_u.empty:
            df_q_u["_m"] = col_series(df_q_u, "id_meta").apply(limpar_id)
            df_q_u["_ac"] = col_series(df_q_u, "acertos").apply(lambda v: para_int(v, 0))
            df_q_u["_tot"] = col_series(df_q_u, "total_questoes").apply(lambda v: para_int(v, 0))
            g_q = df_q_u[df_q_u["_m"] != ""].groupby("_m")[["_ac", "_tot"]].sum()
            q_por_meta = {k: (int(r["_ac"]), int(r["_tot"])) for k, r in g_q.iterrows()}

            for _, rq in df_q_u.iterrows():
                cad_k = limpar_id(rq.get("id_caderno", ""))
                rev_ok = para_bool(rq.get("revisao_feita", ""))
                id_ex = limpar_id(rq.get("id_exec_questoes", ""))
                if cad_k and id_ex and not rev_ok and str(rq.get("tipo_resolucao", "")).strip().lower() == "nova":
                    pend_revisao_por_caderno.setdefault(cad_k, []).append(
                        {col: str(rq.get(col, "")).strip() for col in df_questoes.columns}
                    )

    for idx_linha, (_, row) in enumerate(minhas.iterrows()):
        id_meta_raw = limpar_id(row.get("id_meta", ""))
        key_suf = id_meta_raw if id_meta_raw else f"row_{idx_linha}"
        ja_done = bool(row["_done"])
        tipo_meta = str(row.get("tipo_meta", "estudo")).strip() or "estudo"
        tipo_low = tipo_meta.lower()
        eh_questoes = tipo_low == "questoes"
        disc_meta = str(row.get("disciplina", "")).strip()
        id_alvo = limpar_id(row.get("id_alvo", ""))
        titulo_meta = str(row.get("titulo_meta", "")).strip()
        instr_meta = str(row.get("instrucao_ia", "")).strip()
        prev_min = clamp_int(para_int(row.get("tempo_previsto_min", 50), 50), 1, 720)
        feito_min = int(tempo_por_meta.get(id_meta_raw, 0)) if id_meta_raw else 0
        dt_conc = str(row.get("data_conclusao", "")).strip()

        # Resolve link clicável (caderno_questoes -> lei_seca -> URL na instrução)
        href_meta = ""
        rotulo_link = "Abrir link ↗"
        if tipo_low in ("questoes", "discursiva") and id_alvo in mapa_cadernos and mapa_cadernos[id_alvo]["link"]:
            href_meta = mapa_cadernos[id_alvo]["link"]
            rotulo_link = "🔗 Abrir caderno no TEC ↗"
        elif tipo_low == "lei_seca" and id_alvo in mapa_leis and mapa_leis[id_alvo]["link"]:
            href_meta = mapa_leis[id_alvo]["link"]
            rotulo_link = "⚖️ Abrir norma ↗"
        elif id_alvo in mapa_cadernos and mapa_cadernos[id_alvo]["link"]:
            href_meta = mapa_cadernos[id_alvo]["link"]
            rotulo_link = "🔗 Abrir caderno no TEC ↗"
        else:
            m_url = re.search(r"https?://[^\s\)\],;]+", instr_meta)
            if m_url:
                href_meta = url_segura(m_url.group(0))

        link_html = (
            f'<div style="margin-top:6px;">'
            f'<a class="checklist-link" href="{href_meta}" target="_blank" rel="noopener noreferrer">{esc(rotulo_link)}</a>'
            f'</div>'
            if href_meta
            else ""
        )

        info_q = ""
        if id_meta_raw and id_meta_raw in q_por_meta:
            ac_m, tot_m = q_por_meta[id_meta_raw]
            if tot_m > 0:
                info_q = f" · Questões: {ac_m}/{tot_m} ({ac_m / tot_m * 100:.1f}%)"

        badge_cls = "badge-meta badge-done" if ja_done else "badge-meta"
        card_cls = "meta-card done" if ja_done else "meta-card"
        status_txt = "CONCLUÍDA" if ja_done else "PENDENTE"
        sub_instr = f'<div class="kpi-sub">{esc(instr_meta)}</div>' if instr_meta else ""
        info_conc = f" · Concluída em {esc(dt_conc)}" if ja_done and dt_conc else ""

        st.markdown(
            f'<div class="{card_cls}">'
            f'<span class="{badge_cls}">{esc(tipo_meta.upper())} · {status_txt}</span>'
            f'<div style="font-size:1.08rem; font-weight:700; color:#f8fafc;">'
            f"{esc(disc_meta)} — {esc(titulo_meta)}"
            f"</div>"
            f"{sub_instr}"
            f"{link_html}"
            f'<div class="kpi-sub">⏱ Previsto: {fmt_horas(prev_min)} · Registrado: {fmt_horas(feito_min)}{info_q}{info_conc}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if eh_questoes:
            label_exp = "📝 Registrar questões e tempo nesta meta" if not ja_done else "➕ Registrar nova bateria / revisão"
        else:
            label_exp = "⏱ Registrar tempo nesta meta" if not ja_done else "➕ Registrar tempo adicional"

        with st.expander(label_exp):
            with st.form(key=f"form_reg_meta_{key_suf}", clear_on_submit=True):
                c1, c2, c3 = st.columns([1.2, 1, 1.4])
                dt_exec = c1.date_input("Data", value=date.today(), key=f"dt_{key_suf}")
                mins_exec = c2.number_input(
                    "Tempo estudado (min)",
                    min_value=1,
                    max_value=720,
                    value=prev_min,
                    step=5,
                    key=f"min_{key_suf}",
                )
                concluir_chk = c3.checkbox(
                    "Marcar meta como concluída",
                    value=not ja_done,
                    key=f"chk_meta_{key_suf}",
                )

                caderno_escolhido = id_alvo
                tipo_res = "nova"
                acertos_q = 0
                total_q = 0
                id_origem_esc = ""
                obs_erros_q = ""

                if eh_questoes:
                    st.markdown("**Desempenho no caderno (salvo em `evolucao_questoes`)**")
                    if not id_alvo and cadernos_lista:
                        op_ids = [""] + [x[0] for x in cadernos_lista]
                        labels_cad = {x[0]: x[1] for x in cadernos_lista}
                        caderno_escolhido = st.selectbox(
                            "Caderno resolvido",
                            op_ids,
                            format_func=lambda k: "Selecione um caderno..." if not k else labels_cad.get(k, k),
                            key=f"cad_{key_suf}",
                        )
                    elif id_alvo:
                        st.caption(f"Caderno vinculado: **{id_alvo}**")

                    q1, q2, q3 = st.columns([1.2, 1, 1])
                    tipo_res = q1.selectbox(
                        "Tipo de resolução",
                        ["nova", "revisao_erros"],
                        format_func=lambda v: "Resolução nova" if v == "nova" else "Revisão de erros",
                        key=f"tipores_{key_suf}",
                    )
                    acertos_q = q2.number_input("Acertos", min_value=0, max_value=500, value=0, step=1, key=f"ac_{key_suf}")
                    total_q = q3.number_input("Total de questões", min_value=1, max_value=500, value=20, step=1, key=f"tot_{key_suf}")

                    pends_orig = pend_revisao_por_caderno.get(limpar_id(caderno_escolhido), [])
                    if pends_orig:
                        op_orig = [""] + [p["id_exec_questoes"] for p in pends_orig]
                        lbl_orig = {
                            p["id_exec_questoes"]: f"{p['id_exec_questoes']} ({p.get('data_execucao', '')} · {p.get('acertos', '0')}/{p.get('total_questoes', '0')})"
                            for p in pends_orig
                        }
                        id_origem_esc = st.selectbox(
                            "Bateria original (preencha se for revisão de erros)",
                            op_orig,
                            format_func=lambda k: "Nenhuma" if not k else lbl_orig.get(k, k),
                            key=f"orig_{key_suf}",
                        )

                    obs_erros_q = st.text_input(
                        "Observações / assuntos que errou (opcional)",
                        key=f"obs_{key_suf}",
                    )

                texto_btn = "💾 Salvar questões e tempo" if eh_questoes else "💾 Salvar tempo"
                salvar_exec = st.form_submit_button(texto_btn, type="primary", width="stretch")

            if salvar_exec:
                if not id_meta_raw:
                    st.warning("Esta linha está sem `id_meta` na planilha. Preencha um ID único para vincular o registro.")
                elif eh_questoes and not limpar_id(caderno_escolhido):
                    st.warning("Selecione o caderno resolvido antes de salvar.")
                elif eh_questoes and int(acertos_q) > int(total_q):
                    st.warning("O número de acertos não pode ser maior que o total de questões.")
                else:
                    try:
                        id_ref = ""
                        id_assunto_tempo = id_alvo

                        if eh_questoes:
                            id_exec_q = novo_id("QST")
                            id_cad_limpo = limpar_id(caderno_escolhido)
                            id_ref = id_exec_q
                            id_assunto_tempo = id_cad_limpo

                            teve_erro = int(acertos_q) < int(total_q)
                            dt_limite_rev = (
                                (dt_exec + timedelta(days=prazo_revisao_dias)).isoformat()
                                if tipo_res == "nova" and teve_erro
                                else ""
                            )
                            rev_feita_nova = "FALSE" if (tipo_res == "nova" and teve_erro) else "TRUE"

                            anexar_linhas(
                                "evolucao_questoes",
                                [
                                    {
                                        "id_exec_questoes": id_exec_q,
                                        "data_execucao": dt_exec.isoformat(),
                                        "id_usuario": user["id_usuario"],
                                        "id_caderno": id_cad_limpo,
                                        "id_meta": id_meta_raw,
                                        "tipo_resolucao": tipo_res,
                                        "id_exec_origem": limpar_id(id_origem_esc) if tipo_res == "revisao_erros" else "",
                                        "acertos": int(acertos_q),
                                        "total_questoes": int(total_q),
                                        "tempo_min": int(mins_exec),
                                        "data_limite_revisao": dt_limite_rev,
                                        "revisao_feita": rev_feita_nova,
                                        "obs_erros": obs_erros_q.strip(),
                                    }
                                ],
                            )

                            # Se marcou revisão de erros com bateria original, dá baixa na pendência de origem
                            if tipo_res == "revisao_erros" and limpar_id(id_origem_esc):
                                orig_alvo = next(
                                    (p for p in pend_revisao_por_caderno.get(id_cad_limpo, []) if p["id_exec_questoes"] == limpar_id(id_origem_esc)),
                                    None,
                                )
                                if orig_alvo:
                                    orig_alvo["revisao_feita"] = "TRUE"
                                    upsert_por_chave("evolucao_questoes", "id_exec_questoes", orig_alvo["id_exec_questoes"], orig_alvo)

                        anexar_linhas(
                            "evolucao_tempo",
                            [
                                {
                                    "id_tempo": novo_id("TMP"),
                                    "data_execucao": dt_exec.isoformat(),
                                    "id_usuario": user["id_usuario"],
                                    "id_concurso": user["id_concurso"],
                                    "disciplina": disc_meta,
                                    "id_assunto": id_assunto_tempo,
                                    "tipo_atividade": tipo_meta,
                                    "tempo_min": int(mins_exec),
                                    "id_meta": id_meta_raw,
                                    "id_referencia": id_ref,
                                }
                            ],
                        )

                        if concluir_chk:
                            reg_meta = {
                                "id_meta": id_meta_raw,
                                "id_usuario": user["id_usuario"],
                                "semana_inicio": str(row.get("semana_inicio", semana_atual)).strip(),
                                "tipo_meta": tipo_meta,
                                "id_concurso": limpar_id(row.get("id_concurso", user["id_concurso"])),
                                "disciplina": disc_meta,
                                "id_alvo": id_alvo if id_alvo else id_assunto_tempo,
                                "titulo_meta": titulo_meta,
                                "instrucao_ia": instr_meta,
                                "tempo_previsto_min": int(prev_min),
                                "status": "concluida",
                                "data_conclusao": dt_exec.isoformat(),
                            }
                            upsert_por_chave("metas_semanais", "id_meta", id_meta_raw, reg_meta)

                        if eh_questoes:
                            pct_exec = (int(acertos_q) / int(total_q) * 100.0) if int(total_q) else 0.0
                            st.success(f"{int(acertos_q)}/{int(total_q)} ({pct_exec:.1f}%) e {int(mins_exec)} min registrados em {disc_meta}!")
                        else:
                            st.success(f"{int(mins_exec)} min registrados em {disc_meta}!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao registrar na meta: {exc}")


def _render_lista_checklist(
    itens: list[dict],
    prog_map: dict,
    user_id: str,
    tipo_item: str,
    chave_form: str,
):
    """Lista limpa de checkboxes em lote, sem expor IDs técnicos."""
    vistos = set()
    itens_unicos = []
    for it in itens:
        if it["id"] and it["id"] not in vistos:
            vistos.add(it["id"])
            itens_unicos.append(it)

    if not itens_unicos:
        st.info("Nenhum item disponível para esta disciplina.")
        return

    total = len(itens_unicos)
    feitos = sum(1 for it in itens_unicos if prog_map.get((tipo_item, it["id"]), {}).get("concluido", False))
    pct = (feitos / total) if total else 0.0

    cp1, cp2 = st.columns([4.2, 1])
    cp1.progress(pct)
    cp2.markdown(
        f'<div class="prog-label">{feitos}/{total} ({pct * 100:.0f}%)</div>',
        unsafe_allow_html=True,
    )

    altura_box = min(480, max(160, total * 62 + 24))
    with st.form(key=chave_form, border=False):
        novos_estados = {}
        with st.container(height=altura_box, border=True):
            for it in itens_unicos:
                item_id = it["id"]
                info = prog_map.get((tipo_item, item_id), {})
                marcado_atual = bool(info.get("concluido", False))
                ultima = info.get("ultima", "")

                c_chk, c_txt = st.columns([0.07, 0.93])
                with c_chk:
                    novo_val = st.checkbox(
                        "Concluído",
                        value=marcado_atual,
                        key=f"chk_{user_id}_{tipo_item}_{item_id}",
                        label_visibility="collapsed",
                    )
                with c_txt:
                    cls_t = "checklist-title done" if marcado_atual else "checklist-title"
                    href = url_segura(it.get("link", ""))
                    link_html = (
                        f' &nbsp;·&nbsp; <a class="checklist-link" href="{href}" target="_blank" rel="noopener noreferrer">Abrir norma ↗</a>'
                        if href
                        else ""
                    )
                    meta_html = (
                        f'<div class="checklist-meta">✓ Concluído em {esc(ultima)}</div>'
                        if marcado_atual and ultima
                        else ""
                    )
                    st.markdown(
                        f'<div class="{cls_t}">{esc(it["titulo"])}{link_html}</div>{meta_html}',
                        unsafe_allow_html=True,
                    )
                novos_estados[item_id] = (marcado_atual, novo_val)

        if st.form_submit_button("💾 Salvar alterações", type="primary", width="stretch"):
            alteracoes = [
                {"id_item": item_id, "concluido": bool(novo)}
                for item_id, (antigo, novo) in novos_estados.items()
                if bool(antigo) != bool(novo)
            ]
            if not alteracoes:
                st.info("Nenhuma alteração para salvar.")
            else:
                try:
                    with st.spinner(f"Salvando {len(alteracoes)} item(ns) em lote..."):
                        salvar_progresso_lote(user_id, tipo_item, alteracoes)
                    st.success(f"{len(alteracoes)} item(ns) atualizado(s)!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao salvar checklist: {exc}")


def aba_teoria_lei(user: dict):
    st.subheader("Checklist de Estudo")
    st.caption("Marque apenas o que você já concluiu e salve em lote. O tempo é registrado na aba **Metas**.")

    df_disc = ler_disciplinas_norm()
    df_prog = ler_aba("progresso_checklist")

    prog_map = {}
    if not df_prog.empty and "id_usuario" in df_prog.columns:
        df_prog["_u"] = df_prog["id_usuario"].apply(limpar_cpf)
        meu_prog = df_prog[df_prog["_u"] == user["id_usuario"]]
        for _, r in meu_prog.iterrows():
            chave = (
                str(r.get("tipo_item", "")).strip().lower(),
                limpar_id(r.get("id_item", "")),
            )
            prog_map[chave] = {
                "concluido": esta_concluido(r.get("status", "")),
                "qtd": para_int(r.get("qtd_conclusoes", 0), 0),
                "ultima": str(r.get("data_ultima_conclusao", "")).strip(),
            }

    sub_teoria, sub_lei = st.tabs(["📘 Aulas (Teoria)", "⚖️ Lei Seca"])

    with sub_teoria:
        minhas_disc = (
            df_disc[df_disc["id_concurso"] == user["id_concurso"]].copy()
            if not df_disc.empty and "id_concurso" in df_disc.columns
            else pd.DataFrame()
        )
        if minhas_disc.empty:
            st.warning("Nenhuma aula encontrada para o seu concurso na aba 'disciplinas'.")
        else:
            lista_mat = sorted(
                minhas_disc["disciplina"].replace("", pd.NA).dropna().unique().tolist()
            )
            mat_sel = st.selectbox("Disciplina", lista_mat, key="sel_mat_teoria")
            df_mat = minhas_disc[minhas_disc["disciplina"] == mat_sel]
            itens = [
                {
                    "id": limpar_id(r.get("id_assunto", "")),
                    "titulo": str(r.get("assunto_titulo", "")).strip(),
                    "link": "",
                }
                for _, r in df_mat.iterrows()
                if limpar_id(r.get("id_assunto", ""))
            ]
            _render_lista_checklist(
                itens=itens,
                prog_map=prog_map,
                user_id=user["id_usuario"],
                tipo_item="teoria",
                chave_form=f"form_teoria_{mat_sel}",
            )

    with sub_lei:
        df_lei = ler_aba("lei_seca")
        if df_lei.empty or "id_concurso" not in df_lei.columns:
            st.info(
                "A aba 'lei_seca' ainda está vazia. Assim que você cadastrar as normas lá, "
                "o checklist aparecerá aqui."
            )
        else:
            df_lei["_c"] = df_lei["id_concurso"].apply(limpar_id)
            minhas_leis = df_lei[df_lei["_c"] == user["id_concurso"]].copy()
            if minhas_leis.empty:
                st.info("Nenhuma lei seca cadastrada para o seu concurso ainda.")
            else:
                disc_col = col_series(minhas_leis, "disciplina").replace("", "Geral")
                minhas_leis["_disc"] = disc_col
                lista_mat_lei = sorted(disc_col.unique().tolist())
                mat_lei_sel = st.selectbox("Disciplina", lista_mat_lei, key="sel_mat_lei")
                df_l_filt = minhas_leis[minhas_leis["_disc"] == mat_lei_sel]
                itens_lei = [
                    {
                        "id": limpar_id(r.get("id_lei", "")),
                        "titulo": f"{str(r.get('norma', '')).strip()} — {str(r.get('escopo_artigos', '')).strip()}".strip(" —"),
                        "link": str(r.get("link_norma", "")).strip(),
                    }
                    for _, r in df_l_filt.iterrows()
                    if limpar_id(r.get("id_lei", ""))
                ]
                _render_lista_checklist(
                    itens=itens_lei,
                    prog_map=prog_map,
                    user_id=user["id_usuario"],
                    tipo_item="lei_seca",
                    chave_form=f"form_lei_{mat_lei_sel}",
                )


def _layout_grafico(fig: go.Figure, altura: int = 320, titulo_y: str = "") -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=12, r=24, t=22, b=18),
        paper_bgcolor="rgba(15, 23, 42, 0.35)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font=dict(color="#e2e8f0", size=12),
        xaxis=dict(gridcolor="rgba(148, 163, 184, 0.12)", zeroline=False),
        yaxis=dict(
            title=titulo_y or None,
            gridcolor="rgba(148, 163, 184, 0.12)",
            zeroline=False,
        ),
        hoverlabel=dict(bgcolor="#0f172a", bordercolor="#334155", font=dict(color="#f8fafc")),
        showlegend=False,
    )
    return fig


def aba_desempenho(user: dict):
    st.subheader("Desempenho de Estudos")

    periodo = st.radio(
        "Período",
        options=["7 dias", "30 dias", "90 dias", "Tudo"],
        index=1,
        horizontal=True,
        label_visibility="collapsed",
        key="radio_periodo_dash",
    )

    hoje = pd.Timestamp(date.today())
    mapa_dias = {"7 dias": 7, "30 dias": 30, "90 dias": 90}
    dt_corte = hoje - timedelta(days=mapa_dias[periodo] - 1) if periodo in mapa_dias else None

    df_disc = ler_disciplinas_norm()
    df_prog = ler_aba("progresso_checklist")
    df_tempo = ler_aba("evolucao_tempo")
    df_questoes = ler_aba("evolucao_questoes")
    df_cadernos = ler_aba("caderno_questoes")

    minhas_disc = (
        df_disc[df_disc["id_concurso"] == user["id_concurso"]].copy()
        if not df_disc.empty and "id_concurso" in df_disc.columns
        else pd.DataFrame()
    )
    lista_disciplinas = (
        sorted(minhas_disc["disciplina"].replace("", pd.NA).dropna().unique().tolist())
        if not minhas_disc.empty and "disciplina" in minhas_disc.columns
        else []
    )
    total_aulas = len(minhas_disc)

    # Teoria concluída
    concluidos_ids = set()
    if not df_prog.empty and "id_usuario" in df_prog.columns:
        ok = df_prog[
            (df_prog["id_usuario"].apply(limpar_cpf) == user["id_usuario"])
            & (col_series(df_prog, "tipo_item").str.lower() == "teoria")
            & (col_series(df_prog, "status").apply(esta_concluido))
        ]
        concluidos_ids = set(col_series(ok, "id_item").apply(limpar_id))

    aulas_ok = int(minhas_disc["id_assunto"].isin(concluidos_ids).sum()) if total_aulas else 0
    pct_teoria = (aulas_ok / total_aulas * 100.0) if total_aulas else 0.0

    # Tempo estudado (filtrado por usuário e período)
    df_t = pd.DataFrame()
    if not df_tempo.empty and "id_usuario" in df_tempo.columns:
        df_t = df_tempo[df_tempo["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_t.empty:
            df_t["data_dt"] = parse_datas_series(col_series(df_t, "data_execucao"))
            df_t["tempo_min_num"] = pd.to_numeric(
                col_series(df_t, "tempo_min").str.replace(",", ".", regex=False),
                errors="coerce",
            ).fillna(0.0)
            df_t["disciplina_limpa"] = col_series(df_t, "disciplina").replace("", "Sem disciplina")
            df_t["tipo_limpo"] = col_series(df_t, "tipo_atividade").replace("", "Outro")
            if dt_corte is not None:
                df_t = df_t[df_t["data_dt"] >= dt_corte]

    tempo_total_min = float(df_t["tempo_min_num"].sum()) if not df_t.empty else 0.0

    # Questões (cruzando evolucao_questoes com caderno_questoes pelo id_caderno)
    df_q = pd.DataFrame()
    acerto_geral = None
    total_questoes_periodo = 0
    if not df_questoes.empty and "id_usuario" in df_questoes.columns:
        df_q = df_questoes[df_questoes["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_q.empty:
            df_q["data_dt"] = parse_datas_series(col_series(df_q, "data_execucao"))
            df_q["acertos_num"] = pd.to_numeric(col_series(df_q, "acertos"), errors="coerce").fillna(0.0)
            df_q["total_num"] = pd.to_numeric(col_series(df_q, "total_questoes"), errors="coerce").fillna(0.0)
            df_q["id_caderno_str"] = col_series(df_q, "id_caderno").apply(limpar_id)
            if dt_corte is not None:
                df_q = df_q[df_q["data_dt"] >= dt_corte]

            if not df_q.empty:
                total_questoes_periodo = int(df_q["total_num"].sum())
                if total_questoes_periodo > 0:
                    acerto_geral = df_q["acertos_num"].sum() / total_questoes_periodo * 100.0

                if (
                    not df_cadernos.empty
                    and "id_caderno" in df_cadernos.columns
                    and "disciplina" in df_cadernos.columns
                ):
                    df_cad_map = df_cadernos[["id_caderno", "disciplina"]].copy()
                    df_cad_map["id_caderno_str"] = df_cad_map["id_caderno"].apply(limpar_id)
                    df_cad_map["disciplina_limpa"] = col_series(df_cad_map, "disciplina").replace(
                        "", "Sem disciplina"
                    )
                    df_q = df_q.merge(
                        df_cad_map[["id_caderno_str", "disciplina_limpa"]].drop_duplicates("id_caderno_str"),
                        on="id_caderno_str",
                        how="left",
                    )
                    df_q["disciplina_limpa"] = df_q["disciplina_limpa"].fillna("Sem disciplina")
                else:
                    df_q["disciplina_limpa"] = "Sem disciplina"

    # --- KPIs ---
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_card("Teoria concluída", f"{pct_teoria:.1f}%", f"{aulas_ok} de {total_aulas} aulas")
    with k2:
        render_card(
            f"Tempo acumulado ({periodo})",
            fmt_horas(tempo_total_min),
            f"{int(round(tempo_total_min))} min registrados",
        )
    with k3:
        render_card("Disciplinas", str(len(lista_disciplinas)), "No seu concurso")
    with k4:
        render_card(
            "Acerto geral",
            f"{acerto_geral:.1f}%" if acerto_geral is not None else "—",
            f"{total_questoes_periodo} questões" if acerto_geral is not None else "Sem registros ainda",
        )

    st.divider()

    # --- GRÁFICO 1: EVOLUÇÃO DAS HORAS ESTUDADAS ---
    col_ev1, col_ev2 = st.columns([3, 1.3])
    col_ev1.markdown("#### Evolução das horas estudadas")
    modo_tempo = col_ev2.radio(
        "Agrupar evolução",
        ["Por dia", "Por semana"],
        horizontal=True,
        label_visibility="collapsed",
        key="radio_modo_tempo",
    )

    if df_t.empty or df_t["data_dt"].dropna().empty:
        st.info("Registre tempo pela aba **Metas** para acompanhar sua evolução diária e semanal.")
    else:
        df_t_valid = df_t.dropna(subset=["data_dt"]).copy()
        df_t_valid["horas"] = df_t_valid["tempo_min_num"] / 60.0

        if modo_tempo == "Por dia":
            inicio = dt_corte if dt_corte is not None else df_t_valid["data_dt"].min()
            fim = max(hoje, df_t_valid["data_dt"].max())
            grade = pd.DataFrame({"data_dt": pd.date_range(inicio, fim, freq="D")})
            agg = df_t_valid.groupby("data_dt", as_index=False)["horas"].sum()
            serie_plot = grade.merge(agg, on="data_dt", how="left").fillna({"horas": 0.0})
            x_vals = serie_plot["data_dt"]
            y_vals = serie_plot["horas"]
            hover_labels = serie_plot["data_dt"].dt.strftime("%d/%m/%Y")
        else:
            df_t_valid["semana"] = df_t_valid["data_dt"] - pd.to_timedelta(
                df_t_valid["data_dt"].dt.weekday, unit="D"
            )
            inicio_base = dt_corte if dt_corte is not None else df_t_valid["semana"].min()
            inicio_s = inicio_base - timedelta(days=inicio_base.weekday())
            fim_base = max(hoje, df_t_valid["semana"].max())
            fim_s = fim_base - timedelta(days=fim_base.weekday())
            grade = pd.DataFrame({"semana": pd.date_range(inicio_s, fim_s, freq="7D")})
            agg = df_t_valid.groupby("semana", as_index=False)["horas"].sum()
            serie_plot = grade.merge(agg, on="semana", how="left").fillna({"horas": 0.0})
            x_vals = serie_plot["semana"]
            y_vals = serie_plot["horas"]
            hover_labels = "Sem. " + serie_plot["semana"].dt.strftime("%d/%m/%Y")

        fig_evol = go.Figure(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="lines+markers",
                line=dict(color="#38bdf8", width=3, shape="spline"),
                marker=dict(size=6, color="#38bdf8"),
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.16)",
                customdata=hover_labels,
                hovertemplate="<b>%{customdata}</b><br>%{y:.2f} h estudadas<extra></extra>",
            )
        )
        _layout_grafico(fig_evol, altura=300, titulo_y="Horas")
        fig_evol.update_xaxes(tickformat="%d/%m")
        st.plotly_chart(fig_evol, width="stretch")

    st.divider()

    # --- GRÁFICO 2: % DE ACERTOS POR MATÉRIA ---
    st.markdown("#### Percentual de acertos por matéria")
    if df_q.empty or total_questoes_periodo == 0:
        st.info(
            "Quando você registrar baterias de questões na aba `evolucao_questoes` "
            "(vinculadas a `caderno_questoes`), o percentual de acertos por matéria aparecerá aqui."
        )
    else:
        df_acc = (
            df_q.groupby("disciplina_limpa", as_index=False)
            .agg(acertos=("acertos_num", "sum"), total=("total_num", "sum"))
        )
        df_acc = df_acc[df_acc["total"] > 0].copy()
        df_acc["pct"] = df_acc["acertos"] / df_acc["total"] * 100.0
        df_acc = df_acc.sort_values("pct", ascending=True)

        cores = [
            "#10b981" if v >= 80 else "#f59e0b" if v >= 60 else "#f43f5e"
            for v in df_acc["pct"]
        ]
        fig_acc = go.Figure(
            go.Bar(
                x=df_acc["pct"],
                y=df_acc["disciplina_limpa"],
                orientation="h",
                marker=dict(color=cores),
                text=[
                    f"{p:.1f}% ({int(a)}/{int(t)})"
                    for p, a, t in zip(df_acc["pct"], df_acc["acertos"], df_acc["total"])
                ],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>%{x:.1f}% de acerto<extra></extra>",
            )
        )
        fig_acc.add_vline(x=80, line_dash="dash", line_color="rgba(16, 185, 129, 0.65)")
        _layout_grafico(fig_acc, altura=max(260, 42 * len(df_acc) + 60))
        fig_acc.update_xaxes(range=[0, 122], ticksuffix="%")
        st.plotly_chart(fig_acc, width="stretch")

    st.divider()

    # --- GRÁFICO 3: MAIS ESTUDADAS × MENOS ESTUDADAS ---
    col_t1, col_t2 = st.columns([3, 1.3])
    col_t1.markdown("#### Mais estudadas × Menos estudadas")
    agrup = col_t2.selectbox(
        "Agrupar por",
        ["Disciplina", "Tipo de tarefa"],
        label_visibility="collapsed",
        key="sel_agrup_rank",
    )

    if agrup == "Disciplina":
        base_nomes = (
            pd.DataFrame({"nome": lista_disciplinas})
            if lista_disciplinas
            else pd.DataFrame(columns=["nome"])
        )
        if not df_t.empty:
            agg_t = (
                df_t.groupby("disciplina_limpa", as_index=False)
                .agg(minutos=("tempo_min_num", "sum"), sessoes=("tempo_min_num", "count"))
                .rename(columns={"disciplina_limpa": "nome"})
            )
            df_rank = base_nomes.merge(agg_t, on="nome", how="outer").fillna(
                {"minutos": 0.0, "sessoes": 0}
            )
        else:
            df_rank = base_nomes.assign(minutos=0.0, sessoes=0)
    else:
        if not df_t.empty:
            df_rank = (
                df_t.groupby("tipo_limpo", as_index=False)
                .agg(minutos=("tempo_min_num", "sum"), sessoes=("tempo_min_num", "count"))
                .rename(columns={"tipo_limpo": "nome"})
            )
        else:
            df_rank = pd.DataFrame(columns=["nome", "minutos", "sessoes"])

    if df_rank.empty:
        st.info("Ainda não há dados para comparar.")
    else:
        df_rank["horas"] = df_rank["minutos"] / 60.0
        col_mais, col_menos = st.columns(2)

        with col_mais:
            st.markdown("##### 🟢 Mais estudadas")
            top_mais = df_rank[df_rank["minutos"] > 0].sort_values("minutos", ascending=False).head(8)
            if top_mais.empty:
                st.info("Nenhum tempo registrado neste período.")
            else:
                plot_mais = top_mais.sort_values("minutos", ascending=True)
                fig_mais = go.Figure(
                    go.Bar(
                        x=plot_mais["horas"],
                        y=plot_mais["nome"],
                        orientation="h",
                        marker=dict(color="#10b981"),
                        text=[
                            f"{fmt_horas(m)} ({int(s)}×)"
                            for m, s in zip(plot_mais["minutos"], plot_mais["sessoes"])
                        ],
                        textposition="outside",
                        cliponaxis=False,
                        hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
                    )
                )
                _layout_grafico(fig_mais, altura=max(250, 40 * len(plot_mais) + 50))
                fig_mais.update_xaxes(
                    range=[0, max(float(plot_mais["horas"].max()) * 1.48, 0.55)],
                    ticksuffix="h",
                )
                st.plotly_chart(fig_mais, width="stretch")

        with col_menos:
            st.markdown("##### 🟠 Menos estudadas (inclui zeradas)")
            top_menos = df_rank.sort_values(["minutos", "nome"], ascending=[True, True]).head(8)
            plot_menos = top_menos.sort_values(["minutos", "nome"], ascending=[False, False])
            cores_menos = ["#f43f5e" if m == 0 else "#f59e0b" for m in plot_menos["minutos"]]
            textos_menos = [
                "0 min (não estudada)" if m == 0 else f"{fmt_horas(m)} ({int(s)}×)"
                for m, s in zip(plot_menos["minutos"], plot_menos["sessoes"])
            ]
            fig_menos = go.Figure(
                go.Bar(
                    x=plot_menos["horas"].apply(lambda h: h if h > 0 else 0.025),
                    y=plot_menos["nome"],
                    orientation="h",
                    marker=dict(color=cores_menos),
                    text=textos_menos,
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
                )
            )
            _layout_grafico(fig_menos, altura=max(250, 40 * len(plot_menos) + 50))
            fig_menos.update_xaxes(
                range=[0, max(float(plot_menos["horas"].max()) * 1.6, 0.8)],
                ticksuffix="h",
            )
            st.plotly_chart(fig_menos, width="stretch")


def aba_mentor_ia(user: dict):
    st.subheader("Mentor IA (Gemini)")
    st.caption(
        "Converse sobre sua rotina, matérias que quer pausar ou priorizar. "
        "O histórico fica salvo na aba 'conversas_ia'."
    )

    df_conv = ler_aba("conversas_ia")
    minhas_msgs = pd.DataFrame()
    if not df_conv.empty and "id_usuario" in df_conv.columns:
        df_conv["_u"] = df_conv["id_usuario"].apply(limpar_cpf)
        minhas_msgs = df_conv[df_conv["_u"] == user["id_usuario"]].tail(16)
        for _, m in minhas_msgs.iterrows():
            papel = "user" if str(m.get("role", "")).strip().lower() == "user" else "assistant"
            with st.chat_message(papel):
                st.write(m.get("mensagem", ""))

    with st.form("form_chat_mentor", clear_on_submit=True):
        msg_user = st.text_area(
            "Sua mensagem para o Mentor:",
            placeholder="Ex.: Por enquanto quero pausar uma disciplina e focar 50 min nas matérias mais cobradas.",
            height=90,
        )
        enviar = st.form_submit_button("Enviar", type="primary", width="stretch")

    if enviar and msg_user.strip():
        try:
            df_disc = ler_disciplinas_norm()
            minhas_d = (
                df_disc[df_disc["id_concurso"] == user["id_concurso"]]
                if not df_disc.empty and "id_concurso" in df_disc.columns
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

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🔌 Testar Google Sheets", width="stretch"):
            try:
                abas = list(mapa_abas().values())
                st.success(f"Conectado! {len(abas)} abas: {', '.join(abas)}")
            except Exception as exc:
                st.error(f"Falha no Sheets: {exc}")
    with c2:
        if st.button("✨ Testar Gemini", width="stretch"):
            try:
                out = chamar_gemini("Responda apenas: Conexão Gemini OK.")
                st.success(out)
            except Exception as exc:
                st.error(f"Falha no Gemini: {exc}")
    with c3:
        if st.button("📋 Listar modelos Gemini", width="stretch"):
            try:
                if "GEMINI_API_KEY" not in st.secrets:
                    st.error("Configure GEMINI_API_KEY em Secrets.")
                else:
                    client = genai.Client(api_key=str(st.secrets["GEMINI_API_KEY"]).strip())
                    modelos = sorted(
                        m.name.replace("models/", "") for m in client.models.list() if m.name
                    )
                    st.code("\n".join(modelos))
            except Exception as exc:
                st.error(f"Erro ao listar modelos: {exc}")

    st.divider()
    st.markdown("#### Editais / Contagem Regressiva (`concursos`)")
    df_c = ler_aba("concursos")
    if not df_c.empty and "id_concurso" in df_c.columns:
        df_c["_cid"] = df_c["id_concurso"].apply(limpar_id)
        escolha_c = st.selectbox(
            "Selecione o concurso:",
            df_c["_cid"].tolist(),
            format_func=lambda cid: f"{cid} — {df_c.loc[df_c['_cid'] == cid, 'nome_completo'].iloc[0]}",
        )
        row_c = df_c[df_c["_cid"] == escolha_c].iloc[0]
        dt_atual = parse_data(row_c.get("data_prova", ""))
        with st.form("form_admin_concurso"):
            banca = st.text_input("Banca", value=str(row_c.get("banca", "")))
            tem_data = st.checkbox("Definir data da prova", value=dt_atual is not None)
            data_prova = st.date_input("Data da prova", value=dt_atual or date.today())
            pos_edital = st.checkbox("Pós-edital", value=para_bool(row_c.get("pos_edital", False)))
            salvar_c = st.form_submit_button("Salvar concurso", type="primary", width="stretch")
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
        if not df_cfg.empty and "id_usuario" in df_cfg.columns:
            df_cfg["_u"] = df_cfg["id_usuario"].apply(limpar_cpf)
            m = df_cfg[df_cfg["_u"] == uid]
            if not m.empty:
                cfg_atual = m.iloc[0].to_dict()

        with st.form("form_admin_cfg"):
            k1, k2, k3 = st.columns(3)
            qtd_metas = k1.number_input(
                "Metas/semana",
                1,
                50,
                clamp_int(para_int(cfg_atual.get("qtd_metas_semana", 10), 10), 1, 50),
            )
            faz_disc = k2.checkbox(
                "Faz discursiva?",
                value=para_bool(cfg_atual.get("faz_discursiva", False)),
            )
            qtd_disc = k3.number_input(
                "Discursivas/semana",
                0,
                10,
                clamp_int(para_int(cfg_atual.get("qtd_discursivas_semana", 1), 1), 0, 10),
            )

            k4, k5, k6 = st.columns(3)
            faz_sim = k4.checkbox(
                "Faz simulado?",
                value=para_bool(cfg_atual.get("faz_simulado", False)),
            )
            freq_sim = k5.number_input(
                "Simulado a cada (semanas)",
                1,
                8,
                clamp_int(para_int(cfg_atual.get("freq_simulado_semanas", 2), 2), 1, 8),
            )
            prazo_rev = k6.number_input(
                "Prazo revisão erros (dias)",
                1,
                14,
                clamp_int(para_int(cfg_atual.get("prazo_revisao_erros_dias", 14), 14), 1, 14),
            )

            foco_obs = st.text_input("Observação da semana", value=str(cfg_atual.get("foco_semana_obs", "")))
            salvar_cfg = st.form_submit_button("Salvar configuração", type="primary", width="stretch")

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

    if not df_c.empty and "id_concurso" in df_c.columns:
        m = df_c[df_c["id_concurso"].apply(limpar_id) == user["id_concurso"]]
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

    titulos_tabs = ["🎯 Metas", "📚 Teoria & Lei Seca", "📊 Desempenho", "🤖 Mentor IA"]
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