import base64
import html
import os
import re
import textwrap
import uuid
from datetime import date, datetime, timedelta
import random
import time
import gspread
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from google import genai
from google.oauth2.service_account import Credentials
import json
from typing import Literal
from google.genai import types
from pydantic import BaseModel, Field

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
    page_title="Planejamento de Estudos",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


def aplicar_css():
    st.markdown(
        textwrap.dedent(
            """
            <style>
            /* === CONTAGEM REGRESSIVA NEON (SIDEBAR) === */
            .countdown-neon {
                background: radial-gradient(circle at top left, rgba(34, 211, 238, 0.16), rgba(15, 23, 42, 0.94) 70%);
                border: 1.5px solid #22d3ee;
                border-radius: 16px;
                padding: 18px 16px;
                margin: 12px 0 16px 0;
                text-align: center;
                box-shadow: 0 0 12px rgba(34, 211, 238, 0.38), inset 0 0 16px rgba(34, 211, 238, 0.12);
                animation: neonPulseCiano 2.8s ease-in-out infinite;
            }
            .countdown-neon.alerta {
                background: radial-gradient(circle at top left, rgba(250, 204, 21, 0.16), rgba(15, 23, 42, 0.94) 70%);
                border-color: #facc15;
                box-shadow: 0 0 14px rgba(250, 204, 21, 0.42), inset 0 0 16px rgba(250, 204, 21, 0.12);
                animation: neonPulseAlerta 2.2s ease-in-out infinite;
            }
            .countdown-neon.urgente {
                background: radial-gradient(circle at top left, rgba(255, 46, 99, 0.22), rgba(15, 23, 42, 0.94) 70%);
                border-color: #ff2e63;
                box-shadow: 0 0 16px rgba(255, 46, 99, 0.55), inset 0 0 18px rgba(255, 46, 99, 0.16);
                animation: neonPulseVermelho 1.6s ease-in-out infinite;
            }
            .countdown-neon.pre {
                background: radial-gradient(circle at top left, rgba(167, 139, 250, 0.18), rgba(15, 23, 42, 0.94) 70%);
                border-color: #a78bfa;
                box-shadow: 0 0 14px rgba(167, 139, 250, 0.42), inset 0 0 16px rgba(167, 139, 250, 0.12);
                animation: neonPulseVioleta 3.0s ease-in-out infinite;
            }
            .countdown-label {
                font-size: 0.72rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.14em;
                color: #bae6fd;
                margin-bottom: 6px;
            }
            .countdown-value {
                font-size: 2.55rem;
                font-weight: 800;
                line-height: 1.05;
                color: #e0faff;
                letter-spacing: -0.02em;
                text-shadow: 0 0 8px rgba(34, 211, 238, 0.85), 0 0 22px rgba(34, 211, 238, 0.55);
            }
            .countdown-neon.alerta .countdown-label { color: #fef08a; }
            .countdown-neon.alerta .countdown-value {
                color: #fef9c3;
                text-shadow: 0 0 8px rgba(250, 204, 21, 0.85), 0 0 22px rgba(250, 204, 21, 0.50);
            }
            .countdown-neon.urgente .countdown-label { color: #fecdd3; }
            .countdown-neon.urgente .countdown-value {
                color: #ffe4e6;
                text-shadow: 0 0 10px rgba(255, 46, 99, 0.95), 0 0 24px rgba(255, 46, 99, 0.65);
            }
            .countdown-neon.pre .countdown-label { color: #ddd6fe; }
            .countdown-neon.pre .countdown-value {
                font-size: 1.95rem;
                color: #ede9fe;
                text-shadow: 0 0 8px rgba(167, 139, 250, 0.85), 0 0 20px rgba(167, 139, 250, 0.50);
            }
            .countdown-sub {
                font-size: 0.78rem;
                color: #cbd5e1;
                margin-top: 8px;
                opacity: 0.9;
            }
            @keyframes neonPulseCiano {
                0%, 100% { box-shadow: 0 0 12px rgba(34, 211, 238, 0.35), inset 0 0 14px rgba(34, 211, 238, 0.10); }
                50% { box-shadow: 0 0 22px rgba(34, 211, 238, 0.62), inset 0 0 20px rgba(34, 211, 238, 0.18); }
            }
            @keyframes neonPulseAlerta {
                0%, 100% { box-shadow: 0 0 12px rgba(250, 204, 21, 0.38), inset 0 0 14px rgba(250, 204, 21, 0.10); }
                50% { box-shadow: 0 0 24px rgba(250, 204, 21, 0.65), inset 0 0 20px rgba(250, 204, 21, 0.20); }
            }
            @keyframes neonPulseVermelho {
                0%, 100% { box-shadow: 0 0 14px rgba(255, 46, 99, 0.48), inset 0 0 14px rgba(255, 46, 99, 0.14); }
                50% { box-shadow: 0 0 28px rgba(255, 46, 99, 0.85), inset 0 0 22px rgba(255, 46, 99, 0.24); }
            }
            @keyframes neonPulseVioleta {
                0%, 100% { box-shadow: 0 0 12px rgba(167, 139, 250, 0.36), inset 0 0 14px rgba(167, 139, 250, 0.10); }
                50% { box-shadow: 0 0 22px rgba(167, 139, 250, 0.62), inset 0 0 20px rgba(167, 139, 250, 0.18); }
            }
            
            /* === PAINEL DE ESTATÍSTICAS DE CURTO PRAZO (ABA METAS) === */
            .metas-painel {
                background: linear-gradient(145deg, rgba(15, 23, 42, 0.88), rgba(30, 41, 59, 0.66));
                border: 1px solid rgba(56, 189, 248, 0.26);
                border-radius: 16px;
                padding: 16px 18px;
                margin: 8px 0 14px 0;
                box-shadow: 0 10px 26px rgba(0, 0, 0, 0.32);
            }
            .metas-mini-card {
                background: rgba(15, 23, 42, 0.72);
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-radius: 12px;
                padding: 12px 14px;
                height: 100%;
            }
            .metas-mini-label {
                font-size: 0.70rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #94a3b8;
                margin-bottom: 4px;
            }
            .metas-mini-val {
                font-size: 1.50rem;
                font-weight: 800;
                color: #f8fafc;
                line-height: 1.1;
            }
            .metas-mini-sub {
                font-size: 0.76rem;
                color: #cbd5e1;
                margin-top: 5px;
            }
            .prog-bar-bg {
                background: rgba(148, 163, 184, 0.18);
                border-radius: 999px;
                height: 6px;
                margin-top: 8px;
                overflow: hidden;
            }
            .prog-bar-fill {
                background: linear-gradient(90deg, #38bdf8, #00f59b);
                height: 100%;
                border-radius: 999px;
                box-shadow: 0 0 8px rgba(0, 245, 155, 0.65);
            }
            .status-neon-ok {
                display: inline-block;
                padding: 5px 14px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                color: #a7f3d0;
                background: rgba(0, 245, 155, 0.12);
                border: 1.5px solid #00f59b;
                box-shadow: 0 0 12px rgba(0, 245, 155, 0.42);
                text-shadow: 0 0 8px rgba(0, 245, 155, 0.75);
            }
            .status-neon-atraso {
                display: inline-block;
                padding: 5px 14px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                color: #ffe4e6;
                background: rgba(255, 46, 99, 0.16);
                border: 1.5px solid #ff2e63;
                box-shadow: 0 0 16px rgba(255, 46, 99, 0.65), inset 0 0 10px rgba(255, 46, 99, 0.20);
                text-shadow: 0 0 10px rgba(255, 46, 99, 0.95), 0 0 20px rgba(255, 46, 99, 0.65);
                animation: neonPulseVermelho 1.5s ease-in-out infinite;
            }
            .status-neon-neutro {
                display: inline-block;
                padding: 5px 14px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                color: #cbd5e1;
                background: rgba(148, 163, 184, 0.14);
                border: 1px solid rgba(148, 163, 184, 0.35);
            }
            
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
            .badge-err {
                background: rgba(244, 63, 94, 0.16);
                color: #fda4af;
                border: 1px solid rgba(244, 63, 94, 0.40);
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
            .flashcard-box {
                background: rgba(30, 41, 59, 0.78);
                border: 1px solid rgba(148, 163, 184, 0.24);
                border-left: 4px solid #38bdf8;
                border-radius: 14px;
                padding: 20px 22px;
                margin: 10px 0 12px 0;
            }
            .flashcard-box.erro {
                border-left-color: #f43f5e;
            }
            .flashcard-answer {
                background: rgba(16, 185, 129, 0.10);
                border: 1px solid rgba(16, 185, 129, 0.35);
                border-left: 4px solid #10b981;
                border-radius: 14px;
                padding: 18px 22px;
                margin: 8px 0 14px 0;
                color: #f1f5f9;
            }
            .flashcard-text {
                color: #f8fafc;
                font-size: 1.04rem;
                line-height: 1.55;
                white-space: pre-wrap;
                margin-top: 8px;
            }
            .flashcard-sub {
                color: #94a3b8;
                font-size: 0.80rem;
                margin-top: 4px;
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

def excluir_por_chave(
    nome_aba: str,
    col_chave: str,
    valor_chave: str,
    is_cpf: bool = False,
) -> bool:
    sh = abrir_planilha()
    ws = obter_worksheet(sh, nome_aba)
    valores = ws.get_all_values()
    if not valores:
        return False
    cabecalhos = [str(c).strip() for c in valores[0]]
    if col_chave not in cabecalhos:
        raise ValueError(f"Coluna '{col_chave}' não encontrada em '{nome_aba}'.")

    idx_chave = cabecalhos.index(col_chave)
    alvo = limpar_cpf(valor_chave) if is_cpf else limpar_id(valor_chave)

    for num_linha, row in enumerate(valores[1:], start=2):
        atual = row[idx_chave] if idx_chave < len(row) else ""
        atual_norm = limpar_cpf(atual) if is_cpf else limpar_id(atual)
        if atual_norm == alvo:
            ws.delete_rows(num_linha)
            invalidar_aba(nome_aba)
            return True
    return False


ORIGENS_CARD = {
    "erro_questao": "❌ Erro em Questão",
    "erro_simulado": "❌ Erro em Simulado",
    "erro_discursiva": "❌ Erro em Discursiva",
    "erro_lei_seca": "❌ Erro em Lei Seca",
    "manual_teoria": "📘 Teoria / Aula",
    "manual_lei_seca": "⚖️ Lei Seca",
    "manual_livre": "✏️ Livre",
}
ORIGENS_ERRO = [k for k in ORIGENS_CARD if k.startswith("erro_")]
ORIGENS_MANUAL = [k for k in ORIGENS_CARD if not k.startswith("erro_")]


def eh_card_erro(origem: str) -> bool:
    return str(origem or "").strip().lower().startswith("erro_")


def rotulo_origem(origem: str) -> str:
    chave = str(origem or "").strip().lower()
    return ORIGENS_CARD.get(chave, chave or "—")


def calcular_proxima_revisao(
    nivel_atual: int,
    repeticoes_atuais: int,
    avaliacao: str,
) -> tuple[int, int, str]:
    """Repetição espaçada simplificada: retorna (novo_nivel, novas_reps, data_iso)."""
    hoje = date.today()
    nivel = clamp_int(nivel_atual, 0, 5)
    reps = max(0, int(repeticoes_atuais)) + 1

    if avaliacao == "errei":
        novo_nivel = 0
        dias = 1
    elif avaliacao == "dificil":
        novo_nivel = max(1, nivel - 1) if nivel >= 2 else 1
        dias = {1: 2, 2: 3, 3: 5, 4: 7}.get(novo_nivel, 3)
    elif avaliacao == "bom":
        novo_nivel = min(5, nivel + 1)
        dias = {1: 3, 2: 6, 3: 10, 4: 18, 5: 30}.get(novo_nivel, 3)
    else:  # "facil"
        novo_nivel = min(5, nivel + 2)
        dias = {2: 7, 3: 14, 4: 25, 5: 45}.get(novo_nivel, 14)

    return novo_nivel, reps, (hoje + timedelta(days=dias)).isoformat()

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
def _modelos_gemini_configurados() -> list[str]:
    modelos = [str(st.secrets["GEMINI_MODEL"]).strip()]
    raw_fb = st.secrets.get("GEMINI_FALLBACK_MODELS", "")
    extras = (
        [m.strip() for m in raw_fb.split(",") if m.strip()]
        if isinstance(raw_fb, str)
        else [str(m).strip() for m in raw_fb if str(m).strip()]
    )
    for m in extras:
        if m not in modelos:
            modelos.append(m)
    return modelos


def chamar_gemini(prompt: str, tentativas_por_modelo: int = 3) -> str:
    if "GEMINI_API_KEY" not in st.secrets or "GEMINI_MODEL" not in st.secrets:
        raise RuntimeError(
            "Configure GEMINI_API_KEY e GEMINI_MODEL em Settings → Secrets no Streamlit Cloud."
        )

    client = genai.Client(api_key=str(st.secrets["GEMINI_API_KEY"]).strip())
    modelos = _modelos_gemini_configurados()
    ultimo_erro = None
    viu_indisponivel = False

    for modelo in modelos:
        for tentativa in range(tentativas_por_modelo):
            try:
                resp = client.models.generate_content(model=modelo, contents=prompt)
                return (resp.text or "").strip()
            except Exception as exc:
                ultimo_erro = exc
                msg = str(exc).upper()
                codigo = getattr(exc, "code", None)

                # Erros definitivos de autenticação/permissão/payload: para imediatamente
                if codigo in (400, 401, 403) or any(
                    k in msg for k in ("API_KEY_INVALID", "PERMISSION_DENIED", "UNAUTHENTICATED")
                ):
                    raise RuntimeError(f"Erro de configuração/permissão na API do Gemini: {exc}") from exc

                # Modelo inexistente: pula direto para o próximo fallback
                if codigo == 404 or "NOT_FOUND" in msg:
                    break

                # Erro transitório (503/500/504/429/alta demanda): faz retry com backoff
                eh_transitorio = codigo in (429, 500, 502, 503, 504) or any(
                    k in msg
                    for k in (
                        "UNAVAILABLE",
                        "HIGH DEMAND",
                        "OVERLOADED",
                        "DEADLINE_EXCEEDED",
                        "INTERNAL",
                        "RESOURCE_EXHAUSTED",
                    )
                )
                if eh_transitorio:
                    viu_indisponivel = True
                    if tentativa < tentativas_por_modelo - 1:
                        espera = (1.5 * (2 ** tentativa)) + random.uniform(0.0, 0.5)
                        time.sleep(espera)
                        continue
                    break

                # Outro erro inesperado: encerra
                raise

    if viu_indisponivel:
        raise RuntimeError(
            "O serviço do Gemini está temporariamente sobrecarregado (erro 503/indisponível). "
            "Aguarde alguns segundos e tente novamente."
        ) from ultimo_erro
    raise RuntimeError(f"Falha ao consultar o Gemini: {ultimo_erro}") from ultimo_erro

MAX_UPLOAD_DISC_BYTES = 10 * 1024 * 1024  # 10 MB

CAT_ERRO_DISC = {
    "conteudo": "Conteúdo técnico",
    "espelho": "Aderência ao espelho",
    "gramatica": "Gramática / Norma culta",
    "coesao": "Coesão e coerência",
    "estrutura": "Estrutura e clareza",
}


class ErroDiscursiva(BaseModel):
    categoria: Literal["conteudo", "gramatica", "coesao", "estrutura", "espelho"]
    trecho_aluno: str = Field(description="Trecho exato ou ponto omitido na resposta do aluno")
    explicacao: str = Field(description="Por que é erro ou lacuna segundo o espelho")
    sugestao_correcao: str = Field(description="Como deveria ter sido escrito")
    impacto_pontos: float = Field(description="Estimativa de pontos descontados")
    card_frente: str = Field(description="Pergunta curta para virar flashcard depois")
    card_verso: str = Field(description="Resposta objetiva para virar flashcard depois")


class CorrecaoDiscursiva(BaseModel):
    nota_final: float = Field(description="Nota final atribuída respeitando nota_maxima")
    resumo_geral: str = Field(description="Avaliação geral objetiva da resposta")
    aderencia_espelho: str = Field(description="Comparação item a item com o espelho da banca")
    erros: list[ErroDiscursiva] = Field(default_factory=list)


def _chamar_gemini_multimodal(
    contents,
    config: types.GenerateContentConfig | None = None,
    tentativas_por_modelo: int = 3,
):
    if "GEMINI_API_KEY" not in st.secrets or "GEMINI_MODEL" not in st.secrets:
        raise RuntimeError(
            "Configure GEMINI_API_KEY e GEMINI_MODEL em Settings → Secrets no Streamlit Cloud."
        )

    client = genai.Client(api_key=str(st.secrets["GEMINI_API_KEY"]).strip())
    modelos = _modelos_gemini_configurados()
    ultimo_erro = None
    viu_indisponivel = False

    for modelo in modelos:
        for tentativa in range(tentativas_por_modelo):
            try:
                return client.models.generate_content(
                    model=modelo,
                    contents=contents,
                    config=config,
                )
            except Exception as exc:
                ultimo_erro = exc
                msg = str(exc).upper()
                codigo = getattr(exc, "code", None)

                if codigo in (400, 401, 403) or any(
                    k in msg for k in ("API_KEY_INVALID", "PERMISSION_DENIED", "UNAUTHENTICATED")
                ):
                    raise RuntimeError(f"Erro de configuração/permissão na API do Gemini: {exc}") from exc

                if codigo == 404 or "NOT_FOUND" in msg:
                    break

                eh_transitorio = codigo in (429, 500, 502, 503, 504) or any(
                    k in msg
                    for k in (
                        "UNAVAILABLE",
                        "HIGH DEMAND",
                        "OVERLOADED",
                        "DEADLINE_EXCEEDED",
                        "INTERNAL",
                        "RESOURCE_EXHAUSTED",
                    )
                )
                if eh_transitorio:
                    viu_indisponivel = True
                    if tentativa < tentativas_por_modelo - 1:
                        espera = (1.5 * (2 ** tentativa)) + random.uniform(0.0, 0.5)
                        time.sleep(espera)
                        continue
                    break

                raise

    if viu_indisponivel:
        raise RuntimeError(
            "O serviço do Gemini está temporariamente sobrecarregado (erro 503/indisponível). "
            "Aguarde alguns segundos e tente novamente."
        ) from ultimo_erro
    raise RuntimeError(f"Falha ao consultar o Gemini: {ultimo_erro}") from ultimo_erro


def transcrever_discursiva_ocr(file_bytes: bytes, mime_type: str) -> str:
    prompt = (
        "Transcreva fielmente o texto manuscrito deste arquivo em português.\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. NÃO corrija ortografia, acentuação, pontuação ou gramática — preserve exatamente o que o aluno escreveu.\n"
        "2. Preserve a divisão em parágrafos (e numeração de linhas, se houver).\n"
        "3. Se houver trecho riscado/rasurado, ignore o riscado ou indique [rasura].\n"
        "4. Se alguma palavra estiver ilegível, escreva [ilegível: palpite?].\n"
        "5. Retorne apenas a transcrição, sem comentários extras."
    )
    resp = _chamar_gemini_multimodal(
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return (resp.text or "").strip()


def corrigir_discursiva_ia(
    enunciado: str,
    espelho_banca: str,
    resposta_usuario: str,
    nota_maxima: float,
    disciplina: str = "",
) -> CorrecaoDiscursiva:
    prompt = (
        f"Você é examinador rigoroso de prova discursiva de concurso público ({disciplina or 'geral'}).\n"
        f"Avalie a resposta do aluno comparando diretamente com o enunciado e o espelho da banca.\n"
        f"Nota máxima: {nota_maxima:.2f}.\n"
        "Regras:\n"
        "- A nota_final deve estar entre 0 e a nota máxima.\n"
        "- Considere aderência técnica ao espelho (macroestrutura/conteúdo) e clareza, coesão e norma culta (microestrutura).\n"
        "- Em 'erros', seja objetivo e conciso: liste cada erro ou omissão relevante com impacto_pontos realista "
        "e card_frente / card_verso prontos para revisão espaçada.\n\n"
        f"ENUNCIADO:\n{enunciado}\n\n"
        f"ESPELHO DA BANCA:\n{espelho_banca}\n\n"
        f"RESPOSTA DO ALUNO (transcrita e revisada):\n{resposta_usuario}"
    )
    resp = _chamar_gemini_multimodal(
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=CorrecaoDiscursiva,
        ),
    )
    correcao = (
        resp.parsed
        if getattr(resp, "parsed", None) is not None
        else CorrecaoDiscursiva.model_validate_json((resp.text or "").strip())
    )
    correcao.nota_final = round(max(0.0, min(float(nota_maxima), float(correcao.nota_final))), 2)
    return correcao


def para_float(val, padrao: float | None = None) -> float | None:
    s = str(val or "").strip()
    if not s:
        return padrao
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return padrao


def parse_erros_json(raw: str) -> list[dict]:
    s = str(raw or "").strip()
    if not s:
        return []
    try:
        data = json.loads(s)
        return data if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []

# ==============================================================================
# 4. TELA DE LOGIN
# ==============================================================================
def tela_login():
    _, col_centro, _ = st.columns([1, 1.25, 1])
    with col_centro:
        st.markdown(
            '<div class="kpi-card" style="text-align:center; margin-top:44px;">'
            '<div class="kpi-label">Planejamento Inteligente</div>'
            '<div style="font-size:2.1rem; font-weight:800; color:#f8fafc;">🎯 de Estudos</div>'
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
def _mime_upload(uploaded_file) -> str:
    tipo = (getattr(uploaded_file, "type", "") or "").lower()
    if tipo in ("application/pdf", "image/jpeg", "image/png"):
        return tipo
    nome = (getattr(uploaded_file, "name", "") or "").lower()
    if nome.endswith(".pdf"):
        return "application/pdf"
    if nome.endswith(".png"):
        return "image/png"
    return "image/jpeg"


def _render_expander_discursiva(
    user: dict,
    row_meta: pd.Series,
    id_meta_raw: str,
    key_suf: str,
    disc_meta: str,
    id_alvo: str,
    titulo_meta: str,
    instr_meta: str,
    prev_min: int,
    semana_atual: str,
    ja_done: bool,
    disc_existente: dict | None,
    tempo_por_ref: dict[str, int],
):
    if not id_meta_raw:
        st.warning("Esta linha está sem `id_meta` na planilha. Preencha um ID único para vincular a discursiva.")
        return

    novo_flag_key = f"disc_nova_tentativa_{key_suf}"
    em_nova_tentativa = bool(st.session_state.get(novo_flag_key, False))
    base = None if em_nova_tentativa else disc_existente

    id_disc_atual = limpar_id(base.get("id_discursiva", "")) if base else ""
    nota_fin_atual = para_float(base.get("nota_final", "")) if base else None
    nota_max_atual = para_float(base.get("nota_maxima", ""), 30.0) if base else 30.0
    if not nota_max_atual or nota_max_atual <= 0:
        nota_max_atual = 30.0
    espelho_atual = str(base.get("espelho_banca", "")).strip() if base else ""
    ja_corrigida = bool(base and nota_fin_atual is not None and espelho_atual)
    tempo_ja_lancado = int(tempo_por_ref.get(id_disc_atual, 0)) if id_disc_atual else 0

    if base:
        status_badge = (
            f"✅ Corrigida — Nota: **{nota_fin_atual:.1f} / {nota_max_atual:.1f}** "
            f"({nota_fin_atual / nota_max_atual * 100:.1f}%)"
            if ja_corrigida
            else "📝 Rascunho salvo — aguardando espelho da banca e correção"
        )
        st.caption(f"Registro vinculado: `{id_disc_atual}` · {status_badge}")

    if ja_corrigida and base:
        erros_lista = parse_erros_json(base.get("erros_ia_json", ""))
        fb_txt = str(base.get("feedback_ia", "")).strip()
        if fb_txt:
            st.markdown(f"**Feedback da IA:**\n\n{fb_txt}")
        if erros_lista:
            st.markdown(f"**Pontos de melhoria identificados ({len(erros_lista)}):**")
            for idx_e, err in enumerate(erros_lista, start=1):
                cat_lbl = CAT_ERRO_DISC.get(str(err.get("categoria", "")).lower(), str(err.get("categoria", "Outro")))
                imp = para_float(err.get("impacto_pontos", 0), 0.0) or 0.0
                st.markdown(
                    f"- **{idx_e}. [{cat_lbl}]** (−{imp:.1f} pts) — {err.get('explicacao', '')}  \n"
                    f"  *Trecho/omissão:* {err.get('trecho_aluno', '—')}  \n"
                    f"  *Sugestão:* {err.get('sugestao_correcao', '—')}"
                )
            if st.button(
                "🧠 Enviar erros para Revisão Ativa (flashcards)",
                key=f"btn_disc_cards_{key_suf}_{id_disc_atual}",
                width="stretch",
            ):
                try:
                    df_fc = ler_aba("flashcards")
                    existentes = set()
                    if not df_fc.empty and "id_usuario" in df_fc.columns:
                        df_fc_u = df_fc[
                            (df_fc["id_usuario"].apply(limpar_cpf) == user["id_usuario"])
                            & (col_series(df_fc, "origem").str.lower() == "erro_discursiva")
                        ]
                        existentes = set(col_series(df_fc_u, "frente").str.lower())

                    novos_cards = []
                    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    hoje_iso = date.today().isoformat()
                    for err in erros_lista:
                        frente_c = str(err.get("card_frente", "")).strip()
                        verso_c = str(err.get("card_verso", "")).strip()
                        if not frente_c or not verso_c or frente_c.lower() in existentes:
                            continue
                        existentes.add(frente_c.lower())
                        novos_cards.append(
                            {
                                "id_card": novo_id("CRD"),
                                "id_usuario": user["id_usuario"],
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_meta,
                                "id_assunto": id_alvo,
                                "origem": "erro_discursiva",
                                "frente": frente_c,
                                "verso": verso_c,
                                "nivel_dominio": 0,
                                "repeticoes": 0,
                                "data_proxima_revisao": hoje_iso,
                                "criado_em": agora,
                            }
                        )
                    if not novos_cards:
                        st.info("Todos os erros desta discursiva já estão nos seus flashcards (ou sem frente/verso).")
                    else:
                        anexar_linhas("flashcards", novos_cards)
                        st.success(f"{len(novos_cards)} erro(s) enviado(s) para a aba Revisão Ativa!")
                except Exception as exc:
                    st.error(f"Erro ao criar flashcards: {exc}")

        c_nt1, c_nt2 = st.columns([2, 1])
        c_nt1.caption("Quer reavaliar ou editar o texto/espelho abaixo? Use os campos em seguida.")
        if c_nt2.button("🆕 Nova tentativa", key=f"btn_disc_nova_{key_suf}", width="stretch"):
            st.session_state[novo_flag_key] = True
            for suf in ("enunc", "resp", "espelho", "nmax", "sim", "min", "dt", "loaded_id"):
                st.session_state.pop(f"disc_{suf}_{key_suf}", None)
            st.rerun()
        st.divider()
    elif em_nova_tentativa and disc_existente:
        if st.button("↩️ Voltar para a tentativa salva", key=f"btn_disc_voltar_{key_suf}"):
            st.session_state[novo_flag_key] = False
            for suf in ("enunc", "resp", "espelho", "nmax", "sim", "min", "dt", "loaded_id"):
                st.session_state.pop(f"disc_{suf}_{key_suf}", None)
            st.rerun()

    k_dt = f"disc_dt_{key_suf}"
    k_min = f"disc_min_{key_suf}"
    k_sim = f"disc_sim_{key_suf}"
    k_enunc = f"disc_enunc_{key_suf}"
    k_resp = f"disc_resp_{key_suf}"
    k_espelho = f"disc_espelho_{key_suf}"
    k_nmax = f"disc_nmax_{key_suf}"
    k_ver = f"disc_loaded_id_{key_suf}"

    marcador_atual = f"{id_disc_atual or 'NEW'}_{int(em_nova_tentativa)}"
    if st.session_state.get(k_ver) != marcador_atual:
        st.session_state[k_dt] = parse_data(base.get("data_execucao", "")) if base else date.today()
        if st.session_state[k_dt] is None:
            st.session_state[k_dt] = date.today()
        st.session_state[k_min] = clamp_int(
            para_int(base.get("tempo_min", prev_min), prev_min) if base else prev_min,
            0,
            720,
        )
        st.session_state[k_sim] = str(base.get("id_simulado", "")).strip() if base else ""
        st.session_state[k_enunc] = str(base.get("enunciado", "")).strip() if base else ""
        st.session_state[k_resp] = str(base.get("resposta_usuario", "")).strip() if base else ""
        st.session_state[k_espelho] = espelho_atual
        st.session_state[k_nmax] = float(nota_max_atual)
        st.session_state[k_ver] = marcador_atual

    st.markdown("**1. Manuscrito (OCR), proposta e revisão do texto**")
    c1, c2, c3 = st.columns([1.2, 1, 1.3])
    dt_exec = c1.date_input("Data", key=k_dt)
    mins_exec = c2.number_input("Tempo gasto (min)", min_value=0, max_value=720, step=5, key=k_min)
    id_sim_in = c3.text_input("ID Simulado (opcional)", placeholder="Deixe vazio se for avulsa/TEC", key=k_sim)

    enunciado_in = st.text_area(
        "Enunciado / Proposta do TEC",
        height=100,
        placeholder="Cole aqui o enunciado da questão discursiva...",
        key=k_enunc,
    )

    arq_up = st.file_uploader(
        "Upload da folha escaneada (PDF ou foto JPG/PNG — máx. 10 MB)",
        type=["pdf", "jpg", "jpeg", "png"],
        key=f"up_disc_{key_suf}_{marcador_atual}",
    )
    if arq_up is not None:
        if arq_up.size > MAX_UPLOAD_DISC_BYTES:
            st.error("Arquivo maior que 10 MB. Reduza a resolução ou envie em JPG/PDF mais leve.")
        elif st.button(
            "🔎 Transcrever arquivo (OCR com Gemini)",
            key=f"btn_ocr_{key_suf}_{marcador_atual}",
            width="stretch",
        ):
            try:
                with st.spinner("Lendo o manuscrito (preservando grafia original)..."):
                    texto_ocr = transcrever_discursiva_ocr(
                        arq_up.getvalue(),
                        _mime_upload(arq_up),
                    )
                if not texto_ocr:
                    st.warning("O OCR retornou texto vazio. Tente uma imagem/PDF mais nítido.")
                else:
                    st.session_state[k_resp] = texto_ocr
                    st.toast("Transcrição concluída! Confira com a folha e ajuste se precisar.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Erro no OCR: {exc}")

    resp_in = st.text_area(
        "Texto transcrito (revise e corrija eventuais erros do OCR antes de salvar/corrigir)",
        height=220,
        placeholder="Suba o PDF/foto acima para transcrever, ou cole/digite sua resposta aqui...",
        key=k_resp,
    )

    label_tempo_chk = (
        f"Registrar tempo adicional em evolucao_tempo (já há {tempo_ja_lancado} min vinculados)"
        if tempo_ja_lancado > 0
        else "Registrar tempo em evolucao_tempo"
    )
    reg_tempo_chk = st.checkbox(
        label_tempo_chk,
        value=(tempo_ja_lancado == 0),
        key=f"disc_chk_tempo_{key_suf}_{marcador_atual}",
    )

    if st.button(
        "💾 Salvar proposta / rascunho",
        key=f"btn_save_draft_{key_suf}_{marcador_atual}",
        width="stretch",
    ):
        if not resp_in.strip():
            st.warning("Transcreva ou digite a sua resposta antes de salvar o rascunho.")
        else:
            try:
                id_d = id_disc_atual or novo_id("DSC")
                reg_disc = {
                    "id_discursiva": id_d,
                    "data_execucao": dt_exec.isoformat(),
                    "id_usuario": user["id_usuario"],
                    "id_concurso": user["id_concurso"],
                    "disciplina": disc_meta,
                    "id_assunto": id_alvo,
                    "id_simulado": limpar_id(id_sim_in),
                    "id_meta": id_meta_raw,
                    "enunciado": enunciado_in.strip(),
                    "espelho_banca": str(base.get("espelho_banca", "")).strip() if base else "",
                    "resposta_usuario": resp_in.strip(),
                    "nota_final": (round(nota_fin_atual, 2) if nota_fin_atual is not None else ""),
                    "nota_maxima": (
                        round(nota_max_atual, 2)
                        if (base and nota_fin_atual is not None)
                        else round(float(st.session_state[k_nmax]), 2)
                    ),
                    "erros_ia_json": str(base.get("erros_ia_json", "")).strip() if base else "",
                    "feedback_ia": str(base.get("feedback_ia", "")).strip() if base else "",
                    "tempo_min": int(mins_exec),
                }
                upsert_por_chave("evolucao_discursivas", "id_discursiva", id_d, reg_disc)

                if reg_tempo_chk and int(mins_exec) > 0:
                    anexar_linhas(
                        "evolucao_tempo",
                        [
                            {
                                "id_tempo": novo_id("TMP"),
                                "data_execucao": dt_exec.isoformat(),
                                "id_usuario": user["id_usuario"],
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_meta,
                                "id_assunto": id_alvo,
                                "tipo_atividade": "discursiva",
                                "tempo_min": int(mins_exec),
                                "id_meta": id_meta_raw,
                                "id_referencia": id_d,
                            }
                        ],
                    )
                st.session_state[novo_flag_key] = False
                st.success(f"Rascunho `{id_d}` salvo! Quando estiver com o espelho, conclua a etapa 2 abaixo.")
                st.rerun()
            except Exception as exc:
                st.error(f"Erro ao salvar rascunho: {exc}")

    st.divider()
    st.markdown("**2. Espelho da banca (TEC) e correção por IA**")
    cn1, cn2 = st.columns([1, 2])
    nota_max_in = cn1.number_input(
        "Nota máxima da questão",
        min_value=1.0,
        max_value=200.0,
        step=1.0,
        key=k_nmax,
    )
    concluir_chk = cn2.checkbox(
        "Marcar meta como concluída ao corrigir",
        value=not ja_done,
        key=f"disc_chk_done_{key_suf}_{marcador_atual}",
    )
    espelho_in = st.text_area(
        "Espelho / padrão de resposta da banca",
        height=160,
        placeholder="Cole aqui o espelho de correção disponibilizado no TEC Concursos...",
        key=k_espelho,
    )

    if st.button(
        "✨ Corrigir com IA, atribuir nota e salvar",
        type="primary",
        key=f"btn_corrigir_{key_suf}_{marcador_atual}",
        width="stretch",
    ):
        if not enunciado_in.strip():
            st.warning("Preencha o enunciado na etapa 1 antes de corrigir.")
        elif not resp_in.strip():
            st.warning("Transcreva ou digite a resposta do aluno antes de corrigir.")
        elif not espelho_in.strip():
            st.warning("Cole o espelho da banca antes de corrigir.")
        else:
            try:
                with st.spinner("Corrigindo resposta com base no espelho da banca..."):
                    corr = corrigir_discursiva_ia(
                        enunciado=enunciado_in.strip(),
                        espelho_banca=espelho_in.strip(),
                        resposta_usuario=resp_in.strip(),
                        nota_maxima=float(nota_max_in),
                        disciplina=disc_meta,
                    )

                id_d = id_disc_atual or novo_id("DSC")
                erros_dicts = [e.model_dump() for e in corr.erros]
                erros_json_str = json.dumps(erros_dicts, ensure_ascii=False)
                feedback_txt = f"{corr.resumo_geral}\n\nAderência ao espelho:\n{corr.aderencia_espelho}".strip()

                reg_disc = {
                    "id_discursiva": id_d,
                    "data_execucao": dt_exec.isoformat(),
                    "id_usuario": user["id_usuario"],
                    "id_concurso": user["id_concurso"],
                    "disciplina": disc_meta,
                    "id_assunto": id_alvo,
                    "id_simulado": limpar_id(id_sim_in),
                    "id_meta": id_meta_raw,
                    "enunciado": enunciado_in.strip(),
                    "espelho_banca": espelho_in.strip(),
                    "resposta_usuario": resp_in.strip(),
                    "nota_final": round(float(corr.nota_final), 2),
                    "nota_maxima": round(float(nota_max_in), 2),
                    "erros_ia_json": erros_json_str,
                    "feedback_ia": feedback_txt,
                    "tempo_min": int(mins_exec),
                }
                upsert_por_chave("evolucao_discursivas", "id_discursiva", id_d, reg_disc)

                if reg_tempo_chk and int(mins_exec) > 0:
                    anexar_linhas(
                        "evolucao_tempo",
                        [
                            {
                                "id_tempo": novo_id("TMP"),
                                "data_execucao": dt_exec.isoformat(),
                                "id_usuario": user["id_usuario"],
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_meta,
                                "id_assunto": id_alvo,
                                "tipo_atividade": "discursiva",
                                "tempo_min": int(mins_exec),
                                "id_meta": id_meta_raw,
                                "id_referencia": id_d,
                            }
                        ],
                    )

                if concluir_chk:
                    upsert_por_chave(
                        "metas_semanais",
                        "id_meta",
                        id_meta_raw,
                        {
                            "id_meta": id_meta_raw,
                            "id_usuario": user["id_usuario"],
                            "semana_inicio": str(row_meta.get("semana_inicio", semana_atual)).strip(),
                            "tipo_meta": str(row_meta.get("tipo_meta", "discursiva")).strip() or "discursiva",
                            "id_concurso": limpar_id(row_meta.get("id_concurso", user["id_concurso"])),
                            "disciplina": disc_meta,
                            "id_alvo": id_alvo,
                            "titulo_meta": titulo_meta,
                            "instrucao_ia": instr_meta,
                            "tempo_previsto_min": int(prev_min),
                            "status": "concluida",
                            "data_conclusao": dt_exec.isoformat(),
                        },
                    )

                st.session_state[novo_flag_key] = False
                pct_nota = (float(corr.nota_final) / float(nota_max_in)) * 100.0
                st.success(f"Correção concluída! Nota: {corr.nota_final:.1f}/{nota_max_in:.1f} ({pct_nota:.1f}%).")
                st.rerun()
            except Exception as exc:
                st.error(f"Erro ao corrigir discursiva: {exc}")

def aba_metas(user: dict):
    st.subheader("Metas da Semana")
    hoje = date.today()
    semana_atual = segunda_da_semana(hoje)

    # Lê as abas uma única vez para alimentar o quadro-resumo e a lista abaixo
    df_metas = ler_aba("metas_semanais")
    df_tempo = ler_aba("evolucao_tempo")
    df_questoes = ler_aba("evolucao_questoes")

    minhas_todas = pd.DataFrame()
    if not df_metas.empty and "id_usuario" in df_metas.columns:
        df_m_tmp = df_metas.copy()
        df_m_tmp["_u"] = df_m_tmp["id_usuario"].apply(limpar_cpf)
        minhas_todas = df_m_tmp[df_m_tmp["_u"] == user["id_usuario"]].copy()
        if not minhas_todas.empty:
            minhas_todas["_sem"] = col_series(minhas_todas, "semana_inicio")
            minhas_todas["_done"] = col_series(minhas_todas, "status").apply(esta_concluido)

    # Semanas disponíveis (com metas + semana atual)
    semanas_disp = (
        sorted(
            {s for s in minhas_todas["_sem"].tolist() if parse_data(s) is not None} | {semana_atual},
            reverse=True,
        )
        if not minhas_todas.empty
        else [semana_atual]
    )
    idx_padrao = semanas_disp.index(semana_atual) if semana_atual in semanas_disp else 0

    def _fmt_semana(s_iso: str) -> str:
        d_ini = parse_data(s_iso)
        if not d_ini:
            return s_iso
        d_fim = d_ini + timedelta(days=6)
        suf = " · semana atual" if s_iso == semana_atual else ""
        return f"{d_ini.strftime('%d/%m/%Y')} a {d_fim.strftime('%d/%m/%Y')}{suf}"

    c_cap, c_sem = st.columns([2.2, 1.3])
    c_cap.caption("Todo registro de tempo e de questões acontece aqui nas metas.")
    semana_sel = c_sem.selectbox(
        "Período de análise",
        semanas_disp,
        index=idx_padrao,
        format_func=_fmt_semana,
        label_visibility="collapsed",
        key="sel_periodo_metas",
    )
    ini_periodo = parse_data(semana_sel) or parse_data(semana_atual)
    fim_periodo = ini_periodo + timedelta(days=6)

    # --- QUADRO DE ESTATÍSTICAS DE CURTO PRAZO (PERÍODO SELECIONADO) ---
    df_per = (
        minhas_todas[minhas_todas["_sem"] == semana_sel].copy()
        if not minhas_todas.empty
        else pd.DataFrame()
    )
    total_per = len(df_per)
    concl_per = int(df_per["_done"].sum()) if total_per else 0
    pend_per = total_per - concl_per
    pct_concl = (concl_per / total_per * 100.0) if total_per else 0.0
    prev_total_per = (
        int(sum(para_int(v, 0) for v in col_series(df_per, "tempo_previsto_min").tolist()))
        if total_per
        else 0
    )

    # Tempo estudado NO PERÍODO (evolucao_tempo)
    df_t_u = pd.DataFrame()
    min_periodo = 0.0
    if not df_tempo.empty and "id_usuario" in df_tempo.columns:
        df_t_u = df_tempo[df_tempo["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_t_u.empty:
            df_t_u["_dt"] = parse_datas_series(col_series(df_t_u, "data_execucao"))
            df_t_u["_min"] = pd.to_numeric(
                col_series(df_t_u, "tempo_min").str.replace(",", ".", regex=False),
                errors="coerce",
            ).fillna(0.0)
            mask_t_per = (df_t_u["_dt"] >= pd.Timestamp(ini_periodo)) & (
                df_t_u["_dt"] <= pd.Timestamp(fim_periodo)
            )
            min_periodo = float(df_t_u.loc[mask_t_per, "_min"].sum())

    # Desempenho médio DO PERÍODO (evolucao_questoes)
    df_q_u = pd.DataFrame()
    ac_per, tot_q_per = 0, 0
    if not df_questoes.empty and "id_usuario" in df_questoes.columns:
        df_q_u = df_questoes[df_questoes["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        if not df_q_u.empty:
            df_q_u["_dt"] = parse_datas_series(col_series(df_q_u, "data_execucao"))
            df_q_u["_ac"] = pd.to_numeric(
                col_series(df_q_u, "acertos").str.replace(",", ".", regex=False),
                errors="coerce",
            ).fillna(0.0)
            df_q_u["_tot"] = pd.to_numeric(
                col_series(df_q_u, "total_questoes").str.replace(",", ".", regex=False),
                errors="coerce",
            ).fillna(0.0)
            mask_q_per = (df_q_u["_dt"] >= pd.Timestamp(ini_periodo)) & (
                df_q_u["_dt"] <= pd.Timestamp(fim_periodo)
            )
            ac_per = int(df_q_u.loc[mask_q_per, "_ac"].sum())
            tot_q_per = int(df_q_u.loc[mask_q_per, "_tot"].sum())

    desemp_val = f"{(ac_per / tot_q_per * 100.0):.1f}%" if tot_q_per > 0 else "—"
    desemp_sub = f"{ac_per}/{tot_q_per} questões no período" if tot_q_per > 0 else "Sem baterias no período"

    # Situação ("EM DIA" / "EM ATRASO")
    if total_per == 0:
        sit_html = '<span class="status-neon-neutro">SEM METAS</span>'
        sit_sub = f"Período: {ini_periodo.strftime('%d/%m')} a {fim_periodo.strftime('%d/%m')}"
    elif pend_per == 0:
        sit_html = '<span class="status-neon-ok">✓ EM DIA</span>'
        sit_sub = "Todas as metas concluídas"
    elif hoje > fim_periodo:
        sit_html = '<span class="status-neon-atraso">⚠ EM ATRASO</span>'
        sit_sub = f"Prazo venceu em {fim_periodo.strftime('%d/%m/%Y')} ({pend_per} pendente{'s' if pend_per > 1 else ''})"
    else:
        sit_html = '<span class="status-neon-ok">● EM DIA</span>'
        sit_sub = f"Dentro do prazo · limite {fim_periodo.strftime('%d/%m/%Y')}"

    # Alerta discreto caso haja metas vencidas de outras semanas
    atraso_anterior = 0
    if not minhas_todas.empty:
        for _, ra in minhas_todas[~minhas_todas["_done"]].iterrows():
            d_sem_a = parse_data(ra.get("_sem", ""))
            if d_sem_a and (d_sem_a + timedelta(days=6)) < hoje and str(ra.get("_sem", "")) != semana_sel:
                atraso_anterior += 1

    col_stats, col_pizza = st.columns([1.45, 1])
    with col_stats:
        alerta_ant_html = (
            f'<div style="margin-top:10px; font-size:0.78rem; color:#fda4af;">'
            f'⚠ Há <b style="color:#ff2e63; text-shadow:0 0 8px rgba(255,46,99,0.7);">{atraso_anterior}</b> '
            f'meta(s) pendente(s) vencida(s) em semana(s) anterior(es).'
            f"</div>"
            if atraso_anterior > 0
            else ""
        )
        st.markdown(
            f'<div class="metas-painel">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">'
            f'<span style="font-size:0.84rem; font-weight:700; color:#e2e8f0; text-transform:uppercase; letter-spacing:0.08em;">'
            f'📌 Resumo · {ini_periodo.strftime("%d/%m")} a {fim_periodo.strftime("%d/%m")}'
            f"</span>"
            f'<div style="text-align:right;">{sit_html}'
            f'<div style="font-size:0.72rem; color:#94a3b8; margin-top:4px;">{esc(sit_sub)}</div>'
            f"</div>"
            f"</div>"
            f'<div style="display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:10px;">'
            f'<div class="metas-mini-card">'
            f'<div class="metas-mini-label">Metas no período</div>'
            f'<div class="metas-mini-val">{total_per}</div>'
            f'<div class="metas-mini-sub">{concl_per} concluída(s) · {pend_per} pendente(s)</div>'
            f"</div>"
            f'<div class="metas-mini-card">'
            f'<div class="metas-mini-label">% Concluídas</div>'
            f'<div class="metas-mini-val">{pct_concl:.1f}%</div>'
            f'<div class="prog-bar-bg"><div class="prog-bar-fill" style="width:{min(100.0, pct_concl):.1f}%;"></div></div>'
            f"</div>"
            f'<div class="metas-mini-card">'
            f'<div class="metas-mini-label">Horas estudadas no período</div>'
            f'<div class="metas-mini-val">{esc(fmt_horas(min_periodo))}</div>'
            f'<div class="metas-mini-sub">Previsto nas metas: {esc(fmt_horas(prev_total_per))}</div>'
            f"</div>"
            f'<div class="metas-mini-card">'
            f'<div class="metas-mini-label">Desempenho médio</div>'
            f'<div class="metas-mini-val">{esc(desemp_val)}</div>'
            f'<div class="metas-mini-sub">{esc(desemp_sub)}</div>'
            f"</div>"
            f"</div>"
            f"{alerta_ant_html}"
            f"</div>",
            unsafe_allow_html=True,
        )

    with col_pizza:
        if total_per == 0:
            st.info("Nenhuma meta neste período para montar a distribuição por tipo.")
        else:
            nomes_tipo = {
                "teoria": "Teoria",
                "questoes": "Questões",
                "lei_seca": "Lei Seca",
                "discursiva": "Discursiva",
                "revisao": "Revisão",
                "flashcards": "Flashcards",
                "simulado": "Simulado",
            }
            cores_tipo = {
                "Teoria": "#38bdf8",
                "Questões": "#a78bfa",
                "Lei Seca": "#facc15",
                "Discursiva": "#f472b6",
                "Revisão": "#fb923c",
                "Flashcards": "#00f59b",
                "Simulado": "#ff3b5c",
            }
            tipos_s = (
                col_series(df_per, "tipo_meta")
                .str.lower()
                .replace("", "outro")
                .map(lambda k: nomes_tipo.get(k, k.replace("_", " ").title()))
            )
            cont_tipos = tipos_s.value_counts()
            labels_pz = cont_tipos.index.tolist()
            vals_pz = cont_tipos.values.tolist()
            cores_pz = [cores_tipo.get(lb, "#64748b") for lb in labels_pz]

            fig_pz = go.Figure(
                go.Pie(
                    labels=labels_pz,
                    values=vals_pz,
                    hole=0.56,
                    sort=True,
                    marker=dict(colors=cores_pz, line=dict(color="#0b1120", width=2.2)),
                    textinfo="label+percent",
                    textfont=dict(size=11, color="#f8fafc"),
                    hovertemplate="<b>%{label}</b><br>%{value} meta(s) (%{percent})<extra></extra>",
                )
            )
            fig_pz.update_layout(
                height=275,
                margin=dict(l=8, r=8, t=26, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e2e8f0", size=11),
                showlegend=False,
                title=dict(
                    text="Distribuição por tipo de meta",
                    x=0.5,
                    font=dict(size=12, color="#94a3b8"),
                ),
                annotations=[
                    dict(
                        text=f"<b>{total_per}</b><br><span style='font-size:10px;color:#94a3b8'>metas</span>",
                        x=0.5,
                        y=0.5,
                        font=dict(size=18, color="#f8fafc"),
                        showarrow=False,
                    )
                ],
                hoverlabel=dict(bgcolor="#0f172a", bordercolor="#38bdf8", font=dict(color="#f8fafc")),
            )
            st.plotly_chart(fig_pz, width="stretch")

    # Carrega disciplinas, cadernos, leis secas e config_metas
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

    # Carrega cadernos do concurso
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
            mapa_cadernos[cid] = {"disciplina": disc_c, "assunto": ass_c, "link": link_c}
            cadernos_lista.append((cid, f"{cid} — {disc_c} ({ass_c})" if ass_c else f"{cid} — {disc_c}"))
    cadernos_lista.sort(key=lambda x: x[0])

    # Carrega leis secas do concurso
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

    # Criação manual de meta (já salva na semana selecionada acima)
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
                                "semana_inicio": semana_sel,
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

    if minhas_todas.empty:
        st.info("Você ainda não tem metas registradas. Crie a primeira acima!")
        return

    c_fil, c_per = st.columns([2, 1.2])
    filtro_metas = c_fil.radio(
        "Mostrar",
        ["Pendentes", "Todas", "Concluídas"],
        horizontal=True,
        label_visibility="collapsed",
        key="radio_filtro_metas",
    )
    so_periodo = c_per.checkbox(
        "Filtrar cards pelo período acima",
        value=False,
        key="chk_so_periodo_metas",
    )

    minhas = df_per.copy() if so_periodo else minhas_todas.copy()
    if filtro_metas == "Pendentes":
        minhas = minhas[~minhas["_done"]]
    elif filtro_metas == "Concluídas":
        minhas = minhas[minhas["_done"]]

    if minhas.empty:
        st.info(f"Nenhuma meta em **{filtro_metas.lower()}** para esse filtro.")
        return

    tempo_por_meta: dict[str, int] = {}
    tempo_por_meta: dict[str, int] = {}
    tempo_por_ref: dict[str, int] = {}
    if not df_t_u.empty:
        if "id_meta" in df_t_u.columns:
            df_t_u["_m"] = col_series(df_t_u, "id_meta").apply(limpar_id)
            g_t = df_t_u[df_t_u["_m"] != ""].groupby("_m")["_min"].sum()
            tempo_por_meta = {k: int(round(v)) for k, v in g_t.items()}
        if "id_referencia" in df_t_u.columns:
            df_t_u["_ref"] = col_series(df_t_u, "id_referencia").apply(limpar_id)
            g_ref = df_t_u[df_t_u["_ref"] != ""].groupby("_ref")["_min"].sum()
            tempo_por_ref = {k: int(round(v)) for k, v in g_ref.items()}

    # Histórico de discursivas vinculadas por id_meta (último registro vence)
    df_discursivas = ler_aba("evolucao_discursivas")
    disc_por_meta: dict[str, dict] = {}
    if not df_discursivas.empty and "id_usuario" in df_discursivas.columns:
        df_d_u = df_discursivas[df_discursivas["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
        for _, rd in df_d_u.iterrows():
            m_id = limpar_id(rd.get("id_meta", ""))
            if not m_id:
                continue
            nf = para_float(rd.get("nota_final", ""))
            nm = para_float(rd.get("nota_maxima", ""))
            esp = str(rd.get("espelho_banca", "")).strip()
            corrigida = bool(nf is not None and nm is not None and nm > 0 and esp)
            disc_por_meta[m_id] = {
                "row": {col: str(rd.get(col, "")).strip() for col in df_discursivas.columns},
                "corrigida": corrigida,
                "nota_final": nf or 0.0,
                "nota_maxima": nm or 0.0,
                "pct": (nf / nm * 100.0) if corrigida else 0.0,
            }
            
    q_por_meta: dict[str, tuple[int, int]] = {}
    pend_revisao_por_caderno: dict[str, list[dict]] = {}
    if not df_q_u.empty:
        df_q_u["_m"] = col_series(df_q_u, "id_meta").apply(limpar_id)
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
        eh_discursiva = tipo_low == "discursiva"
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

        info_disc = ""
        if eh_discursiva and id_meta_raw and id_meta_raw in disc_por_meta:
            di = disc_por_meta[id_meta_raw]
            if di["corrigida"]:
                info_disc = f" · Nota: {di['nota_final']:.1f}/{di['nota_maxima']:.1f} ({di['pct']:.1f}%)"
            else:
                info_disc = " · Rascunho salvo (aguardando espelho)"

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
            f'<div class="kpi-sub">⏱ Previsto: {fmt_horas(prev_min)} · Registrado: {fmt_horas(feito_min)}{info_q}{info_disc}{info_conc}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if eh_discursiva:
            di_lbl = disc_por_meta.get(id_meta_raw)
            if di_lbl and di_lbl["corrigida"]:
                label_exp = f"📊 Ver correção ({di_lbl['nota_final']:.1f}/{di_lbl['nota_maxima']:.1f}) ou revisar"
            elif di_lbl:
                label_exp = "📝 Continuar rascunho / colar espelho e corrigir"
            else:
                label_exp = "✍️ Subir PDF/foto (OCR), revisar e corrigir discursiva"
        elif eh_questoes:
            label_exp = "📝 Registrar questões e tempo nesta meta" if not ja_done else "➕ Registrar nova bateria / revisão"
        else:
            label_exp = "⏱ Registrar tempo nesta meta" if not ja_done else "➕ Registrar tempo adicional"

        with st.expander(label_exp):
            if eh_discursiva:
                di_obj = disc_por_meta.get(id_meta_raw)
                _render_expander_discursiva(
                    user=user,
                    row_meta=row,
                    id_meta_raw=id_meta_raw,
                    key_suf=key_suf,
                    disc_meta=disc_meta,
                    id_alvo=id_alvo,
                    titulo_meta=titulo_meta,
                    instr_meta=instr_meta,
                    prev_min=prev_min,
                    semana_atual=semana_atual,
                    ja_done=ja_done,
                    disc_existente=(di_obj["row"] if di_obj else None),
                    tempo_por_ref=tempo_por_ref,
                )
            else:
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

def _seletor_disc_assunto(
    minhas_disc: pd.DataFrame,
    lista_mat: list[str],
    prefixo_key: str,
) -> tuple[str, str]:
    """Seletores fora do form para atualizar os assuntos assim que a disciplina mudar."""
    c1, c2 = st.columns([1.2, 2])
    disc_sel = c1.selectbox("Disciplina", lista_mat, key=f"{prefixo_key}_disc")
    opcoes_assunto: list[tuple[str, str]] = [("", "— Geral / sem aula específica —")]
    if (
        not minhas_disc.empty
        and {"disciplina", "id_assunto", "assunto_titulo"}.issubset(minhas_disc.columns)
    ):
        df_sub = minhas_disc[minhas_disc["disciplina"] == disc_sel]
        for _, r in df_sub.iterrows():
            aid = limpar_id(r.get("id_assunto", ""))
            tit = str(r.get("assunto_titulo", "")).strip()
            if aid and tit:
                opcoes_assunto.append((aid, tit))

    mapa_lbl = {aid: tit for aid, tit in opcoes_assunto}
    id_assunto_sel = c2.selectbox(
        "Assunto / Aula (opcional)",
        options=[aid for aid, _ in opcoes_assunto],
        format_func=lambda aid: mapa_lbl.get(aid, aid),
        key=f"{prefixo_key}_assunto",
    )
    return disc_sel, id_assunto_sel

def aba_discursivas(user: dict):
    st.subheader("Discursivas")
    st.caption(
        "Escolha uma questão já feita para ler sua resposta, o espelho da banca, "
        "a correção e as recomendações."
    )

    df_disc_ev = ler_aba("evolucao_discursivas")
    if df_disc_ev.empty or "id_usuario" not in df_disc_ev.columns:
        st.info("Você ainda não tem discursivas registradas. Elas aparecerão aqui automaticamente.")
        return

    df_u = df_disc_ev[df_disc_ev["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
    if df_u.empty:
        st.info("Nenhuma discursiva encontrada para o seu usuário.")
        return

    # Padronização das colunas
    df_u["_id"] = col_series(df_u, "id_discursiva").apply(limpar_id)
    df_u["_dt"] = parse_datas_series(col_series(df_u, "data_execucao"))
    df_u["_disc"] = col_series(df_u, "disciplina").replace("", "Sem disciplina")
    df_u["_assunto"] = col_series(df_u, "id_assunto").apply(limpar_id)
    df_u["_sim"] = col_series(df_u, "id_simulado").apply(limpar_id)
    df_u["_enunc"] = col_series(df_u, "enunciado")
    df_u["_resp"] = col_series(df_u, "resposta_usuario")
    df_u["_espelho"] = col_series(df_u, "espelho_banca")
    df_u["_fb"] = col_series(df_u, "feedback_ia")
    df_u["_erros_raw"] = col_series(df_u, "erros_ia_json")
    df_u["_nota"] = pd.to_numeric(
        col_series(df_u, "nota_final").str.replace(",", ".", regex=False),
        errors="coerce",
    )
    df_u["_max"] = pd.to_numeric(
        col_series(df_u, "nota_maxima").str.replace(",", ".", regex=False),
        errors="coerce",
    )
    df_u["_tempo"] = pd.to_numeric(
        col_series(df_u, "tempo_min").str.replace(",", ".", regex=False),
        errors="coerce",
    ).fillna(0.0)
    df_u["_corrigida"] = (
        df_u["_nota"].notna() & (df_u["_max"] > 0) & (df_u["_espelho"] != "")
    )
    df_u["_pct"] = df_u.apply(
        lambda r: (r["_nota"] / r["_max"] * 100.0) if r["_corrigida"] else None,
        axis=1,
    )
    df_u = df_u.sort_values(["_dt", "_id"], ascending=[False, False]).reset_index(drop=True)

    # Link opcional para o caderno no TEC (se id_assunto estiver cadastrado)
    mapa_links: dict[str, str] = {}
    df_cad = ler_aba("caderno_questoes")
    if not df_cad.empty and "id_caderno" in df_cad.columns:
        df_cad_filt = df_cad
        if "id_concurso" in df_cad.columns:
            df_cad_filt = df_cad[
                df_cad["id_concurso"].apply(limpar_id) == limpar_id(user["id_concurso"])
            ]
        for _, rc in df_cad_filt.iterrows():
            cid = limpar_id(rc.get("id_caderno", ""))
            lnk = url_segura(str(rc.get("link_tec", "")).strip())
            if cid and lnk:
                mapa_links[cid] = lnk

    # Filtros: Disciplina + Status
    c_disc, c_stat = st.columns([1.6, 1])
    disciplinas = ["Todas"] + sorted(df_u["_disc"].unique().tolist())
    disc_sel = c_disc.selectbox("Disciplina", disciplinas, key="disc_simples_mat")
    status_sel = c_stat.selectbox(
        "Status",
        ["Todas", "Corrigidas", "Aguardando espelho"],
        key="disc_simples_status",
    )

    df_filt = df_u.copy()
    if disc_sel != "Todas":
        df_filt = df_filt[df_filt["_disc"] == disc_sel]
    if status_sel == "Corrigidas":
        df_filt = df_filt[df_filt["_corrigida"]]
    elif status_sel == "Aguardando espelho":
        df_filt = df_filt[~df_filt["_corrigida"]]

    if df_filt.empty:
        st.info("Nenhuma discursiva encontrada para esse filtro.")
        return

    # Escolha da questão
    labels_q: dict[str, str] = {}
    for _, row in df_filt.iterrows():
        dt_s = row["_dt"].strftime("%d/%m/%Y") if pd.notna(row["_dt"]) else "Sem data"
        nota_s = (
            f"{row['_nota']:.1f}/{row['_max']:.1f} ({row['_pct']:.0f}%)"
            if row["_corrigida"]
            else "Aguardando espelho"
        )
        ref_extra = ""
        if row["_sim"]:
            ref_extra = f" · Sim. {row['_sim']}"
        elif row["_assunto"]:
            ref_extra = f" · {row['_assunto']}"
        labels_q[row["_id"]] = f"{dt_s} | {row['_disc']}{ref_extra} — {nota_s}"

    id_sel = st.selectbox(
        "Escolha a questão:",
        options=df_filt["_id"].tolist(),
        format_func=lambda x: labels_q.get(x, x),
        key="disc_simples_sel",
    )
    r = df_filt[df_filt["_id"] == id_sel].iloc[0]

    # Resumo da questão selecionada
    eh_corr = bool(r["_corrigida"])
    badge_cls = "badge-meta badge-done" if eh_corr else "badge-meta"
    badge_txt = (
        f"CORRIGIDA · {r['_nota']:.1f}/{r['_max']:.1f} ({r['_pct']:.1f}%)"
        if eh_corr
        else "RASCUNHO · AGUARDANDO ESPELHO"
    )
    dt_str = r["_dt"].strftime("%d/%m/%Y") if pd.notna(r["_dt"]) else "—"
    tempo_str = fmt_horas(r["_tempo"]) if r["_tempo"] > 0 else "—"
    detalhe_ref = ""
    if r["_sim"]:
        detalhe_ref += f" · Simulado: {esc(r['_sim'])}"
    if r["_assunto"]:
        detalhe_ref += f" · Assunto/Caderno: {esc(r['_assunto'])}"
    href_tec = mapa_links.get(r["_assunto"], "")
    link_html = (
        f' · <a class="checklist-link" href="{href_tec}" target="_blank" rel="noopener noreferrer">Abrir no TEC ↗</a>'
        if href_tec
        else ""
    )

    st.markdown(
        f'<div class="meta-card{" done" if eh_corr else ""}">'
        f'<span class="{badge_cls}">{esc(badge_txt)}</span>'
        f'<div style="font-size:1.12rem; font-weight:700; color:#f8fafc;">'
        f'{esc(r["_disc"])}'
        f"</div>"
        f'<div class="kpi-sub">📅 {dt_str} · ⏱ {tempo_str}{detalhe_ref}{link_html}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # 1. Enunciado
    st.markdown("#### Enunciado")
    enunc_txt = str(r["_enunc"]).strip() or "— Enunciado não informado —"
    st.markdown(
        f'<div class="flashcard-box">'
        f'<div class="flashcard-text" style="font-size:0.95rem; white-space:pre-wrap;">{esc(enunc_txt)}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # 2. Sua resposta × Espelho da banca (lado a lado)
    col_resp, col_esp = st.columns(2)
    with col_resp:
        st.markdown("#### O que você escreveu")
        resp_txt = str(r["_resp"]).strip() or "— Resposta não registrada —"
        st.markdown(
            f'<div class="flashcard-box">'
            f'<div class="flashcard-text" style="font-size:0.95rem; white-space:pre-wrap;">{esc(resp_txt)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    with col_esp:
        st.markdown("#### Espelho da banca")
        esp_txt = str(r["_espelho"]).strip() or "— Espelho ainda não cadastrado —"
        st.markdown(
            f'<div class="flashcard-answer">'
            f'<div class="flashcard-text" style="font-size:0.95rem; white-space:pre-wrap;">{esc(esp_txt)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    # 3. Correção geral da IA
    st.markdown("#### Correção da IA")
    fb_txt = str(r["_fb"]).strip()
    if fb_txt:
        st.markdown(
            f'<div class="flashcard-box">'
            f'<div class="flashcard-text" style="font-size:0.95rem; white-space:pre-wrap;">{esc(fb_txt)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        st.info("Esta questão ainda não recebeu correção da IA.")

    # 4. Recomendações e pontos de melhoria
    erros_lista = parse_erros_json(r["_erros_raw"])
    st.markdown(f"#### Recomendações e pontos de melhoria ({len(erros_lista)})")
    if not erros_lista:
        st.info("Nenhuma recomendação estruturada registrada para esta questão.")
        return

    erros_ord = sorted(
        erros_lista,
        key=lambda e: para_float(e.get("impacto_pontos", 0), 0.0) or 0.0,
        reverse=True,
    )
    for idx_e, err in enumerate(erros_ord, start=1):
        cat_raw = str(err.get("categoria", "")).strip().lower()
        cat_lbl = CAT_ERRO_DISC.get(cat_raw, str(err.get("categoria", "Outro")).strip() or "Outro")
        imp = max(0.0, para_float(err.get("impacto_pontos", 0), 0.0) or 0.0)
        trecho = str(err.get("trecho_aluno", "")).strip() or "—"
        explic = str(err.get("explicacao", "")).strip() or "—"
        sugest = str(err.get("sugestao_correcao", "")).strip() or "—"

        st.markdown(
            f'<div class="flashcard-box erro">'
            f'<span class="badge-meta badge-err">{idx_e}. {esc(cat_lbl)} · −{imp:.1f} pts</span>'
            f'<div class="kpi-sub" style="margin-top:8px;"><b>Trecho / omissão:</b> {esc(trecho)}</div>'
            f'<div class="kpi-sub" style="margin-top:6px;"><b>O que ajustar:</b> {esc(explic)}</div>'
            f'<div class="kpi-sub" style="margin-top:6px; color:#a7f3d0;"><b>Recomendação:</b> {esc(sugest)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

def aba_revisao_ativa(user: dict):
    st.subheader("Revisão Ativa & Caderno de Erros")
    st.caption(
        "Crie flashcards, registre seus erros para não repeti-los e revise no ritmo certo "
        "(tudo salvo na aba `flashcards`)."
    )

    hoje = date.today()
    df_disc = ler_disciplinas_norm()
    minhas_disc = (
        df_disc[df_disc["id_concurso"] == user["id_concurso"]].copy()
        if not df_disc.empty and "id_concurso" in df_disc.columns
        else pd.DataFrame()
    )
    lista_mat = (
        sorted(minhas_disc["disciplina"].replace("", pd.NA).dropna().unique().tolist())
        if not minhas_disc.empty and "disciplina" in minhas_disc.columns
        else []
    )
    opcoes_mat = lista_mat if lista_mat else ["Geral"]
    mapa_assunto = (
        dict(zip(minhas_disc["id_assunto"], minhas_disc["assunto_titulo"]))
        if not minhas_disc.empty and {"id_assunto", "assunto_titulo"}.issubset(minhas_disc.columns)
        else {}
    )

    df_fc = ler_aba("flashcards")
    df_meu = pd.DataFrame()
    if not df_fc.empty and "id_usuario" in df_fc.columns:
        df_meu = df_fc[df_fc["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()

    if not df_meu.empty:
        df_meu["_id"] = col_series(df_meu, "id_card").apply(limpar_id)
        df_meu["_disc"] = col_series(df_meu, "disciplina").replace("", "Geral")
        df_meu["_assunto_id"] = col_series(df_meu, "id_assunto").apply(limpar_id)
        df_meu["_origem"] = col_series(df_meu, "origem").str.lower()
        df_meu["_eh_erro"] = df_meu["_origem"].apply(eh_card_erro)
        df_meu["_frente"] = col_series(df_meu, "frente")
        df_meu["_verso"] = col_series(df_meu, "verso")
        df_meu["_nivel"] = col_series(df_meu, "nivel_dominio").apply(lambda v: clamp_int(para_int(v, 0), 0, 5))
        df_meu["_reps"] = col_series(df_meu, "repeticoes").apply(lambda v: max(0, para_int(v, 0)))
        df_meu["_prox_dt"] = col_series(df_meu, "data_proxima_revisao").apply(parse_data)
        df_meu["_criado"] = col_series(df_meu, "criado_em")
        df_meu["_vencido"] = df_meu["_prox_dt"].apply(lambda d: d is None or d <= hoje)

        total_cards = len(df_meu)
        pendentes_hoje = int(df_meu["_vencido"].sum())
        total_erros = int(df_meu["_eh_erro"].sum())
        dominados = int((df_meu["_nivel"] >= 4).sum())
    else:
        total_cards = pendentes_hoje = total_erros = dominados = 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_card("Para revisar hoje", str(pendentes_hoje), "Vencidos ou sem data")
    with k2:
        render_card("Total de cards", str(total_cards), "No seu acervo")
    with k3:
        render_card("Erros registrados", str(total_erros), "Caderno de erros ativo")
    with k4:
        render_card("Dominados (nível 4–5)", str(dominados), "Intervalos longos")

    sub_rev, sub_erro, sub_novo, sub_acervo = st.tabs(
        ["🔁 Revisar Agora", "❌ Registrar Erro", "➕ Novo Flashcard", "📚 Caderno de Erros & Acervo"]
    )

    # ------------------------------------------------------------------
    # SUB-ABA 1: FILA DE REVISÃO ATIVA (REPETIÇÃO ESPAÇADA)
    # ------------------------------------------------------------------
    with sub_rev:
        if df_meu.empty:
            st.info(
                "Você ainda não tem flashcards nem erros cadastrados. "
                "Use **❌ Registrar Erro** ou **➕ Novo Flashcard** ao lado para começar!"
            )
        else:
            pulados = st.session_state.setdefault("rev_pulados", [])
            fc1, fc2, fc3 = st.columns([1.6, 1.6, 1.3])
            escopo = fc1.selectbox(
                "O que revisar",
                ["Tudo", "Somente Erros", "Somente Flashcards"],
                key="rev_escopo",
            )
            discs_exist = ["Todas"] + sorted(df_meu["_disc"].unique().tolist())
            disc_f = fc2.selectbox("Disciplina", discs_exist, key="rev_disc")
            treino_livre = fc3.checkbox(
                "Incluir não vencidos",
                value=False,
                key="rev_livre",
                help="Permite treinar mesmo quando todos os cards de hoje já foram revisados.",
            )

            fila = df_meu.copy()
            if escopo == "Somente Erros":
                fila = fila[fila["_eh_erro"]]
            elif escopo == "Somente Flashcards":
                fila = fila[~fila["_eh_erro"]]
            if disc_f != "Todas":
                fila = fila[fila["_disc"] == disc_f]
            if not treino_livre:
                fila = fila[fila["_vencido"]]

            if fila.empty:
                st.success("🎉 Tudo revisado por aqui com os filtros atuais!")
                if not treino_livre and total_cards > 0:
                    st.caption("Marque **Incluir não vencidos** acima se quiser fazer um treino livre.")
            else:
                fila_restante = fila[~fila["_id"].isin(pulados)].copy()
                if fila_restante.empty:
                    st.info("Você pulou todos os cards desta fila.")
                    if st.button("↩️ Voltar aos cards pulados", key="rev_reset_pulados"):
                        st.session_state["rev_pulados"] = []
                        st.rerun()
                else:
                    fila_restante["_prox_sort"] = fila_restante["_prox_dt"].apply(lambda d: d or date.min)
                    fila_restante = fila_restante.sort_values(
                        ["_prox_sort", "_nivel", "_criado"],
                        ascending=[True, True, True],
                    )
                    card = fila_restante.iloc[0]
                    cid = card["_id"]
                    eh_erro = bool(card["_eh_erro"])
                    nivel_atual = int(card["_nivel"])
                    reps_atuais = int(card["_reps"])
                    assunto_txt = mapa_assunto.get(card["_assunto_id"], "")
                    prox_str = card["_prox_dt"].strftime("%d/%m/%Y") if card["_prox_dt"] else "hoje"

                    st.caption(
                        f"**{len(fila_restante)}** card(s) restante(s) na fila · "
                        f"Nível **{nivel_atual}/5** · **{reps_atuais}** revisão(ões) · "
                        f"Previsto: {prox_str}"
                    )

                    badge_cls = "badge-meta badge-err" if eh_erro else "badge-meta"
                    box_cls = "flashcard-box erro" if eh_erro else "flashcard-box"
                    sub_assunto = f'<div class="flashcard-sub">{esc(assunto_txt)}</div>' if assunto_txt else ""
                    rot_frente = "PEGADINHA / O QUE EU ERREI" if eh_erro else "PERGUNTA (FRENTE)"
                    st.markdown(
                        f'<div class="{box_cls}">'
                        f'<span class="{badge_cls}">{esc(rotulo_origem(card["_origem"]))} · {esc(card["_disc"])}</span>'
                        f"{sub_assunto}"
                        f'<div class="kpi-label" style="margin-top:12px;">{rot_frente}</div>'
                        f'<div class="flashcard-text">{esc(card["_frente"])}</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                    show_key = f"rev_show_{cid}"
                    mostrando = st.session_state.get(show_key, False)

                    if not mostrando:
                        cb1, cb2 = st.columns([3, 1])
                        if cb1.button("👁️ Mostrar resposta", type="primary", width="stretch", key=f"btn_rev_show_{cid}"):
                            st.session_state[show_key] = True
                            st.rerun()
                        if cb2.button("⏭️ Pular", width="stretch", key=f"btn_rev_skip_{cid}"):
                            pulados.append(cid)
                            st.session_state["rev_pulados"] = pulados
                            st.rerun()
                    else:
                        rot_verso = "REGRA CORRETA / COMO NÃO REPETIR" if eh_erro else "RESPOSTA (VERSO)"
                        st.markdown(
                            f'<div class="flashcard-answer">'
                            f'<div class="kpi-label" style="color:#6ee7b7;">{rot_verso}</div>'
                            f'<div class="flashcard-text">{esc(card["_verso"])}</div>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )

                        # Calcula prévia dos dias de cada botão
                        _, _, dt_e = calcular_proxima_revisao(nivel_atual, reps_atuais, "errei")
                        _, _, dt_d = calcular_proxima_revisao(nivel_atual, reps_atuais, "dificil")
                        _, _, dt_b = calcular_proxima_revisao(nivel_atual, reps_atuais, "bom")
                        _, _, dt_f = calcular_proxima_revisao(nivel_atual, reps_atuais, "facil")
                        d_e = (parse_data(dt_e) - hoje).days
                        d_d = (parse_data(dt_d) - hoje).days
                        d_b = (parse_data(dt_b) - hoje).days
                        d_f = (parse_data(dt_f) - hoje).days

                        opcoes_av = [
                            ("errei", f"❌ Errei ({d_e}d)"),
                            ("dificil", f"🟠 Difícil ({d_d}d)"),
                            ("bom", f"🟢 Bom ({d_b}d)"),
                            ("facil", f"🚀 Fácil ({d_f}d)"),
                        ]
                        cols_av = st.columns(4)
                        escolha_av = None
                        for col_b, (cod_av, lbl_av) in zip(cols_av, opcoes_av):
                            if col_b.button(lbl_av, width="stretch", key=f"btn_av_{cod_av}_{cid}"):
                                escolha_av = cod_av

                        if escolha_av:
                            try:
                                novo_nv, novas_rp, nova_dt = calcular_proxima_revisao(
                                    nivel_atual, reps_atuais, escolha_av
                                )
                                reg_upd = {
                                    "id_card": cid,
                                    "id_usuario": user["id_usuario"],
                                    "id_concurso": limpar_id(card.get("id_concurso", user["id_concurso"])),
                                    "disciplina": card["_disc"],
                                    "id_assunto": card["_assunto_id"],
                                    "origem": card["_origem"],
                                    "frente": card["_frente"],
                                    "verso": card["_verso"],
                                    "nivel_dominio": novo_nv,
                                    "repeticoes": novas_rp,
                                    "data_proxima_revisao": nova_dt,
                                    "criado_em": card["_criado"],
                                }
                                upsert_por_chave("flashcards", "id_card", cid, reg_upd)
                                st.session_state.pop(show_key, None)
                                st.toast(
                                    f"Revisão salva! Próxima revisão em {parse_data(nova_dt).strftime('%d/%m/%Y')}."
                                )
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Erro ao salvar revisão: {exc}")

    # ------------------------------------------------------------------
    # SUB-ABA 2: REGISTRAR ERRO (CADERNO DE ERROS)
    # ------------------------------------------------------------------
    with sub_erro:
        st.caption(
            "Registre a armadilha onde você escorregou e a regra exata para não errar novamente. "
            "Ele entra imediatamente na fila de **Revisar Agora**."
        )
        disc_err, assunto_err = _seletor_disc_assunto(minhas_disc, opcoes_mat, "err")
        with st.form("form_reg_erro", clear_on_submit=True):
            c_o, c_h = st.columns([2, 1.2])
            origem_err = c_o.selectbox(
                "Onde ocorreu o erro",
                ORIGENS_ERRO,
                format_func=rotulo_origem,
                key="err_origem",
            )
            revisar_hoje_err = c_h.checkbox("Colocar para revisar hoje", value=True, key="err_hoje")
            frente_err = st.text_area(
                "O que você errou / Pegadinha da banca (Frente)",
                placeholder="Ex.: Marquei que a inexigibilidade é rol taxativo na Lei 14.133/2021.",
                height=95,
                key="err_frente",
            )
            verso_err = st.text_area(
                "Regra correta / Como não errar de novo (Verso)",
                placeholder="Ex.: Na Lei 14.133, inexigibilidade (art. 74) tem rol EXEMPLIFICATIVO; dispensa (art. 75) tem rol TAXATIVO.",
                height=110,
                key="err_verso",
            )
            salvar_err = st.form_submit_button("💾 Registrar erro no caderno", type="primary", width="stretch")

        if salvar_err:
            if not frente_err.strip() or not verso_err.strip():
                st.warning("Preencha tanto o que você errou (Frente) quanto a regra correta (Verso).")
            else:
                try:
                    dt_prox = hoje.isoformat() if revisar_hoje_err else (hoje + timedelta(days=1)).isoformat()
                    anexar_linhas(
                        "flashcards",
                        [
                            {
                                "id_card": novo_id("CRD"),
                                "id_usuario": user["id_usuario"],
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_err,
                                "id_assunto": assunto_err,
                                "origem": origem_err,
                                "frente": frente_err.strip(),
                                "verso": verso_err.strip(),
                                "nivel_dominio": 0,
                                "repeticoes": 0,
                                "data_proxima_revisao": dt_prox,
                                "criado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            }
                        ],
                    )
                    st.success("Erro registrado e adicionado à sua revisão ativa!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao registrar na planilha: {exc}")

    # ------------------------------------------------------------------
    # SUB-ABA 3: NOVO FLASHCARD MANUAL
    # ------------------------------------------------------------------
    with sub_novo:
        st.caption("Crie flashcards de teoria, lei seca ou anotações livres.")
        disc_fc, assunto_fc = _seletor_disc_assunto(minhas_disc, opcoes_mat, "fc")
        with st.form("form_novo_fc", clear_on_submit=True):
            c_o, c_h = st.columns([2, 1.2])
            origem_fc = c_o.selectbox(
                "Origem",
                ORIGENS_MANUAL,
                format_func=rotulo_origem,
                key="fc_origem",
            )
            revisar_hoje_fc = c_h.checkbox("Disponível para revisar hoje", value=True, key="fc_hoje")
            frente_fc = st.text_area(
                "Frente (pergunta / gatilho de memória)",
                placeholder="Ex.: Quais são os princípios expressos do art. 37, caput, da CF/88?",
                height=95,
                key="fc_frente",
            )
            verso_fc = st.text_area(
                "Verso (resposta objetiva)",
                placeholder="Ex.: LIMPE — Legalidade, Impessoalidade, Moralidade, Publicidade e Eficiência.",
                height=110,
                key="fc_verso",
            )
            salvar_fc = st.form_submit_button("💾 Salvar flashcard", type="primary", width="stretch")

        if salvar_fc:
            if not frente_fc.strip() or not verso_fc.strip():
                st.warning("Preencha a frente e o verso do flashcard.")
            else:
                try:
                    dt_prox = hoje.isoformat() if revisar_hoje_fc else (hoje + timedelta(days=1)).isoformat()
                    anexar_linhas(
                        "flashcards",
                        [
                            {
                                "id_card": novo_id("CRD"),
                                "id_usuario": user["id_usuario"],
                                "id_concurso": user["id_concurso"],
                                "disciplina": disc_fc,
                                "id_assunto": assunto_fc,
                                "origem": origem_fc,
                                "frente": frente_fc.strip(),
                                "verso": verso_fc.strip(),
                                "nivel_dominio": 0,
                                "repeticoes": 0,
                                "data_proxima_revisao": dt_prox,
                                "criado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            }
                        ],
                    )
                    st.success("Flashcard criado com sucesso!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao salvar flashcard: {exc}")

    # ------------------------------------------------------------------
    # SUB-ABA 4: CADERNO DE ERROS & ACERVO (CONSULTA, BUSCA, EDIÇÃO)
    # ------------------------------------------------------------------
    with sub_acervo:
        if df_meu.empty:
            st.info("Seu acervo ainda está vazio.")
            return

        af1, af2, af3, af4 = st.columns([1.2, 1.4, 1.2, 1.6])
        tipo_ac = af1.selectbox("Mostrar", ["Somente Erros", "Todos", "Somente Flashcards"], key="ac_tipo")
        disc_ac = af2.selectbox(
            "Disciplina",
            ["Todas"] + sorted(df_meu["_disc"].unique().tolist()),
            key="ac_disc",
        )
        status_ac = af3.selectbox(
            "Status",
            ["Todos", "Vencidos hoje", "A vencer", "Dominados (4–5)"],
            key="ac_status",
        )
        busca_ac = af4.text_input("Buscar texto", placeholder="Palavra-chave...", key="ac_busca").strip().lower()

        df_view = df_meu.copy()
        if tipo_ac == "Somente Erros":
            df_view = df_view[df_view["_eh_erro"]]
        elif tipo_ac == "Somente Flashcards":
            df_view = df_view[~df_view["_eh_erro"]]
        if disc_ac != "Todas":
            df_view = df_view[df_view["_disc"] == disc_ac]
        if status_ac == "Vencidos hoje":
            df_view = df_view[df_view["_vencido"]]
        elif status_ac == "A vencer":
            df_view = df_view[~df_view["_vencido"]]
        elif status_ac == "Dominados (4–5)":
            df_view = df_view[df_view["_nivel"] >= 4]
        if busca_ac:
            df_view["_assunto_nome"] = df_view["_assunto_id"].map(mapa_assunto).fillna("")
            mascara_txt = (
                df_view["_frente"].str.lower().str.contains(busca_ac, regex=False)
                | df_view["_verso"].str.lower().str.contains(busca_ac, regex=False)
                | df_view["_assunto_nome"].str.lower().str.contains(busca_ac, regex=False)
            )
            df_view = df_view[mascara_txt]

        if df_view.empty:
            st.info("Nenhum registro encontrado para os filtros aplicados.")
            return

        df_view = df_view.sort_values(["_vencido", "_nivel", "_criado"], ascending=[False, True, False])
        df_tabela = pd.DataFrame(
            {
                "Origem": df_view["_origem"].apply(rotulo_origem),
                "Disciplina": df_view["_disc"],
                "Assunto": df_view["_assunto_id"].map(mapa_assunto).fillna(""),
                "Frente / Erro": df_view["_frente"],
                "Verso / Regra correta": df_view["_verso"],
                "Nível": df_view["_nivel"].apply(lambda n: f"{n}/5"),
                "Reps": df_view["_reps"],
                "Próxima revisão": df_view["_prox_dt"].apply(lambda d: d.strftime("%d/%m/%Y") if d else "Hoje"),
            }
        )
        st.caption(f"Exibindo **{len(df_tabela)}** registro(s).")
        st.dataframe(df_tabela, width="stretch", hide_index=True)

        with st.expander("✏️ Editar ou excluir um registro"):
            opcoes_ids = df_view["_id"].tolist()
            mapa_prev = {
                r["_id"]: f"[{rotulo_origem(r['_origem'])}] {r['_disc']} — {r['_frente'][:65]}"
                for _, r in df_view.iterrows()
            }
            cid_ed = st.selectbox(
                "Selecione o registro",
                options=opcoes_ids,
                format_func=lambda x: mapa_prev.get(x, x),
                key="ac_sel_edit",
            )
            row_ed = df_view[df_view["_id"] == cid_ed].iloc[0]
            opcoes_orig = list(ORIGENS_CARD.keys())
            if row_ed["_origem"] and row_ed["_origem"] not in opcoes_orig:
                opcoes_orig.append(row_ed["_origem"])

            with st.form(key=f"form_edit_card_{cid_ed}"):
                ce1, ce2, ce3 = st.columns([1.4, 1.4, 1])
                orig_ed = ce1.selectbox(
                    "Origem",
                    opcoes_orig,
                    index=opcoes_orig.index(row_ed["_origem"]) if row_ed["_origem"] in opcoes_orig else 0,
                    format_func=rotulo_origem,
                )
                dt_ed = ce2.date_input(
                    "Próxima revisão",
                    value=row_ed["_prox_dt"] or hoje,
                )
                nv_ed = ce3.number_input("Nível (0–5)", min_value=0, max_value=5, value=int(row_ed["_nivel"]))
                frente_ed = st.text_area("Frente / Erro", value=row_ed["_frente"], height=85)
                verso_ed = st.text_area("Verso / Regra correta", value=row_ed["_verso"], height=100)
                salvar_ed = st.form_submit_button("💾 Salvar alterações", type="primary", width="stretch")

            if salvar_ed:
                if not frente_ed.strip() or not verso_ed.strip():
                    st.warning("Frente e verso não podem ficar vazios.")
                else:
                    try:
                        upsert_por_chave(
                            "flashcards",
                            "id_card",
                            cid_ed,
                            {
                                "id_card": cid_ed,
                                "id_usuario": user["id_usuario"],
                                "id_concurso": limpar_id(row_ed.get("id_concurso", user["id_concurso"])),
                                "disciplina": row_ed["_disc"],
                                "id_assunto": row_ed["_assunto_id"],
                                "origem": orig_ed,
                                "frente": frente_ed.strip(),
                                "verso": verso_ed.strip(),
                                "nivel_dominio": int(nv_ed),
                                "repeticoes": int(row_ed["_reps"]),
                                "data_proxima_revisao": dt_ed.isoformat(),
                                "criado_em": row_ed["_criado"],
                            },
                        )
                        st.success("Registro atualizado!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao atualizar: {exc}")

            cd1, cd2 = st.columns([2, 1])
            conf_del = cd1.checkbox("Confirmar exclusão definitiva deste registro", key=f"chk_del_{cid_ed}")
            if cd2.button("🗑️ Excluir", width="stretch", key=f"btn_del_{cid_ed}"):
                if not conf_del:
                    st.warning("Marque a caixa de confirmação antes de excluir.")
                else:
                    try:
                        excluir_por_chave("flashcards", "id_card", cid_ed)
                        st.success("Registro excluído.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao excluir: {exc}")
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

def _render_painel_discursivas(user: dict, periodo: str, dt_corte: pd.Timestamp | None):
    st.markdown("#### Indicador de Discursivas")
    df_disc_ev = ler_aba("evolucao_discursivas")
    if df_disc_ev.empty or "id_usuario" not in df_disc_ev.columns:
        st.info("Quando você salvar e corrigir discursivas pela aba **Metas**, o painel exclusivo delas aparecerá aqui.")
        return

    df_d_all = df_disc_ev[df_disc_ev["id_usuario"].apply(limpar_cpf) == user["id_usuario"]].copy()
    if df_d_all.empty:
        st.info("Você ainda não registrou nenhuma discursiva.")
        return

    df_d_all["data_dt"] = parse_datas_series(col_series(df_d_all, "data_execucao"))
    df_d_all["nota_num"] = pd.to_numeric(
        col_series(df_d_all, "nota_final").str.replace(",", ".", regex=False),
        errors="coerce",
    )
    df_d_all["max_num"] = pd.to_numeric(
        col_series(df_d_all, "nota_maxima").str.replace(",", ".", regex=False),
        errors="coerce",
    )
    df_d_all["tempo_num"] = pd.to_numeric(
        col_series(df_d_all, "tempo_min").str.replace(",", ".", regex=False),
        errors="coerce",
    ).fillna(0.0)
    df_d_all["disciplina_limpa"] = col_series(df_d_all, "disciplina").replace("", "Sem disciplina")
    df_d_all["corrigida"] = df_d_all["nota_num"].notna() & (df_d_all["max_num"] > 0)
    df_d_all["pct_nota"] = df_d_all.apply(
        lambda r: (r["nota_num"] / r["max_num"] * 100.0) if r["corrigida"] else None,
        axis=1,
    )

    df_d = df_d_all[df_d_all["data_dt"] >= dt_corte].copy() if dt_corte is not None else df_d_all.copy()
    if df_d.empty:
        st.info(f"Nenhuma discursiva registrada em **{periodo}**. Selecione **Tudo** acima para ver o histórico.")
        return

    df_corr = df_d[df_d["corrigida"]].sort_values("data_dt").copy()
    qtd_corr = len(df_corr)
    qtd_pend = int((~df_d["corrigida"]).sum())
    tempos_validos = df_d[df_d["tempo_num"] > 0]["tempo_num"]
    tempo_medio = float(tempos_validos.mean()) if not tempos_validos.empty else 0.0

    d1, d2, d3, d4 = st.columns(4)
    if qtd_corr > 0:
        media_norm = float(df_corr["pct_nota"].mean())
        soma_n = float(df_corr["nota_num"].sum())
        soma_m = float(df_corr["max_num"].sum())
        media_pond = (soma_n / soma_m * 100.0) if soma_m > 0 else 0.0
        ultima = df_corr.iloc[-1]
        ult_txt = f"{ultima['nota_num']:.1f}/{ultima['max_num']:.1f}"
        if qtd_corr >= 2:
            ant_media = float(df_corr.iloc[:-1]["pct_nota"].mean())
            delta_pp = float(ultima["pct_nota"]) - ant_media
            sinal = "+" if delta_pp >= 0 else ""
            ult_sub = f"{ultima['pct_nota']:.1f}% ({sinal}{delta_pp:.1f} p.p. vs. média ant.)"
        else:
            ult_sub = f"{ultima['pct_nota']:.1f}% · {ultima['disciplina_limpa']}"
        with d1:
            render_card("Aproveitamento médio", f"{media_norm:.1f}%", f"Ponderado: {media_pond:.1f}% ({qtd_corr} prova(s))")
        with d2:
            render_card("Última nota", ult_txt, ult_sub)
    else:
        with d1:
            render_card("Aproveitamento médio", "—", "Sem discursivas corrigidas")
        with d2:
            render_card("Última nota", "—", "Cole o espelho na aba Metas")

    with d3:
        render_card("Corrigidas / Pendentes", f"{qtd_corr} / {qtd_pend}", "Pendentes aguardam espelho")
    with d4:
        render_card(
            "Tempo médio / redação",
            fmt_horas(tempo_medio) if tempo_medio > 0 else "—",
            "Ritmo para treino de prova",
        )

    if qtd_corr == 0:
        st.info("Você já tem rascunho(s) salvo(s) neste período. Assim que corrigir com o espelho, os gráficos serão gerados.")
        return

    g1, g2 = st.columns([1.25, 1])

    with g1:
        st.markdown("##### Evolução da nota normalizada (%)")
        df_plot = df_corr.reset_index(drop=True)
        labels_x = [
            f"{i + 1}ª ({dt.strftime('%d/%m') if pd.notna(dt) else '—'})"
            for i, dt in enumerate(df_plot["data_dt"])
        ]
        hover_txt = [
            f"<b>{r['disciplina_limpa']}</b><br>"
            f"Data: {r['data_dt'].strftime('%d/%m/%Y') if pd.notna(r['data_dt']) else '—'}<br>"
            f"Nota: {r['nota_num']:.1f}/{r['max_num']:.1f} ({r['pct_nota']:.1f}%)"
            for _, r in df_plot.iterrows()
        ]
        fig_d = go.Figure(
            go.Scatter(
                x=labels_x,
                y=df_plot["pct_nota"],
                mode="lines+markers+text",
                line=dict(color="#a78bfa", width=3),
                marker=dict(size=9, color="#a78bfa"),
                text=[f"{v:.0f}%" for v in df_plot["pct_nota"]],
                textposition="top center",
                hovertext=hover_txt,
                hovertemplate="%{hovertext}<extra></extra>",
            )
        )
        fig_d.add_hline(y=80, line_dash="dash", line_color="rgba(16, 185, 129, 0.7)", annotation_text="Meta 80%")
        fig_d.add_hline(y=60, line_dash="dot", line_color="rgba(244, 63, 94, 0.6)", annotation_text="Corte 60%")
        _layout_grafico(fig_d, altura=300, titulo_y="% da nota máxima")
        fig_d.update_yaxes(range=[0, 108], ticksuffix="%")
        st.plotly_chart(fig_d, width="stretch")

    with g2:
        st.markdown("##### Onde você perde mais pontos")
        perdas_por_cat: dict[str, dict[str, float]] = {}
        for _, r in df_corr.iterrows():
            max_r = float(r["max_num"])
            for err in parse_erros_json(r.get("erros_ia_json", "")):
                cat = str(err.get("categoria", "")).strip().lower()
                if cat not in CAT_ERRO_DISC:
                    cat = "conteudo"
                imp = max(0.0, para_float(err.get("impacto_pontos", 0), 0.0) or 0.0)
                slot = perdas_por_cat.setdefault(cat, {"pct_sum": 0.0, "qtd": 0.0})
                slot["pct_sum"] += (imp / max_r * 100.0) if max_r > 0 else 0.0
                slot["qtd"] += 1.0

        if not perdas_por_cat:
            st.info("Nenhum erro categorizado registrado nas correções deste período.")
        else:
            df_err = pd.DataFrame(
                [
                    {
                        "categoria": CAT_ERRO_DISC[k],
                        "pp_medio": v["pct_sum"] / qtd_corr,
                        "qtd": int(v["qtd"]),
                    }
                    for k, v in perdas_por_cat.items()
                ]
            ).sort_values("pp_medio", ascending=True)
            fig_err = go.Figure(
                go.Bar(
                    x=df_err["pp_medio"],
                    y=df_err["categoria"],
                    orientation="h",
                    marker=dict(color="#f43f5e"),
                    text=[f"{p:.1f} p.p. ({q}×)" for p, q in zip(df_err["pp_medio"], df_err["qtd"])],
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>Impacto médio estimado: %{x:.1f} p.p./redação<extra></extra>",
                )
            )
            _layout_grafico(fig_err, altura=300, titulo_y="")
            fig_err.update_xaxes(
                range=[0, max(float(df_err["pp_medio"].max()) * 1.5, 5.0)],
                ticksuffix=" p.p.",
            )
            st.plotly_chart(fig_err, width="stretch")

    linhas_disc = []
    for disc_nome, grp in df_corr.groupby("disciplina_limpa"):
        cont_cat: dict[str, float] = {}
        for _, r in grp.iterrows():
            max_r = float(r["max_num"])
            for err in parse_erros_json(r.get("erros_ia_json", "")):
                c = str(err.get("categoria", "")).strip().lower()
                if c not in CAT_ERRO_DISC:
                    c = "conteudo"
                imp = max(0.0, para_float(err.get("impacto_pontos", 0), 0.0) or 0.0)
                cont_cat[c] = cont_cat.get(c, 0.0) + ((imp / max_r * 100.0) if max_r > 0 else 0.0)
        maior_perda = CAT_ERRO_DISC[max(cont_cat, key=cont_cat.get)] if cont_cat else "—"
        t_vals = grp[grp["tempo_num"] > 0]["tempo_num"]
        linhas_disc.append(
            {
                "Disciplina": disc_nome,
                "Corrigidas": len(grp),
                "Média (%)": round(float(grp["pct_nota"].mean()), 1),
                "Tempo médio": fmt_horas(float(t_vals.mean())) if not t_vals.empty else "—",
                "Principal perda": maior_perda,
            }
        )
    if linhas_disc:
        st.caption("Resumo por disciplina (impacto estimado com base nas correções da IA):")
        st.dataframe(
            pd.DataFrame(linhas_disc).sort_values("Média (%)", ascending=True),
            width="stretch",
            hide_index=True,
        )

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
    st.markdown("#### Desempenho por disciplina")
    if df_q.empty or total_questoes_periodo == 0:
        st.info(
            "Quando você registrar baterias de questões na aba `evolucao_questoes` "
            "(vinculadas a `caderno_questoes`), o gráfico polar e a dispersão por registro aparecerão aqui."
        )
    else:
        def _quebrar_label(txt: str, limite: int = 18) -> str:
            txt = str(txt or "").strip()
            if len(txt) <= limite:
                return txt
            linhas, atual = [], ""
            for palavra in txt.split():
                cand = f"{atual} {palavra}".strip()
                if len(cand) <= limite or not atual:
                    atual = cand
                else:
                    linhas.append(atual)
                    atual = palavra
            if atual:
                linhas.append(atual)
            return "<br>".join(linhas[:3])

        df_pts = df_q[df_q["total_num"] > 0].copy()
        df_pts["pct"] = df_pts["acertos_num"] / df_pts["total_num"] * 100.0
        df_pts["disciplina_limpa"] = (
            df_pts["disciplina_limpa"].fillna("Sem disciplina").astype(str).str.strip().replace("", "Sem disciplina")
        )
        if "data_dt" in df_pts.columns:
            df_pts["dt_txt"] = df_pts["data_dt"].dt.strftime("%d/%m/%Y").fillna("Sem data")
        else:
            dt_tmp = parse_datas_series(col_series(df_pts, "data_execucao"))
            df_pts["dt_txt"] = dt_tmp.dt.strftime("%d/%m/%Y").fillna("Sem data")
        df_pts["cad_txt"] = (
            df_pts["id_caderno_str"].replace("", "—")
            if "id_caderno_str" in df_pts.columns
            else "—"
        )

        df_acc = (
            df_pts.groupby("disciplina_limpa", as_index=False)
            .agg(acertos=("acertos_num", "sum"), total=("total_num", "sum"))
        )
        df_acc = df_acc[df_acc["total"] > 0].copy()
        df_acc["pct"] = df_acc["acertos"] / df_acc["total"] * 100.0
        df_acc = df_acc.sort_values("disciplina_limpa", ascending=True).reset_index(drop=True)

        discs_ord = df_acc["disciplina_limpa"].tolist()
        labels_pol = [_quebrar_label(d, 18) for d in discs_ord]
        cores_med = [
            "#ff3b5c" if v < 80.0 else "#facc15" if v <= 90.0 else "#00f59b"
            for v in df_acc["pct"]
        ]

        # 2A — GRÁFICO POLAR (MÉDIA POR MATÉRIA)
        fig_pol = go.Figure()
        if len(df_acc) >= 3:
            theta_f = labels_pol + [labels_pol[0]]
            r_f = df_acc["pct"].tolist() + [df_acc["pct"].iloc[0]]
            cd_f = [
                [d, float(p), int(a), int(t)]
                for d, p, a, t in zip(
                    df_acc["disciplina_limpa"], df_acc["pct"], df_acc["acertos"], df_acc["total"]
                )
            ]
            cd_f.append(cd_f[0])

            fig_pol.add_trace(
                go.Scatterpolar(
                    r=[80] * len(theta_f),
                    theta=theta_f,
                    mode="lines",
                    line=dict(color="rgba(250, 204, 21, 0.55)", width=1.2, dash="dash"),
                    hoverinfo="skip",
                    name="Meta 80%",
                )
            )
            fig_pol.add_trace(
                go.Scatterpolar(
                    r=[90] * len(theta_f),
                    theta=theta_f,
                    mode="lines",
                    line=dict(color="rgba(0, 245, 155, 0.55)", width=1.2, dash="dot"),
                    hoverinfo="skip",
                    name="Excelência 90%",
                )
            )
            fig_pol.add_trace(
                go.Scatterpolar(
                    r=r_f,
                    theta=theta_f,
                    mode="lines+markers",
                    fill="toself",
                    fillcolor="rgba(56, 189, 248, 0.18)",
                    line=dict(color="#38bdf8", width=2.8),
                    marker=dict(
                        size=10,
                        color=cores_med + [cores_med[0]],
                        line=dict(color="#0f172a", width=1.5),
                    ),
                    customdata=cd_f,
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Média: <b>%{customdata[1]:.1f}%</b><br>"
                        "Acertos: %{customdata[2]}/%{customdata[3]}<extra></extra>"
                    ),
                    name="Média da matéria",
                )
            )
        else:
            fig_pol.add_trace(
                go.Barpolar(
                    r=df_acc["pct"],
                    theta=labels_pol,
                    marker=dict(color=cores_med, line=dict(color="#0f172a", width=1.5)),
                    customdata=list(
                        zip(
                            df_acc["disciplina_limpa"],
                            df_acc["acertos"].astype(int),
                            df_acc["total"].astype(int),
                        )
                    ),
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Média: <b>%{r:.1f}%</b><br>"
                        "Acertos: %{customdata[1]}/%{customdata[2]}<extra></extra>"
                    ),
                    name="Média da matéria",
                )
            )

        fig_pol.update_layout(
            height=430,
            margin=dict(l=55, r=55, t=42, b=52),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0", size=11),
            polar=dict(
                bgcolor="rgba(15, 23, 42, 0.55)",
                radialaxis=dict(
                    visible=True,
                    range=[0, 105],
                    tickvals=[0, 20, 40, 60, 80, 90, 100],
                    ticksuffix="%",
                    tickfont=dict(size=10, color="#94a3b8"),
                    gridcolor="rgba(148, 163, 184, 0.16)",
                    linecolor="rgba(148, 163, 184, 0.16)",
                ),
                angularaxis=dict(
                    tickfont=dict(size=11, color="#e2e8f0"),
                    gridcolor="rgba(148, 163, 184, 0.16)",
                    linecolor="rgba(148, 163, 184, 0.25)",
                ),
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.16,
                xanchor="center",
                x=0.5,
                bgcolor="rgba(0,0,0,0)",
                font=dict(size=11, color="#cbd5e1"),
            ),
            hoverlabel=dict(bgcolor="#0f172a", bordercolor="#38bdf8", font=dict(color="#f8fafc")),
        )

        # 2B — DISPERSÃO 2D (TODOS OS REGISTROS POR MATÉRIA)
        mapa_x = {d: i for i, d in enumerate(discs_ord)}
        df_pts["x_base"] = df_pts["disciplina_limpa"].map(mapa_x)
        df_pts["_grp"] = df_pts["disciplina_limpa"] + "|" + df_pts["pct"].round(1).astype(str)
        df_pts["_cnt"] = df_pts.groupby("_grp")["_grp"].transform("count")
        df_pts["_idx"] = df_pts.groupby("_grp").cumcount()
        df_pts["x_plot"] = df_pts.apply(
            lambda r: r["x_base"]
            + (
                (r["_idx"] - (r["_cnt"] - 1) / 2.0) * min(0.14, 0.38 / max(r["_cnt"], 1))
                if r["_cnt"] > 1
                else 0.0
            ),
            axis=1,
        )
        df_pts["sz"] = df_pts["total_num"].apply(
            lambda t: max(11.0, min(25.0, 9.0 + (float(t) ** 0.5) * 2.1))
        )

        fig_disp = go.Figure()
        fig_disp.add_hrect(y0=0, y1=80, fillcolor="rgba(255, 59, 92, 0.045)", line_width=0, layer="below")
        fig_disp.add_hrect(y0=80, y1=90, fillcolor="rgba(250, 204, 21, 0.055)", line_width=0, layer="below")
        fig_disp.add_hrect(y0=90, y1=106, fillcolor="rgba(0, 245, 155, 0.055)", line_width=0, layer="below")
        fig_disp.add_hline(y=80, line_dash="dash", line_color="rgba(250, 204, 21, 0.58)", line_width=1.3)
        fig_disp.add_hline(y=90, line_dash="dot", line_color="rgba(0, 245, 155, 0.60)", line_width=1.3)

        faixas = [
            ("< 80%", df_pts[df_pts["pct"] < 80.0], "#ff3b5c", "rgba(255, 59, 92, 0.28)", "#ffb3c1"),
            (
                "80% a 90%",
                df_pts[(df_pts["pct"] >= 80.0) & (df_pts["pct"] <= 90.0)],
                "#facc15",
                "rgba(250, 204, 21, 0.26)",
                "#fef08a",
            ),
            ("> 90%", df_pts[df_pts["pct"] > 90.0], "#00f59b", "rgba(0, 245, 155, 0.26)", "#a7f3d0"),
        ]
        for nome_f, sub, cor, halo, borda in faixas:
            if sub.empty:
                continue
            fig_disp.add_trace(
                go.Scatter(
                    x=sub["x_plot"],
                    y=sub["pct"],
                    mode="markers",
                    marker=dict(size=sub["sz"] + 10, color=halo, line=dict(width=0)),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
            fig_disp.add_trace(
                go.Scatter(
                    x=sub["x_plot"],
                    y=sub["pct"],
                    mode="markers",
                    name=nome_f,
                    marker=dict(
                        size=sub["sz"],
                        color=cor,
                        opacity=0.95,
                        line=dict(width=1.8, color=borda),
                    ),
                    customdata=list(
                        zip(
                            sub["disciplina_limpa"],
                            sub["dt_txt"],
                            sub["cad_txt"],
                            sub["acertos_num"].astype(int),
                            sub["total_num"].astype(int),
                            sub["pct"],
                        )
                    ),
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Data: %{customdata[1]} · Caderno: %{customdata[2]}<br>"
                        "Desempenho: <b>%{customdata[5]:.1f}%</b> (%{customdata[3]}/%{customdata[4]})"
                        "<extra></extra>"
                    ),
                )
            )

        fig_disp.update_layout(
            height=430,
            margin=dict(l=46, r=20, t=24, b=82),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(15, 23, 42, 0.45)",
            font=dict(color="#e2e8f0", size=11),
            xaxis=dict(
                tickmode="array",
                tickvals=list(range(len(discs_ord))),
                ticktext=[_quebrar_label(d, 15) for d in discs_ord],
                range=[-0.6, len(discs_ord) - 0.4],
                tickangle=-20 if len(discs_ord) > 5 else 0,
                gridcolor="rgba(148, 163, 184, 0.12)",
                zeroline=False,
            ),
            yaxis=dict(
                range=[-5, 108],
                tickvals=[0, 20, 40, 60, 80, 90, 100],
                ticksuffix="%",
                gridcolor="rgba(148, 163, 184, 0.14)",
                zeroline=False,
            ),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=1.10,
                xanchor="center",
                x=0.5,
                bgcolor="rgba(0,0,0,0)",
                font=dict(size=11, color="#cbd5e1"),
            ),
            hoverlabel=dict(bgcolor="#0f172a", bordercolor="#334155", font=dict(color="#f8fafc")),
        )

        if len(df_acc) <= 5:
            col_pol, col_disp = st.columns([1, 1.25])
            with col_pol:
                st.caption("🧭 Desempenho médio por matéria (polar)")
                st.plotly_chart(fig_pol, width="stretch")
            with col_disp:
                st.caption("🎯 Registros individuais (tamanho = nº de questões)")
                st.plotly_chart(fig_disp, width="stretch")
        else:
            st.caption("🧭 Desempenho médio por matéria (polar)")
            st.plotly_chart(fig_pol, width="stretch")
            st.caption("🎯 Registros individuais (tamanho = nº de questões)")
            st.plotly_chart(fig_disp, width="stretch")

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

    st.divider()
    _render_painel_discursivas(user, periodo, dt_corte)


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

    mentor_seq = st.session_state.setdefault("mentor_seq", 0)
    with st.form(f"form_chat_mentor_{mentor_seq}", clear_on_submit=False):
        msg_user = st.text_area(
            "Sua mensagem para o Mentor:",
            placeholder="Ex.: Por enquanto quero pausar uma disciplina e focar 50 min nas matérias mais cobradas.",
            height=90,
            key=f"txt_mentor_{mentor_seq}",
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
            st.session_state["mentor_seq"] = mentor_seq + 1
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
    dt_prova_obj = None
    dias_diff = None

    if not df_c.empty and "id_concurso" in df_c.columns:
        m = df_c[df_c["id_concurso"].apply(limpar_id) == user["id_concurso"]]
        if not m.empty:
            rc = m.iloc[0]
            nome_concurso = str(rc.get("nome_completo", nome_concurso)).strip()
            banca_txt = str(rc.get("banca", "")).strip()
            dt_prova_obj = parse_data(rc.get("data_prova", ""))
            if dt_prova_obj:
                dias_diff = (dt_prova_obj - date.today()).days
                dias_restantes_txt = f"{dias_diff} dias" if dias_diff >= 0 else "Prova realizada"

    if dias_diff is None:
        cls_neon = "countdown-neon pre"
        sub_neon = "Aguardando data da prova"
    elif dias_diff < 0:
        cls_neon = "countdown-neon pre"
        sub_neon = f"Realizada em {dt_prova_obj.strftime('%d/%m/%Y')}"
    elif dias_diff <= 30:
        cls_neon = "countdown-neon urgente"
        sub_neon = f"Reta final · Prova em {dt_prova_obj.strftime('%d/%m/%Y')}"
    elif dias_diff <= 60:
        cls_neon = "countdown-neon alerta"
        sub_neon = f"Foco total · Prova em {dt_prova_obj.strftime('%d/%m/%Y')}"
    else:
        cls_neon = "countdown-neon"
        sub_neon = f"Prova em {dt_prova_obj.strftime('%d/%m/%Y')}"

    with st.sidebar:
        st.markdown(f"### 👋 {user['nome']}")
        st.caption(nome_concurso + (f" · {banca_txt}" if banca_txt else ""))
        st.markdown(
            f'<div class="{cls_neon}">'
            f'<div class="countdown-label">⏳ Contagem regressiva</div>'
            f'<div class="countdown-value">{esc(dias_restantes_txt)}</div>'
            f'<div class="countdown-sub">{esc(sub_neon)}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        if st.button("🔄 Atualizar dados", width="stretch"):
            st.session_state["cache_versoes"] = {}
            mapa_abas.clear()
            st.rerun()
        if st.button("Sair", width="stretch"):
            st.session_state.pop("user", None)
            st.rerun()

    titulos_tabs = [
        "🎯 Metas",
        "📚 Teoria & Lei Seca",
        "✍️ Discursivas",
        "🧠 Revisão Ativa",
        "📊 Desempenho",
        "🤖 Mentor IA",
    ]
    if user["is_admin"]:
        titulos_tabs.append("⚙️ Admin")

    tabs = st.tabs(titulos_tabs)
    with tabs[0]:
        aba_metas(user)
    with tabs[1]:
        aba_teoria_lei(user)
    with tabs[2]:
        aba_discursivas(user)
    with tabs[3]:
        aba_revisao_ativa(user)
    with tabs[4]:
        aba_desempenho(user)
    with tabs[5]:
        aba_mentor_ia(user)
    if user["is_admin"]:
        with tabs[6]:
            aba_admin()


if __name__ == "__main__":
    main()
