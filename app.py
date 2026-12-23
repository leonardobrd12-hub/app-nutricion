import hashlib
import hmac
import html
import importlib
import math
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import altair as alt
import gspread
import pandas as pd
import streamlit as st
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

import recompensas as rec

if getattr(rec, "VERSION", 0) != 1:  # quedó en memoria una versión vieja: se vuelve a leer el archivo
    rec = importlib.reload(rec)
try:
    import tarjetas
    if getattr(tarjetas, "VERSION", 0) != 1:
        tarjetas = importlib.reload(tarjetas)
except Exception:
    tarjetas = None  # si falta tarjetas.py la app funciona igual, solo sin las tarjetas con foto y calendario

# ---------------------------------------------------------------- Marca (logo de Sofía Gauna)
MARCA_NOMBRE = "Sofía Gauna"
MARCA_SUB = "NUTRIÓLOGA"
CARPETA_APP = os.path.dirname(os.path.abspath(__file__))


def ruta_imagen(nombre: str) -> str:
    """Busca la imagen en assets/ o junto a app.py (por si se subió sin carpeta)."""
    for carpeta in (os.path.join(CARPETA_APP, "assets"), CARPETA_APP):
        ruta = os.path.join(carpeta, nombre)
        if os.path.exists(ruta):
            return ruta
    return ""


ICONO = ruta_imagen("icono.png")
HOJA_BLANCA = ruta_imagen("hoja_blanca.png")

st.set_page_config(
    page_title=f"{MARCA_NOMBRE} · Nutrióloga",
    page_icon=ICONO or "🌿",
    layout="wide" if st.session_state.get("admin") else "centered",
)


def hoja_svg(tam: int = 48, grosor: float = 1.6) -> str:
    """La hoja del logo como imagen (Streamlit limpia los <svg> sueltos dentro de st.html)."""
    import base64

    color = "#CFE6D5" if st.session_state.get("oscuro") else "#2F4A34"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" stroke="{color}" '
        f'stroke-width="{grosor}" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M32 6 C48 16 52 38 32 58 C12 38 16 16 32 6 Z"/><path d="M32 14 L32 62"/>'
        '<path d="M32 28 L41 21"/><path d="M32 38 L23 31"/><path d="M32 47 L42 40"/></svg>'
    )
    datos = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{datos}" width="{tam}" height="{tam}" alt="">'



def logo_vertical() -> str:
    return (
        f'<div class="marca">{hoja_svg(64)}<div class="m-nombre">{MARCA_NOMBRE}</div>'
        f'<div class="m-linea"></div><div class="m-sub">{MARCA_SUB}</div></div>'
    )


def logo_horizontal() -> str:
    return (
        f'<div class="marca-h">{hoja_svg(38, 1.8)}<div class="m-div"></div>'
        f'<div><div class="m-nombre">{MARCA_NOMBRE}</div><div class="m-sub">{MARCA_SUB}</div></div></div>'
    )

# Paleta "Mercado": fondo blanco, verde de la marca y colores de fruta
CREMA = "#FFFFFF"
CREMA_2 = "#EFF6EC"
BORDE = "#DCE9DA"
SALVIA = "#7FA88A"
VERDE = "#1F6B3E"
VERDE_OSC = "#1F5B3A"
VERDE_CLARO = "#DDEFD8"
TEXTO = "#1D3327"

ESTILO = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600&family=Cormorant+Garamond:wght@500&family=Montserrat:wght@500&display=swap');

html, body, .stApp, p, label, li, input, textarea, button, [data-testid="stMarkdownContainer"] {{
  font-family: 'Fredoka', sans-serif;
}}
.stApp {{ background: {CREMA}; color: {TEXTO}; }}
h1, h2, h3 {{ font-family: 'Fredoka', sans-serif !important; color: {VERDE_OSC} !important; letter-spacing: -.3px; }}
h1 {{ font-size: 2.1rem !important; }}
h3 {{ font-size: 1.25rem !important; margin-top: .6rem; }}
.block-container {{ max-width: 780px; padding-top: 1.8rem; padding-bottom: 4rem; }}
header[data-testid="stHeader"] {{ visibility: hidden; }}
html {{ -webkit-text-size-adjust: 100%; }}
button, a, label, [role="tab"], [role="radio"] {{ touch-action: manipulation; }}
footer {{ visibility: hidden; }}

/* Pestañas como botones redondeados */
[data-baseweb="tab-list"] {{
  background: {CREMA_2}; border-radius: 999px; padding: 5px; gap: 4px;
  overflow-x: auto; scrollbar-width: none;
}}
[data-baseweb="tab-list"]::-webkit-scrollbar {{ display: none; }}
button[data-baseweb="tab"] {{
  border-radius: 999px !important; padding: 8px 16px !important; height: auto !important;
  background: transparent; color: {TEXTO}; white-space: nowrap;
}}
button[data-baseweb="tab"] p {{ font-weight:600; font-size: .95rem; }}
button[data-baseweb="tab"][aria-selected="true"] {{
  background: #fff !important; color: {VERDE_OSC} !important;
  box-shadow: 0 2px 8px rgba(54, 89, 74, .12);
}}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{ display: none !important; }}
[data-baseweb="tab-panel"] {{ padding-top: 1.1rem; }}

/* Botones */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  border-radius: 999px; font-weight:600; padding: .55rem 1.3rem;
  border: 1px solid {BORDE}; background: #fff; color: {VERDE_OSC};
  transition: all .15s ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {{
  background: {VERDE_CLARO}; border-color: {SALVIA}; color: {VERDE_OSC};
}}
button[kind="primary"], button[kind="primaryFormSubmit"] {{
  background: {VERDE} !important; border-color: {VERDE} !important; color: #fff !important;
}}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {{
  background: {VERDE_OSC} !important; border-color: {VERDE_OSC} !important;
}}

/* Campos: 16px evita que el celular haga zoom al tocarlos */
input, textarea, [data-baseweb="select"] div {{ font-size: 16px !important; }}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {{
  border-radius: 12px !important; background: #fff !important;
}}

/* Tarjetas */
[data-testid="stForm"] {{
  background: #fff; border: 1px solid {BORDE}; border-radius: 20px; padding: 1.3rem;
  box-shadow: 0 4px 18px rgba(54, 89, 74, .06);
}}
[data-testid="stMetric"] {{
  background: #fff; border: 1px solid {BORDE}; border-radius: 18px; padding: 14px 16px;
  box-shadow: 0 2px 10px rgba(54, 89, 74, .05);
}}
[data-testid="stMetricLabel"] p {{ font-weight:600; color: {VERDE}; }}
[data-testid="stMetricValue"] {{ font-family: 'Fredoka', sans-serif; color: {VERDE_OSC}; }}
[data-testid="stExpander"] details {{ background: #fff; border-radius: 16px; border-color: {BORDE}; }}
[data-testid="stAlert"] {{ border-radius: 14px; }}
.stVegaLiteChart, [data-testid="stVegaLiteChart"] {{
  background: #fff; border: 1px solid {BORDE}; border-radius: 18px; padding: 10px;
}}

/* Bloques propios */
.hero {{ text-align: center; margin: .5rem 0 1.4rem; }}
.hero .logo {{
  width: 84px; height: 84px; margin: 0 auto 10px; border-radius: 50%;
  background: {VERDE_CLARO}; display: flex; align-items: center; justify-content: center;
  font-size: 42px; box-shadow: 0 0 0 8px {CREMA_2};
}}
.hero h1 {{ margin: 0; padding: 0; }}
.hero p {{ color: #55695D; margin: .3rem 0 0; font-size: 1.02rem; }}
.saludo {{
  background: linear-gradient(135deg, #FFFFFF 0%, {VERDE_CLARO} 100%);
  border: 1px solid {BORDE}; border-radius: 22px; padding: 18px 20px; margin-bottom: 1rem;
}}
.saludo .s-hola {{ font-family: 'Fredoka', sans-serif; font-size: 1.7rem; font-weight:600; color: {VERDE_OSC}; }}
.saludo .s-sub {{ color: #5f6f64; margin-top: 2px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}
.chip {{
  background: #fff; border: 1px solid {BORDE}; border-radius: 999px; padding: 6px 12px;
  font-size: .9rem; color: {VERDE_OSC}; font-weight: 600;
}}
.vacio {{
  text-align: center; background: #fff; border: 1px dashed {BORDE}; border-radius: 18px;
  padding: 26px 16px; color: #55695D;
}}
.vacio .icono {{ font-size: 34px; }}

@media (max-width: 640px) {{
  .block-container {{ padding: 1.2rem .9rem 3rem; }}
  h1 {{ font-size: 1.7rem !important; }}
  .saludo .s-hola {{ font-size: 1.45rem; }}
  button[data-baseweb="tab"] {{ padding: 7px 12px !important; }}
}}
</style>"""
st.html(ESTILO)


def vacio(icono: str, texto: str):
    st.html(f'<div class="vacio"><div class="icono">{icono}</div>{html.escape(texto)}</div>')

# Espacio entre la barra de secciones y la orilla de abajo en el celular. Con 56 no la tapa el botón rojo
# "Hosted with Streamlit"; en un servidor propio, sin ese botón, cámbialo a 10.
SEPARACION_BARRA = 56

CSS_EXTRA = """<style>
[class*="st-key-tarjeta_"] {
  background:#fff; border:1px solid #DCE9DA; border-left:6px solid #B5D3BC; border-radius:16px;
  padding:12px 14px 4px; box-shadow:0 2px 10px rgba(54,89,74,.06); gap:.25rem;
}
[class*="st-key-tarjeta_ok_"] { background:#F1F8F0; border-left-color:#1F6B3E; }
.t-com { font-size:12px; font-weight:600; color:#1F6B3E; letter-spacing:1px; text-transform:uppercase;
  display:flex; justify-content:space-between; align-items:center; gap:8px; }
.t-com .kc { background:#DDEFD8; color:#1F5B3A; border-radius:999px; padding:2px 9px; font-size:11px;
  letter-spacing:.3px; white-space:nowrap; }
.t-body { font-size:15px; color:#1D3327; line-height:1.4; margin-top:4px; }
.t-body .m-tit { font-family:'Fredoka', sans-serif; font-weight:600; color:#1F5B3A; text-transform:uppercase;
  font-size:16px; margin:2px 0 4px; }
.t-body .m-sep { border-top:1px solid #E8EEE5; margin:7px 0; }
.t-hecho { text-decoration: line-through; opacity:.55; }
.score { background:linear-gradient(135deg,#FFFFFF 0%,#DDEFD8 100%); border:1px solid #DCE9DA;
  border-radius:20px; padding:16px 18px; margin:6px 0 12px; }
.score .s-top { display:flex; align-items:baseline; flex-wrap:wrap; gap:4px; }
.score .s-num { font-family:'Fredoka', sans-serif; font-size:2.1rem; font-weight:600; color:#1F5B3A; line-height:1; }
.score .s-de { color:#55695D; font-weight:600; }
.score .barra { height:12px; background:#E2ECE3; border-radius:999px; overflow:hidden; margin:12px 0 8px; }
.score .barra div { height:100%; background:linear-gradient(90deg,#B5D3BC,#1F6B3E); border-radius:999px; }
.score .s-msg { font-weight:600; color:#1F6B3E; }
.meta-card { background:#fff; border:1px solid #DCE9DA; border-radius:16px; padding:10px 14px;
  margin:4px 0 10px; color:#1F5B3A; font-weight:600; }
.meta-card b { font-family:'Fredoka', sans-serif; }
.aviso { font-size:.95rem; line-height:1.5; }
.agua { background:#fff; border:1px solid #DCE9DA; border-radius:18px; padding:12px 16px; margin:4px 0 8px; }
.agua .a-top { color:#1F5B3A; display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; }
.agua .a-msg { color:#1F6B3E; font-weight:600; font-size:.9rem; }
.agua .gotas { display:flex; flex-wrap:wrap; gap:4px; margin-top:8px; font-size:22px; }
.agua .gota { filter:grayscale(1); opacity:.28; }
.agua .gota.llena { filter:none; opacity:1; }
.logros { background:#fff; border:1px solid #DCE9DA; border-radius:18px; padding:14px 16px; margin:10px 0; }
.logros .l-top { color:#1F5B3A; margin-bottom:10px; }
.insignias { display:flex; flex-wrap:wrap; gap:10px; }
.insignia { background:#DDEFD8; border-radius:14px; padding:8px 12px; text-align:center; min-width:74px; }
.insignia .i-ico { font-size:26px; }
.insignia .i-txt { font-size:.78rem; font-weight:600; color:#1F5B3A; }
.insignia.bloqueada { background:#F1F1EE; filter:grayscale(1); opacity:.45; }
.instalar { background:linear-gradient(135deg,#FFFFFF 0%,#F8F3E6 100%); border:1px solid #E6DECB;
  border-radius:20px; padding:16px 18px; margin:4px 0 8px; color:#1D3327; }
.instalar .i-tit { font-family:'Fredoka', sans-serif; font-size:1.2rem; font-weight:600; color:#1F5B3A; }
.instalar .i-sub { color:#55695D; margin:2px 0 10px; }
.instalar ol { margin:0; padding-left:1.2rem; }
.instalar li { margin:6px 0; line-height:1.45; }
.instalar .btn { display:inline-block; background:#DDEFD8; color:#1F5B3A; border-radius:8px;
  padding:1px 8px; font-weight:600; white-space:nowrap; }
.marca { display:flex; flex-direction:column; align-items:center; gap:12px; color:#2F4A34; margin:4px 0 6px; }
.marca .m-nombre { font-family:'Cormorant Garamond', Georgia, serif; font-weight:500; font-size:3.4rem;
  line-height:1; letter-spacing:.5px; }
.marca .m-linea { width:90px; height:1px; background:currentColor; opacity:.45; }
.marca .m-sub { font-family:'Montserrat', Arial, sans-serif; font-weight:500; font-size:.85rem;
  letter-spacing:8px; padding-left:8px; }
.marca-h { display:flex; align-items:center; gap:12px; color:#2F4A34; }
.marca-h .m-div { width:1px; height:40px; background:currentColor; opacity:.4; }
.marca-h .m-nombre { font-family:'Cormorant Garamond', Georgia, serif; font-weight:500; font-size:1.55rem; line-height:1; }
.marca-h .m-sub { font-family:'Montserrat', Arial, sans-serif; font-weight:500; font-size:.62rem;
  letter-spacing:4px; margin-top:5px; }
.hero-sub { text-align:center; color:#55695D; margin:.2rem 0 1.4rem; font-size:1.02rem; }
@media (max-width: 640px) { .marca .m-nombre { font-size:2.6rem; } .marca .m-sub { letter-spacing:6px; } }
.alerta { background:#FFF8EC; border:1px solid #F0DDB8; border-radius:14px; padding:10px 14px; margin:6px 0; }
/* Selector de paciente fijo arriba al hacer scroll (panel) */
[class*="st-key-selpac_"] {
  background: #FFFFFF; border: 1px solid #DCE9DA; border-left: 6px solid #1F6B3E;
  border-radius: 16px; padding: 8px 14px 12px; margin-bottom: 6px;
  box-shadow: 0 6px 18px rgba(54,89,74,.14);
}
[class*="st-key-selpac_"] [data-testid="stWidgetLabel"] p { font-weight:600 !important; color: #1F5B3A !important; }
/* Quitar el marco de "enfoque" que el navegador dibuja alrededor del área principal */
[data-testid="stMain"], [data-testid="stAppViewContainer"], [data-testid="stMainBlockContainer"],
section.main, .main, [role="tabpanel"], [data-baseweb="tab-panel"] {
  outline: none !important;
}
[data-testid="stMain"]:focus, [data-testid="stMain"]:focus-visible,
[data-testid="stAppViewContainer"]:focus, [role="tabpanel"]:focus, [role="tabpanel"]:focus-visible {
  outline: none !important; box-shadow: none !important;
}
/* Etiqueta chiquita fija en la esquina con la paciente seleccionada */
.chip-pac {
  position: fixed; left: 16px; bottom: 16px; z-index: 990;
  background: #1F6B3E; color: #FFFFFF !important; text-decoration: none !important;
  border-radius: 999px; padding: 8px 14px; font-weight:600; font-size: .88rem;
  box-shadow: 0 6px 16px rgba(54,89,74,.3); max-width: 70vw;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.chip-pac:hover { background: #1F5B3A; }
/* Pestañas principales en forma de cápsula (selectores estables por rol) */
[data-testid="stTabs"] [role="tablist"] {
  display:flex; flex-wrap:wrap; gap:10px !important; background:transparent !important;
  padding:4px 0 10px !important; border-bottom:none !important; box-shadow:none !important;
}
[data-testid="stTabs"] [role="tab"] {
  border-radius:999px !important; padding:11px 22px !important; height:auto !important; margin:0 !important;
  background:#FFFFFF !important; border:1.5px solid #CFE0D2 !important; justify-content:center;
  box-shadow:0 2px 8px rgba(54,89,74,.08) !important; transition:all .15s ease;
}
[data-testid="stTabs"] [role="tab"] p { font-size:1.05rem !important; font-weight:600 !important; color:#1F5B3A !important; }
[data-testid="stTabs"] [role="tab"]:hover { background:#DDEFD8 !important; border-color:#9DC2A5 !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  background:#1F6B3E !important; border-color:#1F6B3E !important; box-shadow:0 4px 12px rgba(54,89,74,.25) !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color:#FFFFFF !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"] {
  display:none !important;
}
@media (max-width: 640px) {
  [data-testid="stTabs"] [role="tablist"] { flex-wrap:nowrap; gap:6px !important; }
  [data-testid="stTabs"] [role="tab"] { padding:11px 6px !important; flex:1 1 0; justify-content:center; min-width:0; }
  [data-testid="stTabs"] [role="tab"] p { font-size:.9rem !important; white-space:nowrap; }
}
/* Menú de secciones de la paciente, en cápsulas (como en Sttoica) */
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"], .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] {
  display:grid !important; grid-auto-flow:column !important; grid-auto-columns:minmax(0,1fr) !important;
  gap:8px !important; width:100% !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label {
  background:#FFFFFF !important; border:1.5px solid #CFE0D2 !important; border-radius:999px !important;
  padding:11px 6px !important; margin:0 !important; min-width:0 !important; display:flex !important;
  justify-content:center !important; align-items:center !important; cursor:pointer !important;
  box-shadow:0 2px 8px rgba(54,89,74,.08) !important; transition:all .15s ease !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:hover, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:hover { background:#DDEFD8 !important; border-color:#9DC2A5 !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label div:not(:has(p)):not([data-testid="stMarkdownContainer"]), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label span:not(:has(p)):not(p span), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label svg, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label div:not(:has(p)):not([data-testid="stMarkdownContainer"]), .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label span:not(:has(p)):not(p span), .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label svg {
  display:none !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label div[data-testid="stMarkdownContainer"], .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label div[data-testid="stMarkdownContainer"] { margin:0 !important; padding:0 !important; width:100% !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label p {
  color:#1F5B3A !important; font-weight:600 !important; font-size:.98rem !important; line-height:1.2 !important;
  margin:0 !important; text-align:center !important; white-space:nowrap !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"], .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] {
  background:#1F6B3E !important; border-color:#1F6B3E !important; box-shadow:0 4px 12px rgba(54,89,74,.25) !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p { color:#FFFFFF !important; }
.st-key-nav_pac label:has(input:focus-visible), .st-key-tarjeta_cual label:has(input:focus-visible) {
  outline:3px solid #7FA88A !important; outline-offset:2px; }
@media (max-width: 640px) {
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"], .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] { gap:5px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label { padding:10px 2px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label p { font-size:.78rem !important; }
}
/* Los íconos van arriba del nombre */
.st-key-nav_pac p span { font-size:1.35rem !important; width:1em; overflow:hidden; display:inline-block; vertical-align:-.3em; margin-right:5px; }
@media (max-width: 640px) {
  /* Barra flotante abajo. Va a 56px de la orilla para que no la tape el botón rojo de Streamlit */
  .st-key-nav_pac { position:fixed !important; left:10px; right:10px; bottom:56px; z-index:980; width:auto !important;
    background:#FFFFFF; border:1px solid #DCE9DA; border-radius:26px; padding:5px; box-shadow:0 8px 26px rgba(29,51,39,.2); }
  .st-key-nav_pac [data-testid="stRadio"], .st-key-nav_pac [data-testid="stElementContainer"] { width:100% !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] { gap:2px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label { background:transparent !important; border:0 !important;
    box-shadow:none !important; border-radius:20px !important; padding:6px 0 !important; min-height:52px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p { color:#55695D !important; font-weight:500 !important; }
  .st-key-nav_pac p span { display:block !important; margin:0 auto 1px !important; line-height:1.1 !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked),
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] { background:#DDEFD8 !important; box-shadow:none !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p,
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p { color:#1F5B3A !important; font-weight:600 !important; }
  .stApp:has(.st-key-nav_pac) .block-container { padding-bottom:9.5rem !important; }
}
/* Inicio de la paciente */
.cabeza { display:flex; justify-content:space-between; align-items:center; gap:10px; }
.cabeza .c-marca { display:flex; align-items:center; gap:8px; font-size:1.15rem; font-weight:600; color:#1F5B3A; }
.cabeza .c-racha { background:#FFD65C; color:#1D3327; border-radius:18px; padding:7px 14px; font-size:.95rem; font-weight:500; white-space:nowrap; }
.titular { font-size:1.95rem; line-height:1.12; font-weight:600; color:#1D3327; margin:2px 0 4px; text-wrap:balance; }
.plato { display:flex; align-items:center; gap:18px; margin:6px 0; }
.plato img { width:168px; height:168px; flex:none; }
.plato .p-lista { display:flex; flex-direction:column; gap:9px; font-size:1rem; min-width:0; }
.plato .p-item { display:flex; align-items:center; gap:9px; color:#55695D; }
.plato .p-item.hecha { color:#1D3327; font-weight:500; }
.plato .p-item i { width:20px; height:20px; flex:none; border-radius:50%; border:2px solid #8CA294; box-sizing:border-box;
  display:flex; align-items:center; justify-content:center; font-style:normal; font-size:12px; line-height:1; color:#fff; }
.cuadro-n { font-size:1.45rem; font-weight:600; line-height:1.15; color:#1D3327; }
.cuadro-t { font-size:.98rem; line-height:1.3; color:#1D3327; }
.st-key-cuadro_agua, .st-key-cuadro_cita { border-radius:26px; padding:14px 14px 12px; gap:.5rem; height:100%; }
.st-key-cuadro_agua { background:#D9EEFA; }
.st-key-cuadro_cita { background:#FFF0B8; }
.st-key-cuadro_agua .stButton > button { background:#15628F !important; border-color:#15628F !important; color:#fff !important; }
.st-key-cuadro_agua .st-key-menos_agua button { background:transparent !important; border-color:transparent !important; color:#15506F !important; min-height:0; padding:.1rem; }
.st-key-cuadro_cita .stButton > button { background:#1D3327 !important; border-color:#1D3327 !important; color:#fff !important; }
.st-key-cuadro_agua .stButton button *, .st-key-cuadro_cita .stButton button * { color:inherit !important; }
.st-key-par_inicio [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:12px !important; align-items:stretch !important; }
.st-key-par_inicio [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; }
.st-key-par_inicio [data-testid="stColumn"] > div { height:100%; }
.st-key-par_inicio [data-testid="stColumn"] > div > div { flex:1; }
.frutas { display:flex; justify-content:center; gap:10px; margin:0 0 6px; }
.nivel { display:flex; align-items:center; gap:14px; background:#DDEFD8; border-radius:24px; padding:16px 18px; margin:2px 0 10px; color:#1D3327; }
.nivel i { font-style:normal; font-size:2.3rem; line-height:1; }
.nivel b { display:block; font-size:1.25rem; font-weight:600; }
/* Tarjetas de comida, una fruta y un color por tiempo */
[class*="st-key-tarjeta_"] { border:0 !important; border-radius:26px !important; padding:16px 18px !important; box-shadow:none !important; gap:.7rem !important; }
.t-cab { display:flex; gap:14px; align-items:center; }
.t-cab img { width:58px; height:58px; flex:none; }
.t-cab .t-nom { font-size:1.25rem; font-weight:600; color:#1D3327; line-height:1.2; }
[class*="st-key-tarjeta_"] .t-body { font-size:1rem; line-height:1.38; color:#1D3327; margin-top:3px; }
[class*="st-key-tarjeta_ok_"] .t-cab { opacity:.62; }
[class*="st-key-tarjeta_"][class*="desayuno_"] { background:#FFEFD9 !important; }
[class*="st-key-tarjeta_"][class*="desayuno_"] .stButton > button { background:#B4531A !important; border-color:#B4531A !important; color:#fff !important; }
[class*="st-key-tarjeta_"][class*="almuerzo_"] { background:#FFE8D6 !important; }
[class*="st-key-tarjeta_"][class*="almuerzo_"] .stButton > button { background:#A84E12 !important; border-color:#A84E12 !important; color:#fff !important; }
[class*="st-key-tarjeta_"][class*="colacion_1_"] { background:#E4F3DE !important; }
[class*="st-key-tarjeta_"][class*="colacion_1_"] .stButton > button { background:#2F7D43 !important; border-color:#2F7D43 !important; color:#fff !important; }
[class*="st-key-tarjeta_"][class*="comida_"] { background:#FFE4DB !important; }
[class*="st-key-tarjeta_"][class*="comida_"] .stButton > button { background:#B93A17 !important; border-color:#B93A17 !important; color:#fff !important; }
[class*="st-key-tarjeta_"][class*="colacion_2_"] { background:#EFE8FB !important; }
[class*="st-key-tarjeta_"][class*="colacion_2_"] .stButton > button { background:#6B4BB0 !important; border-color:#6B4BB0 !important; color:#fff !important; }
[class*="st-key-tarjeta_"][class*="cena_"] { background:#EDF4D3 !important; }
[class*="st-key-tarjeta_"][class*="cena_"] .stButton > button { background:#4F7317 !important; border-color:#4F7317 !important; color:#fff !important; }
[class*="st-key-tarjeta_"] .stButton button * { color:inherit !important; }
[class*="st-key-tarjeta_ok_"][class*="st-key-tarjeta_ok_"] .stButton > button { background:transparent !important; color:#1D3327 !important; border-color:rgba(29,51,39,.3) !important; }
/* Botones, campos y formularios más amables */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button, [data-testid="stLinkButton"] a {
  border-radius:18px !important; min-height:48px; font-size:1rem; }
[data-testid="stForm"] { background:#F4F9F1; border:0; border-radius:26px; box-shadow:none; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div { border-color:#C9DCC6 !important; }
[data-testid="stButtonGroup"] button { border-radius:16px !important; min-height:44px; }
[data-testid="stButtonGroup"] button[kind$="Active"], [data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[aria-pressed="true"] { background:#DDEFD8 !important; border-color:#1F6B3E !important; }
.stButton > button:focus-visible { outline:3px solid #7FA88A !important; outline-offset:2px; }
/* Tarjetas blancas, números y barras */
.caja { background:#fff; border:1px solid #DCE9DA; border-radius:18px; padding:14px 16px; margin:4px 0 8px; color:#1D3327; }
.fila-n { display:flex; justify-content:space-between; gap:10px; align-items:baseline; }
.fila-n b, .minis b { color:#1F5B3A; }
.suave { color:#55695D; font-size:.88rem; }
.barrita { background:#E2ECE3; border-radius:999px; height:9px; margin:8px 0 6px; overflow:hidden; }
.barrita div { background:#1F6B3E; height:100%; border-radius:999px; }
.minis { display:flex; gap:10px; margin:4px 0 10px; }
.minis > div { flex:1; min-width:0; background:#D9EEFA; border-radius:22px; padding:12px 8px; text-align:center; }
.minis > div:nth-child(2) { background:#FFF0B8; } .minis > div:nth-child(3) { background:#FFE4DB; }
.minis span { display:block; font-size:.82rem; color:#3F5247; }
.minis b { display:block; font-family:'Fredoka', sans-serif; font-size:1.25rem; margin-top:2px; }
.medallas { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px; }
.medalla { display:flex; align-items:center; gap:10px; background:#fff; border:1px solid #9DC2A5; border-radius:16px; padding:11px; }
.medalla i { font-style:normal; font-size:1.5rem; }
.medalla b { display:block; font-size:.84rem; line-height:1.25; color:#1F5B3A; }
.medalla.falta { background:transparent; border-color:#DCE9DA; }
.medalla.falta i { filter:grayscale(1); opacity:.45; }
/* Lo que el navegador llena solo (código y contraseña guardados) usa los colores de la app */
input:-webkit-autofill, input:-webkit-autofill:hover, input:-webkit-autofill:focus, textarea:-webkit-autofill {
  -webkit-box-shadow:0 0 0 1000px #FFFFFF inset !important; box-shadow:0 0 0 1000px #FFFFFF inset !important;
  -webkit-text-fill-color:#1D3327 !important; caret-color:#1D3327 !important; }
[data-testid$="RootElement"], [data-testid="stNumberInputContainer"] {
  background-color:#FFFFFF !important; border-color:#C9DCC6 !important; border-radius:14px !important; overflow:hidden; }
[data-testid$="RootElement"] input, [data-testid$="RootElement"] textarea, [data-testid="stNumberInputContainer"] input {
  background-color:transparent !important; font-family:'Fredoka', sans-serif !important; }
/* Línea que Streamlit dibuja debajo de las pestañas */
[data-testid="stTabs"] .react-aria-SelectionIndicator { display:none !important; }
[data-testid="stTabs"] [role="tablist"]::after { display:none !important; }
</style>""".replace("bottom:56px;", f"bottom:{SEPARACION_BARRA}px;")
st.html(CSS_EXTRA)

# ---------------------------------------------------------------- Modo oscuro
CSS_OSCURO = """<style>
.stApp { background:#1B2420 !important; color:#E4ECE6 !important; }
.stApp p, .stApp label, .stApp li, [data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"] p { color:#E4ECE6 !important; }
[data-testid="stCaptionContainer"], .stApp small { color:#9FB3A6 !important; }
h1, h2, h3 { color:#BFE3CB !important; }
[data-baseweb="tab-list"] { background:#26332C !important; }
button[data-baseweb="tab"] p { color:#C9D9CE !important; }
button[data-baseweb="tab"][aria-selected="true"] { background:#35463C !important; box-shadow:none !important; }
button[data-baseweb="tab"][aria-selected="true"] p { color:#FFFFFF !important; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button,
[data-testid="stLinkButton"] a, [data-testid="stBaseButton-segmented_control"] {
  background:#26332C !important; color:#E4ECE6 !important; border-color:#3D5045 !important; }
.stButton > button:hover, .stDownloadButton > button:hover { background:#2F4037 !important; }
button[kind="primary"], button[kind="primaryFormSubmit"] {
  background:#6FA07E !important; border-color:#6FA07E !important; color:#10251A !important; }
[data-baseweb="input"], [data-baseweb="input"] > div, [data-baseweb="textarea"], [data-baseweb="base-input"],
[data-baseweb="select"] > div, [data-testid="stTextArea"] div, [data-testid="stNumberInput"] div,
[data-testid="stDateInput"] div { background-color:#26332C !important; border-color:#3D5045 !important; }
input, textarea { color:#E4ECE6 !important; -webkit-text-fill-color:#E4ECE6 !important;
  background-color:#26332C !important; }
[data-baseweb="select"] span, [data-baseweb="select"] div { color:#E4ECE6 !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [role="listbox"] {
  background:#26332C !important; color:#E4ECE6 !important; }
[data-baseweb="popover"] li:hover { background:#35463C !important; }
[data-testid="stForm"], [data-testid="stMetric"], [data-testid="stExpander"] details,
[data-testid="stVegaLiteChart"], .stVegaLiteChart, [data-testid="stVerticalBlockBorderWrapper"] {
  background:#222D27 !important; border-color:#3D5045 !important; box-shadow:none !important; }
[data-testid="stExpander"] summary:hover { background:#2A3830 !important; }
[data-testid="stMetricValue"] { color:#BFE3CB !important; }
[data-testid="stMetricLabel"] p { color:#8FC29F !important; }
.saludo { background:linear-gradient(135deg,#222D27 0%,#2C3D33 100%) !important; border-color:#3D5045 !important; }
.saludo .s-hola { color:#BFE3CB !important; }
.saludo .s-sub, .hero p { color:#9FB3A6 !important; }
.hero .logo { background:#2C3D33 !important; box-shadow:0 0 0 8px #26332C !important; }
.chip { background:#26332C !important; border-color:#3D5045 !important; color:#CFE3D5 !important; }
.vacio, .agua, .logros, .meta-card, .instalar, [class*="st-key-tarjeta_"], .card-menu,
.menu-wrap, table.menu, .score {
  background:#222D27 !important; border-color:#3D5045 !important; color:#E4ECE6 !important; box-shadow:none !important; }
[class*="st-key-tarjeta_ok_"] { background:#25392D !important; border-left-color:#6FA07E !important; }
.score { background:linear-gradient(135deg,#222D27 0%,#2C3D33 100%) !important; }
.score .s-num, .t-body .m-tit, .m-tit, .meta-card b, .instalar .i-tit, .logros .l-top { color:#BFE3CB !important; }
.score .barra { background-color:#2F3D35 !important; }
.t-com, .card-menu .c-com, .score .s-msg, .agua .a-msg { color:#8FC29F !important; }
.t-body, .agua .a-top, .instalar, .instalar .i-sub { color:#E4ECE6 !important; }
.t-com .kc, .instalar .btn, .insignia { background:#2C3D33 !important; color:#CFE3D5 !important; }
.insignia .i-txt { color:#CFE3D5 !important; }
.insignia.bloqueada { background:#26302B !important; }
.m-sep, .t-body .m-sep { border-color:#3D5045 !important; }
table.menu th, .dia-head, .g-head { background:#3F6A50 !important; color:#FFFFFF !important; }
table.menu td { border-color:#3D5045 !important; color:#E4ECE6 !important; background:#222D27; }
table.menu td.comida, .g-comida { background:#2C3D33 !important; color:#BFE3CB !important; }
table.menu tr.indic td, .card-menu.indic { background:#2E2A22 !important; }
.alerta { background:#3A3222 !important; border-color:#5A4B2E !important; color:#F2E6CC !important; }
.marca, .marca-h { color:#CFE6D5 !important; }
.hero-sub { color:#9FB3A6 !important; }
/* Encabezados de los desplegables (al abrirse se ponían claros) */
[data-testid="stExpander"] summary, [data-testid="stExpander"] details[open] > summary,
[data-testid="stExpanderDetails"] { background:#26332C !important; color:#E4ECE6 !important; }
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary svg { color:#E4ECE6 !important; fill:#E4ECE6 !important; }
[data-testid="stExpanderDetails"] { background:#222D27 !important; }
/* Selectores, fechas, contraseñas y cuadros de texto */
[data-baseweb="select"] div, [data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div { background-color:#26332C !important; }
[data-baseweb="tag"], [data-baseweb="tag"] div, [data-baseweb="tag"] span {
  background-color:#5E8B6C !important; color:#FFFFFF !important; }
[data-testid="stTextInput"] button, [data-testid="stNumberInput"] button,
[data-testid="stDateInput"] button { background:#26332C !important; color:#E4ECE6 !important; }
[data-testid="stDateInput"] input, [data-testid="stNumberInput"] input, [data-testid="stTextInput"] input {
  color:#E4ECE6 !important; -webkit-text-fill-color:#E4ECE6 !important; opacity:1 !important; }
input::placeholder, textarea::placeholder { color:#7F9487 !important; -webkit-text-fill-color:#7F9487 !important; }
[data-testid="stTextArea"] textarea, [data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stTextArea"] [data-baseweb="base-input"] { background-color:#26332C !important;
  color:#E4ECE6 !important; -webkit-text-fill-color:#E4ECE6 !important; }
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] div { background:transparent !important; }
/* Calendario y menús desplegables */
[data-baseweb="calendar"], [data-baseweb="calendar"] div, [data-baseweb="datepicker"] {
  background-color:#26332C !important; color:#E4ECE6 !important; }
[data-baseweb="calendar"] [aria-selected="true"] div { background-color:#5E8B6C !important; }
[data-baseweb="menu"], [data-baseweb="menu"] li { background:#26332C !important; color:#E4ECE6 !important; }
/* Casillas y radios */
[data-testid="stCheckbox"] label span, [data-baseweb="radio"] div { border-color:#6FA07E !important; }
/* Avisos de Streamlit */
[data-testid="stAlert"] * { color:#E4ECE6 !important; }
/* Fondo general (también detrás de la barra del celular) */
html, body { background:#1B2420 !important; }
header[data-testid="stHeader"] { background:transparent !important; }
/* Botones Por día / Semana / Súper */
[data-testid="stButtonGroup"] button, [data-testid*="segmented_control"] {
  background:#26332C !important; border-color:#3D5045 !important; }
[data-testid="stButtonGroup"] button p, [data-testid="stButtonGroup"] button div,
[data-testid="stButtonGroup"] button span { color:#E4ECE6 !important; }
[data-testid="stButtonGroup"] button[kind$="Active"], [data-testid*="segmented_controlActive"],
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[aria-pressed="true"] {
  background:#5E8B6C !important; border-color:#6FA07E !important; }
[data-testid="stButtonGroup"] button[kind$="Active"] p, [data-testid*="segmented_controlActive"] p {
  color:#FFFFFF !important; }
/* Selectores: caja completa, flecha y lista de opciones */
[data-testid="stSelectbox"] div, [data-testid="stMultiSelect"] div {
  background-color:#26332C !important; color:#E4ECE6 !important; }
[data-testid="stTextInput"] div, [data-testid="stTextInput"] button {
  background-color:#26332C !important; color:#E4ECE6 !important; }
[data-testid="stTextInput"] svg { fill:#E4ECE6 !important; color:#E4ECE6 !important; }
[data-testid="stTextInput"] [data-testid="stWidgetLabel"], [data-testid="stTextInput"] [data-testid="stWidgetLabel"] div,
[data-testid="stSelectbox"] [data-testid="stWidgetLabel"], [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] div,
[data-testid="stMultiSelect"] [data-testid="stWidgetLabel"], [data-testid="stMultiSelect"] [data-testid="stWidgetLabel"] div {
  background-color:transparent !important; }
[data-testid="stSelectbox"] svg, [data-testid="stMultiSelect"] svg { fill:#E4ECE6 !important; color:#E4ECE6 !important; }
[data-testid="stMultiSelect"] [data-baseweb="tag"], [data-testid="stMultiSelect"] [data-baseweb="tag"] * {
  background-color:#5E8B6C !important; color:#FFFFFF !important; }
[data-baseweb="popover"], [data-baseweb="popover"] > div, [data-baseweb="popover"] ul,
[data-baseweb="popover"] li, [role="listbox"], [role="option"] {
  background-color:#26332C !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li *, [role="option"], [role="option"] * {
  color:#E4ECE6 !important; -webkit-text-fill-color:#E4ECE6 !important; opacity:1 !important; }
[data-baseweb="popover"] li[aria-selected="true"], [role="option"][aria-selected="true"],
[data-baseweb="popover"] li:hover, [role="option"]:hover { background-color:#3A5245 !important; }
/* Mensajes flotantes (cita agendada, cancelada, etc.) */
[data-testid="stToast"], [data-testid="stToastContainer"] > div {
  background:#2C3D33 !important; border:1px solid #3D5045 !important; }
[data-testid="stToast"] *, [data-testid="stToastContainer"] * { color:#E4ECE6 !important; }
/* Radios */
[data-testid="stRadio"] label p { color:#E4ECE6 !important; }
[data-testid="stTabs"] [role="tab"] { background:#26332C !important; border-color:#3D5045 !important; box-shadow:none !important; }
[data-testid="stTabs"] [role="tab"] p { color:#DCEBE0 !important; }
[data-testid="stTabs"] [role="tab"]:hover { background:#2F4037 !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background:#6FA07E !important; border-color:#6FA07E !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color:#10251A !important; }
[data-testid="stTabs"] [role="tablist"] { background:transparent !important; }
[class*="st-key-selpac_"] { background:#222D27 !important; border-color:#3D5045 !important;
  border-left-color:#6FA07E !important; box-shadow:0 6px 18px rgba(0,0,0,.35) !important; }
[class*="st-key-selpac_"] [data-testid="stWidgetLabel"] p { color:#BFE3CB !important; }
.chip-pac { background:#6FA07E !important; color:#10251A !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label { background:#26332C !important; border-color:#3D5045 !important; box-shadow:none !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:hover, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:hover { background:#2F4037 !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label p { color:#DCEBE0 !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"], .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] { background:#6FA07E !important; border-color:#6FA07E !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-tarjeta_cual div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p { color:#10251A !important; }
.cabeza .c-marca, .titular, .cuadro-n, .cuadro-t, .nivel, .t-cab .t-nom, [class*="st-key-tarjeta_"] .t-body, .plato .p-item.hecha { color:#E4ECE6 !important; }
.plato .p-item { color:#9FB3A6; }
.st-key-cuadro_agua { background:#1D3644 !important; } .st-key-cuadro_cita { background:#3A3420 !important; }
.st-key-cuadro_agua .st-key-menos_agua button { color:#CFE6F2 !important; }
.st-key-cuadro_cita .stButton > button { background:#FFD65C !important; border-color:#FFD65C !important; color:#1D3327 !important; }
.nivel { background:#2C4434 !important; }
[class*="st-key-tarjeta_"][class*="st-key-tarjeta_"] { background:#26332C !important; }
[class*="st-key-tarjeta_ok_"][class*="st-key-tarjeta_ok_"] .stButton > button { color:#E4ECE6 !important; border-color:#4A6153 !important; }
.stButton button[kind="primary"] p, [data-testid="stFormSubmitButton"] button p { color:#10251A !important; }
[class*="st-key-tarjeta_"] .stButton button[kind="primary"] p { color:#FFFFFF !important; }
@media (max-width: 640px) {
  .st-key-nav_pac { background:#222D27 !important; border-color:#3D5045 !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p { color:#C9D9CE !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p { color:#10251A !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) { background:#6FA07E !important; }
}
.caja, .minis > div, .medalla { background:#222D27 !important; border-color:#3D5045 !important; color:#E4ECE6 !important; }
.medalla.falta { background:transparent !important; }
.fila-n b, .minis b, .medalla b { color:#CFE3D5 !important; }
.suave, .minis span { color:#9FB3A6 !important; }
.barrita { background:#35463C !important; }
.barrita div { background:#6FA07E !important; }
input:-webkit-autofill, input:-webkit-autofill:hover, input:-webkit-autofill:focus, textarea:-webkit-autofill {
  -webkit-box-shadow:0 0 0 1000px #26332C inset !important; box-shadow:0 0 0 1000px #26332C inset !important;
  -webkit-text-fill-color:#E4ECE6 !important; caret-color:#E4ECE6 !important; }
[data-testid$="RootElement"], [data-testid="stNumberInputContainer"] {
  background-color:#26332C !important; border-color:#3D5045 !important; }
</style>"""


def es_oscuro() -> bool:
    return bool(st.session_state.get("oscuro"))


def _sincronizar_tema():
    if st.session_state.get("oscuro"):
        st.query_params["tema"] = "oscuro"
    elif "tema" in st.query_params:
        del st.query_params["tema"]


def interruptor_tema(clave: str):
    st.toggle("🌙 Modo oscuro" if clave == "paciente" else "🌙", key="oscuro", on_change=_sincronizar_tema, help="Modo oscuro")


if "oscuro" not in st.session_state:
    st.session_state.oscuro = st.query_params.get("tema") == "oscuro"
if st.session_state.oscuro:
    st.html(CSS_OSCURO)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                "septiembre", "octubre", "noviembre", "diciembre"]
ORDEN_COMIDAS = ["Desayuno", "Almuerzo", "Colación 1", "Comida", "Colación 2", "Cena", "Indicaciones"]
COLUMNAS_MENU = ["dia", "comida", "titulo", "platillo", "notas", "kcal", "kcal_dia"]
COLUMNAS_PACIENTE_EXTRA = [
    "meta_peso", "cambiar_pwd", "acepto_aviso", "estatura_m", "fecha_nacimiento", "meta_agua"
]
METRICAS = {
    "Peso (kg)": "peso_kg",
    "Grasa (%)": "grasa_pct",
    "Músculo (%)": "musculo_pct",
    "Circunferencia abdominal (cm)": "cintura_cm",
    "Cadera (cm)": "cadera_cm",
    "Músculo (kg)": "musculo_kg",  # registros anteriores
}


def metricas_con_datos(med: pd.DataFrame) -> list:
    """Solo las métricas que esa paciente sí tiene capturadas."""
    con = [k for k, c in METRICAS.items() if c in med.columns and med[c].notna().any()]
    return con or ["Peso (kg)"]
# Hojas que la app crea sola si no existen
HOJAS_NUEVAS = {
    "Bloqueos": ["fecha", "hora", "motivo"],
    "NotasPrivadas": ["id_paciente", "fecha", "nota"],
    "Registro": ["id_paciente", "fecha", "comida", "kcal"],
    "Agua": ["id_paciente", "fecha", "vasos"],
    "Pagos": ["id_pago", "id_paciente", "fecha", "monto", "metodo", "concepto", "id_cita"],
}


# ================================================================ Conexión
def credenciales():
    return Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )


@st.cache_resource
def conectar():
    try:
        # Reintenta solo (con espera creciente) si Google dice "demasiadas solicitudes"
        cliente = gspread.authorize(credenciales(), http_client=gspread.BackOffHTTPClient)
    except (AttributeError, TypeError):
        cliente = gspread.authorize(credenciales())
    return cliente.open(st.secrets["sheet_name"])


@st.cache_resource
def drive():
    return AuthorizedSession(credenciales())


# ---------------------------------------------------------------- Memoria compartida
# Las pestañas y sus encabezados se recuerdan para no pedírselos a Google en cada clic.
# Cada hoja tiene un número de "versión": al guardar en una hoja solo esa se vuelve a leer.
@st.cache_resource
def _memoria() -> dict:
    return {"pestanas": {}, "encabezados": {}, "versiones": {}}


def _pestana(nombre: str):
    mem = _memoria()["pestanas"]
    if nombre not in mem:
        mem[nombre] = conectar().worksheet(nombre)
    return mem[nombre]


def invalidar(nombre: str):
    """Avisa que la hoja cambió: la próxima lectura viene fresca de Google (para todos)."""
    versiones = _memoria()["versiones"]
    versiones[nombre] = versiones.get(nombre, 0) + 1
    _memoria()["encabezados"].pop(nombre, None)


def reintentar(funcion, *args, intentos: int = 4, **kwargs):
    """Respaldo extra: si Google limita las solicitudes, espera y vuelve a intentar."""
    import time

    for i in range(intentos):
        try:
            return funcion(*args, **kwargs)
        except gspread.exceptions.APIError as e:
            codigo = getattr(getattr(e, "response", None), "status_code", None)
            if codigo not in (429, 500, 503) or i == intentos - 1:
                raise
            time.sleep(2 ** (i + 1))


def hoja(nombre: str):
    """Devuelve la pestaña; si es una de las hojas nuevas y no existe, la crea."""
    try:
        return reintentar(_pestana, nombre)
    except gspread.WorksheetNotFound:
        encabezados = HOJAS_NUEVAS.get(nombre)
        if not encabezados:
            raise
        ws = conectar().add_worksheet(title=nombre, rows=1000, cols=max(6, len(encabezados)))
        ws.append_row(encabezados)
        _memoria()["pestanas"][nombre] = ws
        invalidar(nombre)
        return ws


def encabezados_de(nombre: str) -> list:
    mem = _memoria()["encabezados"]
    if nombre not in mem:
        mem[nombre] = reintentar(hoja(nombre).row_values, 1)
    return list(mem[nombre])


def asegurar_columnas(nombre: str, columnas: list[str]):
    """Agrega al Sheet los encabezados que falten."""
    encabezados = encabezados_de(nombre)
    faltan = [c for c in columnas if c not in encabezados]
    if faltan:
        ws = hoja(nombre)
        if ws.col_count < len(encabezados) + len(faltan):
            reintentar(ws.add_cols, len(faltan))
        for k, c in enumerate(faltan):
            reintentar(ws.update_cell, 1, len(encabezados) + k + 1, c)
        invalidar(nombre)
        _memoria()["encabezados"][nombre] = encabezados + faltan
    return encabezados + faltan


@st.cache_data(ttl=180, show_spinner=False)
def _leer(nombre: str, version: int) -> pd.DataFrame:
    try:
        ws = reintentar(_pestana, nombre)
    except gspread.WorksheetNotFound:
        return pd.DataFrame(columns=HOJAS_NUEVAS.get(nombre, []))
    valores = reintentar(ws.get_all_values)
    if not valores:
        return pd.DataFrame(columns=HOJAS_NUEVAS.get(nombre, []))
    encabezados = [c for c in valores[0]]
    _memoria()["encabezados"][nombre] = encabezados
    filas = [f + [""] * (len(encabezados) - len(f)) for f in valores[1:]]
    df = pd.DataFrame([f[: len(encabezados)] for f in filas], columns=encabezados)
    df = df.loc[:, [c for c in df.columns if c]]
    # Igual que antes: números como números (para teléfonos, kcal, pesos…)
    for c in df.columns:
        convertida = pd.to_numeric(df[c], errors="coerce")
        if df[c].astype(str).str.strip().ne("").any() and convertida[df[c].astype(str).str.strip() != ""].notna().all():
            if (convertida.dropna() % 1 == 0).all():
                convertida = convertida.astype("Int64")
            df[c] = convertida.astype(object).where(df[c].astype(str).str.strip() != "", "")
    if "id_paciente" in df.columns:
        df["id_paciente"] = df["id_paciente"].astype(str).str.strip().str.upper()
    return df


def leer(nombre: str) -> pd.DataFrame:
    """Lee una hoja (desde la memoria si nadie la ha cambiado; se refresca cada 3 min)."""
    return _leer(nombre, _memoria()["versiones"].get(nombre, 0)).copy()


def agregar_filas(nombre: str, filas: list[dict]):
    """Agrega filas respetando el orden de los encabezados (y crea columnas que falten)."""
    claves = list(dict.fromkeys(k for f in filas for k in f))
    encabezados = asegurar_columnas(nombre, claves)
    valores = [[f.get(c, "") for c in encabezados] for f in filas]
    reintentar(hoja(nombre).append_rows, valores, value_input_option="RAW")
    invalidar(nombre)


def actualizar_celda(nombre: str, fila_df: int, columna: str, valor):
    """fila_df = índice del DataFrame leído con leer() (fila 0 = fila 2 del Sheet)."""
    encabezados = asegurar_columnas(nombre, [columna])
    reintentar(hoja(nombre).update_cell, fila_df + 2, encabezados.index(columna) + 1, valor)
    invalidar(nombre)


def _vivo(nombre: str) -> pd.DataFrame:
    """Lectura directa de Google (para borrar sin riesgo de equivocarse de fila)."""
    valores = reintentar(hoja(nombre).get_all_values)
    if len(valores) < 2:
        return pd.DataFrame()
    enc = valores[0]
    return pd.DataFrame([(f + [""] * len(enc))[: len(enc)] for f in valores[1:]], columns=enc)


def borrar_donde(nombre: str, **campos):
    """Borra las filas donde todas las columnas indicadas coinciden (leyendo en vivo)."""
    ws = hoja(nombre)
    vivo = _vivo(nombre)
    if vivo.empty:
        return
    mask = pd.Series(True, index=vivo.index)
    for col, val in campos.items():
        mask &= vivo[col].astype(str).str.strip().str.upper() == str(val).strip().upper()
    for i in sorted(vivo.index[mask], reverse=True):
        reintentar(ws.delete_rows, int(i) + 2)
    invalidar(nombre)


def borrar_filas_de(nombre: str, pid: str) -> int:
    """Borra todas las filas de una paciente en una hoja, en UNA sola llamada a Google."""
    try:
        ws = reintentar(_pestana, nombre)
    except gspread.WorksheetNotFound:
        return 0
    vivo = _vivo(nombre)
    if vivo.empty or "id_paciente" not in vivo.columns:
        return 0
    indices = sorted(vivo.index[vivo["id_paciente"].astype(str).str.strip().str.upper() == pid].tolist())
    if not indices:
        return 0
    grupos = []  # filas seguidas se borran juntas
    for i in indices:
        if grupos and i == grupos[-1][1]:
            grupos[-1][1] = i + 1
        else:
            grupos.append([i, i + 1])
    solicitudes = [
        {"deleteDimension": {"range": {"sheetId": ws.id, "dimension": "ROWS",
                                       "startIndex": a + 1, "endIndex": b + 1}}}
        for a, b in reversed(grupos)  # de abajo hacia arriba para no mover las demás
    ]
    reintentar(conectar().batch_update, {"requests": solicitudes})
    invalidar(nombre)
    return len(indices)


def eliminar_paciente(pid: str, borrar_pagos: bool) -> dict:
    hojas_paciente = ["Mediciones", "Menus", "Citas", "Registro", "Agua", "NotasPrivadas"]
    if borrar_pagos:
        hojas_paciente.append("Pagos")
    borradas = {h: borrar_filas_de(h, pid) for h in hojas_paciente}
    borradas["Pacientes"] = borrar_filas_de("Pacientes", pid)
    return borradas


def borrar_menu(pid: str, fecha: str):
    """Borra el menú de una paciente con esa fecha_inicio (leyendo el Sheet en vivo)."""
    ws = hoja("Menus")
    vivo = _vivo("Menus")
    if vivo.empty:
        return
    mask = (vivo["id_paciente"].astype(str).str.strip().str.upper() == pid) & (
        vivo["fecha_inicio"].apply(fecha_iso) == fecha
    )
    for i in sorted(vivo.index[mask], reverse=True):
        reintentar(ws.delete_rows, int(i) + 2)
    invalidar("Menus")


def idx_paciente(pid: str):
    pacientes = leer("Pacientes")
    filas = pacientes.index[pacientes["id_paciente"] == pid]
    return int(filas[0]) if len(filas) else None


# ================================================================ Utilidades
def a_numero(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(serie.astype(str).str.replace(",", "."), errors="coerce")


def sin_acentos(texto) -> str:
    t = unicodedata.normalize("NFKD", str(texto).strip().lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def hora_hhmm(valor) -> str:
    """'9:00', '09:00', '9:00:00' -> '09:00'."""
    partes = str(valor).strip().split(":")
    try:
        return f"{int(partes[0]):02d}:{int(partes[1]) if len(partes) > 1 else 0:02d}"
    except ValueError:
        return str(valor).strip()


def fecha_iso(valor) -> str:
    f = pd.to_datetime(str(valor).strip(), errors="coerce")
    return "" if pd.isna(f) else f.strftime("%Y-%m-%d")


def fecha_bonita(d) -> str:
    return f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1]}"


def ahora_mx() -> datetime:
    # Hora del centro de México (sin horario de verano desde 2022)
    return datetime.now(timezone(timedelta(hours=-6))).replace(tzinfo=None)


def citas_limpias(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if df.empty:
        # Sin citas: tabla vacía pero con "inicio" como fecha, para que los filtros no fallen
        vacia = pd.DataFrame(columns=["id_cita", "id_paciente", "fecha", "hora", "estado", "notas"], dtype=str)
        vacia["inicio"] = pd.Series(dtype="datetime64[ns]")
        return vacia
    df["id_paciente"] = df["id_paciente"].astype(str).str.strip().str.upper()
    df["fecha"] = df["fecha"].apply(fecha_iso)
    df["hora"] = df["hora"].apply(hora_hhmm)
    df["estado"] = df["estado"].astype(str).str.strip().str.lower()
    df["inicio"] = pd.to_datetime(df["fecha"].astype(str) + " " + df["hora"].astype(str), errors="coerce")
    return df


def siguiente_id(serie: pd.Series, prefijo: str) -> str:
    nums = pd.to_numeric(serie.astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    maximo = nums.max()
    return f"{prefijo}{(0 if pd.isna(maximo) else int(maximo)) + 1:03d}"


# ================================================================ Contraseñas
def crear_hash(password: str) -> str:
    sal = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), sal, 200_000).hex()
    return f"{sal.hex()}${h}"


def verificar(password: str, guardado: str) -> bool:
    """El Sheet guarda 'sal$hash'."""
    try:
        sal, hash_guardado = guardado.split("$")
        calculado = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(sal), 200_000
        ).hex()
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calculado, hash_guardado)



def numero(valor):
    """Convierte '65', '65.5', '65,5' a float; vacío o inválido -> None."""
    try:
        v = float(str(valor).replace(",", ".").strip())
        return None if pd.isna(v) else v
    except ValueError:
        return None


def link_whatsapp(telefono, mensaje: str):
    digitos = re.sub(r"\D", "", str(telefono))
    if len(digitos) == 10:  # número mexicano sin lada de país
        digitos = "52" + digitos
    if len(digitos) < 11:
        return None
    return f"https://wa.me/{digitos}?text={quote(mensaje)}"


def slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", sin_acentos(texto)).strip("_")


# ================================================================ Gráfica
def unidad_de(nombre: str) -> str:
    m = re.search(r"\(([^)]*)\)", nombre)
    return m.group(1) if m else ""


def titulo_metrica(nombre: str) -> str:
    return re.sub(r"\s*\([^)]*\)", "", nombre).strip()


def grafica_metrica(med: pd.DataFrame, nombre: str, columna: str, meta=None):
    """Un punto por consulta, separados de forma pareja (no por días)."""
    d = med.dropna(subset=[columna])[["fecha", columna]].copy()
    etiquetas, vistas = [], {}
    for f in d["fecha"]:
        e = f"{f.day} {MESES[f.month - 1]} {str(f.year)[2:]}"
        vistas[e] = vistas.get(e, 0) + 1
        etiquetas.append(e if vistas[e] == 1 else f"{e} ({vistas[e]})")
    d["consulta"] = etiquetas
    orden = list(d["consulta"])
    oscuro = es_oscuro()
    base = alt.Chart(d).encode(
        x=alt.X("consulta:O", sort=orden, title=None,
                axis=alt.Axis(labelAngle=-35 if len(orden) > 6 else 0, labelOverlap=False)),
        y=alt.Y(f"{columna}:Q", title=None, scale=alt.Scale(zero=False, nice=True)),
        tooltip=[
            alt.Tooltip("consulta:O", title="Consulta"),
            alt.Tooltip(f"{columna}:Q", title=nombre, format=".1f"),
        ],
    )
    color = "#6FB583" if oscuro else VERDE
    linea = base.mark_line(color=color, strokeWidth=3)
    puntos = base.mark_circle(size=95, color=color, stroke="#1B2420" if oscuro else "#fff",
                              strokeWidth=2, opacity=1)
    valores = base.mark_text(dy=-14, fontSize=11, fontWeight="bold", font="Fredoka",
                             color="#CFE6D5" if oscuro else "#36594A").encode(
        text=alt.Text(f"{columna}:Q", format=".1f"))
    capas = linea + puntos + valores
    if meta is not None:
        df_meta = pd.DataFrame({"meta": [meta]})
        regla = alt.Chart(df_meta).mark_rule(
            color="#C9A66B", strokeDash=[6, 5], strokeWidth=2
        ).encode(y="meta:Q", tooltip=[alt.Tooltip("meta:Q", title="Meta")])
        capas = capas + regla
    return (
        capas.properties(height=210, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor="#9FB3A6" if oscuro else "#6b7a70", labelFont="Fredoka", labelFontSize=12,
            gridColor="#2E3A33" if oscuro else "#E8EFE8", domain=False, ticks=False,
        )
    )


def graficas_apiladas(med: pd.DataFrame, meta=None):
    """Todas las medidas capturadas, una debajo de otra (sin altura)."""
    for nombre in metricas_con_datos(med):
        col = METRICAS[nombre]
        if col not in med.columns:
            continue
        serie = med[col].dropna()
        if serie.empty:
            continue
        uni = unidad_de(nombre)
        uni = uni if uni == "%" else f" {uni}"
        ini, fin = float(serie.iloc[0]), float(serie.iloc[-1])
        if len(serie) >= 2:
            dif = fin - ini
            signo = "−" if dif < 0 else "+"
            txt = (f"{ini:.1f}{uni} → {fin:.1f}{uni} "
                   f'<span style="color:{"#8FC29F" if es_oscuro() else VERDE};font-weight:600">({signo}{abs(dif):.1f}{uni})</span>')
        else:
            txt = f"{fin:.1f}{uni}"
        st.html(f'<div style="font-size:15.5px;margin:18px 0 0 2px">'
                f'<b>{html.escape(titulo_metrica(nombre))}:</b> {txt}</div>')
        st.altair_chart(
            grafica_metrica(med, nombre, col, meta if col == "peso_kg" else None),
            width="stretch",
        )


def mediciones_de(pid: str) -> pd.DataFrame:
    med = leer("Mediciones")
    med = med[med["id_paciente"] == pid].copy()
    if med.empty:
        return med
    med["fecha"] = pd.to_datetime(med["fecha"], errors="coerce")
    for c in METRICAS.values():
        med[c] = a_numero(med[c]) if c in med.columns else float("nan")
    return med.dropna(subset=["fecha"]).sort_values("fecha")


# ================================================================ PDFs de Canva (Google Drive)
@st.cache_data(ttl=300)
def listar_pdfs() -> list[dict]:
    """PDFs que la nutrióloga compartió con la cuenta de la app."""
    q = "mimeType='application/pdf' and trashed=false"
    carpeta = str(st.secrets.get("drive_folder_id", "")).strip()
    if carpeta:
        q += f" and '{carpeta}' in parents"
    archivos, token = [], None
    while True:
        r = drive().get(
            "https://www.googleapis.com/drive/v3/files",
            params={
                "q": q,
                "fields": "nextPageToken, files(id,name,modifiedTime)",
                "pageSize": 1000,
                "pageToken": token,
                "supportsAllDrives": True,
                "includeItemsFromAllDrives": True,
            },
        )
        r.raise_for_status()
        datos = r.json()
        archivos += datos.get("files", [])
        token = datos.get("nextPageToken")
        if not token:
            return archivos


def normalizar_nombre(texto) -> str:
    return re.sub(r"[^a-z0-9]+", " ", sin_acentos(texto)).strip()


def pdf_de(pid: str, nombre: str):
    """El PDF más reciente cuyo nombre empiece con el código (P001 ...) o con el
    nombre completo de la paciente seguido de la fecha (ALMA EDITH AGUIRRE. 10 octubre...)."""
    try:
        archivos = listar_pdfs()
    except Exception:
        return None
    n_nombre, n_id = normalizar_nombre(nombre), pid.lower()
    propios = []
    for a in archivos:
        n = normalizar_nombre(a["name"].removesuffix(".pdf"))
        por_id = n.split(" ")[0] == n_id
        resto = n[len(n_nombre):].strip()
        por_nombre = bool(n_nombre) and n.startswith(n_nombre) and (resto == "" or resto[0].isdigit())
        if por_id or por_nombre:
            propios.append(a)
    return max(propios, key=lambda a: a["modifiedTime"]) if propios else None


@st.cache_data(ttl=600, show_spinner="Cargando PDF…")
def descargar_pdf(file_id: str, modificado: str) -> bytes:
    r = drive().get(
        f"https://www.googleapis.com/drive/v3/files/{file_id}",
        params={"alt": "media", "supportsAllDrives": True},
    )
    r.raise_for_status()
    return r.content


@st.cache_data(show_spinner=False)
def pdf_a_imagenes(datos: bytes) -> list[bytes]:
    import pymupdf

    doc = pymupdf.open(stream=datos, filetype="pdf")
    return [pagina.get_pixmap(dpi=150).tobytes("png") for pagina in doc]


def mostrar_pdf(archivo: dict, clave: str):
    datos = descargar_pdf(archivo["id"], archivo["modifiedTime"])
    try:
        for img in pdf_a_imagenes(datos):
            st.image(img, width="stretch")
    except ImportError:
        st.caption("Descarga el PDF para verlo.")
    nombre = archivo["name"] if archivo["name"].lower().endswith(".pdf") else archivo["name"] + ".pdf"
    st.download_button(
        "⬇️ Descargar PDF",
        datos,
        file_name=nombre,
        mime="application/pdf",
        width="stretch",
        key=clave,
    )


# ================================================================ Menú con el estilo de la nutrióloga
CSS_MENU = """<style>
.menu-wrap{overflow-x:auto;border:1px solid #DCE6D8;border-radius:16px;box-shadow:0 2px 12px rgba(54,89,74,.06)}
table.menu{border-collapse:collapse;width:100%;min-width:950px;table-layout:fixed;background:#fff;color:#33433A;
  font-family:'Fredoka', sans-serif;font-size:13px;line-height:1.35}
table.menu th{background:#6F9A7C;color:#fff;font-weight:400;padding:9px 6px;letter-spacing:.5px}
table.menu td{border:1px solid #DCE6D8;padding:8px 9px;vertical-align:middle}
table.menu td.comida{background:#E5EFE2;color:#5E8B6C;font-weight:600;text-align:center;
  text-transform:uppercase;width:92px}
table.menu td.junta{text-align:center}
table.menu tr.indic td{background:#F6F0E1}
.m-tit{font-family:'Fredoka', sans-serif;font-weight:600;color:#36594A;text-transform:uppercase;text-align:center;margin-bottom:6px}
.m-sep{border-top:1px solid #E8EEE5;margin:7px 0}
.dia-head{background:#1F6B3E;color:#fff;border-radius:18px;padding:10px 16px;
  font-family:'Fredoka', sans-serif;font-weight:600;font-size:1.15rem}
.card-menu{background:#F4F9F1;color:#1D3327;border-radius:22px;
  padding:12px 14px;margin:10px 0;font-family:'Fredoka', sans-serif;font-size:15px}
.card-menu .c-com{font-size:12px;font-weight:600;color:#5E8B6C;letter-spacing:1px;
  text-transform:uppercase;margin-bottom:4px;opacity:.8}
.card-menu .m-tit{text-align:left;font-size:16px;margin-bottom:4px}
.card-menu.indic{background:#F6F0E1}
</style>"""


def menu_limpio(df: pd.DataFrame) -> pd.DataFrame:
    df = df.reindex(columns=COLUMNAS_MENU).fillna("").astype(str)
    for c in COLUMNAS_MENU:
        df[c] = df[c].str.strip()
    return df[(df["platillo"] != "") | (df["titulo"] != "")]


def items_de(m: pd.DataFrame, dia: str, comida: str) -> pd.DataFrame:
    """Lo específico del día manda; si no hay, se usa lo de 'Todos'."""
    de_comida = m[m["comida"] == comida]
    propios = de_comida[de_comida["dia"] == dia]
    return propios if not propios.empty else de_comida[de_comida["dia"] == "Todos"]


def es_titulo(linea: str) -> bool:
    return linea == linea.upper() and any(ch.isalpha() for ch in linea)


def texto_html(texto: str) -> str:
    """Líneas en MAYÚSCULAS = título en negritas; línea en blanco = separador."""
    partes, sep = [], False
    for linea in str(texto).splitlines():
        linea = linea.strip()
        if not linea:
            sep = bool(partes)
            continue
        if sep:
            partes.append('<div class="m-sep"></div>')
            sep = False
        clase = ' class="m-tit"' if es_titulo(linea) else ""
        partes.append(f"<div{clase}>{html.escape(linea)}</div>")
    return "".join(partes)


def celda_html(items: pd.DataFrame) -> str:
    bloques = []
    for _, f in items.iterrows():
        b = ""
        if f["titulo"]:
            b += f'<div class="m-tit">{html.escape(f["titulo"])}</div>'
        if f["platillo"]:
            b += texto_html(f["platillo"])
        if f["notas"]:
            b += f'<div class="m-sep"></div>{texto_html(f["notas"])}'
        bloques.append(b)
    return '<div class="m-sep"></div>'.join(bloques)


def menu_semana_html(m: pd.DataFrame) -> str:
    m = menu_limpio(m)
    filas = []
    for comida in ORDEN_COMIDAS[:-1]:
        if comida not in set(m["comida"]):
            continue
        celdas = [celda_html(items_de(m, d, comida)) for d in DIAS]
        tds, i = "", 0
        while i < len(DIAS):  # junta días seguidos iguales, como en su formato
            j = i
            while j + 1 < len(DIAS) and celdas[j + 1] == celdas[i]:
                j += 1
            span = j - i + 1
            clase = ' class="junta"' if span > 1 else ""
            tds += f'<td colspan="{span}"{clase}>{celdas[i]}</td>'
            i = j + 1
        filas.append(f'<tr><td class="comida">{comida}</td>{tds}</tr>')
    for extra, titulo in (("Indicaciones", "Indicaciones"), ("Agua", "Consumo de agua")):
        bloque = m[m["comida"] == extra]
        if not bloque.empty:
            filas.append(
                f'<tr class="indic"><td class="comida">{titulo}</td>'
                f'<td colspan="7">{celda_html(bloque)}</td></tr>'
            )
    cabecera = "<tr><th>COMIDA</th>" + "".join(f"<th>{d.upper()}</th>" for d in DIAS) + "</tr>"
    kd = kcal_dia_de(m)
    arriba = f'<div class="kcal-dia">🔥 Plan de <b>{kd:,} kcal</b> diarias</div>' if kd else ""
    return (
        f'{CSS_MENU}{arriba}<div class="menu-wrap"><table class="menu"><thead>{cabecera}</thead>'
        f'<tbody>{"".join(filas)}</tbody></table></div>'
    )


def menu_dia_html(m: pd.DataFrame, dia: str) -> str:
    m = menu_limpio(m)
    tarjetas = ""
    for comida in ORDEN_COMIDAS[:-1]:
        items = items_de(m, dia, comida)
        if not items.empty:
            tarjetas += f'<div class="card-menu"><div class="c-com">{comida}</div>{celda_html(items)}</div>'
    tarjetas += extras_html(m)
    return f'{CSS_MENU}<div class="dia-head">{dia}</div>{tarjetas}'


def extras_html(m: pd.DataFrame) -> str:
    """Tarjetas de Indicaciones y Consumo de agua."""
    salida = ""
    for extra, titulo in (("Indicaciones", "Indicaciones"), ("Agua", "💧 Consumo de agua")):
        bloque = m[m["comida"] == extra]
        if not bloque.empty:
            salida += (
                f'<div class="card-menu indic"><div class="c-com">{titulo}</div>'
                f"{celda_html(bloque)}</div>"
            )
    return salida


CSS_CUADRICULA = """<style>
.block-container { max-width: 1500px !important; }
.g-head { background:#6F9A7C; color:#fff; border-radius:10px; text-align:center; padding:8px 4px;
  font-weight:600; font-size:.78rem; letter-spacing:.6px; }
.g-comida { background:#E5EFE2; color:#36594A; border-radius:10px; text-align:center; padding:10px 4px;
  font-weight:600; font-size:.8rem; letter-spacing:.5px; margin-bottom:6px; }
textarea { font-size:13.5px !important; line-height:1.4 !important; }
[data-testid="stTextArea"] textarea,
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stTextArea"] [data-baseweb="base-input"] {
  background-color:#F8F3E6 !important; color:#33433A !important;
  -webkit-text-fill-color:#33433A !important;
}
[data-testid="stTextArea"] textarea { border-radius:12px !important; }
[data-testid="stTextArea"] textarea::placeholder {
  color:#B8AE9C !important; -webkit-text-fill-color:#B8AE9C !important; opacity:1 !important;
}
</style>"""

CSS_CUADRICULA_OSCURO = CSS_CUADRICULA.replace(
    "background-color:#F8F3E6 !important; color:#33433A !important;\n  -webkit-text-fill-color:#33433A !important;",
    "background-color:#26332C !important; color:#E4ECE6 !important;\n  -webkit-text-fill-color:#E4ECE6 !important;",
).replace(
    ".g-comida { background:#E5EFE2; color:#36594A;", ".g-comida { background:#2C3D33; color:#BFE3CB;"
).replace(".g-head { background:#6F9A7C;", ".g-head { background:#3F6A50;")


def texto_de(items: pd.DataFrame) -> str:
    """Convierte filas guardadas al texto que se edita en la cuadrícula."""
    bloques = []
    for _, f in items.iterrows():
        lineas = []
        if f["titulo"]:
            lineas.append(f["titulo"].upper())
        if f["platillo"]:
            lineas.append(f["platillo"])
        if f["notas"]:
            lineas += ["", f["notas"]]
        bloques.append("\n".join(lineas))
    return "\n\n".join(bloques)


def _inicial(clave: str, valor):
    """Pone el valor inicial de un campo SOLO la primera vez; después manda lo que escriba la usuaria."""
    if clave not in st.session_state:
        st.session_state[clave] = valor


def vaciar_cuadros(k: str):
    """Deja en blanco todos los cuadros del menú que se está editando."""
    for clave in list(st.session_state.keys()):
        if isinstance(clave, str) and (
            clave.startswith(f"c_{k}_") or clave.startswith(f"todos_{k}_")
            or clave in (f"indic_{k}", f"agua_{k}")
        ):
            st.session_state[clave] = ""


def capturar_semana(actual: pd.DataFrame, tiempos: list[str], k: str) -> list[dict]:
    """Dibuja la semana como en Canva y devuelve las filas a guardar."""
    st.html(CSS_CUADRICULA_OSCURO if es_oscuro() else CSS_CUADRICULA)
    anchos = [1.1] + [1] * 7
    filas = []

    cab = st.columns(anchos, gap="small")
    cab[0].html('<div class="g-head">COMIDA</div>')
    for col, d in zip(cab[1:], DIAS):
        col.html(f'<div class="g-head">{d.upper()}</div>')

    for comida in tiempos:
        de_c = actual[actual["comida"] == comida]
        solo_todos = not de_c.empty and set(de_c["dia"]) == {"Todos"}
        clave_igual = f"igual_{k}_{comida}"
        igual = st.session_state.get(clave_igual, solo_todos)

        cols = st.columns([1.1, 7] if igual else anchos, gap="small")
        with cols[0]:
            st.html(f'<div class="g-comida">{comida.upper()}</div>')
            _inicial(clave_igual, solo_todos)
            st.toggle("Igual toda la semana", key=clave_igual)

        if igual:
            inicial = texto_de(de_c[de_c["dia"] == "Todos"]) or texto_de(items_de(de_c, "Lunes", comida))
            _inicial(f"todos_{k}_{comida}", inicial)
            t = cols[1].text_area(
                comida, label_visibility="collapsed", height=110, key=f"todos_{k}_{comida}",
            )
            if t.strip():
                filas.append({"dia": "Todos", "comida": comida, "titulo": "", "platillo": t.strip(),
                              "notas": ""})
        else:
            for col, d in zip(cols[1:], DIAS):
                _inicial(f"c_{k}_{comida}_{d}", texto_de(items_de(de_c, d, comida)))
                t = col.text_area(
                    f"{comida} {d}", label_visibility="collapsed", height=170,
                    key=f"c_{k}_{comida}_{d}",
                )
                if t.strip():
                    filas.append({"dia": d, "comida": comida, "titulo": "", "platillo": t.strip(),
                                  "notas": ""})
        st.write("")

    # Indicaciones (agua, etc.)
    cols = st.columns([1.1, 7], gap="small")
    cols[0].html('<div class="g-comida">INDICACIONES</div>')
    _inicial(f"indic_{k}", texto_de(actual[actual["comida"] == "Indicaciones"]))
    t = cols[1].text_area(
        "Indicaciones", label_visibility="collapsed", height=80,
        key=f"indic_{k}",
    )
    if t.strip():
        filas.append({"dia": "Todos", "comida": "Indicaciones", "titulo": "", "platillo": t.strip(), "notas": ""})

    # Consumo de agua
    cols = st.columns([1.1, 7], gap="small")
    cols[0].html('<div class="g-comida">CONSUMO DE AGUA</div>')
    _inicial(f"agua_{k}", texto_de(actual[actual["comida"] == "Agua"]))
    t = cols[1].text_area(
        "Consumo de agua", label_visibility="collapsed", height=68,
        key=f"agua_{k}",
    )
    if t.strip():
        filas.append({"dia": "Todos", "comida": "Agua", "titulo": "", "platillo": t.strip(), "notas": ""})
    return filas


def menu_excel(m: pd.DataFrame, nombre: str, vigente) -> bytes:
    """Menú semanal en Excel con el mismo formato de la app."""
    from io import BytesIO

    from openpyxl import Workbook
    from openpyxl.cell.rich_text import CellRichText, TextBlock
    from openpyxl.cell.text import InlineFont
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    m = menu_limpio(m)
    wb = Workbook()
    ws = wb.active
    ws.title = "Menú"

    fino = Side(style="thin", color="C9D8C9")
    borde = Border(left=fino, right=fino, top=fino, bottom=fino)
    verde = PatternFill("solid", fgColor="6F9A7C")
    verde_claro = PatternFill("solid", fgColor="E5EFE2")
    crema = PatternFill("solid", fgColor="F6F0E1")
    centro = Alignment(horizontal="center", vertical="center", wrap_text=True)
    normal = InlineFont(rFont="Calibri", sz=10, color="33433A")
    negrita = InlineFont(rFont="Calibri", sz=10, b=True, color="36594A")

    ws.merge_cells("A1:H1")
    ws["A1"] = f"Menú de {nombre}"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="36594A")
    ws.merge_cells("A2:H2")
    kd = kcal_dia_de(m)
    ws["A2"] = " · ".join(x for x in [
        f"Vigente desde el {vigente:%d/%m/%Y}" if vigente is not None else "",
        f"Kcal diarias: {kd:,}" if kd else "",
    ] if x)
    ws["A2"].font = Font(name="Calibri", size=11, color="6B7A70")

    def texto_rico(texto: str):
        partes = CellRichText()
        lineas = [ln.strip() for ln in texto.splitlines()]
        for i, ln in enumerate(lineas):
            fin = "\n" if i < len(lineas) - 1 else ""
            partes.append(TextBlock(negrita if ln and es_titulo(ln) else normal, ln + fin))
        return partes, len(lineas)

    fila = 4
    for col, titulo in enumerate(["COMIDA"] + [d.upper() for d in DIAS], start=1):
        c = ws.cell(fila, col, titulo)
        c.fill, c.alignment, c.border = verde, centro, borde
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    ws.row_dimensions[fila].height = 22

    def fila_comida(etiqueta: str, textos: list[str], relleno=None):
        nonlocal fila
        fila += 1
        c = ws.cell(fila, 1, etiqueta.upper())
        c.fill, c.alignment, c.border = verde_claro, centro, borde
        c.font = Font(name="Calibri", size=10, bold=True, color="36594A")
        max_lineas, i = 1, 0
        while i < len(textos):
            j = i
            while j + 1 < len(textos) and textos[j + 1] == textos[i]:
                j += 1
            celda = ws.cell(fila, i + 2)
            if textos[i]:
                celda.value, n = texto_rico(textos[i])
                ancho = j - i + 1
                max_lineas = max(max_lineas, n + len(textos[i]) // (30 * ancho))
            for k in range(i, j + 1):
                ws.cell(fila, k + 2).border = borde
                if relleno:
                    ws.cell(fila, k + 2).fill = relleno
            celda.alignment = centro
            if j > i:
                ws.merge_cells(start_row=fila, start_column=i + 2, end_row=fila, end_column=j + 2)
            i = j + 1
        ws.row_dimensions[fila].height = max(30, 14 * max_lineas + 8)

    for comida in ORDEN_COMIDAS[:-1]:
        if comida in set(m["comida"]):
            fila_comida(comida, [texto_de(items_de(m, d, comida)) for d in DIAS])
    for extra, titulo in (("Indicaciones", "Indicaciones"), ("Agua", "Consumo de agua")):
        bloque = m[m["comida"] == extra]
        if not bloque.empty:
            fila_comida(titulo, [texto_de(bloque)] * 7, relleno=crema)

    ws.column_dimensions["A"].width = 16
    for letra in "BCDEFGH":
        ws.column_dimensions[letra].width = 26
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    salida = BytesIO()
    wb.save(salida)
    return salida.getvalue()



def menus_de(pid: str):
    """Todos los menús de la paciente: ({fecha: df}, fecha_vigente)."""
    menus = leer("Menus")
    if menus.empty:
        return {}, None
    m = menus[menus["id_paciente"] == pid].copy()
    if m.empty:
        return {}, None
    m["fecha_dt"] = pd.to_datetime(m["fecha_inicio"].apply(fecha_iso), errors="coerce")
    m = m.dropna(subset=["fecha_dt"])
    por_fecha = {f: g for f, g in m.groupby("fecha_dt")}
    if not por_fecha:
        return {}, None
    hoy = pd.Timestamp(ahora_mx().date())
    # El vigente es el más reciente que ya empezó (si no hay, el más próximo)
    ya = [f for f in por_fecha if f <= hoy]
    vigente = max(ya) if ya else min(por_fecha)
    return por_fecha, vigente


def kcal_de(m: pd.DataFrame, comida: str):
    if "kcal" not in m.columns:
        return None
    v = pd.to_numeric(m.loc[m["comida"] == comida, "kcal"], errors="coerce").dropna()
    return int(v.iloc[0]) if not v.empty else None


def kcal_dia_de(m: pd.DataFrame):
    """Kcal diarias que escribió la nutrióloga (menús viejos: suma de cada tiempo)."""
    if m is None or m.empty:
        return None
    if "kcal_dia" in m.columns:
        v = pd.to_numeric(m["kcal_dia"], errors="coerce").dropna()
        v = v[v > 0]
        if not v.empty:
            return int(v.iloc[0])
    total = sum(k for k in (kcal_de(m, c) for c in ORDEN_COMIDAS[:-1]) if k)
    return total or None


def meta_agua_menu(m: pd.DataFrame):
    """Vasos al día según el cuadro 'Consumo de agua' (ej. '2.8 litros (11 vasos aprox.)')."""
    if m is None or m.empty:
        return None
    m = menu_limpio(m)
    texto = sin_acentos(texto_de(m[m["comida"] == "Agua"]))
    if not texto:
        return None
    v = re.search(r"(\d+)\s*vasos?", texto)
    if v:
        n = int(v.group(1))
    else:
        lt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:l\b|lt|litro)", texto)
        if not lt:
            return None
        n = round(float(lt.group(1).replace(",", ".")) / 0.25)
    return n if 1 <= n <= 30 else None


def comidas_del_dia(m: pd.DataFrame, dia: str) -> list[str]:
    return [c for c in ORDEN_COMIDAS[:-1] if not items_de(m, dia, c).empty]


# ---------------------------------------------------------------- Lista del súper
_CANT = r"(?:\d+/\d+|\d+(?:[.,]\d+)?(?:\s*-\s*\d+)?|[½⅓¼¾]|(?:medi[oa]|un[oa]?)(?=\s))"
_UNID = (
    r"(?:gr|grs|g|kg|ml|lt|l|litros?|tazas?|cucharadas?|cucharaditas?|cdas?|cdtas?|"
    r"rebanadas?|rebs?|reb|piezas?|pzas?|pz|latas?|filetes?|scoops?|sobres?|vasos?|"
    r"porciones?|puños?|tiras?|rodajas?|bolsitas?)\b\.?"
)
_PATRON_CANT = re.compile(rf"^\s*(?:{_CANT})?\s*(?:{_UNID})?\s*(?:de\s+)?", re.IGNORECASE)


def lista_super(m: pd.DataFrame) -> list[dict]:
    """Arma una lista sugerida a partir del menú (cuántos días aparece cada cosa)."""
    m = menu_limpio(m)
    conteo = {}
    for d in DIAS:
        vistos_hoy = set()
        for comida in ORDEN_COMIDAS[:-1]:
            for _, f in items_de(m, d, comida).iterrows():
                for linea in "\n".join([f["platillo"], f["notas"]]).splitlines():
                    linea = linea.strip()
                    if not linea or es_titulo(linea) or sin_acentos(linea).startswith(("elige", "libre")):
                        continue
                    for parte in re.split(r"\s\+\s|\s/\s|,|\by\b(?=\s+\d)", linea):
                        parte = parte.strip(" .;:-")
                        nombre = _PATRON_CANT.sub("", parte).strip(" .;:-()")
                        if len(nombre) < 3:
                            continue
                        clave = sin_acentos(nombre)
                        item = conteo.setdefault(clave, {"nombre": nombre[0].upper() + nombre[1:],
                                                         "dias": 0, "ejemplos": []})
                        if clave not in vistos_hoy:
                            item["dias"] += 1
                            vistos_hoy.add(clave)
                        if parte != nombre and parte not in item["ejemplos"] and len(item["ejemplos"]) < 2:
                            item["ejemplos"].append(parte)
    return sorted(conteo.values(), key=lambda x: (-x["dias"], x["nombre"]))


# ---------------------------------------------------------------- Tarjetas de comida
def tarjeta_comida(m: pd.DataFrame, dia: str, comida: str, hecho: bool, clave: str,
                   marcar=None, titulo: str = ""):
    items = items_de(m, dia, comida)
    with st.container(key=f"tarjeta_{'ok_' if hecho else ''}{clave}"):
        st.html(
            f'<div class="t-cab">{fruta(comida)}<div><div class="t-nom">{titulo or comida}</div>'
            f'<div class="t-body">{celda_html(items)}</div></div></div>'
        )
        if marcar is not None:
            st.button("Listo ✓ (tocar para deshacer)" if hecho else "Ya lo comí", key=f"chk_{clave}", on_click=marcar,
                      type="secondary" if hecho else "primary", width="stretch")


COLOR_COMIDA = {"Desayuno": "#F0852F", "Almuerzo": "#E0651F", "Colación 1": "#3B9155",
                "Comida": "#E8452F", "Colación 2": "#7E5CC4", "Cena": "#7FA32B"}
_HOJA = '<path d="M31 15c1-7 6-11 13-11 0 7-5 12-13 11Z" fill="#2F7D43"/>'
FRUTAS = {
    "Desayuno": '<circle cx="31" cy="36" r="23" fill="#F28A2E"/><circle cx="31" cy="36" r="18" fill="#FFD08A"/>'
                '<path d="M31 18v36M13 36h36M18 23l26 26M44 23L18 49" stroke="#F28A2E" stroke-width="3"/>',
    "Almuerzo": '<path d="M31 60C22 48 16 32 19 22c3-8 21-8 24 0 3 10-3 26-12 38Z" fill="#F0702F"/>'
                '<path d="M22 32h8M33 41h7M24 47h6" stroke="#C9501B" stroke-width="2.4" stroke-linecap="round"/>'
                '<path d="M31 18C27 12 22 9 18 9M31 18V4M31 18c4-6 9-9 13-9" stroke="#2F7D43" stroke-width="5" stroke-linecap="round" fill="none"/>',
    "Colación 1": '<path d="M31 20c-5-4-21-4-21 14 0 14 10 24 16 24 3 0 3-2 5-2s2 2 5 2c6 0 16-10 16-24 0-18-16-18-21-14Z" fill="#5DB046"/>'
                  '<path d="M31 20c0-6-1-9-3-12" stroke="#7A4A2B" stroke-width="3.4" stroke-linecap="round" fill="none"/>' + _HOJA,
    "Comida": '<circle cx="31" cy="36" r="23" fill="#E8452F"/><path d="M31 15c-6-6-13-5-16-1 6 0 10 3 12 6-4 0-8 3-8 7 '
              '5-3 9-4 12-7 3 3 7 4 12 7 0-4-4-7-8-7 2-3 6-6 12-6-3-4-10-5-16 1Z" fill="#2F7D43"/>',
    "Colación 2": '<g fill="#7E5CC4"><circle cx="18" cy="26" r="9"/><circle cx="44" cy="26" r="9"/><circle cx="24" cy="39" r="9"/>'
                  '<circle cx="38" cy="39" r="9"/></g><g fill="#9A7BDB"><circle cx="31" cy="26" r="9"/><circle cx="31" cy="51" r="9"/></g>' + _HOJA,
    "Cena": '<path d="M31 4c14 0 23 19 23 34 0 14-10 21-23 21S8 52 8 38C8 23 17 4 31 4Z" fill="#3B7A45"/>'
            '<path d="M31 11c10 0 16 15 16 27 0 10-7 15-16 15s-16-5-16-15c0-12 6-27 16-27Z" fill="#D8E88E"/><circle cx="31" cy="38" r="9" fill="#8A5230"/>',
}


def imagen_svg(dibujo: str, caja: int, tam: int, texto: str = "") -> str:
    """Streamlit limpia los <svg> sueltos; como imagen sí se ven."""
    import base64

    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {caja} {caja}">{dibujo}</svg>'
    datos = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{datos}" width="{tam}" height="{tam}" alt="{html.escape(texto)}">'


def fruta(comida: str, tam: int = 58) -> str:
    return imagen_svg(FRUTAS.get(comida, FRUTAS["Comida"]), 62, tam)


def plato_html(comidas: list, hechas: set, kcal_dia=None) -> str:
    """El plato que se va llenando: un gajo por cada comida del día."""
    n, r = len(comidas), 66
    vuelta = 2 * math.pi * r
    hueco = 6 if n > 1 else 0
    oscuro = es_oscuro()
    dibujo = (f'<circle cx="84" cy="84" r="82" fill="{"#2C3D33" if oscuro else "#E9F3E4"}"/>'
              f'<circle cx="84" cy="84" r="{r}" fill="none" stroke="{"#1B2420" if oscuro else "#FFFFFF"}" stroke-width="20"/>')
    for i, comida in enumerate(comidas):
        if comida in hechas:
            dibujo += (f'<circle cx="84" cy="84" r="{r}" fill="none" stroke="{COLOR_COMIDA[comida]}" stroke-width="20" '
                       f'stroke-dasharray="{vuelta / n - hueco:.1f} {vuelta:.1f}" transform="rotate({-90 + 360 / n * i:.1f} 84 84)"/>')
    sigue = next((x for x in comidas if x not in hechas), "Cena")
    dibujo += f'<g transform="translate(50 49) scale(1.1)">{FRUTAS[sigue]}</g>'
    lista = "".join(
        f'<div class="p-item{" hecha" if x in hechas else ""}">'
        + (f'<i style="background:{COLOR_COMIDA[x]};border-color:{COLOR_COMIDA[x]}">✓</i>' if x in hechas else "<i></i>")
        + f"{x}</div>" for x in comidas)
    kcal = f'<div class="suave">Tu plan: {kcal_dia:,} kcal</div>' if kcal_dia else ""
    hechas_n = len([x for x in comidas if x in hechas])
    return (f'<div class="plato">{imagen_svg(dibujo, 168, 168, f"Plato con {hechas_n} de {n} comidas completas")}'
            f'<div class="p-lista">{lista}{kcal}</div></div>')


# ================================================================ Agua, racha e IMC
# Logros por racha que salen en la tarjeta "Mi progreso": (días, texto)
LOGROS_TARJETA = [(3, "3 días"), (7, "1 semana"), (15, "15 días"), (30, "1 mes"), (60, "2 meses")]


def edad_de(fecha_nac):
    f = pd.to_datetime(fecha_iso(fecha_nac), errors="coerce")
    if pd.isna(f):
        return None
    hoy = ahora_mx().date()
    return hoy.year - f.year - ((hoy.month, hoy.day) < (f.month, f.day))


def meta_agua_de(p) -> int:
    v = numero(p.get("meta_agua", ""))
    return int(v) if v else 8


def vasos_de(pid: str, fecha: str) -> int:
    agua = leer("Agua")
    if agua.empty:
        return 0
    agua = agua[(agua["id_paciente"] == pid) & (agua["fecha"].apply(fecha_iso) == fecha)]
    v = pd.to_numeric(agua["vasos"], errors="coerce").dropna()
    return int(v.max()) if not v.empty else 0


def guardar_vasos(pid: str, fecha: str, vasos: int):
    """Actualiza el número del día (1 llamada); si es el primer vaso del día, agrega la fila."""
    agua = leer("Agua")
    if not agua.empty:
        filas = agua.index[(agua["id_paciente"] == pid) & (agua["fecha"].apply(fecha_iso) == fecha)]
        if len(filas):
            actualizar_celda("Agua", int(filas[0]), "vasos", max(vasos, 0))
            return
    if vasos > 0:
        agregar_filas("Agua", [{"id_paciente": pid, "fecha": fecha, "vasos": vasos}])


def dias_cumplidos(pid: str) -> set:
    """Días (AAAA-MM-DD) en que la paciente marcó al menos el 80% de sus comidas."""
    registro = leer("Registro")
    por_fecha, _ = menus_de(pid)
    if registro.empty or not por_fecha:
        return set()
    r = registro[registro["id_paciente"] == pid].copy()
    if r.empty:
        return set()
    r["fecha"] = r["fecha"].apply(fecha_iso)
    fechas_menu = sorted(por_fecha)
    limpios = {}
    ok = set()
    for f, grupo in r.groupby("fecha"):
        d = pd.Timestamp(f)
        aplicables = [x for x in fechas_menu if x <= d]
        mf = max(aplicables) if aplicables else fechas_menu[0]
        if mf not in limpios:
            limpios[mf] = menu_limpio(por_fecha[mf])
        esperadas = len(comidas_del_dia(limpios[mf], DIAS[d.weekday()]))
        if esperadas and grupo["comida"].nunique() >= max(1, math.ceil(esperadas * 0.8)):
            ok.add(f)
    return ok


def constancia(pid: str) -> dict:
    """Todo lo que se necesita para la racha, el nivel, el reto y las tarjetas."""
    hoy = ahora_mx().date()
    dias = {pd.Timestamp(f).date() for f in dias_cumplidos(pid) if f}
    dias = {d for d in dias if d <= hoy}
    sin_menu = set()
    if dias:
        por_fecha, _ = menus_de(pid)
        fechas_menu = sorted(por_fecha)
        libres = {}  # {menú: días de la semana sin comidas}
        d = min(dias)
        while d <= hoy:
            t = pd.Timestamp(d)
            mf = max((x for x in fechas_menu if x <= t), default=fechas_menu[0])
            if mf not in libres:
                m = menu_limpio(por_fecha[mf])
                libres[mf] = {n for n, nombre in enumerate(DIAS) if not comidas_del_dia(m, nombre)}
            if d.weekday() in libres[mf]:
                sin_menu.add(d)
            d += timedelta(days=1)
    return {"dias": sorted(dias), "total": len(dias), "mes": rec.del_mes(dias, hoy),
            **rec.calcular_racha(dias, sin_menu, hoy)}


def dias_con_agua(pid: str, meta: int) -> int:
    agua = leer("Agua")
    if agua.empty:
        return 0
    a = agua[agua["id_paciente"] == pid].copy()
    a["vasos"] = pd.to_numeric(a["vasos"], errors="coerce").fillna(0)
    return int(a.loc[a["vasos"] >= meta, "fecha"].apply(fecha_iso).nunique())


def barra_html(avance: int, meta: int) -> str:
    pct = min(100, round(avance / meta * 100)) if meta else 0
    return f'<div class="barrita"><div style="width:{pct}%"></div></div>'


def minis_html(datos) -> str:
    return '<div class="minis">' + "".join(
        f"<div><span>{etiqueta}</span><b>{valor}</b></div>" for etiqueta, valor in datos) + "</div>"


def plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def imc(peso, estatura):
    if peso is None or estatura is None or pd.isna(peso) or not estatura:
        return None
    est = estatura / 100 if estatura > 3 else estatura  # acepta 1.60 o 160
    return peso / (est ** 2)


def categoria_imc(valor) -> str:
    if valor is None:
        return ""
    if valor < 18.5:
        return "Bajo peso"
    if valor < 25:
        return "Normal"
    if valor < 30:
        return "Sobrepeso"
    return "Obesidad"


# ================================================================ PDF del menú (formato de la nutrióloga)
def menu_pdf(m: pd.DataFrame, paciente: dict, fecha_menu, peso=None) -> bytes:
    from io import BytesIO

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def limpio(t: str) -> str:
        for a, b in {"⅓": "1/3", "½": "1/2", "¼": "1/4", "¾": "3/4", "⅔": "2/3"}.items():
            t = t.replace(a, b)
        return html.escape(t)

    verde = colors.HexColor("#5E8B6C")
    verde_osc = colors.HexColor("#36594A")
    verde_cl = colors.HexColor("#E5EFE2")
    crema = colors.HexColor("#F6F0E1")
    linea = colors.HexColor("#C9D8C9")
    texto = colors.HexColor("#33433A")

    e_celda = ParagraphStyle("c", fontName="Helvetica", fontSize=8.6, leading=10.6, textColor=texto,
                             alignment=TA_LEFT)
    e_celda_c = ParagraphStyle("cc", parent=e_celda, alignment=TA_CENTER)
    e_tit = ParagraphStyle("t", parent=e_celda, fontName="Helvetica-Bold", textColor=verde_osc,
                           alignment=TA_CENTER, fontSize=9, leading=11)
    e_com = ParagraphStyle("com", parent=e_tit, fontSize=8.2)
    e_head = ParagraphStyle("h", parent=e_celda, fontName="Helvetica-Bold", textColor=colors.white,
                            alignment=TA_CENTER, fontSize=8)

    def celda(texto_celda: str, centrado: bool):
        if not texto_celda.strip():
            return ""
        partes = []
        for ln in texto_celda.splitlines():
            ln = ln.strip()
            if not ln:
                partes.append(Spacer(1, 4))
            elif es_titulo(ln):
                partes.append(Paragraph(limpio(ln), e_tit))
            else:
                partes.append(Paragraph(limpio(ln), e_celda_c if centrado else e_celda))
        return partes

    m = menu_limpio(m)
    responsable = str(st.secrets.get("nombre_nutriologa", "")).upper()
    cedula = str(st.secrets.get("cedula_profesional", ""))
    encabezado = f"NUTRIÓLOGA {responsable or MARCA_NOMBRE.upper()}"
    if cedula:
        encabezado += f"   CED. PROF. {cedula}"
    fecha_txt = f"{fecha_menu.day} {MESES_LARGOS[fecha_menu.month - 1]} {fecha_menu.year}"

    kcal_total = kcal_dia_de(m)
    edad = edad_de(paciente.get("fecha_nacimiento", ""))
    est = numero(paciente.get("estatura_m", ""))
    datos = [
        f"<b>Paciente:</b> {limpio(str(paciente.get('nombre', '')).upper())}",
        f"<b>Edad:</b> {edad} años" if edad else "",
        f"<b>Peso:</b> {peso:.1f} kg" if peso else "",
        f"<b>Altura:</b> {est:.2f} mts" if est else "",
        f"<b>Kcal diarias:</b> {kcal_total:,}" if kcal_total else "",
    ]
    e_dato = ParagraphStyle("d", parent=e_celda, fontSize=8, textColor=verde_osc)

    ancho_com, ancho_dia = 82, 94
    filas = [[Paragraph("COMIDA", e_head)] + [Paragraph(d.upper(), e_head) for d in DIAS]]
    estilos = [
        ("BACKGROUND", (0, 0), (-1, 0), verde),
        ("GRID", (0, 0), (-1, -1), 0.5, linea),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for comida in ORDEN_COMIDAS[:-1]:
        if comida not in set(m["comida"]):
            continue
        r = len(filas)
        textos = [texto_de(items_de(m, d, comida)) for d in DIAS]
        fila = [Paragraph(limpio(comida.upper()), e_com)]
        i = 0
        while i < 7:
            j = i
            while j + 1 < 7 and textos[j + 1] == textos[i]:
                j += 1
            fila.append(celda(textos[i], centrado=j > i))
            fila += [""] * (j - i)
            if j > i:
                estilos.append(("SPAN", (i + 1, r), (j + 1, r)))
            i = j + 1
        filas.append(fila)
        estilos.append(("BACKGROUND", (0, r), (0, r), verde_cl))
    for extra, titulo in (("Indicaciones", "INDICACIONES"), ("Agua", "CONSUMO DE AGUA")):
        bloque = m[m["comida"] == extra]
        if not bloque.empty:
            r = len(filas)
            filas.append([Paragraph(titulo, e_com), celda(texto_de(bloque), centrado=False)] + [""] * 6)
            estilos += [("SPAN", (1, r), (7, r)), ("BACKGROUND", (0, r), (-1, r), crema)]

    tabla = Table(filas, colWidths=[ancho_com] + [ancho_dia] * 7, repeatRows=1)
    tabla.setStyle(TableStyle(estilos))

    ancho_total = ancho_com + ancho_dia * 7
    from reportlab.platypus import Image as ImagenPDF

    hoja = ImagenPDF(HOJA_BLANCA, width=22, height=22) if HOJA_BLANCA else ""
    cabecera = Table(
        [[hoja,
          Paragraph(limpio(encabezado), ParagraphStyle("e", parent=e_head, alignment=TA_LEFT, fontSize=11)),
          Paragraph(f"Menú: {fecha_txt}", ParagraphStyle("f", parent=e_head, fontSize=10,
                                                          alignment=2))]],
        colWidths=[34, ancho_total * 0.7 - 34, ancho_total * 0.3],
    )
    cabecera.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2F4A34")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    fila_datos = Table(
        [[Paragraph(d, e_dato) for d in datos]],
        colWidths=[ancho_total * 0.32] + [ancho_total * 0.17] * 4,
    )
    fila_datos.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), crema),
        ("GRID", (0, 0), (-1, -1), 0.5, linea),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    salida = BytesIO()
    doc = SimpleDocTemplate(
        salida, pagesize=landscape(letter),
        leftMargin=24, rightMargin=24, topMargin=22, bottomMargin=22,
        title=f"Menú {paciente.get('nombre', '')}",
    )
    doc.build([cabecera, fila_datos, Spacer(1, 6), tabla])
    return salida.getvalue()


def ultimo_peso(pid: str):
    med = mediciones_de(pid)
    if med.empty:
        return None
    v = med["peso_kg"].dropna()
    return float(v.iloc[-1]) if not v.empty else None


# ================================================================ Tarjeta para compartir (tipo Spotify Wrapped)
PALETAS_TARJETA = {
    "Bosque": {"arriba": "#2F4A34", "abajo": "#6F9A7C", "texto": "#F7F5EF", "acento": "#CFE6D5",
               "suave": "#B9CDBF", "circulo": "#3E5E45"},
    "Salvia": {"arriba": "#A9CBB1", "abajo": "#E8F1E4", "texto": "#22382A", "acento": "#2F4A34",
               "suave": "#4F6B57", "circulo": "#F7F5EF"},
    "Crema": {"arriba": "#F7F5EF", "abajo": "#E9DCC3", "texto": "#2F4A34", "acento": "#5E8B6C",
              "suave": "#6B7A70", "circulo": "#FFFFFF"},
}


def _fuente(nombre: str, tam: int, variante: str | None = None):
    from PIL import ImageFont

    ruta = ruta_imagen(nombre)
    if ruta:
        try:
            f = ImageFont.truetype(ruta, tam)
            if variante:
                try:
                    f.set_variation_by_name(variante)
                except Exception:
                    pass
            return f
        except OSError:
            pass
    try:
        return ImageFont.truetype("DejaVuSans.ttf", tam)
    except OSError:
        return ImageFont.load_default(tam)


def mostrar_tarjeta(png: bytes, nombre_archivo: str):
    """Vista previa con los botones de Compartir y Descargar."""
    import streamlit.components.v1 as components

    _, centro, _ = st.columns([1, 2, 1])
    centro.image(png, width="stretch")
    if tarjetas:
        components.html(
            tarjetas.boton_compartir_html(png, nombre_archivo, "image/png", es_oscuro()),
            height=tarjetas.ALTO_COMPARTIR,
        )
    st.download_button("📥 Descargar imagen", png, file_name=nombre_archivo, mime="image/png",
                       width="stretch", key="descargar_tarjeta")


def datos_tarjeta(pid: str, p: dict) -> dict:
    """Junta los números de la paciente para la tarjeta."""
    hoy = ahora_mx().date()
    d = {"nombre": str(p.get("nombre", "")).split()[0].title() if p.get("nombre") else ""}

    med = mediciones_de(pid)
    inicio = pd.to_datetime(fecha_iso(p.get("fecha_alta", "")), errors="coerce")
    if pd.isna(inicio) and not med.empty:
        inicio = med["fecha"].min()
    if not pd.isna(inicio):
        d["inicio"] = inicio
        d["dias_plan"] = max((pd.Timestamp(hoy) - inicio).days, 0)

    d["racha_mejor"] = constancia(pid)["mejor"]

    registro = leer("Registro")
    d["comidas"] = int((registro["id_paciente"] == pid).sum()) if not registro.empty else 0
    agua = leer("Agua")
    if not agua.empty:
        d["vasos"] = int(pd.to_numeric(agua.loc[agua["id_paciente"] == pid, "vasos"], errors="coerce").fillna(0).sum())
    citas = citas_limpias(leer("Citas"))
    d["consultas"] = int(((citas["id_paciente"] == pid) & (citas["estado"] == "atendida")).sum())
    return d


@st.cache_data(show_spinner=False, max_entries=60)
def tarjeta_png(d: dict, paleta: str, resultados: tuple) -> bytes:
    """resultados: lo que la paciente eligió mostrar, [(valor, etiqueta)]. El primero va en grande."""
    from io import BytesIO

    from PIL import Image, ImageDraw

    ancho, alto = 1080, 1920
    c = PALETAS_TARJETA.get(paleta, PALETAS_TARJETA["Bosque"])

    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    # Fondo degradado
    a, b = rgb(c["arriba"]), rgb(c["abajo"])
    img = Image.new("RGB", (ancho, alto))
    dib = ImageDraw.Draw(img)
    for y in range(alto):
        t = y / (alto - 1)
        dib.line([(0, y), (ancho, y)], fill=tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    # Círculos decorativos suaves
    capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.ellipse((640, -220, 1320, 460), fill=rgb(c["acento"]) + (34,))
    dc.ellipse((-260, 1380, 420, 2060), fill=rgb(c["acento"]) + (26,))
    img = Image.alpha_composite(img.convert("RGBA"), capa)
    dib = ImageDraw.Draw(img)

    texto, acento, suave = rgb(c["texto"]), rgb(c["acento"]), rgb(c["suave"])
    serif = lambda t, v="Medium": _fuente("Lora-Variable.ttf", t, v)  # noqa: E731
    sans = lambda t: _fuente("Poppins-Regular.ttf", t)  # noqa: E731
    sans_m = lambda t: _fuente("Poppins-Medium.ttf", t)  # noqa: E731
    sans_b = lambda t: _fuente("Poppins-Bold.ttf", t)  # noqa: E731

    def espaciado(xy, txt, fuente, color, sep, centrado=False):
        x, y = xy
        anchos = [dib.textlength(ch, font=fuente) for ch in txt]
        total = sum(anchos) + sep * (len(txt) - 1)
        if centrado:
            x = (ancho - total) / 2
        for ch, w in zip(txt, anchos):
            dib.text((x, y), ch, font=fuente, fill=color)
            x += w + sep

    # --- Marca
    hoja = ruta_imagen("hoja_blanca.png")
    if hoja:
        h = Image.open(hoja).convert("RGBA").resize((86, 86))
        tinta = Image.new("RGBA", h.size, texto + (255,))
        img.paste(tinta, ((ancho - 86) // 2, 96), h)
    f = serif(58)
    w = dib.textlength(MARCA_NOMBRE, font=f)
    dib.text(((ancho - w) / 2, 196), MARCA_NOMBRE, font=f, fill=texto)
    espaciado((0, 276), MARCA_SUB, sans_m(22), suave, 9, centrado=True)

    # --- Título
    x0 = 90
    dib.text((x0, 360), "Mi progreso", font=serif(118, "SemiBold"), fill=texto)
    sub = d.get("nombre", "")
    if d.get("inicio") is not None:
        ini = d["inicio"]
        sub += f" · desde {MESES_LARGOS[ini.month - 1]} {ini.year}"
    dib.text((x0, 505), sub, font=sans(38), fill=suave)

    # --- Número principal
    if resultados:
        grande, etiqueta = resultados[0]
        l1 = "de cambio en mi peso" if etiqueta in ("peso", "de mi peso") else f"de cambio en mi {etiqueta}"
        l2 = "desde que empecé mi plan"
    elif d.get("racha_mejor", 0) >= 2:
        n = d["racha_mejor"]
        grande, l1, l2 = f"{n} días", "mi mejor racha", "cumpliendo mi menú"
    elif d.get("comidas", 0) > 0:
        grande, l1, l2 = f"{d['comidas']}", "comidas cumplidas", "de mi plan de alimentación"
    else:
        grande, l1, l2 = "Día 1", "empezando mi plan", "con mi nutrióloga"
    fg = sans_b(210)
    while dib.textlength(grande, font=fg) > ancho - 2 * x0 and fg.size > 90:
        fg = sans_b(fg.size - 10)
    dib.text((x0 - 6, 590), grande, font=fg, fill=acento)
    dib.text((x0, 845), l1, font=sans_m(44), fill=texto)
    dib.text((x0, 905), l2, font=sans(40), fill=suave)

    # --- Mis números (estilo ranking)
    filas = [("Cambio de peso" if e == "de mi peso" else e.capitalize(), v) for v, e in resultados[1:]]
    if d.get("racha_mejor"):
        filas.append(("Racha más larga", f"{d['racha_mejor']} días"))
    if d.get("comidas"):
        filas.append(("Comidas cumplidas", f"{d['comidas']}"))
    if d.get("vasos"):
        filas.append(("Vasos de agua", f"{d['vasos']}"))
    if d.get("consultas"):
        filas.append(("Consultas", f"{d['consultas']}"))
    if d.get("dias_plan"):
        filas.append(("Días en mi plan", f"{d['dias_plan']}"))
    filas = filas[:5]

    y = 1020
    if filas:
        espaciado((x0, y), "MIS NÚMEROS", sans_m(28), suave, 6)
        y += 70
        for i, (etiqueta, valor) in enumerate(filas, start=1):
            dib.text((x0, y - 10), str(i), font=serif(66, "Bold"), fill=acento)
            dib.text((x0 + 80, y + 4), etiqueta, font=sans(42), fill=texto)
            fv = sans_b(46)
            dib.text((ancho - x0 - dib.textlength(valor, font=fv), y), valor, font=fv, fill=texto)
            y += 98
            if i < len(filas):
                dib.line([(x0 + 80, y - 22), (ancho - x0, y - 22)], fill=suave + (), width=1)

    if not filas:
        fq = serif(76, "Medium")
        dib.text((x0, 1140), "Este es el comienzo", font=fq, fill=texto)
        dib.text((x0, 1240), "de algo muy bueno.", font=fq, fill=texto)

    # --- Logros
    ganadas = [(dias, txt) for dias, txt in LOGROS_TARJETA if d.get("racha_mejor", 0) >= dias]
    y = max(y + 20, 1590)
    r = 66
    if ganadas and y + 130 + r <= 1810:
        espaciado((x0, y), "MIS LOGROS", sans_m(28), suave, 6)
        cx, cy = x0 + r, y + 130
        for dias, txt in ganadas[:5]:
            dib.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb(c["circulo"]), outline=acento, width=4)
            num, uni = (str(dias), "días") if dias < 30 else (("1", "mes") if dias == 30 else ("2", "meses"))
            fn, fu = serif(52, "Bold"), sans_m(22)
            dib.text((cx - dib.textlength(num, font=fn) / 2, cy - 48), num, font=fn, fill=acento)
            dib.text((cx - dib.textlength(uni, font=fu) / 2, cy + 12), uni, font=fu, fill=texto)
            cx += 2 * r + 30

    # --- Pie
    pie = "Mi Nutrición · " + MARCA_NOMBRE
    fp = sans(28)
    dib.text(((ancho - dib.textlength(pie, font=fp)) / 2, 1846), pie, font=fp, fill=suave)

    salida = BytesIO()
    img.convert("RGB").save(salida, format="PNG", optimize=True)
    return salida.getvalue()


# ================================================================ Aviso para agregar a inicio
def tipo_dispositivo() -> str:
    try:
        ua = str(st.context.headers.get("User-Agent", ""))
    except Exception:
        return "otro"
    if any(x in ua for x in ("Instagram", "FBAN", "FBAV", "TikTok")):
        return "app_social"
    if "iPhone" in ua or "iPad" in ua:
        return "iphone_otro" if any(x in ua for x in ("CriOS", "FxiOS", "EdgiOS")) else "iphone"
    if "Android" in ua:
        return "android"
    return "otro"


PASOS_INSTALAR = {
    "iphone": [
        'Toca el botón <span class="btn">Compartir ⬆️</span> en la barra de abajo de Safari.',
        'Desliza hacia abajo y elige <span class="btn">Agregar a inicio ➕</span>.',
        'Toca <span class="btn">Agregar</span> arriba a la derecha. ¡Listo!',
    ],
    "iphone_otro": [
        'Toca el botón <span class="btn">Compartir ⬆️</span> junto a la barra de dirección.',
        'Elige <span class="btn">Agregar a inicio ➕</span>. Si no aparece, abre este link en '
        '<b>Safari</b> y repite.',
        'Toca <span class="btn">Agregar</span>. ¡Listo!',
    ],
    "android": [
        'Toca el menú <span class="btn">⋮</span> arriba a la derecha de Chrome.',
        'Elige <span class="btn">Agregar a pantalla principal</span> o '
        '<span class="btn">Instalar app</span>.',
        'Confirma con <span class="btn">Agregar</span>. ¡Listo!',
    ],
    "app_social": [
        'Toca el menú <span class="btn">⋯</span> de arriba.',
        'Elige <span class="btn">Abrir en el navegador</span> (Safari o Chrome).',
        'Ahí podrás agregarla a tu pantalla de inicio.',
    ],
}


def aviso_instalar(p: dict):
    """Tarjeta con los pasos para guardar la app en el celular (solo celulares)."""
    tipo = tipo_dispositivo()
    if tipo not in PASOS_INSTALAR:
        return
    if str(p.get("app_instalada", "")).strip() or st.session_state.get("ocultar_instalar"):
        return
    pasos = "".join(f"<li>{x}</li>" for x in PASOS_INSTALAR[tipo])
    st.html(
        '<div class="instalar"><div class="i-tit">📲 Guarda Mi Nutrición en tu celular</div>'
        '<div class="i-sub">Así la abres con un toque, como cualquier app.</div>'
        f"<ol>{pasos}</ol></div>"
    )
    c1, c2 = st.columns(2)
    if c1.button("✅ Ya la agregué", key="ya_instalada", width="stretch"):
        idx = idx_paciente(p["id_paciente"])
        if idx is not None:
            actualizar_celda("Pacientes", idx, "app_instalada", ahora_mx().strftime("%Y-%m-%d"))
        st.session_state.paciente["app_instalada"] = "SI"
        st.rerun()
    if c2.button("Ahora no", key="ocultar_instalar_btn", width="stretch"):
        st.session_state.ocultar_instalar = True
        st.rerun()


# ================================================================ Aviso de privacidad
def texto_aviso() -> str:
    responsable = st.secrets.get("nombre_nutriologa", "La nutrióloga responsable de tu tratamiento")
    contacto = st.secrets.get("contacto_privacidad", "los datos de contacto de tu nutrióloga")
    return f"""
**Responsable.** {responsable} es responsable del uso y protección de tus datos personales.

**Datos que se recaban.** Datos de identificación y contacto (nombre, teléfono y correo) y
**datos de salud, que la ley considera sensibles**: peso, medidas corporales, porcentaje de grasa
y músculo, objetivo, plan de alimentación, notas de consulta y el registro de las comidas que marques.

**Para qué se usan.** Para dar seguimiento a tu tratamiento nutricional, elaborar tus planes de
alimentación, mostrarte tu progreso y administrar tus citas. No se usan con fines publicitarios.

**Dónde se guardan.** En servicios de Google (Google Sheets y Google Drive) con acceso restringido
a tu nutrióloga.

**Transferencias.** Tus datos no se comparten con terceros, salvo en los casos que la ley lo exija.

**Tus derechos.** Puedes acceder, rectificar, cancelar u oponerte al uso de tus datos (derechos ARCO),
así como revocar tu consentimiento, comunicándote a: {contacto}.

**Cambios.** Cualquier cambio a este aviso se te informará dentro de esta app.
"""


# ================================================================ Login y pantallas previas
MAX_INTENTOS = 5
BLOQUEO_SEG = 60


@st.cache_resource
def _intentos() -> dict:
    """{cuenta: [fallos, bloqueada hasta]}. Se comparte: recargar la página no lo reinicia."""
    return {}


def segundos_bloqueo(cuenta: str) -> int:
    return max(0, math.ceil(_intentos().get(cuenta, [0, 0])[1] - time.time()))


def anotar_intento(cuenta: str, bien: bool):
    if bien:
        _intentos().pop(cuenta, None)
        return
    fallos = _intentos().get(cuenta, [0, 0])[0] + 1
    if fallos >= MAX_INTENTOS:
        _intentos()[cuenta] = [0, time.time() + BLOQUEO_SEG]
    else:
        _intentos()[cuenta] = [fallos, 0]


def pantalla_login():
    _, c_tema = st.columns([5, 1])
    with c_tema:
        interruptor_tema("login")
    st.html(
        logo_vertical() + f'<div class="frutas">{"".join(fruta(x, 40) for x in FRUTAS)}</div>'
        '<div class="hero-sub">Tu menú, tu progreso y tus citas en un solo lugar.</div>'
    )
    tab_pac, tab_nut = st.tabs(["🙋‍♀️ Soy paciente", "🩺 Soy la nutrióloga"])

    with tab_pac:
        with st.form("login"):
            pid = st.text_input("Código de paciente", placeholder="P001").strip().upper()
            pwd = st.text_input("Contraseña", type="password")
            entrar = st.form_submit_button("Entrar", type="primary", width="stretch")
        if entrar and not pid:
            st.error("Escribe tu código de paciente.")
        elif entrar and segundos_bloqueo(pid):
            st.error(f"Demasiados intentos. Espera {segundos_bloqueo(pid)} segundos.")
        elif entrar:
            pacientes = leer("Pacientes")
            fila = pacientes[pacientes["id_paciente"] == pid]
            bien = (
                not fila.empty
                and str(fila.iloc[0]["activo"]).strip().upper() == "SI"
                and verificar(pwd, str(fila.iloc[0]["contrasena"]))
            )
            if not fila.empty:
                anotar_intento(pid, bien)
            if bien:
                st.session_state.paciente = fila.iloc[0].to_dict()
                st.rerun()
            else:
                st.error("Código o contraseña incorrectos.")

    with tab_nut:
        with st.form("login_admin"):
            pwd = st.text_input("Contraseña de administradora", type="password")
            entrar = st.form_submit_button("Entrar al panel", type="primary", width="stretch")
        if entrar and segundos_bloqueo("*panel*"):
            st.error(f"Demasiados intentos. Espera {segundos_bloqueo('*panel*')} segundos.")
        elif entrar:
            bien = hmac.compare_digest(pwd.encode(), str(st.secrets["admin_password"]).encode())
            anotar_intento("*panel*", bien)
            if bien:
                st.session_state.admin = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")


def boton_salir(clave: str):
    if st.button("Salir", key=clave):
        st.session_state.clear()
        st.rerun()


def pantalla_aviso():
    p = st.session_state.paciente
    st.html(
        '<div class="hero"><div class="logo">🔒</div><h1>Aviso de privacidad</h1>'
        "<p>Antes de empezar, lee cómo cuidamos tu información.</p></div>"
    )
    with st.container(border=True, height=380):
        st.markdown(texto_aviso())
    acepto = st.checkbox(
        "Leí el aviso de privacidad y doy mi consentimiento expreso para el tratamiento de mis "
        "datos personales, incluidos mis datos de salud."
    )
    if st.button("Continuar", type="primary", disabled=not acepto, width="stretch"):
        idx = idx_paciente(p["id_paciente"])
        momento = ahora_mx().strftime("%Y-%m-%d %H:%M")
        actualizar_celda("Pacientes", idx, "acepto_aviso", momento)
        st.session_state.paciente["acepto_aviso"] = momento
        st.rerun()
    boton_salir("salir_aviso")


def formulario_contrasena(p: dict, pedir_actual: bool, clave: str) -> bool:
    with st.form(clave, clear_on_submit=True):
        actual = st.text_input("Contraseña actual", type="password") if pedir_actual else ""
        nueva = st.text_input("Nueva contraseña", type="password")
        confirma = st.text_input("Repite la nueva contraseña", type="password")
        enviar = st.form_submit_button("Guardar contraseña", type="primary", width="stretch")
    if not enviar:
        return False
    idx = idx_paciente(p["id_paciente"])
    guardada = str(leer("Pacientes").loc[idx, "contrasena"])
    if pedir_actual and not verificar(actual, guardada):
        st.error("La contraseña actual no es correcta.")
    elif len(nueva) < 6:
        st.error("La nueva contraseña debe tener al menos 6 caracteres.")
    elif nueva != confirma:
        st.error("Las contraseñas no coinciden.")
    elif verificar(nueva, guardada):
        st.error("Elige una contraseña diferente a la anterior.")
    else:
        actualizar_celda("Pacientes", idx, "contrasena", crear_hash(nueva))
        actualizar_celda("Pacientes", idx, "cambiar_pwd", "NO")
        st.session_state.paciente["cambiar_pwd"] = "NO"
        return True
    return False


def pantalla_primera_contrasena():
    p = st.session_state.paciente
    st.html(
        '<div class="hero"><div class="logo">🔑</div><h1>Crea tu contraseña</h1>'
        "<p>La que te dio tu nutrióloga es temporal. Elige una que solo tú conozcas.</p></div>"
    )
    if formulario_contrasena(p, pedir_actual=False, clave="primera_pwd"):
        st.toast("Contraseña guardada ✅")
        st.rerun()
    boton_salir("salir_pwd")


# ================================================================ Vista paciente
def comidas_hechas(pid: str, fecha: str) -> set:
    registro = leer("Registro")
    if registro.empty:
        return set()
    r = registro[registro["id_paciente"] == pid]
    return set(r.loc[r["fecha"].apply(fecha_iso) == fecha, "comida"])


def al_marcar(pid: str, fecha: str, comida: str):
    """La acción del botón "Ya lo comí": marca la comida, o la desmarca si ya estaba."""
    def marcar():
        if comida in comidas_hechas(pid, fecha):
            borrar_donde("Registro", id_paciente=pid, fecha=fecha, comida=comida)
        else:
            agregar_filas("Registro", [{"id_paciente": pid, "fecha": fecha, "comida": comida, "kcal": ""}])
    return marcar


def cuadro_agua(pid: str, fecha: str, meta: int):
    vasos = vasos_de(pid, fecha)
    with st.container(key="cuadro_agua"):
        st.html(f'<div class="cuadro-n">{vasos} de {meta}</div>'
                f'<div class="cuadro-t">{"¡meta de agua cumplida!" if vasos >= meta else "vasos de agua"}</div>')
        if st.button("Agregar uno", key="mas_agua", width="stretch"):
            guardar_vasos(pid, fecha, vasos + 1)
            st.rerun()
        if vasos and st.button("Quitar uno", key="menos_agua", width="stretch"):
            guardar_vasos(pid, fecha, vasos - 1)
            st.rerun()


def cuadro_cita(proxima: pd.DataFrame):
    with st.container(key="cuadro_cita"):
        if proxima.empty:
            st.html('<div class="cuadro-n">Tu cita</div><div class="cuadro-t">aún no agendas</div>')
        else:
            c = proxima.iloc[0]
            st.html(f'<div class="cuadro-n">{DIAS[c["inicio"].weekday()][:3]} {c["inicio"].day} {MESES[c["inicio"].month - 1]}</div>'
                    f'<div class="cuadro-t">tu cita, {c["hora"]}</div>')
        st.button("Agendar" if proxima.empty else "Ver cita", key="ir_citas", width="stretch", on_click=ir_a, args=("Citas",))


def ir_a(seccion: str, tarjeta: str = ""):
    st.session_state["nav_pac"] = seccion
    if tarjeta:
        st.session_state["tarjeta_cual"] = tarjeta


def proximas_de(pid: str, citas: pd.DataFrame, ahora: datetime) -> pd.DataFrame:
    return citas[
        (citas["id_paciente"] == pid) & (citas["estado"] == "agendada") & (citas["inicio"] > ahora)
    ].sort_values("inicio")


SECCIONES = ["Inicio", "Menú", "Progreso", "Logros", "Citas"]
ICONOS = {"Inicio": "home", "Menú": "restaurant", "Progreso": "bar_chart", "Logros": "star", "Citas": "calendar_month"}


def vista_paciente():
    p = st.session_state.paciente
    # La lista del súper conserva lo palomeado aunque cambie de sección
    for k in [k for k in st.session_state if str(k).startswith("super_")]:
        st.session_state[k] = st.session_state[k]

    racha = constancia(p["id_paciente"])["racha"]
    st.html(f'<div class="cabeza"><div class="c-marca">{hoja_svg(30, 3)}{MARCA_NOMBRE}</div>'
            + (f'<div class="c-racha">{plural(racha, "día seguido", "días seguidos")}</div>' if racha else "") + "</div>")
    seccion = st.radio("Sección", SECCIONES, horizontal=True, width="stretch",
                       label_visibility="collapsed", key="nav_pac",
                       format_func=lambda x: f":material/{ICONOS[x]}: {x}")
    {"Inicio": pac_inicio, "Menú": pac_menu, "Progreso": pac_progreso,
     "Logros": pac_logros, "Citas": pac_citas}[seccion](p, p["id_paciente"], ahora_mx())

    st.write("")
    with st.expander("⚙️ Mi cuenta"):
        interruptor_tema("paciente")
        st.markdown("**Cambiar contraseña**")
        if formulario_contrasena(p, pedir_actual=True, clave="cambiar_pwd_cuenta"):
            st.success("Contraseña actualizada ✅")
    boton_salir("salir_paciente")


def pac_inicio(p: dict, pid: str, ahora: datetime):
    hoy_iso = str(ahora.date())
    nombre = html.escape((str(p["nombre"]).split() or [""])[0].title())
    por_fecha, vigente = menus_de(pid)
    m = menu_limpio(por_fecha[vigente]) if por_fecha else pd.DataFrame()
    dia = DIAS[ahora.weekday()]
    comidas = comidas_del_dia(m, dia) if por_fecha else []
    hechas = comidas_hechas(pid, hoy_iso) & set(comidas)

    if not comidas:
        titular = f"Hola, {nombre}"
    elif not hechas:
        titular = f"{nombre}, empecemos el día"
    elif len(hechas) < len(comidas):
        titular = f"{nombre}, ya llevas {len(hechas)} de tus {len(comidas)} comidas"
    else:
        titular = f"{nombre}, ¡completaste tu menú de hoy!"
    objetivo = str(p.get("objetivo", "")).strip()
    st.html(f'<div class="titular">{titular}</div>'
            + (f'<div class="suave">Tu objetivo: {html.escape(objetivo)}</div>' if objetivo else ""))
    aviso_instalar(p)

    if comidas:
        st.html(plato_html(comidas, hechas, kcal_dia_de(m)))
        sigue = next((x for x in comidas if x not in hechas), None)
        if sigue:
            articulo = "el" if sigue in ("Desayuno", "Almuerzo") else "la"
            tarjeta_comida(m, dia, sigue, False, f"{slug(sigue)}_{slug(dia)}", al_marcar(pid, hoy_iso, sigue),
                           f"Ahora toca {articulo} {sigue[0].lower()}{sigue[1:]}")
    elif por_fecha:
        st.caption("Tu plan no tiene comidas para hoy.")
    elif pdf_de(pid, str(p["nombre"])):
        st.button("Ver mi menú", key="ir_menu", type="primary", width="stretch", on_click=ir_a, args=("Menú",))
    else:
        vacio("🍽️", "Tu nutrióloga aún no te ha asignado un menú.")

    proxima = proximas_de(pid, citas_limpias(leer("Citas")), ahora)
    with st.container(key="par_inicio"):
        izq, der = st.columns(2)
        with izq:
            cuadro_agua(pid, hoy_iso, meta_agua_menu(m) or meta_agua_de(p))
        with der:
            cuadro_cita(proxima)
    if tarjetas:
        st.button(":material/photo_camera: Crear mi tarjeta para Instagram", key="ir_tarjetas", type="primary",
                  width="stretch", on_click=ir_a, args=("Logros",))


def pac_menu(p: dict, pid: str, ahora: datetime):
    hoy_iso = str(ahora.date())
    por_fecha, vigente = menus_de(pid)
    archivo = pdf_de(pid, str(p["nombre"]))

    if not por_fecha and not archivo:
        vacio("🍽️", "Tu nutrióloga aún no te ha asignado un menú.")
    else:
        elegido = vigente
        if len(por_fecha) > 1:
            fechas = sorted(por_fecha, reverse=True)
            elegido = st.selectbox(
                "Menú",
                fechas,
                index=fechas.index(vigente),
                format_func=lambda f: (
                    f"{'Vigente' if f == vigente else 'Anterior' if f < vigente else 'Próximo'}"
                    f" · desde el {f:%d/%m/%Y}"
                ),
            )
        m = menu_limpio(por_fecha[elegido]) if por_fecha else pd.DataFrame()

        vistas = []
        if not m.empty:
            vistas += ["Por día", "Semana", "🛒 Súper"]
        if archivo:
            vistas.append("PDF")
        vista = st.segmented_control(
            "Ver menú", vistas, default=vistas[0], label_visibility="collapsed", key="vista_menu"
        ) if vistas else None
        vista = vista or (vistas[0] if vistas else None)

        if vista is None:
            vacio("🍽️", "Tu nutrióloga aún no te ha asignado un menú.")
        elif vista == "PDF":
            mostrar_pdf(archivo, "pdf_paciente")

        elif vista == "Por día":
            dia = st.selectbox("Día", DIAS, index=ahora.weekday())
            es_hoy = dia == DIAS[ahora.weekday()] and elegido == vigente
            comidas = comidas_del_dia(m, dia)
            kcal_dia = kcal_dia_de(m)

            hechas = comidas_hechas(pid, hoy_iso) if es_hoy else set()
            if es_hoy:
                st.caption(f"Llevas {len(hechas & set(comidas))} de {len(comidas)} comidas"
                           + (f" · Tu plan: {kcal_dia:,} kcal" if kcal_dia else ""))

            st.html(f'{CSS_MENU}<div class="dia-head">{"Hoy · " if es_hoy else ""}{dia}</div>')
            for comida in comidas:
                clave = f"{slug(comida)}_{slug(dia)}"
                marcar = al_marcar(pid, hoy_iso, comida) if es_hoy else None
                tarjeta_comida(m, dia, comida, comida in hechas, clave, marcar)

            extras = extras_html(m)
            if extras:
                st.html(CSS_MENU + extras)
            if kcal_dia and not es_hoy:
                st.caption(f"Tu plan: **{kcal_dia:,} kcal** diarias")

        elif vista == "Semana":
            st.html(menu_semana_html(m))

        else:  # Súper
            items = lista_super(m)
            if not items:
                vacio("🛒", "No pude armar la lista con este menú.")
            else:
                st.caption("Lista sugerida a partir de tu menú. Revisa las cantidades.")
                with st.container(border=True):
                    for i, it in enumerate(items):
                        dias = "todos los días" if it["dias"] == 7 else (
                            f"{it['dias']} día" + ("s" if it["dias"] > 1 else ""))
                        ejemplo = f" · {', '.join(it['ejemplos'])}" if it["ejemplos"] else ""
                        st.checkbox(
                            f"**{it['nombre']}**  \n:gray[{dias}{ejemplo}]",
                            key=f"super_{slug(it['nombre'])}_{i}",
                        )

        if vista in ("Por día", "Semana") and not m.empty:
            d1, d2 = st.columns(2)
            try:
                d1.download_button(
                    "📥 Descargar en Excel",
                    menu_excel(m, str(p["nombre"]), elegido),
                    file_name=f"Menu {p['nombre']} {elegido:%d-%m-%Y}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    width="stretch",
                    key="excel_menu",
                )
            except ImportError:
                pass
            try:
                d2.download_button(
                    "📄 Descargar en PDF",
                    menu_pdf(m, p, elegido, ultimo_peso(pid)),
                    file_name=f"Menu {p['nombre']} {elegido:%d-%m-%Y}.pdf",
                    mime="application/pdf",
                    width="stretch",
                    key="pdf_menu",
                )
            except ImportError:
                pass


def pac_progreso(p: dict, pid: str, ahora: datetime):
    meta = numero(p.get("meta_peso", ""))
    med = mediciones_de(pid)
    if med.empty:
        vacio("📈", "Aún no tienes mediciones. Aparecerán aquí después de tu primera consulta.")
    else:
        primera, ultima = med.iloc[0], med.iloc[-1]
        st.caption(
            f"Desde {primera['fecha']:%d/%m/%Y} · Última medición {ultima['fecha']:%d/%m/%Y}"
        )
        tarjetas = [
            ("Peso (kg)", "peso_kg", "off"),
            ("Grasa (%)", "grasa_pct", "inverse"),
            ("Circ. abdominal (cm)", "cintura_cm", "inverse"),
        ]
        for col, (nombre, c, color) in zip(st.columns(3), tarjetas):
            if pd.isna(ultima[c]) or pd.isna(primera[c]):
                col.metric(nombre, "—")
            else:
                col.metric(
                    nombre,
                    f"{ultima[c]:.1f}",
                    f"{ultima[c] - primera[c]:+.1f}",
                    delta_color=color,
                )

        datos = []
        if not pd.isna(ultima["peso_kg"]) and not pd.isna(primera["peso_kg"]) and primera["peso_kg"]:
            cambio = (ultima["peso_kg"] - primera["peso_kg"]) / primera["peso_kg"] * 100
            datos.append(f"⚖️ Cambio de peso: <b>{cambio:+.1f}%</b> desde el inicio")
        valor_imc = imc(ultima["peso_kg"], numero(p.get("estatura_m", "")))
        if valor_imc:
            datos.append(f"📐 IMC actual: <b>{valor_imc:.1f}</b>")
        if meta is not None and not pd.isna(ultima["peso_kg"]):
            falta = ultima["peso_kg"] - meta
            if abs(falta) < 0.1:
                txt = "🎉 ¡Llegaste a tu meta!"
            else:
                txt = f"te faltan <b>{abs(falta):.1f} kg</b>"
            datos.append(f"🎯 Meta: <b>{meta:g} kg</b> · {txt}")
        if datos:
            st.html('<div class="meta-card">' + "<br>".join(datos) + "</div>")

        graficas_apiladas(med, meta)

        notas = med[med["notas"].astype(str).str.strip() != ""]
        if not notas.empty:
            with st.expander("Notas de tus consultas", expanded=False):
                for _, fila in notas.iloc[::-1].iterrows():
                    st.markdown(f"**{fila['fecha']:%d/%m/%Y}** — {fila['notas']}")


def version_tarjetas() -> str:
    return f"{tarjetas.VERSION}-{MARCA_NOMBRE}"


@st.cache_data(show_spinner=False, max_entries=60)
def capas_foto(total, este_mes, racha, fecha, nombre, resultados, version):
    """Se guardan en memoria para que la sección abra rápido. No incluyen ninguna foto."""
    return tarjetas.estilos_foto(total, este_mes, racha, fecha, nombre, resultados)


def resultados_de(pid: str) -> dict:
    """{opción: (valor, etiqueta)} con lo que ha cambiado desde su primera medición. Solo lo que tiene 2 o más registros."""
    med = mediciones_de(pid)
    salida = {}
    if med.empty:
        return salida

    def agregar(opcion, etiqueta, cambio, unidad):
        if abs(cambio) >= 0.05:
            salida[opcion] = (f"{'−' if cambio < 0 else '+'}{abs(cambio):.1f}{unidad}", etiqueta)

    for columna, opcion, etiqueta, unidad in (
        ("peso_kg", "Kilos", "peso", " kg"), ("cintura_cm", "Abdomen", "abdomen", " cm"),
        ("cadera_cm", "Cadera", "cadera", " cm"), ("grasa_pct", "Grasa", "grasa", "%"),
        ("musculo_pct", "Músculo", "músculo", "%"),
    ):
        serie = med[columna].dropna()
        if len(serie) < 2:
            continue
        ini, fin = float(serie.iloc[0]), float(serie.iloc[-1])
        agregar(opcion, etiqueta, fin - ini, unidad)
        if columna == "peso_kg" and ini:
            agregar("% de peso", "de mi peso", (fin - ini) / ini * 100, "%")
    return salida


MAX_RESULTADOS = 3


def elegir_resultados(pid: str) -> tuple:
    """La paciente decide qué resultados salen en su tarjeta. De inicio, ninguno."""
    disponibles = resultados_de(pid)
    if not disponibles:
        st.caption("Cuando tengas dos mediciones, aquí podrás agregar a tu tarjeta cuánto has cambiado.")
        return ()
    elegidos = st.pills(
        "¿Quieres agregar tus resultados?", list(disponibles), selection_mode="multi", key="t_resultados",
        format_func=lambda x: f"{x} {disponibles[x][0]}",
    ) or []
    if len(elegidos) > MAX_RESULTADOS:
        st.caption(f"Caben {MAX_RESULTADOS}: quita alguno para cambiar los que salen.")
    else:
        st.caption(f"Elige hasta {MAX_RESULTADOS}. Si no eliges ninguno, tu tarjeta no muestra peso ni medidas.")
    return tuple(disponibles[x] for x in elegidos[:MAX_RESULTADOS] if x in disponibles)


def tarjeta_progreso(p: dict, pid: str, resultados: tuple):
    paleta = st.segmented_control(
        "Color de tu tarjeta", list(PALETAS_TARJETA), default="Bosque", key="paleta_tarjeta"
    ) or "Bosque"
    try:
        mostrar_tarjeta(tarjeta_png(datos_tarjeta(pid, p), paleta, resultados), "mi_progreso.png")
    except Exception:
        st.caption("No pude generar la tarjeta en este momento.")


def compartir(p: dict, pid: str, c: dict):
    opciones = (["Con mi foto", "Mi mes"] if tarjetas and c["total"] else []) + ["Mi progreso"]
    cual = opciones[0]
    if len(opciones) > 1:
        cual = st.radio("Tarjeta", opciones, horizontal=True, width="stretch",
                        label_visibility="collapsed", key="tarjeta_cual")
    resultados = elegir_resultados(pid)
    if cual == "Mi progreso":
        tarjeta_progreso(p, pid, resultados)
        return
    nombre = (str(p.get("nombre", "")).split() or ["Paciente"])[0].title()
    if cual == "Mi mes":
        meses = sorted({(f.year, f.month) for f in c["dias"]}, reverse=True)
        anio, mes = st.selectbox("Mes", meses, key="tarjeta_mes",
                                 format_func=lambda x: f"{MESES_LARGOS[x[1] - 1].capitalize()} {x[0]}")
        png = tarjetas.calendario_png(nombre, anio, mes, MESES_LARGOS[mes - 1], c["dias"], resultados)
        mostrar_tarjeta(png, f"mi_plan_{MESES_LARGOS[mes - 1]}_{anio}.png")
        return

    import streamlit.components.v1 as components

    st.caption("Usa una foto de tu platillo o tuya. La foto no sale de tu celular.")
    dia = c["dias"][-1]  # el último día cumplido, para que los números coincidan con la fecha
    mes = MESES_LARGOS[dia.month - 1]
    fecha = {"corta": f"{DIAS[dia.weekday()][:3]} {dia.day} de {mes}", "mini": f"{dia.day} {MESES[dia.month - 1]}",
             "mes": mes}
    estilos = capas_foto(c["total"], rec.del_mes(c["dias"], dia), c["racha"], fecha, nombre, resultados,
                         version_tarjetas())
    components.html(tarjetas.editor_foto_html(estilos, f"mi_dia_{c['total']}.jpg", es_oscuro()),
                    height=tarjetas.ALTO_EDITOR)


def pac_logros(p: dict, pid: str, ahora: datetime):
    c = constancia(pid)
    st.subheader("Comparte en Instagram")
    compartir(p, pid, c)

    st.subheader(f"Reto de {MESES_LARGOS[ahora.month - 1]}")
    falta = rec.META_RETO - c["mes"]
    texto = "¡Reto cumplido!" if falta <= 0 else f"Te {'falta' if falta == 1 else 'faltan'} {plural(falta, 'día', 'días')}"
    st.html(f'<div class="caja"><div class="fila-n"><b>Cumple tu menú {rec.META_RETO} días</b>'
            f'<b>{c["mes"]}/{rec.META_RETO}</b></div>{barra_html(c["mes"], rec.META_RETO)}'
            f'<div class="suave">{texto}</div></div>')

    st.subheader("Mi constancia")
    icono, nombre_nivel, faltan = rec.nivel(c["total"])
    sub = (f"Te {'falta' if faltan == 1 else 'faltan'} {plural(faltan, 'día', 'días')} para el siguiente nivel."
           if faltan else "Llegaste al nivel más alto.")
    st.html(f'<div class="nivel"><i>{icono}</i><div><b>Nivel {nombre_nivel}</b>{sub}</div></div>')
    st.html(minis_html([("Racha", plural(c["racha"], "día", "días")),
                        ("Mejor racha", plural(c["mejor"], "día", "días")), ("Días cumplidos", c["total"])]))
    st.caption(
        "Un día cuenta cuando marcas al menos el 80% de tus comidas. "
        f"Cada {rec.DIAS_POR_DESCANSO} días de racha ganas un descanso: si un día no puedes, tu racha sigue. "
        + ("Tienes 1 descanso guardado." if c["descansos"] == 1 else f"Tienes {c['descansos']} descansos guardados.")
    )

    st.subheader("Insignias")
    por_fecha, vigente = menus_de(pid)
    meta_agua = (meta_agua_menu(por_fecha[vigente]) if por_fecha else None) or meta_agua_de(p)
    citas = citas_limpias(leer("Citas"))
    consultas = int(((citas["id_paciente"] == pid) & (citas["estado"] == "atendida")).sum())
    st.html('<div class="medallas">' + "".join(
        f'<div class="medalla{"" if n >= m else " falta"}"><i>{e}</i><div><b>{t}</b>'
        f'<span class="suave">{"Lograda" if n >= m else f"{n} de {m}"}</span></div></div>'
        for e, t, n, m in rec.insignias(c["dias"], c["mejor"], dias_con_agua(pid, meta_agua), consultas)
    ) + "</div>")


def pac_citas(p: dict, pid: str, ahora: datetime):
    citas = citas_limpias(leer("Citas"))
    mias = citas[
        (citas["id_paciente"] == pid)
        & (citas["estado"] == "agendada")
        & (citas["inicio"] > ahora)
    ].sort_values("inicio")

    st.subheader("Mis próximas citas")
    if mias.empty:
        vacio("📅", "No tienes citas agendadas. Elige un horario aquí abajo.")
    for idx, cita in mias.iterrows():
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**{fecha_bonita(cita['inicio'])}** · {cita['hora']} hrs")
            if c2.button("Cancelar", key=f"cancelar_{cita['id_cita']}"):
                st.session_state.confirmar = cita["id_cita"]

            if st.session_state.get("confirmar") == cita["id_cita"]:
                st.warning("¿Seguro que quieres cancelar esta cita?")
                s1, s2 = st.columns(2)
                if s1.button("Sí, cancelar", key=f"si_{cita['id_cita']}", type="primary"):
                    actualizar_celda("Citas", idx, "estado", "cancelada")
                    st.session_state.pop("confirmar", None)
                    st.toast("Cita cancelada")
                    st.rerun()
                if s2.button("No", key=f"no_{cita['id_cita']}"):
                    st.session_state.pop("confirmar", None)
                    st.rerun()

    st.subheader("Agendar una cita")
    if not mias.empty:
        st.info("Ya tienes una cita próxima. Si necesitas otro horario, cancélala primero.")
    else:
        opciones = horarios_libres(citas, ahora)
        if not opciones:
            st.caption("No hay horarios disponibles por ahora.")
        else:
            dia = st.selectbox("Día", list(opciones), format_func=fecha_bonita)
            hora = st.radio("Horario", opciones[dia], horizontal=True)
            nota = st.text_input("Motivo o comentario (opcional)")

            if st.button("Agendar cita", type="primary", width="stretch"):
                # Volver a leer en vivo por si alguien tomó el horario hace un momento
                actuales = citas_limpias(_vivo("Citas"))
                inicio = datetime.strptime(f"{dia} {hora}", "%Y-%m-%d %H:%M")
                tomado = (
                    (actuales["estado"] == "agendada") & (actuales["inicio"] == inicio)
                ).any()
                if tomado:
                    st.error("Ese horario se acaba de ocupar. Elige otro.")
                    invalidar("Citas")
                else:
                    agregar_filas("Citas", [{
                        "id_cita": siguiente_id(actuales["id_cita"], "C"),
                        "id_paciente": pid,
                        "fecha": str(dia),
                        "hora": hora,
                        "estado": "agendada",
                        "notas": nota,
                    }])
                    st.toast("¡Cita agendada! ✅")
                    st.rerun()


def bloqueos_limpios() -> pd.DataFrame:
    b = leer("Bloqueos")
    if b.empty:
        return pd.DataFrame(columns=["fecha", "hora", "motivo"])
    b = b.copy()
    b["fecha"] = b["fecha"].apply(fecha_iso)
    b["hora"] = b["hora"].apply(lambda h: hora_hhmm(h) if str(h).strip() else "")
    return b


def horarios_libres(citas: pd.DataFrame, ahora: datetime) -> dict:
    """{fecha: [horas libres]} de los próximos 30 días."""
    horarios = leer("Horarios")
    horarios["dia"] = horarios["dia_semana"].apply(sin_acentos)
    horarios["hora"] = horarios["hora"].apply(hora_hhmm)
    ocupadas = set(citas.loc[citas["estado"] == "agendada", "inicio"].dropna())

    bloq = bloqueos_limpios()
    dias_bloq = set(bloq.loc[bloq["hora"] == "", "fecha"])
    horas_bloq = set(zip(bloq.loc[bloq["hora"] != "", "fecha"], bloq.loc[bloq["hora"] != "", "hora"]))

    opciones = {}
    for i in range(31):
        dia = ahora.date() + timedelta(days=i)
        if str(dia) in dias_bloq:
            continue
        horas = sorted(horarios.loc[horarios["dia"] == sin_acentos(DIAS[dia.weekday()]), "hora"])
        libres = []
        for h in horas:
            inicio = datetime.strptime(f"{dia} {h}", "%Y-%m-%d %H:%M")
            if (
                inicio > ahora + timedelta(hours=2)
                and inicio not in ocupadas
                and (str(dia), h) not in horas_bloq
            ):
                libres.append(h)
        if libres:
            opciones[dia] = libres
    return opciones


# ================================================================ Panel: seguimiento, horario y pagos
def alertas_seguimiento(pacientes: pd.DataFrame, citas: pd.DataFrame, ahora: datetime) -> list:
    """[(id, nombre, [motivos])] de pacientes activas que necesitan seguimiento."""
    if pacientes.empty:
        return []
    registro = leer("Registro")
    if not registro.empty:
        registro = registro.copy()
        registro["fecha"] = registro["fecha"].apply(fecha_iso)
    hace7 = str(ahora.date() - timedelta(days=6))
    resultado = []
    for _, fila in pacientes.iterrows():
        if str(fila.get("activo", "")).upper() != "SI":
            continue
        pid = fila["id_paciente"]
        motivos = []
        suyas = citas[citas["id_paciente"] == pid].dropna(subset=["inicio"])
        proxima = suyas[(suyas["estado"] == "agendada") & (suyas["inicio"] > ahora)]
        atendidas = suyas[suyas["estado"] == "atendida"]
        if proxima.empty:
            if atendidas.empty:
                motivos.append("sin consultas registradas")
            else:
                dias = (ahora - atendidas["inicio"].max()).days
                if dias > 30:
                    motivos.append(f"{dias} días sin cita")
        por_fecha, vigente = menus_de(pid)
        if not por_fecha:
            motivos.append("sin menú")
        else:
            dias_menu = (pd.Timestamp(ahora.date()) - vigente).days
            if dias_menu > 45:
                motivos.append(f"menú de hace {dias_menu} días")
            sin_marcar = registro.empty or registro[
                (registro["id_paciente"] == pid) & (registro["fecha"] >= hace7)
            ].empty
            if sin_marcar:
                motivos.append("no ha marcado comidas en 7 días")
        if motivos:
            resultado.append((pid, str(fila["nombre"]), motivos))
    return resultado


def editar_horario():
    horarios = leer("Horarios")
    actuales = set()
    if not horarios.empty:
        actuales = set(zip(horarios["dia_semana"].apply(sin_acentos), horarios["hora"].apply(hora_hhmm)))
    horas = sorted({f"{h:02d}:00" for h in range(7, 22)} | {h for _, h in actuales})
    tabla = pd.DataFrame(
        {"Hora": horas, **{d: [(sin_acentos(d), h) in actuales for h in horas] for d in DIAS}}
    )
    editado = st.data_editor(
        tabla,
        hide_index=True,
        disabled=["Hora"],
        width="stretch",
        key="editor_horario",
        column_config={d: st.column_config.CheckboxColumn(d[:3]) for d in DIAS},
    )
    st.caption("Palomea los horarios en que das consulta. Las citas ya agendadas no se modifican.")
    if st.button("Guardar horario", type="primary"):
        filas = [[d, fila["Hora"]] for d in DIAS for _, fila in editado.iterrows() if fila[d]]
        ws = hoja("Horarios")
        reintentar(ws.clear)
        reintentar(ws.append_rows, [["dia_semana", "hora"]] + filas, value_input_option="RAW")
        invalidar("Horarios")
        st.toast("Horario guardado ✅")
        st.rerun()


def seccion_pagos(pacientes: pd.DataFrame, nombres: dict):
    pagos = leer("Pagos").copy()
    if not pagos.empty:
        pagos["fecha"] = pagos["fecha"].apply(fecha_iso)
        pagos["monto"] = pd.to_numeric(pagos["monto"], errors="coerce").fillna(0)
        pagos["mes"] = pagos["fecha"].str[:7]
    else:
        pagos = pd.DataFrame(columns=HOJAS_NUEVAS["Pagos"] + ["mes"])

    ahora = ahora_mx()
    mes_actual = ahora.strftime("%Y-%m")
    meses = sorted(set(pagos["mes"].dropna()) | {mes_actual}, reverse=True)

    def nombre_mes(m: str) -> str:
        a, n = m.split("-")
        return f"{MESES_LARGOS[int(n) - 1].capitalize()} {a}"

    mes = st.selectbox("Mes", meses, format_func=nombre_mes, key="mes_pagos")
    del_mes = pagos[pagos["mes"] == mes]
    anio, num = map(int, mes.split("-"))
    previo = f"{anio - 1}-12" if num == 1 else f"{anio}-{num - 1:02d}"
    total, total_prev = del_mes["monto"].sum(), pagos.loc[pagos["mes"] == previo, "monto"].sum()

    c1, c2, c3 = st.columns(3)
    c1.metric("Ingresos del mes", f"${total:,.0f}", f"{total - total_prev:+,.0f} vs mes anterior"
              if total_prev else None)
    c2.metric("Pagos", len(del_mes))
    c3.metric("Promedio por pago", f"${(total / len(del_mes)) if len(del_mes) else 0:,.0f}")

    # Ingresos de los últimos 6 meses
    ultimos = []
    for i in range(5, -1, -1):
        y, mm = anio, num - i
        while mm <= 0:
            y, mm = y - 1, mm + 12
        clave = f"{y}-{mm:02d}"
        ultimos.append({"mes": f"{MESES[mm - 1]} {str(y)[2:]}", "orden": clave,
                        "total": float(pagos.loc[pagos["mes"] == clave, "monto"].sum())})
    grafica = (
        alt.Chart(pd.DataFrame(ultimos))
        .mark_bar(color="#6FB583" if es_oscuro() else VERDE, cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=34)
        .encode(
            x=alt.X("mes:N", sort=alt.SortField("orden"), title=None),
            y=alt.Y("total:Q", title=None, axis=alt.Axis(format="$,.0f")),
            tooltip=[alt.Tooltip("mes:N", title="Mes"), alt.Tooltip("total:Q", title="Ingresos", format="$,.0f")],
        )
        .properties(height=220, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor="#6b7a70", labelFont="Fredoka",
                        gridColor="#2E3A33" if es_oscuro() else "#E8EFE8",
                        domain=False, ticks=False)
    )
    st.altair_chart(grafica, width="stretch")

    precio = numero(st.secrets.get("precio_consulta", "")) or None
    metodos = ["Efectivo", "Transferencia", "Tarjeta"]

    # Citas atendidas sin pago
    citas = citas_limpias(leer("Citas"))
    pagadas = set(pagos["id_cita"].astype(str)) if "id_cita" in pagos.columns else set()
    sin_pago = citas[
        (citas["estado"] == "atendida")
        & (citas["fecha"].str[:7] == mes)
        & (~citas["id_cita"].astype(str).isin(pagadas))
    ].sort_values("inicio")
    if not sin_pago.empty:
        st.subheader(f"Consultas sin pago ({len(sin_pago)})")
        for _, cita in sin_pago.iterrows():
            with st.container(border=True):
                a, b, c, d = st.columns([3, 1.4, 1.6, 1.2], vertical_alignment="bottom")
                a.markdown(
                    f"**{nombres.get(cita['id_paciente'], cita['id_paciente'])}**  \n"
                    f"{fecha_bonita(cita['inicio'])} · {cita['hora']}"
                )
                monto = b.number_input("Monto", min_value=0.0, step=50.0, value=precio,
                                       key=f"monto_{cita['id_cita']}")
                metodo = c.selectbox("Método", metodos, key=f"met_{cita['id_cita']}")
                if d.button("Registrar", key=f"pago_{cita['id_cita']}", width="stretch"):
                    if not monto:
                        st.error("Escribe el monto.")
                    else:
                        agregar_filas("Pagos", [{
                            "id_pago": siguiente_id(pagos["id_pago"], "PG"),
                            "id_paciente": cita["id_paciente"],
                            "fecha": cita["fecha"],
                            "monto": monto,
                            "metodo": metodo,
                            "concepto": "Consulta",
                            "id_cita": cita["id_cita"],
                        }])
                        st.toast("Pago registrado ✅")
                        st.rerun()

    with st.expander("➕ Registrar otro pago"):
        with st.form("pago_manual", clear_on_submit=True):
            c1, c2 = st.columns(2)
            pid = c1.selectbox(
                "Paciente", pacientes["id_paciente"].tolist(),
                format_func=lambda x: f"{x} · {nombres.get(x, '')}",
            ) if not pacientes.empty else None
            fecha = c2.date_input("Fecha", value=ahora.date(), format="DD/MM/YYYY")
            c3, c4, c5 = st.columns(3)
            monto = c3.number_input("Monto", min_value=0.0, step=50.0, value=precio)
            metodo = c4.selectbox("Método", metodos)
            concepto = c5.selectbox("Concepto", ["Consulta", "Primera consulta", "Paquete", "Otro"])
            guardar = st.form_submit_button("Guardar pago", type="primary")
        if guardar:
            if not pid or not monto:
                st.error("Elige la paciente y escribe el monto.")
            else:
                agregar_filas("Pagos", [{
                    "id_pago": siguiente_id(pagos["id_pago"], "PG"),
                    "id_paciente": pid,
                    "fecha": str(fecha),
                    "monto": monto,
                    "metodo": metodo,
                    "concepto": concepto,
                    "id_cita": "",
                }])
                st.toast("Pago registrado ✅")
                st.rerun()

    st.subheader("Pagos del mes")
    if del_mes.empty:
        st.caption("No hay pagos registrados este mes.")
    for _, pg in del_mes.sort_values("fecha", ascending=False).iterrows():
        with st.container(border=True):
            a, b, c = st.columns([4, 2, 1], vertical_alignment="center")
            f = pd.Timestamp(pg["fecha"])
            a.markdown(
                f"**{nombres.get(pg['id_paciente'], pg['id_paciente'])}**  \n"
                f"{fecha_bonita(f)} · {pg['concepto']} · {pg['metodo']}"
            )
            b.markdown(f"### ${pg['monto']:,.0f}")
            if c.button("🗑️", key=f"bp_{pg['id_pago']}"):
                borrar_donde("Pagos", id_pago=pg["id_pago"])
                st.rerun()


# ================================================================ Panel: inicio
@st.cache_data(ttl=180, show_spinner=False)
def cumplimiento_semana(pids: tuple, hoy: str, versiones: tuple) -> dict:
    """{paciente: (comidas marcadas, comidas del plan, días con registro)} de los últimos 7 días, solo con menú."""
    registro = leer("Registro")
    dias = [datetime.strptime(hoy, "%Y-%m-%d").date() - timedelta(days=n) for n in range(7)]
    if not registro.empty:
        registro["fecha"] = registro["fecha"].apply(fecha_iso)
        registro = registro[registro["fecha"].isin([str(d) for d in dias])]
        registro = registro.drop_duplicates(["id_paciente", "fecha", "comida"])
    salida = {}
    for pid in pids:
        por_fecha, vigente = menus_de(pid)
        if not por_fecha:
            continue
        m = menu_limpio(por_fecha[vigente])
        plan = sum(len(comidas_del_dia(m, DIAS[d.weekday()])) for d in dias)
        suyas = registro[registro["id_paciente"] == pid] if not registro.empty else registro
        salida[pid] = (len(suyas), plan, int(suyas["fecha"].nunique()) if len(suyas) else 0)
    return salida


def cumplimiento_de(pids) -> dict:
    v = _memoria()["versiones"]
    return cumplimiento_semana(tuple(pids), str(ahora_mx().date()), (v.get("Registro", 0), v.get("Menus", 0)))


def pct(hechas: int, plan: int) -> int:
    return min(100, round(hechas / plan * 100)) if plan else 0


def panel_inicio(pacientes: pd.DataFrame, nombres: dict, telefonos: dict):
    ahora = ahora_mx()
    citas = citas_limpias(leer("Citas"))
    agendadas = citas[citas["estado"] == "agendada"].dropna(subset=["inicio"])
    hoy = agendadas[agendadas["inicio"].dt.date == ahora.date()].sort_values("inicio")
    activas = pacientes[pacientes["activo"].astype(str).str.strip().str.upper() == "SI"]

    pagos = leer("Pagos")
    ingresos = 0.0
    if not pagos.empty:
        este_mes = pagos["fecha"].apply(fecha_iso).str[:7] == ahora.strftime("%Y-%m")
        ingresos = pd.to_numeric(pagos.loc[este_mes, "monto"], errors="coerce").fillna(0).sum()
    st.html(minis_html([("Citas hoy", len(hoy)), ("Pacientes activas", len(activas)),
                        ("Ingresos del mes", f"${ingresos:,.0f}")]))

    izq, der = st.columns(2, gap="large")
    with izq:
        st.subheader("Citas de hoy")
        if hoy.empty:
            st.caption("No tienes citas hoy.")
        for _, cita in hoy.iterrows():
            nombre = str(nombres.get(cita["id_paciente"], cita["id_paciente"]))
            nota = f'<div class="suave">{html.escape(str(cita["notas"]))}</div>' if str(cita["notas"]).strip() else ""
            st.html(f'<div class="caja"><div class="fila-n"><b>{html.escape(nombre)}</b>'
                    f'<b>{cita["hora"]}</b></div>{nota}</div>')

        st.subheader("Requieren seguimiento")
        avisos = alertas_seguimiento(pacientes, citas, ahora)
        if not avisos:
            st.caption("Todo en orden: nadie necesita seguimiento.")

        def tarjeta_aviso(pid_a, nombre_a, motivos):
            st.html(f'<div class="alerta"><b>{html.escape(nombre_a)}</b><br>'
                    f'{" · ".join(html.escape(x) for x in motivos)}</div>')
            enlace = link_whatsapp(
                telefonos.get(pid_a, ""),
                f"Hola {(nombre_a.split() or [''])[0].title()}, ¿cómo vas con tu plan? "
                "Cuando gustes agenda tu siguiente cita en la app 🌿",
            )
            if enlace:
                st.link_button("💬 Escribirle", enlace, width="stretch")

        for a in avisos[:5]:
            tarjeta_aviso(*a)
        if len(avisos) > 5:
            with st.expander(f"Ver {len(avisos) - 5} más"):
                for a in avisos[5:]:
                    tarjeta_aviso(*a)

    with der:
        st.subheader("Cómo van esta semana")
        st.caption("Comidas marcadas en los últimos 7 días.")
        datos = cumplimiento_de(activas["id_paciente"])
        if not datos:
            st.caption("Aparecerán aquí cuando tengan un menú asignado.")
        for pid_c, (hechas, plan, _) in sorted(datos.items(), key=lambda x: -pct(x[1][0], x[1][1])):
            st.html(f'<div class="caja"><div class="fila-n"><b>{html.escape(str(nombres.get(pid_c, pid_c)))}</b>'
                    f'<b>{pct(hechas, plan)}%</b></div>{barra_html(hechas, plan)}'
                    f'<div class="suave">{hechas} de {plan} comidas</div></div>')


# ================================================================ Panel general
def elegir_paciente(pacientes: pd.DataFrame, clave: str, etiqueta_fija: bool = False):
    if pacientes.empty:
        st.info("Aún no hay pacientes.")
        return None
    nombres = dict(zip(pacientes["id_paciente"], pacientes["nombre"]))
    st.html(f'<div id="ancla_{clave}"></div>')
    with st.container(key=f"selpac_{clave}"):
        pid = st.selectbox(
            "👤 Paciente",
            pacientes["id_paciente"].tolist(),
            format_func=lambda x: f"{x} · {nombres.get(x, '')}",
            key=clave,
        )
    if etiqueta_fija and pid:
        # Se queda en la esquina al bajar; al tocarla regresa al selector
        st.html(
            f'<a class="chip-pac" href="#ancla_{clave}" title="Cambiar de paciente">'
            f'👤 {html.escape(str(nombres.get(pid, pid)))}</a>'
        )
    return pid


def panel_nutriologa():
    col_titulo, col_tema, col_act, col_salir = st.columns([6, 1, 1, 1], vertical_alignment="center")
    with col_titulo:
        st.html(
            '<div class="saludo" style="margin:0;display:flex;align-items:center;gap:22px;flex-wrap:wrap">'
            + logo_horizontal() + '<div class="s-hola" style="margin-left:auto">Panel general</div></div>'
        )
    with col_tema:
        interruptor_tema("panel")
    with col_act:
        if st.button("🔄", key="actualizar_panel", help="Volver a leer los datos del Google Sheet"):
            for hoja_n in ["Pacientes", "Mediciones", "Menus", "Horarios", "Citas", *HOJAS_NUEVAS]:
                invalidar(hoja_n)
            st.toast("Datos actualizados")
            st.rerun()
    with col_salir:
        boton_salir("salir_admin")

    pacientes = leer("Pacientes")
    nombres = dict(zip(pacientes["id_paciente"], pacientes["nombre"]))
    telefonos = dict(zip(pacientes["id_paciente"], pacientes.get("telefono", pd.Series(dtype=str))))

    tab_inicio, tab_agenda, tab_pac, tab_med, tab_menu, tab_pagos = st.tabs(
        ["🏠 Inicio", "📅 Agenda", "👥 Pacientes", "📏 Mediciones", "🍽️ Menús", "💰 Pagos"]
    )

    with tab_inicio:
        panel_inicio(pacientes, nombres, telefonos)

    # ---------------------------------------------------------- Agenda
    with tab_agenda:
        ahora = ahora_mx()
        citas = citas_limpias(leer("Citas"))
        agendadas = citas[citas["estado"] == "agendada"].dropna(subset=["inicio"])
        hoy = agendadas[agendadas["inicio"].dt.date == ahora.date()]
        proximas = agendadas[agendadas["inicio"] > ahora].sort_values("inicio")
        pendientes = agendadas[agendadas["inicio"] <= ahora].sort_values("inicio")

        activos = (pacientes["activo"].astype(str).str.upper() == "SI").sum() if not pacientes.empty else 0
        c1, c2, c3 = st.columns(3)
        c1.metric("Citas hoy", len(hoy))
        c2.metric("Próximas", len(proximas))
        c3.metric("Pacientes activos", int(activos))

        def tarjeta_cita(idx, cita, pasada: bool):
            with st.container(border=True):
                a, b = st.columns([3, 2])
                nombre = str(nombres.get(cita["id_paciente"], cita["id_paciente"]))
                a.markdown(f"**{fecha_bonita(cita['inicio'])} · {cita['hora']}**  \n{nombre}")
                if str(cita["notas"]).strip():
                    a.caption(cita["notas"])
                if pasada:
                    if b.button("✅ Atendida", key=f"at_{cita['id_cita']}"):
                        actualizar_celda("Citas", idx, "estado", "atendida")
                        st.rerun()
                    if b.button("✖ No asistió", key=f"na_{cita['id_cita']}"):
                        actualizar_celda("Citas", idx, "estado", "cancelada")
                        st.rerun()
                else:
                    mensaje = (
                        f"Hola {nombre.split()[0].title()}, te recuerdo tu cita de nutrición el "
                        f"{fecha_bonita(cita['inicio']).lower()} a las {cita['hora']} hrs. ¡Te espero! 🌿"
                    )
                    enlace = link_whatsapp(telefonos.get(cita["id_paciente"], ""), mensaje)
                    if enlace:
                        b.link_button("💬 Recordar por WhatsApp", enlace, width="stretch")
                    if b.button("Cancelar", key=f"ca_{cita['id_cita']}", width="stretch"):
                        actualizar_celda("Citas", idx, "estado", "cancelada")
                        st.rerun()

        if not pendientes.empty:
            st.subheader("Por marcar")
            for idx, cita in pendientes.iterrows():
                tarjeta_cita(idx, cita, pasada=True)

        st.subheader("Próximas citas")
        if proximas.empty:
            st.caption("No hay citas próximas.")
        for idx, cita in proximas.iterrows():
            tarjeta_cita(idx, cita, pasada=False)

        # --- Bloqueos
        st.subheader("🚫 Días y horarios bloqueados")
        horarios = leer("Horarios")
        horas_posibles = sorted(set(horarios["hora"].apply(hora_hhmm))) if not horarios.empty else []
        with st.expander("➕ Bloquear días u horarios"):
            with st.form("bloqueo", clear_on_submit=True):
                c1, c2 = st.columns(2)
                desde = c1.date_input("Desde", value=ahora.date(), format="DD/MM/YYYY")
                hasta = c2.date_input("Hasta", value=ahora.date(), format="DD/MM/YYYY")
                que = st.radio("¿Qué bloqueo?", ["Todo el día", "Solo un horario"], horizontal=True)
                hora_b = st.selectbox("Horario", horas_posibles) if horas_posibles else ""
                motivo = st.text_input("Motivo (opcional)", placeholder="Vacaciones")
                bloquear = st.form_submit_button("Bloquear", type="primary")
            if bloquear:
                if hasta < desde:
                    st.error("La fecha final es antes de la inicial.")
                elif (hasta - desde).days > 90:
                    st.error("Bloquea máximo 90 días a la vez.")
                else:
                    hora_guardar = "" if que == "Todo el día" else hora_b
                    dias = [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]
                    agregar_filas("Bloqueos", [
                        {"fecha": str(d), "hora": hora_guardar, "motivo": motivo.strip()} for d in dias
                    ])
                    afectadas = agendadas[agendadas["inicio"].dt.date.isin(dias)]
                    if hora_guardar:
                        afectadas = afectadas[afectadas["hora"] == hora_guardar]
                    if not afectadas.empty:
                        st.warning(
                            f"Ojo: ya hay {len(afectadas)} cita(s) agendada(s) en ese periodo. "
                            "No se cancelan solas; revísalas en la agenda."
                        )
                    st.toast("Bloqueado ✅")

        bloq = bloqueos_limpios()
        bloq = bloq[bloq["fecha"] >= str(ahora.date())].sort_values(["fecha", "hora"])
        if bloq.empty:
            st.caption("No hay bloqueos próximos.")
        for _, fila in bloq.iterrows():
            with st.container(border=True):
                a, b = st.columns([4, 1], vertical_alignment="center")
                f = pd.Timestamp(fila["fecha"])
                cuando = "todo el día" if not fila["hora"] else f"{fila['hora']} hrs"
                motivo = f" · {fila['motivo']}" if str(fila["motivo"]).strip() else ""
                a.markdown(f"**{fecha_bonita(f)}** · {cuando}{motivo}")
                if b.button("Quitar", key=f"qb_{fila['fecha']}_{fila['hora']}"):
                    borrar_donde("Bloqueos", fecha=fila["fecha"], hora=fila["hora"])
                    st.rerun()

        # --- Horario semanal
        st.subheader("🕒 Horario de atención")
        with st.expander("Editar horario de la semana"):
            editar_horario()

    # ---------------------------------------------------------- Pacientes
    with tab_pac:
        aviso = st.session_state.pop("aviso_panel", None)
        if aviso:
            st.success(aviso)
        st.subheader("Mis pacientes")
        if not pacientes.empty:
            columnas = [c for c in ["id_paciente", "nombre", "telefono", "objetivo", "meta_peso", "activo"]
                        if c in pacientes.columns]
            st.dataframe(pacientes[columnas].astype(str), hide_index=True, width="stretch")

        with st.expander("➕ Dar de alta paciente"):
            with st.form("alta", clear_on_submit=True):
                nombre = st.text_input("Nombre completo")
                c1, c2 = st.columns(2)
                telefono = c1.text_input("Teléfono (10 dígitos)")
                correo = c2.text_input("Correo")
                c3, c4 = st.columns(2)
                objetivo = c3.text_input("Objetivo", placeholder="Bajar grasa")
                meta_peso = c4.number_input("Meta de peso (kg)", min_value=0.0, step=0.5, value=None)
                c5, c6, c7 = st.columns(3)
                nacimiento = c5.date_input(
                    "Fecha de nacimiento", value=None, min_value=datetime(1930, 1, 1),
                    max_value=ahora_mx(), format="DD/MM/YYYY",
                )
                estatura = c6.number_input("Estatura (m)", min_value=0.0, max_value=2.5, step=0.01, value=None)
                meta_agua = c7.number_input("Vasos de agua al día", min_value=1, max_value=20, value=8)
                pwd = st.text_input("Contraseña temporal", type="password")
                guardar = st.form_submit_button("Guardar paciente", type="primary")
            if guardar:
                if not nombre.strip() or len(pwd) < 6:
                    st.error("Escribe el nombre y una contraseña de al menos 6 caracteres.")
                else:
                    ids = pacientes["id_paciente"] if not pacientes.empty else pd.Series(dtype=str)
                    nuevo = siguiente_id(ids, "P")
                    agregar_filas("Pacientes", [{
                        "id_paciente": nuevo,
                        "nombre": nombre.strip(),
                        "telefono": telefono.strip(),
                        "correo": correo.strip(),
                        "contrasena": crear_hash(pwd),
                        "objetivo": objetivo.strip(),
                        "fecha_alta": str(ahora_mx().date()),
                        "activo": "SI",
                        "meta_peso": meta_peso if meta_peso else "",
                        "fecha_nacimiento": str(nacimiento) if nacimiento else "",
                        "estatura_m": estatura if estatura else "",
                        "meta_agua": meta_agua,
                        "cambiar_pwd": "SI",
                        "acepto_aviso": "",
                    }])
                    st.session_state.aviso_panel = (
                        f"Paciente creada: **{nombre.strip()}**. Compártele su código **{nuevo}** y su "
                        "contraseña temporal; al entrar se le pedirá crear la suya. "
                        "Ya está seleccionada en Mediciones y Menús."
                    )
                    # Dejarla seleccionada en las demás pestañas
                    for clave in ("pac_med", "pac_menu", "pac_editar", "pac_notas"):
                        st.session_state[clave] = nuevo
                    st.rerun()

        with st.expander("✏️ Editar paciente"):
            pid = elegir_paciente(pacientes, "pac_editar")
            if pid:
                idx = pacientes.index[pacientes["id_paciente"] == pid][0]
                fila_p = pacientes.loc[idx]
                with st.form(f"datos_{pid}"):
                    d1, d2 = st.columns(2)
                    tel_n = d1.text_input("Teléfono", value=str(fila_p.get("telefono", "")))
                    obj_n = d2.text_input("Objetivo", value=str(fila_p.get("objetivo", "")))
                    d3, d4, d5, d6 = st.columns(4)
                    nac_actual = pd.to_datetime(fecha_iso(fila_p.get("fecha_nacimiento", "")), errors="coerce")
                    nac_n = d3.date_input(
                        "Fecha de nacimiento", value=None if pd.isna(nac_actual) else nac_actual.date(),
                        min_value=datetime(1930, 1, 1), max_value=ahora_mx(), format="DD/MM/YYYY",
                    )
                    est_n = d4.number_input(
                        "Estatura (m)", min_value=0.0, max_value=2.5, step=0.01,
                        value=numero(fila_p.get("estatura_m", "")),
                    )
                    meta_n = d5.number_input(
                        "Meta de peso (kg)", min_value=0.0, step=0.5,
                        value=numero(fila_p.get("meta_peso", "")),
                    )
                    agua_n = d6.number_input(
                        "Vasos de agua al día", min_value=1, max_value=20,
                        value=int(numero(fila_p.get("meta_agua", "")) or 8),
                    )
                    guardar_datos = st.form_submit_button("Guardar datos", type="primary")
                if guardar_datos:
                    for col, val in {
                        "telefono": tel_n.strip(),
                        "objetivo": obj_n.strip(),
                        "fecha_nacimiento": str(nac_n) if nac_n else "",
                        "estatura_m": est_n if est_n else "",
                        "meta_peso": meta_n if meta_n else "",
                        "meta_agua": agua_n,
                    }.items():
                        if str(val) != str(fila_p.get(col, "")):
                            actualizar_celda("Pacientes", idx, col, val)
                    st.toast("Datos guardados ✅")
                    st.rerun()

                c1, c2 = st.columns(2)
                nueva = c2.text_input("Contraseña temporal nueva", type="password", key=f"pwd_{pid}")
                if c2.button("Restablecer contraseña", key=f"gpwd_{pid}"):
                    if len(nueva) < 6:
                        st.error("Mínimo 6 caracteres.")
                    else:
                        actualizar_celda("Pacientes", idx, "contrasena", crear_hash(nueva))
                        actualizar_celda("Pacientes", idx, "cambiar_pwd", "SI")
                        st.success("Listo. Al entrar se le pedirá crear una nueva.")
                activa = str(pacientes.loc[idx, "activo"]).upper() == "SI"
                if st.button("Desactivar acceso" if activa else "Activar acceso", key=f"act_{pid}"):
                    actualizar_celda("Pacientes", idx, "activo", "NO" if activa else "SI")
                    st.rerun()

                st.divider()
                if st.toggle("🗑️ Eliminar esta paciente", key=f"mostrar_borrar_{pid}"):
                    nombre_p = str(fila_p.get("nombre", pid))
                    st.error(
                        f"Se borrará **{nombre_p}** de forma **permanente**: su ficha, mediciones, "
                        "menús, citas, registro de comidas y agua, y notas privadas. No se puede deshacer."
                    )
                    st.caption(
                        "Si solo quieres que ya no entre a la app, mejor usa **Desactivar acceso**: "
                        "así conservas su historial."
                    )
                    borrar_pagos = st.checkbox(
                        "También borrar sus pagos (si no, se conservan para tus cuentas)",
                        value=False, key=f"borrar_pagos_{pid}",
                    )
                    confirmacion = st.text_input(
                        f"Para confirmar, escribe su código: {pid}", key=f"confirmar_borrar_{pid}"
                    )
                    if st.button(
                        "Eliminar definitivamente", type="primary", key=f"borrar_{pid}",
                        disabled=confirmacion.strip().upper() != pid,
                    ):
                        with st.spinner("Eliminando…"):
                            eliminar_paciente(pid, borrar_pagos)
                        for clave in ("pac_med", "pac_menu", "pac_editar", "pac_notas"):
                            st.session_state.pop(clave, None)
                        st.session_state.aviso_panel = f"Se eliminó a **{nombre_p}** ({pid}) y sus datos."
                        st.rerun()

        with st.expander("📝 Notas privadas"):
            st.caption("Solo tú las ves.")
            pid = elegir_paciente(pacientes, "pac_notas")
            if pid:
                with st.form(f"nota_{pid}", clear_on_submit=True):
                    texto = st.text_area("Nueva nota", height=110)
                    guardar = st.form_submit_button("Guardar nota", type="primary")
                if guardar and texto.strip():
                    agregar_filas("NotasPrivadas", [{
                        "id_paciente": pid,
                        "fecha": ahora_mx().strftime("%Y-%m-%d %H:%M:%S"),
                        "nota": texto.strip(),
                    }])
                    st.rerun()
                notas = leer("NotasPrivadas")
                notas = notas[notas["id_paciente"] == pid] if not notas.empty else notas
                for _, n in notas.sort_values("fecha", ascending=False).iterrows():
                    with st.container(border=True):
                        a, b = st.columns([5, 1])
                        f = pd.to_datetime(n["fecha"], errors="coerce")
                        a.caption(f"{f:%d/%m/%Y %H:%M}" if not pd.isna(f) else str(n["fecha"]))
                        a.write(n["nota"])
                        if b.button("🗑️", key=f"bn_{pid}_{n['fecha']}"):
                            borrar_donde("NotasPrivadas", id_paciente=pid, fecha=n["fecha"])
                            st.rerun()

    # ---------------------------------------------------------- Mediciones
    with tab_med:
        pid = elegir_paciente(pacientes, "pac_med", etiqueta_fija=True)
        if pid:
            # Cumplimiento de los últimos 7 días (comidas que la paciente marcó)
            datos = cumplimiento_de([pid]).get(pid)
            if datos:
                hechas, plan, con_registro = datos
                c1, c2, c3 = st.columns(3)
                c1.metric("Comidas marcadas (7 días)", hechas)
                c2.metric("Cumplimiento", f"{pct(hechas, plan)}%")
                c3.metric("Días con registro", con_registro)

            with st.form("medicion", clear_on_submit=True):
                fecha = st.date_input(
                    "Fecha de la consulta", value=ahora_mx().date(), format="DD/MM/YYYY"
                )
                c1, c2, c3 = st.columns(3)
                peso = c1.number_input("Peso (kg)", min_value=0.0, step=0.1, value=None)
                grasa = c2.number_input("Grasa (%)", min_value=0.0, step=0.1, value=None)
                musculo = c3.number_input("Músculo (%)", min_value=0.0, max_value=100.0, step=0.1, value=None)
                c4, c5 = st.columns(2)
                cintura = c4.number_input("Circunferencia abdominal (cm)", min_value=0.0, step=0.5, value=None)
                cadera = c5.number_input("Cadera (cm)", min_value=0.0, step=0.5, value=None)
                notas = st.text_area("Notas para la paciente (ella las verá)")
                guardar = st.form_submit_button("Guardar medición", type="primary")
            if guardar:
                if peso is None:
                    st.error("Al menos captura el peso.")
                else:
                    def o_vacio(v):
                        return "" if v is None else v

                    agregar_filas("Mediciones", [{
                        "id_paciente": pid,
                        "fecha": str(fecha),
                        "peso_kg": peso,
                        "cintura_cm": o_vacio(cintura),
                        "cadera_cm": o_vacio(cadera),
                        "grasa_pct": o_vacio(grasa),
                        "musculo_pct": o_vacio(musculo),
                        "notas": notas.strip(),
                    }])
                    st.toast("Medición guardada ✅")
                    st.rerun()

            med = mediciones_de(pid)
            if not med.empty:
                fila_p = pacientes[pacientes["id_paciente"] == pid].iloc[0]
                meta = numero(fila_p.get("meta_peso", ""))
                peso_u = med["peso_kg"].dropna()
                valor_imc = imc(peso_u.iloc[-1] if not peso_u.empty else None,
                                numero(fila_p.get("estatura_m", "")))
                edad = edad_de(fila_p.get("fecha_nacimiento", ""))
                resumen = []
                if edad:
                    resumen.append(f"{edad} años")
                if valor_imc:
                    resumen.append(f"IMC {valor_imc:.1f} ({categoria_imc(valor_imc)})")
                if meta:
                    resumen.append(f"meta {meta:g} kg")
                if resumen:
                    st.caption(" · ".join(resumen))
                graficas_apiladas(med, meta)
                tabla = med.drop(columns=["id_paciente"]).iloc[::-1].copy()
                tabla["fecha"] = tabla["fecha"].dt.strftime("%d/%m/%Y")
                nombres_col = {"fecha": "Fecha", "notas": "Notas", **{c: k for k, c in METRICAS.items()}}
                columnas = ["fecha"] + [c for c in METRICAS.values() if c in tabla and tabla[c].notna().any()]
                if "notas" in tabla:
                    columnas.append("notas")
                tabla = tabla[columnas].rename(columns=nombres_col)
                st.dataframe(tabla, hide_index=True, width="stretch")

    # ---------------------------------------------------------- Menús
    with tab_menu:
        pid = elegir_paciente(pacientes, "pac_menu", etiqueta_fija=True)
        if pid:
            nombre_pac = str(nombres.get(pid, ""))
            sub_captura, sub_pdf = st.tabs(["✏️ Capturar menú", "📄 PDF de Canva"])

            with sub_captura:
                menus = leer("Menus")
                todos = (
                    menus[menus["id_paciente"] == pid].copy() if not menus.empty else pd.DataFrame()
                )
                if todos.empty:
                    actual = pd.DataFrame(columns=COLUMNAS_MENU)
                    todos = pd.DataFrame(columns=["fecha_iso"])
                    version = "nuevo"
                else:
                    todos["fecha_iso"] = todos["fecha_inicio"].apply(fecha_iso)
                    version = max(todos["fecha_iso"])
                    actual = menu_limpio(todos[todos["fecha_iso"] == version])

                presentes = [c for c in ORDEN_COMIDAS[:-1] if c in set(actual["comida"])]
                elegidos = st.multiselect(
                    "Tiempos de comida",
                    ORDEN_COMIDAS[:-1],
                    default=presentes or ["Almuerzo", "Colación 1", "Comida", "Colación 2", "Cena"],
                    key=f"tiempos_{pid}_{version}",
                )
                tiempos = [c for c in ORDEN_COMIDAS[:-1] if c in elegidos]

                ronda = st.session_state.get(f"ronda_menu_{pid}", 0)
                k_menu = f"{pid}_{version}_{ronda}"
                _inicial(f"kcal_dia_{k_menu}", kcal_dia_de(actual))
                ck, _ = st.columns([1, 3])
                kcal_dia = ck.number_input(
                    "🔥 Kcal diarias", min_value=0, step=50, key=f"kcal_dia_{k_menu}",
                    placeholder="Ej. 1500",
                )
                filas = capturar_semana(actual, tiempos, k_menu)
                for f in filas:
                    f["kcal_dia"] = int(kcal_dia) if kcal_dia else ""
                st.button(
                    "🧹 Vaciar todos los cuadros", key=f"vaciar_{k_menu}",
                    on_click=vaciar_cuadros, args=(k_menu,),
                    help="Deja la semana en blanco para escribir un menú nuevo desde cero",
                )

                vasos_meta = meta_agua_menu(pd.DataFrame(filas)) if filas else None
                if vasos_meta:
                    st.caption(f"💧 Meta de agua de la paciente en la app: **{vasos_meta} vasos** al día")

                with st.expander("👀 Vista previa (como lo verá la paciente)"):
                    if filas:
                        st.html(menu_semana_html(pd.DataFrame(filas)))
                    else:
                        st.caption("Aún no hay nada escrito.")

                c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
                inicio = c1.date_input(
                    "Vigente a partir de", value=ahora_mx().date(), format="DD/MM/YYYY"
                )
                if c2.button("💾 Guardar menú", type="primary", width="stretch"):
                    if not filas:
                        st.error("El menú está vacío.")
                    else:
                        # Si ya existe un menú con esa misma fecha, se reemplaza
                        if (todos["fecha_iso"] == str(inicio)).any():
                            borrar_menu(pid, str(inicio))
                        agregar_filas("Menus", [
                            {"id_paciente": pid, "fecha_inicio": str(inicio), **f} for f in filas
                        ])
                        st.session_state[f"ronda_menu_{pid}"] = ronda + 1  # recargar los cuadros
                        st.toast("Menú guardado ✅")
                        st.rerun()

                if version != "nuevo":
                    if st.toggle(
                        f"🗑️ Borrar el menú guardado del {pd.to_datetime(version):%d/%m/%Y}",
                        key=f"mostrar_borrar_menu_{k_menu}",
                    ):
                        st.warning(
                            "Se borra ese menú de forma permanente. Si la paciente tiene un menú anterior, "
                            "volverá a ver ese."
                        )
                        if st.button("Sí, borrar este menú", type="primary", key=f"borrar_menu_{k_menu}"):
                            borrar_menu(pid, version)
                            st.session_state[f"ronda_menu_{pid}"] = ronda + 1
                            st.toast("Menú borrado")
                            st.rerun()

                if version != "nuevo":
                    fila_p = pacientes[pacientes["id_paciente"] == pid].iloc[0].to_dict()
                    try:
                        st.download_button(
                            f"📄 Descargar PDF del menú guardado ({pd.to_datetime(version):%d/%m/%Y})",
                            menu_pdf(actual, fila_p, pd.to_datetime(version), ultimo_peso(pid)),
                            file_name=f"{nombre_pac.upper()}. {pd.to_datetime(version):%d-%m-%Y}.pdf",
                            mime="application/pdf",
                            width="stretch",
                            key=f"pdf_admin_menu_{pid}",
                        )
                    except ImportError:
                        st.caption("Para el PDF instala: py -m pip install reportlab")

            with sub_pdf:
                archivo = pdf_de(pid, nombre_pac)
                if archivo:
                    fecha_mod = pd.to_datetime(archivo["modifiedTime"]).tz_convert("America/Mexico_City")
                    st.success(
                        f"La paciente ve: **{archivo['name']}** (subido el {fecha_mod:%d/%m/%Y})"
                    )
                    with st.expander("Ver PDF"):
                        mostrar_pdf(archivo, f"pdf_admin_{pid}")
                else:
                    st.info("No encontré un PDF para esta paciente.")

                correo_app = st.secrets["gcp_service_account"]["client_email"]
                with st.expander("¿Cómo subir un PDF?"):
                    st.markdown(
                        f"""1. En Canva: *Compartir → Descargar (PDF)*, o *Guardar en Google Drive*.
2. Ponlo en tu carpeta de Drive de menús, compartida (como Lector) con: `{correo_app}`
3. El nombre debe empezar con el **nombre completo** de la paciente
(*{nombre_pac or "NOMBRE"}. 10 octubre 2026*) o con su **código** (*{pid} 10 octubre 2026*).
4. La paciente ve siempre el más reciente."""
                    )
                if st.button("🔄 Buscar PDFs nuevos", key=f"buscar_pdf_{pid}"):
                    listar_pdfs.clear()
                    st.rerun()

    # ---------------------------------------------------------- Pagos
    with tab_pagos:
        seccion_pagos(pacientes, nombres)


# ================================================================ Arranque
if st.session_state.get("admin"):
    panel_nutriologa()
elif "paciente" in st.session_state:
    paciente = st.session_state.paciente
    if not str(paciente.get("acepto_aviso", "")).strip():
        pantalla_aviso()
    elif str(paciente.get("cambiar_pwd", "")).strip().upper() == "SI":
        pantalla_primera_contrasena()
    else:
        vista_paciente()
else:
    pantalla_login()
