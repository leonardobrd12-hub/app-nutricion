import functools
import hashlib
import hmac
import html
import importlib
import json
import math
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import altair as alt
import pandas as pd
import streamlit as st
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials


import datos as bd
import recompensas as rec

if getattr(bd, "VERSION", 0) != 3:  # quedó en memoria una versión vieja: se vuelve a leer el archivo
    bd = importlib.reload(bd)
if getattr(rec, "VERSION", 0) != 2:  # quedó en memoria una versión vieja: se vuelve a leer el archivo
    rec = importlib.reload(rec)
try:
    import tarjetas
    if getattr(tarjetas, "VERSION", 0) != 10:
        tarjetas = importlib.reload(tarjetas)
except Exception:
    tarjetas = None  # si falta tarjetas.py la app funciona igual, solo sin las tarjetas con foto y calendario

# ---------------------------------------------------------------- Marca (logo de Sofía Gauna)
MARCA_NOMBRE = "Sofía Gauna"
CEDULA = "15100309"  # cédula profesional: sale arriba en los PDF y el Excel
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

    color = "#2F4A34"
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
:root {{ color-scheme: light !important; }}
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
# "Hosted with Streamlit"; en un servidor propio no sale ese botón (el Dockerfile lo avisa) y basta con 10.
SEPARACION_BARRA = 10 if os.environ.get("SERVIDOR_PROPIO") else 56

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
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"], .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] {
  display:grid !important; grid-auto-flow:column !important; grid-auto-columns:minmax(0,1fr) !important;
  gap:8px !important; width:100% !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label {
  background:#FFFFFF !important; border:1.5px solid #CFE0D2 !important; border-radius:999px !important;
  padding:11px 6px !important; margin:0 !important; min-width:0 !important; display:flex !important;
  justify-content:center !important; align-items:center !important; cursor:pointer !important;
  box-shadow:0 2px 8px rgba(54,89,74,.08) !important; transition:all .15s ease !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:hover, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label:hover { background:#DDEFD8 !important; border-color:#9DC2A5 !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label div:not(:has(p)):not([data-testid="stMarkdownContainer"]), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label span:not(:has(p)):not(p span), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label svg, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label div:not(:has(p)):not([data-testid="stMarkdownContainer"]), .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label span:not(:has(p)):not(p span), .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label svg {
  display:none !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label div[data-testid="stMarkdownContainer"], .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label div[data-testid="stMarkdownContainer"] { margin:0 !important; padding:0 !important; width:100% !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label p {
  color:#1F5B3A !important; font-weight:600 !important; font-size:.98rem !important; line-height:1.2 !important;
  margin:0 !important; text-align:center !important; white-space:nowrap !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"], .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label:has(input:checked), .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] {
  background:#1F6B3E !important; border-color:#1F6B3E !important; box-shadow:0 4px 12px rgba(54,89,74,.25) !important; }
.st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label:has(input:checked) p, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label[aria-checked="true"] p { color:#FFFFFF !important; }
.st-key-nav_pac label:has(input:focus-visible), .st-key-cual_tarjeta label:has(input:focus-visible) {
  outline:3px solid #7FA88A !important; outline-offset:2px; }
@media (max-width: 640px) {
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"], .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] { gap:5px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label { padding:10px 2px !important; }
  .st-key-nav_pac div[role="radiogroup"][role="radiogroup"] label p, .st-key-cual_tarjeta div[role="radiogroup"][role="radiogroup"] label p { font-size:.78rem !important; }
}
/* Los íconos van arriba del nombre */
.st-key-nav_pac p span { font-size:1.35rem !important; width:1em; overflow:hidden; display:inline-block; vertical-align:middle !important; line-height:1 !important; margin-right:5px; }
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
.st-key-cuadro_agua, .st-key-cuadro_cita { border-radius:26px; padding:16px 18px; gap:.6rem; }
.st-key-cuadro_agua { background:#D9EEFA; }
.st-key-cuadro_cita, .st-key-ponte_al_dia { background:#FFF0B8; }
.st-key-ponte_al_dia { border-radius:26px; padding:16px 18px; gap:.6rem; }
.st-key-ponte_al_dia [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; align-items:center; }
.st-key-ponte_al_dia [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; }
.st-key-cuadro_agua .stButton > button { background:#15628F !important; border-color:#15628F !important; color:#fff !important; padding:.4rem .3rem; }
.st-key-cuadro_agua .st-key-agua_meta button { background:#FFFFFF !important; border-color:#15628F !important; color:#15506F !important; }
.st-key-cuadro_agua .st-key-agua_menos button { background:transparent !important; border-color:transparent !important; color:#15506F !important; min-height:0; }
.st-key-cuadro_cita .stButton > button { background:#1D3327 !important; border-color:#1D3327 !important; color:#fff !important; }
.st-key-cuadro_agua .stButton button *, .st-key-cuadro_cita .stButton button * { color:inherit !important; }
.st-key-cuadro_agua [data-testid="stHorizontalBlock"], .st-key-cuadro_cita [data-testid="stHorizontalBlock"] {
  flex-wrap:nowrap !important; gap:8px !important; align-items:center !important; }
.st-key-cuadro_agua [data-testid="stColumn"], .st-key-cuadro_cita [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; }
.agua-barra { background:#FFFFFF; height:14px; border-radius:999px; overflow:hidden; margin-top:10px; }
.agua-barra div { background:#2F8FC4; height:100%; border-radius:999px; }
.frutas { display:flex; justify-content:center; gap:10px; margin:0 0 6px; }
.nivel { display:flex; align-items:center; gap:14px; background:#DDEFD8; border-radius:24px; padding:16px 18px; margin:2px 0 10px; color:#1D3327; }
.nivel i { font-style:normal; font-size:2.3rem; line-height:1; }
.nivel b { display:block; font-size:1.25rem; font-weight:600; }
.nivel i:has(+ div .n-grande) { font-size:3.1rem; }
.nivel .n-grande { font-size:1.75rem; line-height:1.1; margin:1px 0 4px; }
.ganadas { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin:2px 0 6px; }
.ganadas div { border:1px solid #9DC2A5; border-radius:18px; padding:11px 4px; text-align:center; font-size:.78rem; line-height:1.2; font-weight:500; color:#1F5B3A; }
.ganadas i { display:block; font-style:normal; font-size:2rem; line-height:1.2; margin-bottom:4px; }
.proxima { background:#FFF0B8; border-radius:22px; padding:13px 18px; font-size:.95rem; color:#1D3327; }
.proxima b { display:block; font-size:1.12rem; font-weight:600; margin:1px 0; }
.st-key-volver_logros button, .st-key-volver_opciones button { background:transparent !important; border-color:transparent !important; box-shadow:none !important; width:auto !important; min-height:40px; padding:.3rem .8rem .3rem .1rem !important; }
.st-key-volver_logros [data-testid="stMarkdownContainer"] p, .st-key-volver_opciones [data-testid="stMarkdownContainer"] p { color:#1F6B3E !important; font-weight:500; }
/* Opciones de tarjeta: todo el cuadro es el botón */
.st-key-opciones_tarjeta [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:12px !important; }
.st-key-opciones_tarjeta [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; }
.st-key-opciones_tarjeta [class*="st-key-op_"] { position:relative; }
.opcion { border:1px solid #C9DCC6; border-radius:22px; overflow:hidden; background:#fff; padding-bottom:12px; color:#1D3327; }
.opcion img { display:block; width:100% !important; height:auto !important; aspect-ratio:7/5; }
.opcion b { display:block; font-weight:600; color:#1F5B3A; padding:10px 13px 0; line-height:1.2; }
.opcion span { display:block; font-size:.84rem; color:#55695D; padding:2px 13px 0; line-height:1.25; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] { position:absolute !important; inset:0; width:auto !important; height:auto !important; z-index:2; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] div { height:100% !important; width:100% !important; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] button { width:100% !important; height:100% !important; background:transparent !important; border-color:transparent !important; border-radius:22px !important; box-shadow:none !important; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] button * { color:transparent !important; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] button:active { background:rgba(31,107,62,.12) !important; }
.st-key-opciones_tarjeta [class*="st-key-elige_"] button:focus-visible { outline:3px solid #7FA88A !important; }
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
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"], [data-testid="stDateInput"] [role="group"] {
  background-color:#FFFFFF !important; border-color:#C9DCC6 !important; border-radius:14px !important; }
[data-testid="stButtonGroup"] button { background:#FFFFFF; border-color:#C9DCC6 !important; }
[data-testid="stButtonGroup"] button p { color:#1F5B3A !important; }
[data-testid="stRadioOption"]:not(:has(input:checked)) > div > div:first-child { background-color:#FFFFFF !important; }
[data-testid="stRadioOption"]:has(input:checked) > div > div:first-child { background-color:#1F6B3E !important; }
/* Nombre del platillo alineado con el resto de la tarjeta */
[class*="st-key-tarjeta_"] .t-body .m-tit { text-align:left !important; font-size:.95rem !important; margin:2px 0 !important; }
[data-testid="stVegaLiteChart"] { padding:10px 0 !important; overflow:hidden !important; }
.minis em { display:inline-block; font-style:normal; font-size:.82rem; color:#1D3327; margin-top:3px; }
[data-testid="stTextArea"] textarea, [data-testid="stTextArea"] div:has(> textarea) { background-color:#FFFFFF !important; }
[data-testid="stDateInput"] [role="group"], [data-testid="stDateInput"] div:has(> [role="group"]), [data-testid="stDateInput"] button {
  background-color:#FFFFFF !important; }
.st-key-actualizar_panel button { background:#FFFFFF !important; border:1px solid #DCE9DA !important; border-radius:18px !important; min-height:48px; }
[data-testid="stFileUploader"] section { background:#F4F9F1 !important; border-radius:18px !important; }
.lista { border:1px solid #DCE9DA; border-radius:18px; overflow-x:auto; background:#fff; margin:4px 0 8px; }
.lista table { border-collapse:collapse; width:100%; font-size:.95rem; color:#1D3327; }
.lista th { text-align:left; background:#DDEFD8; color:#1F5B3A; font-weight:600; padding:10px 14px; white-space:nowrap; }
.lista td { padding:10px 14px; border-top:1px solid #E8EFE8; }
/* Al salir el teclado del celular se alcanza a ver el fondo de la página */
html, body { background:#FFFFFF !important; }
/* "Press Enter to submit form" y el símbolo de liga junto a los títulos: salen en inglés o no sirven aquí */
[data-testid="InputInstructions"], [data-testid="stHeaderActionElements"] { display:none !important; }
/* Lista de pacientes */
[class*="st-key-filapac_"] { border:1px solid #DCE9DA; border-radius:18px; padding:10px 12px 10px 18px; background:#FFFFFF; }
[class*="st-key-filapac_"] [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:10px; }
[class*="st-key-filapac_"] [data-testid="stColumn"] { min-width:0 !important; }
[class*="st-key-filapac_"] [data-testid="stColumn"]:last-child { flex:0 0 96px !important; width:96px !important; }
.fp-nom { font-weight:600; font-size:17px; color:#1D3327; line-height:1.3; overflow-wrap:anywhere; }
.fp-nom span { font-weight:400; font-size:13.5px; color:#55695D; margin-left:4px; }
.fp-dat { font-size:14.5px; color:#55695D; line-height:1.45; }
.fp-dat b { color:#1F5B3A; font-weight:600; } .fp-dat b.no { color:#A8330F; }
/* Línea que Streamlit dibuja debajo de las pestañas */
[data-testid="stTabs"] .react-aria-SelectionIndicator { display:none !important; }
[data-testid="stTabs"] [role="tablist"]::after { display:none !important; }
</style>""".replace("bottom:56px;", f"bottom:{SEPARACION_BARRA}px;")
st.html(CSS_EXTRA)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                "septiembre", "octubre", "noviembre", "diciembre"]
ORDEN_COMIDAS = ["Desayuno", "Almuerzo", "Colación 1", "Comida", "Colación 2", "Cena", "Indicaciones"]
COLUMNAS_MENU = ["dia", "comida", "titulo", "platillo", "notas", "kcal", "kcal_dia", "gusto"]  # gusto: SI / NO, solo lo ve la nutrióloga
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
    "Registro": ["id_paciente", "fecha", "comida", "kcal", "despues"],  # despues: SI = lo anotó otro día
    "Respuestas": ["id_paciente", "fecha", "respuesta"],  # días por los que ya contestó "Ponte al día"
    "Agua": ["id_paciente", "fecha", "vasos", "ml"],
    "Respaldos": ["fecha", "pacientes"],  # cuándo se descargó cada copia
    "Pagos": ["id_pago", "id_paciente", "fecha", "monto", "metodo", "concepto", "id_cita"],
}


# ================================================================ Conexión
# La lectura y escritura del Google Sheet vive en datos.py (todo en memoria y con llamadas por detrás)
@st.cache_resource(show_spinner=False)
def _credenciales_info() -> tuple:
    return dict(st.secrets["gcp_service_account"]), str(st.secrets["sheet_name"])


def credenciales():
    return Credentials.from_service_account_info(_credenciales_info()[0], scopes=SCOPES)


@st.cache_resource(show_spinner=False)
def drive():
    return AuthorizedSession(credenciales())


leer, vivo, invalidar = bd.leer, bd.vivo, bd.invalidar
agregar_filas = bd.agregar_filas


def actualizar_celda(nombre: str, fila_df: int, columna: str, valor, **kw):
    """fila_df = índice del DataFrame leído con leer() (fila 0 = fila 2 del Sheet)."""
    bd.actualizar_celdas(nombre, fila_df, {columna: valor}, **kw)


def _igual(serie: pd.Series, valor) -> pd.Series:
    return serie.astype(str).str.strip().str.upper() == str(valor).strip().upper()


def borrar_donde(nombre: str, espera: bool = True, quien=None, **campos):
    """Borra las filas donde todas las columnas indicadas coinciden."""
    def criterio(t):
        mask = pd.Series(True, index=t.index)
        for col, val in campos.items():
            mask &= _igual(t[col], val)
        return mask
    return bd.borrar_si(nombre, criterio, espera, quien)


def eliminar_paciente(pid: str, borrar_pagos: bool) -> dict:
    hojas_paciente = ["Mediciones", "Menus", "Citas", "Registro", "Agua", "Respuestas", "NotasPrivadas"]
    if borrar_pagos:
        hojas_paciente.append("Pagos")
    cuantas = bd.borrar_en_varias([*hojas_paciente, "Pacientes"], lambda t: _igual(t["id_paciente"], pid))
    bd.olvidar("archivos")
    return cuantas


def borrar_menu(pid: str, fecha: str):
    """Borra el menú de una paciente con esa fecha_inicio."""
    bd.borrar_si("Menus", lambda t: _igual(t["id_paciente"], pid) & (t["fecha_inicio"].apply(fecha_iso) == fecha))


def guardar_menu(pid: str, fecha: str, filas: list):
    """Si ya existe un menú con esa misma fecha, se reemplaza."""
    menus = leer("Menus")
    if not menus.empty and (_igual(menus["id_paciente"], pid) & (menus["fecha_inicio"].apply(fecha_iso) == fecha)).any():
        borrar_menu(pid, fecha)
    agregar_filas("Menus", [{"id_paciente": pid, "fecha_inicio": fecha, **f} for f in filas])


def idx_paciente(pid: str):
    pacientes = leer("Pacientes")
    filas = pacientes.index[pacientes["id_paciente"] == pid]
    return int(filas[0]) if len(filas) else None


def por_version(*hojas):
    """Recuerda el resultado hasta que cambie alguna de esas hojas (o el día)."""
    def envolver(f):
        @functools.wraps(f)
        def g(*args):
            clave = (f.__name__, args, tuple(bd.version(h) for h in hojas), ahora_mx().date())
            valor = bd.recordar(clave, lambda: f(*args))
            return valor.copy() if isinstance(valor, (pd.DataFrame, dict, set)) else valor
        return g
    return envolver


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


@functools.lru_cache(maxsize=20000)
def _fecha_iso(texto: str) -> str:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):  # lo normal: ya viene bien, solo se confirma
        try:
            datetime.strptime(texto, "%Y-%m-%d")
            return texto
        except ValueError:
            return ""
    f = pd.to_datetime(texto, errors="coerce")
    return "" if pd.isna(f) else f.strftime("%Y-%m-%d")


def fecha_iso(valor) -> str:
    return _fecha_iso(str(valor).strip())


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


@por_version("Citas")
def citas_todas() -> pd.DataFrame:
    return citas_limpias(leer("Citas"))


def siguiente_id(serie: pd.Series, prefijo: str) -> str:
    nums = pd.to_numeric(serie.astype(str).str.extract(r"(\d+)")[0], errors="coerce")
    maximo = nums.max()
    return f"{prefijo}{(0 if pd.isna(maximo) else int(maximo)) + 1:03d}"


# ================================================================ Acceso de los pacientes: usuario y PIN
PIN_TEMPORAL = "2027"  # con este entran la primera vez; ahí mismo confirman su celular y crean el suyo


def crear_hash(password: str, pin: bool = True) -> str:
    """'sal$hash$pin'. Las contraseñas de antes, con letras, no llevan la marca final."""
    sal = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), sal, 200_000).hex()
    return f"{sal.hex()}${h}" + ("$pin" if pin else "")


def verificar(password: str, guardado: str) -> bool:
    try:
        sal, hash_guardado = guardado.removesuffix("$pin").split("$")
        calculado = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(sal), 200_000
        ).hex()
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calculado, hash_guardado)


def celular_de(p) -> str:
    """Los 10 dígitos de su celular, o vacío si no está completo."""
    d = re.sub(r"\D", "", str(p.get("telefono", "")))[-10:]
    return d if len(d) == 10 else ""


def usuario_de(p) -> str:
    """Los últimos 4 dígitos de su celular; si no tiene celular, el número de su código."""
    return celular_de(p)[-4:] or str(p["id_paciente"]).lstrip("P")


def buscar_usuario(texto: str) -> pd.DataFrame:
    """Pacientes con acceso que pueden ser ese usuario: 4 dígitos, el celular completo o su código (P012 o 012)."""
    pacientes, t = leer("Pacientes"), texto.strip().upper()
    pacientes = pacientes[pacientes["activo"].astype(str).str.strip().str.upper() == "SI"]
    d = re.sub(r"\D", "", t)
    if re.fullmatch(r"P\d+|\d{1,3}", t):
        return pacientes[pacientes["id_paciente"] == f"P{int(d):03d}"]
    if len(d) != 4 and len(d) < 10:
        return pacientes.iloc[0:0]
    return pacientes[[bool(c) and (c[-4:] == d if len(d) == 4 else c == d[-10:])
                      for c in (celular_de(f) for _, f in pacientes.iterrows())]]


def pin_debil(pin: str, p) -> bool:
    """Los que cualquiera probaría primero."""
    return pin in (PIN_TEMPORAL, "1234", "4321", "0123", celular_de(p)[-4:]) or len(set(pin)) == 1


def teclado_numerico():
    """En el celular, los cuadros de usuario y PIN abren el teclado de números."""
    import streamlit.components.v1 as components

    components.html("""<script>
const d = window.parent.document;
function pon() {
  d.querySelectorAll('[class*="st-key-num_"] input').forEach(x => {
    if (x.inputMode !== "numeric") { x.inputMode = "numeric"; x.setAttribute("pattern", "[0-9]*"); }
  });
}
pon();
const o = new MutationObserver(pon);
o.observe(d.body, {childList: true, subtree: true});
window.addEventListener("pagehide", () => o.disconnect());
</script>""", height=0)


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
    base = alt.Chart(d).encode(
        x=alt.X("consulta:O", sort=orden, title=None,
                axis=alt.Axis(labelAngle=-35 if len(orden) > 6 else 0, labelOverlap=False)),
        y=alt.Y(f"{columna}:Q", title=None, scale=alt.Scale(zero=False, nice=True)),
        tooltip=[
            alt.Tooltip("consulta:O", title="Consulta"),
            alt.Tooltip(f"{columna}:Q", title=nombre, format=".1f"),
        ],
    )
    color = VERDE
    linea = base.mark_line(color=color, strokeWidth=3)
    puntos = base.mark_circle(size=95, color=color, stroke="#fff",
                              strokeWidth=2, opacity=1)
    valores = base.mark_text(dy=-14, fontSize=11, fontWeight="bold", font="Fredoka",
                             color="#36594A").encode(
        text=alt.Text(f"{columna}:Q", format=".1f"))
    capas = linea + puntos + valores
    if meta is not None:
        df_meta = pd.DataFrame({"meta": [meta]})
        regla = alt.Chart(df_meta).mark_rule(
            color="#C9A66B", strokeDash=[6, 5], strokeWidth=2
        ).encode(y="meta:Q", tooltip=[alt.Tooltip("meta:Q", title="Meta")])
        capas = capas + regla
    return (
        capas.properties(height=210, background="transparent", padding={"left": 10, "right": 16, "top": 5, "bottom": 5})
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor="#6b7a70", labelFont="Fredoka", labelFontSize=12,
            gridColor="#E8EFE8", domain=False, ticks=False,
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
                   f'<span style="color:{VERDE};font-weight:600">({signo}{abs(dif):.1f}{uni})</span>')
        else:
            txt = f"{fin:.1f}{uni}"
        st.html(f'<div style="font-size:15.5px;margin:18px 0 0 2px">'
                f'<b>{html.escape(titulo_metrica(nombre))}:</b> {txt}</div>')
        st.altair_chart(
            grafica_metrica(med, nombre, col, meta if col == "peso_kg" else None),
            width="stretch",
        )


def de_paciente(nombre: str, pid: str) -> pd.DataFrame:
    """Los renglones de una persona en una hoja (con su número de renglón original)."""
    clave = ("de_paciente", nombre, bd.version(nombre))
    grupos = bd.recordar(clave, lambda: dict(tuple(leer(nombre).groupby("id_paciente"))) if "id_paciente" in leer(nombre) else {})
    return grupos[pid].copy() if pid in grupos else leer(nombre).iloc[0:0]


@por_version("Mediciones")
def mediciones_de(pid: str) -> pd.DataFrame:
    med = de_paciente("Mediciones", pid)
    if med.empty:
        return med
    med["fecha"] = pd.to_datetime(med["fecha"], errors="coerce")
    for c in METRICAS.values():
        med[c] = a_numero(med[c]) if c in med.columns else float("nan")
    return med.dropna(subset=["fecha"]).sort_values("fecha")


# ================================================================ Menús en archivo (subidos aquí o puestos en Google Drive)
def _pedir_pdfs(sesion, carpeta: str) -> list[dict]:
    """PDFs que la nutrióloga compartió con la cuenta de la app."""
    q = "mimeType='application/pdf' and trashed=false"
    if carpeta:
        q += f" and '{carpeta}' in parents"
    archivos, token = [], None
    while True:
        r = sesion.get(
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


def listar_pdfs(espera: bool = True) -> list[dict]:
    sesion, carpeta = drive(), str(st.secrets.get("drive_folder_id", "")).strip()
    return bd.refrescable("pdfs", lambda: _pedir_pdfs(sesion, carpeta), espera=espera) or []


def listar_subidos(espera: bool = True) -> list[dict]:
    """Los archivos que la nutrióloga subió desde la app."""
    return bd.refrescable("archivos", bd.archivos, espera=espera) or []


MAX_SUBIDA, MAX_GUARDADO, COMODO = 25_000_000, 6_000_000, 2_500_000  # bytes


def preparar_archivo(subidos: list) -> bytes:
    """Un PDF, o una o varias imágenes, convertido en un solo PDF que no pese de más."""
    from io import BytesIO

    from PIL import Image, ImageOps

    def en_pdf(paginas: list, dpi: int) -> bytes:
        b = BytesIO()
        paginas[0].save(b, "PDF", save_all=True, append_images=paginas[1:], resolution=dpi, quality=82)
        return b.getvalue()

    contenidos = [a.getvalue() for a in subidos]
    if sum(map(len, contenidos)) > MAX_SUBIDA:
        raise ValueError("Pesa más de 25 MB. En Canva descárgalo como PDF estándar.")
    son_pdf = [c[:1024].lstrip().startswith(b"%PDF") for c in contenidos]
    if any(son_pdf) and len(contenidos) > 1:
        raise ValueError("Sube un solo PDF, o varias imágenes, pero no los mezcles.")
    if not son_pdf[0]:
        paginas = []
        for a, c in zip(subidos, contenidos):
            try:
                img = ImageOps.exif_transpose(Image.open(BytesIO(c))).convert("RGBA")
            except Exception:
                raise ValueError(f"No pude abrir {a.name}. Sube un PDF o una imagen JPG o PNG.")
            img.thumbnail((2000, 2800))
            hoja = Image.new("RGB", img.size, "white")  # lo transparente queda blanco
            hoja.paste(img, mask=img.getchannel("A"))
            paginas.append(hoja)
        datos = en_pdf(paginas, 150)
    else:
        import pymupdf

        datos = contenidos[0]
        try:
            doc = pymupdf.open(stream=datos, filetype="pdf")
            con_clave, hojas = doc.needs_pass, doc.page_count
        except Exception:
            raise ValueError("Ese PDF está dañado. Descárgalo otra vez de Canva.")
        if con_clave:
            raise ValueError("Ese PDF tiene contraseña. Descárgalo sin contraseña.")
        if not hojas:
            raise ValueError("Ese PDF no tiene páginas.")
        if len(datos) > COMODO and hojas <= 30:  # muy pesado: se rehace más ligero para que abra rápido en el celular
            paginas = []
            for pagina in doc:
                px = pagina.get_pixmap(dpi=150)
                paginas.append(Image.frombytes("RGB", (px.width, px.height), px.samples))
            ligero = en_pdf(paginas, 150)
            datos = ligero if len(ligero) < len(datos) else datos
    if len(datos) > MAX_GUARDADO:
        raise ValueError("El archivo es muy pesado. Súbelo con menos páginas o en menor calidad.")
    return datos


def _comida_de_etiqueta(texto: str):
    t = sin_acentos(texto)
    for clave, comida in (("agua", "Agua"), ("desayuno", "Desayuno"), ("almuerzo", "Almuerzo"), ("snack", "Colación"),
                          ("colacion", "Colación"), ("merienda", "Colación"), ("cena", "Cena"), ("comida", "Comida"),
                          ("indicacion", "Indicaciones"), ("recomendacion", "Indicaciones"), ("nota", "Indicaciones")):
        if clave in t:
            return comida
    return None


def _renglones(palabras: list) -> list:
    """Las palabras de un cuadro, acomodadas por renglón."""
    lineas = []
    for w in sorted(palabras, key=lambda w: (w["top"] + w["bottom"]) / 2):
        medio = (w["top"] + w["bottom"]) / 2
        if lineas and medio - lineas[-1]["medio"] < 0.5 * (w["bottom"] - w["top"]):
            lineas[-1]["w"].append(w)
        else:
            lineas.append({"medio": medio, "w": [w]})
    return [sorted(x["w"], key=lambda w: w["x0"]) for x in lineas]


def _texto_cuadro(palabras: list) -> str:
    """Los renglones cortados por el ancho del cuadro se juntan; el título en negritas queda en su propio renglón."""
    partes, antes = [], None
    for linea in _renglones(palabras):
        texto = " ".join(w["text"] for w in linea)
        negrita = ["bold" in w["fontname"].lower() for w in linea]
        arriba, abajo = min(w["top"] for w in linea), max(w["bottom"] for w in linea)
        if antes and arriba - antes["abajo"] > 0.9 * (abajo - arriba):
            partes.append("\n\n" + texto)
        elif antes and antes["titulo"] and not any(negrita):
            partes.append("\n" + texto)
        else:
            partes.append((" " if antes else "") + texto)
        antes = {"abajo": abajo, "titulo": all(negrita) and es_titulo(texto)}
    return "".join(partes)


@st.cache_data(show_spinner="Leyendo el menú…", max_entries=10)
def leer_menu_pdf(datos: bytes):
    """
    Lee el menú semanal que Sofía hace en Canva: días arriba, tiempos de comida a la izquierda.
    Regresa {"filas", "kcal", "paciente", "fecha", "dudas"}, o None si el PDF no es una tabla con texto.
    No adivina: lo que no quedó claro va en dudas.
    """
    from io import BytesIO

    import pdfplumber

    with pdfplumber.open(BytesIO(datos)) as pdf:
        pagina, otras = None, 0
        for pag in pdf.pages[:10]:
            palabras = pag.extract_words(extra_attrs=["fontname"], x_tolerance_ratio=0.15)
            dias = {}
            for w in palabras:
                d = next((d for d in DIAS if sin_acentos(d) == sin_acentos(w["text"]).strip(".:")), None)
                if d:
                    dias.setdefault(d, []).append(w)
            # El encabezado: los siete días en un mismo renglón
            fila = next((f for f in ([w0] + [w for d in DIAS[1:] for w in dias.get(d, []) if abs(w["top"] - w0["top"]) < 8]
                                     for w0 in dias.get("Lunes", [])) if len(f) == 7), None)
            if not fila:
                otras += bool(palabras) and pagina is not None
            elif pagina is None:
                pagina = (palabras, fila, sorted({tuple(c) for t in pag.find_tables() for c in t.cells}))
            else:
                otras += 1
    if pagina is None:
        return None
    palabras, encabezado, cuadros = pagina

    def medio(w):
        return (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2

    def dentro(w, c):
        x, y = medio(w)
        return c[0] <= x <= c[2] and c[1] <= y <= c[3]

    columnas = {}
    for d, w in zip(DIAS, encabezado):
        c = min((c for c in cuadros if dentro(w, c)), key=lambda c: (c[2] - c[0]) * (c[3] - c[1]), default=None)
        if c is None:
            return None
        columnas[d] = c
    izquierda, fin_cabecera = columnas["Lunes"][0], columnas["Lunes"][3]
    if len({columnas[d] for d in DIAS}) < 7:
        return None

    dudas, etiquetas = [], []
    for c in cuadros:
        if c[2] <= izquierda + 2 and c[1] >= fin_cabecera - 2:
            texto = " ".join(w["text"] for linea in _renglones([w for w in palabras if dentro(w, c)]) for w in linea)
            if texto:
                etiquetas.append((c, texto, _comida_de_etiqueta(texto)))
    if sum(1 for e in etiquetas if e[2]) < 2:
        return None
    etiquetas.sort(key=lambda e: e[0][1])
    alto_comida = next((e[0][1] for e in etiquetas if e[2] == "Comida"), None)

    usadas, textos = set(), {}
    for c, texto, comida in etiquetas:
        usadas |= {i for i, w in enumerate(palabras) if dentro(w, c)}
        del_renglon = [(i, w) for i, w in enumerate(palabras) if c[1] <= medio(w)[1] <= c[3] and medio(w)[0] > izquierda]
        if comida is None:
            if del_renglon:
                dudas.append(f"No reconocí el renglón «{texto}», así que no lo pasé.")
                usadas |= {i for i, _ in del_renglon}
            continue
        if comida in ("Agua", "Indicaciones"):
            usadas |= {i for i, _ in del_renglon}
            junto = _texto_cuadro([w for _, w in del_renglon])
            if junto:
                textos.setdefault((comida, "Todos"), []).append(junto)
            continue
        if comida == "Colación":
            comida = "Colación 1" if alto_comida is None or c[1] < alto_comida else "Colación 2"
            if alto_comida is None and ("Colación 1", "Lunes") in textos:
                comida = "Colación 2"
        if any(k[0] == comida for k in textos):
            dudas.append(f"Hay más de un renglón de {comida}: los junté. Revísalo.")
        for q in sorted((q for q in cuadros if q[0] >= izquierda - 2 and q[1] >= c[1] - 2 and q[3] <= c[3] + 2),
                        key=lambda q: (q[1], q[0])):
            suyas = [(i, w) for i, w in del_renglon if i not in usadas and dentro(w, q)]
            if not suyas:
                continue
            if any(w["x0"] < q[0] - 3 or w["x1"] > q[2] + 3 for _, w in suyas):
                dudas.append(f"Un texto de {comida} se sale de su cuadro. Revísalo.")
            usadas |= {i for i, _ in suyas}
            t = _texto_cuadro([w for _, w in suyas])
            for d in DIAS:
                centro = (columnas[d][0] + columnas[d][2]) / 2
                if q[0] <= centro <= q[2]:
                    textos.setdefault((comida, d), []).append(t)

    def junta(pedazos: list) -> str:
        """El título va pegado a su platillo; lo demás, separado como en los cuadros de Canva."""
        salida = pedazos[0]
        for previo, t in zip(pedazos, pedazos[1:]):
            salida += ("\n" if es_titulo(previo) else "\n\n") + t
        return salida

    filas, kcal = [], None
    todo = " ".join(w["text"] for linea in _renglones(palabras) for w in linea)
    v = re.search(r"kcal[^\d]{0,20}(\d[\d,]{2,5})", todo, re.I)
    if v:
        kcal = int(v.group(1).replace(",", ""))
    for comida in [*ORDEN_COMIDAS, "Agua"]:
        por_dia = {d: junta(t) for (x, d), t in textos.items() if x == comida}
        if not por_dia:
            continue
        faltan = [d.lower() for d in DIAS if d not in por_dia] if "Todos" not in por_dia else []
        if faltan:
            dudas.append(f"{comida}: no encontré nada para {', '.join(faltan)}.")
        if len(por_dia) == 7 and len(set(por_dia.values())) == 1:
            por_dia = {"Todos": por_dia["Lunes"]}
        for d in ["Todos", *DIAS]:
            if d in por_dia:
                filas.append({"dia": d, "comida": comida, "titulo": "", "platillo": por_dia[d], "notas": "",
                              "gusto": "", "kcal_dia": kcal or ""})
    sueltas = [w["text"] for i, w in enumerate(palabras) if i not in usadas and medio(w)[1] > fin_cabecera]
    if sueltas:
        dudas.append("Esto no supe dónde ponerlo: «" + " ".join(sueltas)[:200] + "».")
    if otras:
        dudas.append("El PDF tiene más páginas. Solo leí la primera tabla.")
    if not kcal:
        dudas.append("No encontré las kcal diarias.")
    if not any(f["comida"] not in ("Agua", "Indicaciones") for f in filas):
        return None
    arriba = [linea for linea in _renglones([w for w in palabras if medio(w)[1] < fin_cabecera])]
    cabecera = "  ".join(" ".join(w["text"] for w in linea) for linea in arriba)
    nombre = re.search(r"Paciente:\s*(.+?)(?=\s+(?:Edad|Peso|Altura|Kcal)\b|\s{2}|$)", cabecera, re.I)
    fecha = re.search(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(20\d\d)\b", cabecera, re.I)
    return {"filas": filas, "kcal": kcal, "dudas": dudas, "paciente": nombre.group(1).strip() if nombre else "",
            "fecha": " ".join(fecha.groups()).lower() if fecha else ""}


def normalizar_nombre(texto) -> str:
    return re.sub(r"[^a-z0-9]+", " ", sin_acentos(texto)).strip()


def pdf_de(pid: str, nombre: str):
    """El más reciente entre el que subieron en la app y los de Drive cuyo nombre empiece con el código
    (P001 ...) o con el nombre completo de la paciente seguido de la fecha (ALMA EDITH AGUIRRE. 10 octubre...)."""
    try:
        archivos = listar_pdfs()
    except Exception:
        archivos = []
    n_nombre, n_id = normalizar_nombre(nombre), pid.lower()
    try:
        propios = [{"id": "app:" + a["clave"], "name": a["nombre"], "modifiedTime": a["subido"]}
                   for a in listar_subidos() if a["id_paciente"] == pid]
    except Exception:
        propios = []
    for a in archivos:
        n = normalizar_nombre(a["name"].removesuffix(".pdf"))
        por_id = n.split(" ")[0] == n_id
        resto = n[len(n_nombre):].strip()
        por_nombre = bool(n_nombre) and n.startswith(n_nombre) and (resto == "" or resto[0].isdigit())
        if por_id or por_nombre:
            propios.append(a)
    return max(propios, key=lambda a: a["modifiedTime"]) if propios else None


@st.cache_data(ttl=3600, max_entries=40, show_spinner="Cargando PDF…")
def descargar_pdf(file_id: str, modificado: str) -> bytes:
    if file_id.startswith("app:"):
        return bd.leer_archivo(file_id.removeprefix("app:"))
    r = drive().get(
        f"https://www.googleapis.com/drive/v3/files/{file_id}",
        params={"alt": "media", "supportsAllDrives": True},
    )
    r.raise_for_status()
    return r.content


@st.cache_data(show_spinner=False, max_entries=20)
def pdf_a_imagenes(datos: bytes) -> list[bytes]:
    import pymupdf

    doc = pymupdf.open(stream=datos, filetype="pdf")
    return [pagina.get_pixmap(dpi=150).tobytes("png") for pagina in doc]


def mostrar_pdf(archivo: dict, clave: str):
    try:
        datos = descargar_pdf(archivo["id"], archivo["modifiedTime"])
    except Exception:
        bd.olvidar("archivos")
        bd.olvidar("pdfs")
        st.error("No se pudo abrir el archivo. Inténtalo otra vez en un momento.")
        return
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
table.menu th{background:#1F6B3E;color:#fff;font-weight:400;padding:9px 6px;letter-spacing:.5px}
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
.card-menu.indic{background:#FFF7DC}
table.menu td.comida,table.menu th:first-child{position:sticky;left:0;z-index:1}
@media (max-width:640px){table.menu td.junta,table.menu td.junta .m-tit{text-align:left}}
</style>"""


def menu_limpio(df: pd.DataFrame) -> pd.DataFrame:
    df = df.reindex(columns=COLUMNAS_MENU).astype(object)
    df = df.where(df.notna(), "").astype(str)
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
.g-head { background:#1F6B3E; color:#fff; border-radius:10px; text-align:center; padding:8px 4px;
  font-weight:600; font-size:.78rem; letter-spacing:.6px; }
.g-comida { background:#E5EFE2; color:#36594A; border-radius:10px; text-align:center; padding:10px 4px;
  font-weight:600; font-size:.8rem; letter-spacing:.5px; margin-bottom:6px; }
@media (min-width: 900px) { [data-testid="stTextArea"] textarea { font-size:13px !important; line-height:1.4 !important; padding:8px !important; } }
[data-testid="stTextArea"] textarea,
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stTextArea"] [data-baseweb="base-input"] {
  background-color:#FFFFFF !important; color:#1D3327 !important;
  -webkit-text-fill-color:#1D3327 !important;
}
[data-testid="stTextArea"] textarea { border-radius:12px !important; }
[data-testid="stTextArea"] textarea::placeholder {
  color:#B8AE9C !important; -webkit-text-fill-color:#B8AE9C !important; opacity:1 !important;
}
</style>"""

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


VERDE_GUSTO, ROJO_GUSTO = "🟢 Le gustó", "🔴 No le gustó"
COLOR_GUSTO = {"SI": ("#D3F0D6", "#2E8B47"), "NO": ("#FBD5D1", "#C93A2E")}  # fondo, orilla


def gusto_de(items: pd.DataFrame) -> str:
    """SI, NO o vacío: cómo está marcado ese cuadro."""
    marcas = [g for g in items.get("gusto", pd.Series(dtype=str)).astype(str).str.upper() if g in COLOR_GUSTO]
    return marcas[0] if marcas else ""


def marcar_gusto(fila: int, valor: str):
    """Se guarda al momento, por detrás."""
    bd.actualizar_celdas("Menus", fila, {"gusto": valor}, espera=False, quien="panel")


def cuadro_marcable(items: pd.DataFrame, guardado: str, texto: str, clave: str, marcar, css: list) -> str:
    """Pinta el cuadro y, si se están marcando gustos, pone su botón. Regresa la marca que se queda con el platillo."""
    if not texto.strip():
        return ""
    igual = texto.strip() == guardado.strip()  # si cambió el platillo, la marca ya no le toca
    gusto = gusto_de(items) if igual else ""
    if gusto:
        fondo, orilla = COLOR_GUSTO[gusto]
        c = ".stApp .st-key-" + re.sub(r"[^a-zA-Z0-9_-]", "-", clave)
        css.append(f"{c} textarea,{c} div:has(> textarea){{background-color:{fondo} !important;}}"
                f"{c} textarea{{box-shadow:inset 0 0 0 2px {orilla} !important;}}")
    if marcar:
        nuevo = "SI" if marcar == VERDE_GUSTO else "NO"
        quitar = gusto == nuevo
        st.button("Quitar" if quitar else marcar.split()[0], key=f"g_{clave}", width="stretch", disabled=not igual,
                  help=None if igual else "Guarda el menú para poder marcar este platillo",
                  on_click=marcar_gusto, args=(int(items.index[0]) if len(items) else 0, "" if quitar else nuevo))
    return gusto


# Pinta el cuadro en el momento del clic, sin esperar al servidor. Cuando éste responde, se queda el color de verdad.
JS_MARCAR = """<script>
const P = window.parent, D = P.document, COLOR = %s;
if (P.__marcar) D.removeEventListener("click", P.__marcar, true);
P.__marcar = e => {
  const caja = e.target.closest && e.target.closest('[class*="st-key-g_"]'), boton = caja && caja.querySelector("button");
  if (!boton || boton.disabled) return;
  const clase = [...caja.classList].find(c => c.startsWith("st-key-g_"));
  const cuadro = D.querySelector("." + CSS.escape(clase.replace("st-key-g_", "st-key-")) + " textarea");
  if (!cuadro) return;
  const antes = boton.innerText, [fondo, orilla] = antes.includes("🟢") ? COLOR.SI : antes.includes("🔴") ? COLOR.NO : ["#FFFFFF", "transparent"];
  const partes = [cuadro, cuadro.parentElement];
  partes.forEach(x => x.style.setProperty("background-color", fondo, "important"));
  cuadro.style.setProperty("box-shadow", "inset 0 0 0 2px " + orilla, "important");
  const soltar = () => {
    ojo.disconnect(); clearTimeout(reloj);
    partes.forEach(x => x.style.removeProperty("background-color")); cuadro.style.removeProperty("box-shadow");
  };
  const ojo = new P.MutationObserver(() => { if (!boton.isConnected || boton.innerText !== antes) P.setTimeout(soltar, 150); });
  ojo.observe(caja, {subtree: true, childList: true, characterData: true});
  const reloj = P.setTimeout(soltar, 8000);
};
D.addEventListener("click", P.__marcar, true);
window.addEventListener("pagehide", () => D.removeEventListener("click", P.__marcar, true));
</script>""" % json.dumps(COLOR_GUSTO)


def capturar_semana(actual: pd.DataFrame, tiempos: list[str], k: str, marcar=None) -> list[dict]:
    """Dibuja la semana como en Canva y devuelve las filas a guardar."""
    st.html(CSS_CUADRICULA)
    css = []  # colores de los platillos marcados
    anchos = [1.1] + [1] * 7
    filas = []

    cab = st.columns(anchos, gap="small")
    cab[0].html('<div class="g-head">COMIDA</div>')
    for col, d in zip(cab[1:], DIAS):
        col.html(f'<div class="g-head">{d.upper()}</div>')

    for comida in tiempos:
        de_c = actual[actual["comida"] == comida]
        por_dia = dict(tuple(de_c.groupby("dia")))
        solo_todos = set(por_dia) == {"Todos"}
        clave_igual = f"igual_{k}_{comida}"
        igual = st.session_state.get(clave_igual, solo_todos)

        cols = st.columns([1.1, 7] if igual else anchos, gap="small")
        with cols[0]:
            st.html(f'<div class="g-comida">{comida.upper()}</div>')
            _inicial(clave_igual, solo_todos)
            st.toggle("Igual diario", key=clave_igual)

        if igual:
            inicial = texto_de(de_c[de_c["dia"] == "Todos"]) or texto_de(items_de(de_c, "Lunes", comida))
            _inicial(f"todos_{k}_{comida}", inicial)
            t = cols[1].text_area(
                comida, label_visibility="collapsed", height=110, key=f"todos_{k}_{comida}",
            )
            with cols[1]:
                de_todos = de_c[de_c["dia"] == "Todos"]
                gusto = cuadro_marcable(de_todos, texto_de(de_todos), t, f"todos_{k}_{comida}", marcar, css)
            if t.strip():
                filas.append({"dia": "Todos", "comida": comida, "titulo": "", "platillo": t.strip(),
                              "notas": "", "gusto": gusto})
        else:
            for col, d in zip(cols[1:], DIAS):
                guardados = por_dia.get(d, por_dia.get("Todos", de_c.iloc[0:0]))
                guardado = texto_de(guardados)
                _inicial(f"c_{k}_{comida}_{d}", guardado)
                t = col.text_area(
                    f"{comida} {d}", label_visibility="collapsed", height=170,
                    key=f"c_{k}_{comida}_{d}",
                )
                with col:
                    gusto = cuadro_marcable(guardados, guardado, t, f"c_{k}_{comida}_{d}", marcar, css)
                if t.strip():
                    filas.append({"dia": d, "comida": comida, "titulo": "", "platillo": t.strip(),
                                  "notas": "", "gusto": gusto})
        st.write("")

    # Indicaciones (agua, etc.)
    cols = st.columns([1.1, 7], gap="small")
    # Los colores van junto con un texto que siempre está: un st.html con puro <style> se queda pegado al quitar la marca
    cols[0].html(f"<style>{''.join(css)}</style>" + '<div class="g-comida">INDICACIONES</div>')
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
        f"Nutrióloga {MARCA_NOMBRE}, Céd. Prof. {CEDULA}",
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



@por_version("Menus")
def menus_de(pid: str):
    """Todos los menús de la paciente: ({fecha: df}, fecha_vigente)."""
    m = de_paciente("Menus", pid)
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


ML_VASO = 250  # para convertir lo que ya estaba registrado en vasos


def meta_agua_menu(m: pd.DataFrame):
    """Meta en ml según el cuadro 'Consumo de agua' (ej. '2.8 litros (11 vasos aprox.)' -> 2800)."""
    if m is None or m.empty:
        return None
    m = menu_limpio(m)
    texto = sin_acentos(texto_de(m[m["comida"] == "Agua"]))
    for patron, factor in ((r"(\d+(?:[.,]\d+)?)\s*(?:litros?|lts?|l)\b", 1000), (r"(\d{3,5})\s*ml\b", 1),
                           (r"(\d+)\s*vasos?", ML_VASO)):
        v = re.search(patron, texto)
        if v:
            ml = round(float(v.group(1).replace(",", ".")) * factor)
            if 250 <= ml <= 8000:
                return ml
    return None


def comidas_del_dia(m: pd.DataFrame, dia: str) -> list[str]:
    hay = set(zip(m["comida"], m["dia"]))
    return [c for c in ORDEN_COMIDAS[:-1] if (c, dia) in hay or (c, "Todos") in hay]


# ---------------------------------------------------------------- Lista del súper
# (sección, nombre en la lista, cómo puede venir escrito en el menú, sin acentos). Para agregar un
# ingrediente, copia un renglón. Si dos coinciden, gana el más largo ("queso panela", no "queso").
INGREDIENTES = [
    ("Carnes y pescado", "Pechuga de pollo", r"pechugas?(?: grandes?)?(?: de pollo)?(?! de pav)|pollo"),
    ("Carnes y pescado", "Pechuga de pavo", r"pechugas? de pavo"),
    ("Carnes y pescado", "Carne molida", r"(?:carne )?molida(?: de res)?"),
    ("Carnes y pescado", "Arrachera", r"(?:carne )?(?:de )?arrachera(?: de res)?"),
    ("Carnes y pescado", "Bistec", r"bistec(?:es)?(?: de res)?"),
    ("Carnes y pescado", "Carne asada", r"carne asada"),
    ("Carnes y pescado", "Carne de cerdo", r"(?:carne|lomo|chuletas?) de (?:cerdo|puerco)|chuletas?"),
    ("Carnes y pescado", "Carne de res", r"(?:carne|falda|filete) de res|carne|\bres\b"),
    ("Carnes y pescado", "Barbacoa", r"barbacoa"),
    ("Carnes y pescado", "Atún", r"atun(?:es)?"),
    ("Carnes y pescado", "Salmón", r"salmon"),
    ("Carnes y pescado", "Camarón", r"camaron(?:es)?"),
    ("Carnes y pescado", "Pescado", r"(?:filetes? de )?(?:pescado|tilapia)"),
    ("Huevo, lácteos y embutidos", "Claras de huevo", r"claras?(?: de huevo)?"),
    ("Huevo, lácteos y embutidos", "Huevo", r"huevos?"),
    ("Huevo, lácteos y embutidos", "Jamón de pavo", r"jamon(?: de (?:pechuga de )?pavo)?"),
    ("Huevo, lácteos y embutidos", "Salchicha de pavo", r"salchichas?(?: de pavo)?"),
    ("Huevo, lácteos y embutidos", "Queso panela", r"(?:queso )?panela"),
    ("Huevo, lácteos y embutidos", "Queso cottage", r"(?:queso )?cottage"),
    ("Huevo, lácteos y embutidos", "Queso Oaxaca", r"(?:queso )?oaxaca"),
    ("Huevo, lácteos y embutidos", "Queso crema", r"queso crema"),
    ("Huevo, lácteos y embutidos", "Queso", r"quesos?"),
    ("Huevo, lácteos y embutidos", "Yogurt griego", r"yogh?urt? griego"),
    ("Huevo, lácteos y embutidos", "Yogurt", r"yogh?urt?"),
    ("Huevo, lácteos y embutidos", "Leche de almendras", r"leche de almendras?"),
    ("Huevo, lácteos y embutidos", "Leche", r"leche(?: (?:light|deslactosada|descremada))*"),
    ("Huevo, lácteos y embutidos", "Crema", r"\bcrema\b(?! de)"),
    ("Tortillas, pan y cereales", "Tortillas de maíz", r"tortillas? de maiz"),
    ("Tortillas, pan y cereales", "Tortillas de harina", r"tortillas? de harina(?: integral)?"),
    ("Tortillas, pan y cereales", "Tortillas de nopal", r"tortillas? de nopal"),
    ("Tortillas, pan y cereales", "Tortillas", r"tortillas?"),
    ("Tortillas, pan y cereales", "Tostadas horneadas", r"tostadas?(?: horneadas?)?(?: de maiz)?"),
    ("Tortillas, pan y cereales", "Bolillo", r"bolillos?"),
    ("Tortillas, pan y cereales", "Pan integral", r"pan(?: de caja)?(?: integral| tostado)*"),
    ("Tortillas, pan y cereales", "Avena", r"avena"),
    ("Tortillas, pan y cereales", "Granola", r"granola"),
    ("Tortillas, pan y cereales", "Cereal", r"cereal(?:es)?"),
    ("Tortillas, pan y cereales", "Galletas de arroz", r"galletas? de arroz|tortitas? de arroz"),
    ("Tortillas, pan y cereales", "Galletas marías", r"galletas? marias?"),
    ("Tortillas, pan y cereales", "Galletas saladas", r"galletas?(?: saladas?)?"),
    ("Tortillas, pan y cereales", "Arroz", r"arroz(?: integral)?"),
    ("Tortillas, pan y cereales", "Pasta", r"pasta|espagueti|spaghetti"),
    ("Tortillas, pan y cereales", "Quinoa", r"quinoa|quinua"),
    ("Frutas y verduras", "Pico de gallo (tomate, cebolla, chile y cilantro)", r"pico de gallo"),
    ("Frutas y verduras", "Tomate", r"(?:salsa|pure) de tomate(?: natural)?|(?:ji)?tomates?(?: cherry)?"),
    ("Frutas y verduras", "Cebolla", r"cebollas?(?: morada)?"),
    ("Frutas y verduras", "Papa", r"papas?"), ("Frutas y verduras", "Camote", r"camotes?"),
    ("Frutas y verduras", "Lechuga", r"lechugas?"), ("Frutas y verduras", "Espinaca", r"espinacas?"),
    ("Frutas y verduras", "Pepino", r"pepinos?"), ("Frutas y verduras", "Aguacate", r"aguacates?|guacamole"),
    ("Frutas y verduras", "Zanahoria", r"zanahorias?"), ("Frutas y verduras", "Calabacita", r"calabacitas?|calabaza"),
    ("Frutas y verduras", "Brócoli", r"brocoli"), ("Frutas y verduras", "Coliflor", r"coliflor"),
    ("Frutas y verduras", "Champiñones", r"champinon(?:es)?"), ("Frutas y verduras", "Nopales", r"nopal(?:es|itos)?"),
    ("Frutas y verduras", "Ejotes", r"ejotes?"), ("Frutas y verduras", "Elote", r"elotes?"),
    ("Frutas y verduras", "Pimiento", r"pimient(?:os?|on|ones)"), ("Frutas y verduras", "Chayote", r"chayotes?"),
    ("Frutas y verduras", "Repollo", r"repollo|\bcol\b"), ("Frutas y verduras", "Apio", r"apio"),
    ("Frutas y verduras", "Cilantro", r"cilantro"), ("Frutas y verduras", "Ajo", r"\bajos?\b"),
    ("Frutas y verduras", "Chile", r"chiles?|jalapenos?"), ("Frutas y verduras", "Betabel", r"betabel"),
    ("Frutas y verduras", "Jícama", r"jicamas?"), ("Frutas y verduras", "Limón", r"limon(?:es)?"),
    ("Frutas y verduras", "Manzana", r"manzanas?"), ("Frutas y verduras", "Uvas", r"uvas?"),
    ("Frutas y verduras", "Naranja", r"naranjas?"), ("Frutas y verduras", "Mandarina", r"mandarinas?"),
    ("Frutas y verduras", "Melón", r"melon(?:es)?"), ("Frutas y verduras", "Sandía", r"sandias?"),
    ("Frutas y verduras", "Papaya", r"papayas?"), ("Frutas y verduras", "Piña", r"\bpinas?\b"),
    ("Frutas y verduras", "Plátano", r"platanos?"), ("Frutas y verduras", "Fresas", r"fresas?"),
    ("Frutas y verduras", "Moras", r"moras? azul(?:es)?|arandanos?|blueberries|zarzamoras?|frambuesas?|moras?|berries"),
    ("Frutas y verduras", "Pera", r"\bperas?\b"), ("Frutas y verduras", "Durazno", r"duraznos?"),
    ("Frutas y verduras", "Mango", r"mangos?"), ("Frutas y verduras", "Kiwi", r"kiwis?"),
    ("Frutas y verduras", "Toronja", r"toronjas?"), ("Frutas y verduras", "Guayaba", r"guayabas?"),
    ("Frutas y verduras", "Verduras (las que prefieras)", r"(?:verduras?|vegetales)(?: mixt[oa]s)?|ensalada(?: verde| mixta)"),
    ("Frutas y verduras", "Fruta (la que prefieras)", r"frutas?(?: de temporada| picada)?"),
    ("Despensa", "Frijoles", r"frijol(?:es)?"), ("Despensa", "Lentejas", r"lentejas?"),
    ("Despensa", "Garbanzos", r"garbanzos?"), ("Despensa", "Almendras", r"almendras?"),
    ("Despensa", "Nuez", r"nue(?:z|ces)"), ("Despensa", "Crema de cacahuate", r"(?:crema|mantequilla) de (?:cacahuate|mani)"),
    ("Despensa", "Cacahuates", r"cacahuates?"), ("Despensa", "Pistaches", r"pistaches?"),
    ("Despensa", "Chía", r"\bchia\b"), ("Despensa", "Linaza", r"linaza"),
    ("Despensa", "Proteína en polvo", r"proteina(?: en polvo)?"), ("Despensa", "Aceite de oliva", r"aceite de oliva"),
    ("Despensa", "Aceite", r"aceite"), ("Despensa", "Mayonesa", r"mayonesa(?: light)?"),
    ("Despensa", "Mostaza", r"mostaza"), ("Despensa", "Miel", r"\bmiel\b"), ("Despensa", "Canela", r"canela"),
    ("Despensa", "Cocoa", r"cocoa|cacao"), ("Despensa", "Chocolate", r"chocolate(?: amargo)?"),
    ("Despensa", "Salsa", r"salsas?(?: verde| roja)?"), ("Despensa", "Café", r"\bcafe\b"),
    ("Despensa", "Palomitas", r"palomitas?"), ("Despensa", "Gelatina", r"gelatinas?(?: light)?"),
]
SECCIONES_SUPER = ["Frutas y verduras", "Carnes y pescado", "Huevo, lácteos y embutidos",
                   "Tortillas, pan y cereales", "Despensa", "Otros"]
_BUSCADORES = [(sec, nom, re.compile(rf"(?<![a-z])(?:{pat})(?![a-z])")) for sec, nom, pat in INGREDIENTES]
_NUM = r"(?:\d+\s+\d/\d|\d+/\d+|\d+(?:[.,]\d+)?|[½⅓⅔¼¾]|media|medio|una|un)"
_UNIDADES = {
    "g": r"grs?|gramos?|g", "kg": r"kgs?|kilos?", "ml": r"ml", "L": r"lts?|litros?|l",
    "taza": r"tazas?", "cucharadita": r"cucharaditas?|cdtas?|cdita", "cucharada": r"cucharadas?|cdas?",
    "rebanada": r"rebanadas?|rebs?", "lata": r"latas?", "scoop": r"scoops?", "sobre": r"sobres?",
    "puño": r"punos?", "mitad": r"mitades|mitad", "": r"piezas?|pzas?|pz|filetes?",
}
_CANTIDAD = re.compile(
    rf"^\W*(?:{_NUM}\s*-\s*)?(?P<n>{_NUM})\s*(?:(?P<u>{'|'.join(_UNIDADES.values())})\b\.?)?\s*(?:de\s+)?")
_FRACCION = {"½": .5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": .25, "¾": .75, "media": .5, "medio": .5, "una": 1, "un": 1}
# Pedazos que no son un ingrediente, sino una indicación
_INDICACION = re.compile(r"\b(?:libre|elige|ejemplo|etc|permitido|anteriores|preparacion|opcion|opcional|maximo|cantidades|gusto)\b")
_PREPARACION = re.compile(
    r"\b(?:a la (?:plancha|parrilla|mexicana)|al (?:vapor|horno|carbon)|(?:asad|cocid|hervid|guisad|salteado?|saltead|picad|"
    r"rallad|desmenuzad|marinad|hornead|tostad|frit|median|grande|chic|natural|fresc)[a-z]*|sin [a-z]+|en [a-z]+|con)\b.*$")


def _a_cantidad(texto: str) -> float:
    if texto in _FRACCION:
        return _FRACCION[texto]
    total = 0.0
    for parte in texto.replace(",", ".").split():
        a, _, b = parte.partition("/")
        total += float(a) / float(b) if b and float(b) else float(a)
    return total


def _cantidad_texto(unidad: str, n: float) -> str:
    if unidad == "g":
        return f"{n / 1000:.2f}".rstrip("0").rstrip(".") + " kg" if n >= 1000 else f"{n:.0f} g"
    if unidad in ("kg", "L", "ml"):
        return f"{n:.2f}".rstrip("0").rstrip(".") + f" {unidad}"
    if unidad == "mitad":  # 7 mitades de nuez al día…
        return f"{math.ceil(n - .01)} mitades"
    if unidad in ("", "rebanada", "lata", "sobre", "scoop"):
        n = math.ceil(n - .01)  # no se compra medio aguacate
    if abs(n - .5) < .01:
        return f"½ {unidad}"
    numero_txt = f"{n:.1f}".rstrip("0").rstrip(".")
    nombre = unidad or "pieza"
    return f"{numero_txt} {nombre}{'' if numero_txt == '1' else 's'}"


def lista_super(m: pd.DataFrame) -> tuple[dict, bool]:
    """
    ({sección: [{nombre, detalle}]}, si el plan tiene comidas libres) para una semana.
    Junta los ingredientes repetidos y suma sus cantidades. Lo separado con " / " son opciones: no se suma.
    """
    m = menu_limpio(m)
    todo, libres = {}, False
    for dia in DIAS:
        for comida in ORDEN_COMIDAS[:-1]:
            for _, f in items_de(m, dia, comida).iterrows():
                for linea in "\n".join([f["platillo"], f["notas"]]).splitlines():
                    linea = linea.strip()
                    con_espacio = re.sub(r"(\d)([½⅓⅔¼¾])", r"\1 \2", linea)  # "1½" -> "1 ½"
                    plano = re.sub(r"[*•]|\baprox\w*\.?", " ", sin_acentos(con_espacio).replace("⁄", "/"))
                    if re.search(r"\b(?:libre|elige)\b", plano):
                        libres = True
                    if not linea or es_titulo(linea):
                        continue
                    opciones = bool(re.search(r"\s/\s", plano))
                    if opciones:  # "1 porción de fruta: 1 manzana / 1 piña": el encabezado no es algo que comprar
                        plano = re.sub(r"^[^:/+]{3,40}:\s", "", plano)
                    if re.search(r"\blibre\b", plano):  # "guiso libre (huevo, pollo…)": son ejemplos
                        plano = re.sub(r"\([^)]*\)?", " ", plano)
                    # "yogur + 1 manzana / 6 fresas": el yogur va siempre; lo que se elige es la fruta
                    seguro, mas, _ = re.split(r"\s/\s", plano)[0].rpartition(" + ") if opciones else (plano, "", "")
                    resto_linea = plano[len(seguro) + len(mas):] if opciones else ""
                    trozos = [(t, opcion) for texto, opcion in ((seguro, False), (resto_linea, True))
                              for t in re.split(r"\s\+\s|\s/\s|[;,()]|\.\s", texto)]
                    for parte, opcion in trozos:
                        parte = parte.strip(" .:-")
                        if len(parte) < 3 or _INDICACION.search(parte):
                            continue
                        q = _CANTIDAD.match(parte)
                        resto = parte[q.end():] if q else parte
                        hallados = []
                        posibles = [(h.start(), h.end(), sec, nom) for sec, nom, patron in _BUSCADORES
                                    for h in patron.finditer(resto)]
                        ocupado = set()  # si dos coinciden en el mismo lugar, gana el más largo
                        for a, b, sec, nom in sorted(posibles, key=lambda x: x[0] - x[1]):
                            if ocupado.isdisjoint(range(a, b)):
                                ocupado.update(range(a, b))
                                hallados.append((a, sec, nom))
                        if not hallados:
                            nombre = _PREPARACION.sub("", resto).strip(" .:-")
                            if 3 <= len(nombre) and len(nombre.split()) <= 4 and re.search("[a-z]", nombre):
                                hallados = [(0, "Otros", nombre[0].upper() + nombre[1:])]
                        for k, (_, sec, nom) in enumerate(sorted(hallados)):
                            item = todo.setdefault(nom, {"seccion": sec, "dias": set(), "elegir": set(), "sumas": {}})
                            item["elegir" if opcion else "dias"].add(dia)
                            if opcion:
                                continue
                            if q and k == 0:  # la cantidad es del primer ingrediente del pedazo
                                u = next((x for x, p in _UNIDADES.items() if re.fullmatch(p, q["u"] or "")), "")
                                item["sumas"][u] = item["sumas"].get(u, 0) + _a_cantidad(q["n"])
    listas = {}
    for nom, it in todo.items():
        fijo, extra = bool(it["dias"]), len(it["elegir"] - it["dias"])
        if fijo:
            dias = "todos los días" if len(it["dias"]) == 7 else plural(len(it["dias"]), "día", "días")
            detalle = " + ".join(_cantidad_texto(u, n) for u, n in it["sumas"].items())
            detalle = (f"{detalle} · " if detalle else "") + dias
            if extra:  # también es una opción en otras colaciones
                detalle += f", y a elegir {plural(extra, 'día', 'días')} más"
        else:
            detalle = "a elegir en tus colaciones o comidas"
        listas.setdefault(it["seccion"], []).append({"nombre": nom, "detalle": detalle, "fijo": fijo})
    return ({sec: sorted(listas[sec], key=lambda x: (not x["fijo"], sin_acentos(x["nombre"])))
             for sec in SECCIONES_SUPER if sec in listas}, libres)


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


def imagen_svg(dibujo: str, caja: int, tam: int, texto: str = "", alto: int = 0) -> str:
    """Streamlit limpia los <svg> sueltos; como imagen sí se ven."""
    import base64

    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {caja} {alto or caja}">{dibujo}</svg>'
    datos = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{datos}" width="{tam}" height="{tam}" alt="{html.escape(texto)}">'


def fruta(comida: str, tam: int = 58) -> str:
    return imagen_svg(FRUTAS.get(comida, FRUTAS["Comida"]), 62, tam)


def plato_html(comidas: list, hechas: set, kcal_dia=None) -> str:
    """El plato que se va llenando: un gajo por cada comida del día."""
    n, r = len(comidas), 66
    vuelta = 2 * math.pi * r
    hueco = 6 if n > 1 else 0
    dibujo = (f'<circle cx="84" cy="84" r="82" fill="#E9F3E4"/>'
              f'<circle cx="84" cy="84" r="{r}" fill="none" stroke="#FFFFFF" stroke-width="20"/>')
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
    """Meta de la ficha, en ml. Las fichas anteriores la tienen en vasos (números chicos)."""
    v = numero(p.get("meta_agua", ""))
    if not v:
        return 2000
    return int(v * ML_VASO) if v <= 30 else int(v)


def en_ml(agua: pd.DataFrame) -> pd.Series:
    """Los ml de cada renglón; los días anotados en vasos se convierten."""
    vasos = pd.to_numeric(agua["vasos"], errors="coerce") if "vasos" in agua else pd.Series(0.0, index=agua.index)
    ml = pd.to_numeric(agua["ml"], errors="coerce") if "ml" in agua else pd.Series(float("nan"), index=agua.index)
    return ml.astype(float).fillna(vasos.astype(float) * ML_VASO).fillna(0)


def agua_de(pid: str, fecha: str) -> int:
    agua = de_paciente("Agua", pid)
    agua = agua[agua["fecha"].apply(fecha_iso) == fecha] if not agua.empty else agua
    return int(en_ml(agua).max()) if not agua.empty else 0


def guardar_agua(pid: str, fecha: str, ml: int):
    """Actualiza los ml del día; si es lo primero del día, agrega el renglón. Se ve al instante."""
    ml = max(int(ml), 0)
    agua = de_paciente("Agua", pid)
    filas = agua.index[agua["fecha"].apply(fecha_iso) == fecha] if not agua.empty else []
    if len(filas):
        actualizar_celda("Agua", int(filas[0]), "ml", ml, espera=False, quien=pid)
    elif ml > 0:
        agregar_filas("Agua", [{"id_paciente": pid, "fecha": fecha, "ml": ml}], espera=False, quien=pid)


def ml_texto(ml: int) -> str:
    """750 -> '750 ml', 1500 -> '1.5 L'."""
    return f"{ml} ml" if ml < 1000 else f"{ml / 1000:.2f}".rstrip("0").rstrip(".") + " L"


@por_version("Menus")
def comidas_por_dia(pid: str, fecha_menu) -> dict:
    """{día: cuántas comidas tiene} de ese menú."""
    por_fecha, _ = menus_de(pid)
    m = menu_limpio(por_fecha[fecha_menu])
    return {d: len(comidas_del_dia(m, d)) for d in DIAS}


@por_version("Registro", "Menus")
def dias_cumplidos(pid: str) -> set:
    """Días (AAAA-MM-DD) en que la paciente marcó al menos el 80% de sus comidas."""
    r = de_paciente("Registro", pid)
    por_fecha, _ = menus_de(pid)
    if r.empty or not por_fecha:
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
            limpios[mf] = comidas_por_dia(pid, mf)
        esperadas = limpios[mf][DIAS[d.weekday()]]
        if esperadas and grupo["comida"].nunique() >= max(1, math.ceil(esperadas * 0.8)):
            ok.add(f)
    return ok


@por_version("Registro", "Menus", "Respuestas", "Pacientes")
def dias_pendientes(pid: str) -> list:
    """Días recientes sin completar y sin respuesta: [(fecha, comidas del plan, comidas ya marcadas)], del más nuevo al más viejo."""
    por_fecha, _ = menus_de(pid)
    if not por_fecha:
        return []
    hoy, listos = ahora_mx().date(), dias_cumplidos(pid)
    resp = de_paciente("Respuestas", pid)
    contestados = set(resp["fecha"].apply(fecha_iso)) if not resp.empty else set()
    ficha = de_paciente("Pacientes", pid)
    alta = fecha_iso(ficha["fecha_alta"].iloc[0]) if not ficha.empty and "fecha_alta" in ficha else ""
    salida = []
    for n in range(1, rec.DIAS_AL_DIA + 1):
        d = hoy - timedelta(days=n)
        f = str(d)
        vigentes = [x for x in por_fecha if x <= pd.Timestamp(d)]
        if f in listos or f in contestados or not vigentes or (alta and f < alta):
            continue
        comidas = comidas_del_dia(menu_limpio(por_fecha[max(vigentes)]), DIAS[d.weekday()])
        if comidas:
            salida.append((d, comidas, [c for c in comidas if c in comidas_hechas(pid, f)]))
    return salida


@por_version("Registro", "Menus", "Respuestas", "Pacientes")
def constancia(pid: str) -> dict:
    """Todo lo que se necesita para la racha, el nivel, el reto y las tarjetas."""
    hoy = ahora_mx().date()
    dias = {pd.Timestamp(f).date() for f in dias_cumplidos(pid) if f}
    dias = {d for d in dias if d <= hoy}
    pendientes = {d for d, _, _ in dias_pendientes(pid)}  # aún puede contestar: no rompen la racha
    sin_menu = set(pendientes)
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
    return {"dias": sorted(dias), "libres": sin_menu - pendientes, "total": len(dias), "mes": rec.del_mes(dias, hoy),
            **rec.calcular_racha(dias, sin_menu, hoy)}


@por_version("Agua")
def dias_con_agua(pid: str, meta: int) -> int:
    a = de_paciente("Agua", pid)
    if a.empty:
        return 0
    # Con 5% de margen, por los días que se anotaron en vasos (no todos los vasos son de 250 ml)
    return int(a.loc[en_ml(a) >= meta * 0.95, "fecha"].apply(fecha_iso).nunique())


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
def _para_pdf(t: str) -> str:
    """La letra del PDF no trae estas fracciones ni emojis."""
    for a, b in {"⅓": "1/3", "½": "1/2", "¼": "1/4", "¾": "3/4", "⅔": "2/3", "−": "-", "≥": ">=", "≤": "<="}.items():
        t = t.replace(a, b)
    return html.escape(t.encode("cp1252", "ignore").decode("cp1252"))


def _cabecera_pdf(derecha: str, ancho_total: float):
    """Franja verde de arriba: hoja, nombre de la nutrióloga, cédula y, a la derecha, de qué es el documento."""
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Image as ImagenPDF
    from reportlab.platypus import Paragraph, Table, TableStyle

    responsable = str(st.secrets.get("nombre_nutriologa", "")).strip() or MARCA_NOMBRE
    e = ParagraphStyle("e", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.white)
    tabla = Table(
        [[ImagenPDF(HOJA_BLANCA, width=22, height=22) if HOJA_BLANCA else "",
          Paragraph(f"NUTRIÓLOGA {_para_pdf(responsable.upper())}<br/><font size=9>CÉD. PROF. {CEDULA}</font>", e),
          Paragraph(_para_pdf(derecha), ParagraphStyle("f", parent=e, fontSize=10, alignment=2))]],
        colWidths=[34, ancho_total * 0.65 - 34, ancho_total * 0.35],
    )
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2F4A34")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return tabla


def menu_pdf(m: pd.DataFrame, paciente: dict, fecha_menu, peso=None, con_gustos=False) -> bytes:
    from io import BytesIO

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    limpio = _para_pdf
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
        gustos = [gusto_de(items_de(m, d, comida)) if con_gustos else "" for d in DIAS]
        fila = [Paragraph(limpio(comida.upper()), e_com)]
        i = 0
        while i < 7:
            j = i
            while j + 1 < 7 and (textos[j + 1], gustos[j + 1]) == (textos[i], gustos[i]):
                j += 1
            fila.append(celda(textos[i], centrado=j > i))
            fila += [""] * (j - i)
            if j > i:
                estilos.append(("SPAN", (i + 1, r), (j + 1, r)))
            if gustos[i]:
                estilos.append(("BACKGROUND", (i + 1, r), (j + 1, r), colors.HexColor(COLOR_GUSTO[gustos[i]][0])))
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
    cabecera = _cabecera_pdf(f"Menú: {fecha_txt}", ancho_total)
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


def _grafica_pdf(titulo: str, unidad: str, serie: list, meta, ancho: float, alto: float = 118):
    """Línea con sus valores. serie: [(fecha, valor)] ya en orden."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
    from reportlab.lib import colors

    verde, gris, linea = (colors.HexColor(c) for c in ("#2E6B45", "#6B7A70", "#DDE7DB"))
    d = Drawing(ancho, alto)
    d.add(Rect(0, 0, ancho, alto, rx=6, ry=6, fillColor=colors.white, strokeColor=linea))
    d.add(String(10, alto - 16, titulo, fontName="Helvetica-Bold", fontSize=9, fillColor=verde))
    valores = [v for _, v in serie] + ([meta] if meta else [])
    bajo, alto_v = min(valores), max(valores)
    hueco = (alto_v - bajo) * 0.12 or 1
    bajo, alto_v = bajo - hueco, alto_v + hueco
    x0, x1, y0, y1 = 24, ancho - 24, 26, alto - 38
    dias = max((serie[-1][0] - serie[0][0]).days, 1)
    puntos = [(x0 + (x1 - x0) * (f - serie[0][0]).days / dias, y0 + (y1 - y0) * (v - bajo) / (alto_v - bajo)) for f, v in serie]
    if meta:
        y = y0 + (y1 - y0) * (meta - bajo) / (alto_v - bajo)
        d.add(Line(x0, y, x1, y, strokeColor=colors.HexColor("#E08A1E"), strokeWidth=1, strokeDashArray=[4, 3]))
        d.add(String(ancho - 10, alto - 16, f"Meta {meta:g}{unidad}", fontName="Helvetica", fontSize=8, textAnchor="end",
                     fillColor=colors.HexColor("#B4690E")))
    d.add(PolyLine([c for p in puntos for c in p], strokeColor=verde, strokeWidth=1.8))
    ultimo_x = -99
    for i, ((x, y), (_, v)) in enumerate(zip(puntos, serie)):
        d.add(Circle(x, y, 2.6, fillColor=verde, strokeColor=colors.white, strokeWidth=0.8))
        final = i == len(serie) - 1
        if final or (x - ultimo_x >= 30 and (i == 0 or puntos[-1][0] - x >= 30)):  # que no se encimen
            d.add(String(x, y + 6, f"{v:.1f}", fontName="Helvetica-Bold", fontSize=7.5, fillColor=verde, textAnchor="middle"))
            ultimo_x = x
    for x, f, ancla in ((x0 - 14, serie[0][0], "start"), (x1 + 14, serie[-1][0], "end")):
        d.add(String(x, 10, f"{f:%d/%m/%Y}", fontName="Helvetica", fontSize=7.5, fillColor=gris, textAnchor=ancla))
    return d


def expediente_pdf(paciente: dict, med: pd.DataFrame) -> bytes:
    """Expediente para enviar al paciente: datos, avance, gráficas y todas sus mediciones. Sin las notas privadas."""
    from io import BytesIO

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    verde, claro, crema, linea, tinta = (
        colors.HexColor(c) for c in ("#5E8B6C", "#E5EFE2", "#F6F0E1", "#C9D8C9", "#33433A"))
    e = ParagraphStyle("n", fontName="Helvetica", fontSize=9, leading=11.5, textColor=tinta)
    e_c = ParagraphStyle("c", parent=e, alignment=1)
    e_b = ParagraphStyle("b", parent=e_c, fontName="Helvetica-Bold")
    e_h = ParagraphStyle("h", parent=e_b, textColor=colors.white, fontSize=8, leading=10)
    e_t = ParagraphStyle("t", parent=e, fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=12, spaceAfter=5,
                         textColor=colors.HexColor("#36594A"))
    ancho = letter[0] - 60

    def tabla(filas, anchos, repetir=1):
        t = Table(filas, colWidths=anchos, repeatRows=repetir)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), verde), ("GRID", (0, 0), (-1, -1), 0.5, linea),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F9F3")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
        return t

    def con_signo(v, unidad):
        return "Sin cambio" if abs(v) < 0.05 else f"{v:+.1f}{unidad}"

    edad, est = edad_de(paciente.get("fecha_nacimiento", "")), numero(paciente.get("estatura_m", ""))
    est = est / 100 if est and est > 3 else est
    meta = numero(paciente.get("meta_peso", ""))
    objetivo = str(paciente.get("objetivo", "") or "").strip()
    datos_p = [("Paciente", str(paciente.get("nombre", ""))), ("Edad", f"{edad} años" if edad else ""),
               ("Estatura", f"{est:.2f} m" if est else ""), ("Objetivo", objetivo),
               ("Meta de peso", f"{meta:g} kg" if meta else ""),
               ("Primera medición", f"{med['fecha'].iloc[0]:%d/%m/%Y}"), ("Última medición", f"{med['fecha'].iloc[-1]:%d/%m/%Y}")]
    celdas = [Paragraph(f"<b>{k}:</b> {_para_pdf(v)}", e) for k, v in datos_p if v]
    celdas += [""] * (-len(celdas) % 2)
    ficha = Table([celdas[i:i + 2] for i in range(0, len(celdas), 2)], colWidths=[ancho / 2] * 2)
    ficha.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), crema), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))

    # Avance: primera y última vez que se midió cada cosa
    avance, graficas = [], []
    for nombre, c in METRICAS.items():
        s = med[["fecha", c]].dropna()
        if s.empty:
            continue
        titulo, unidad = nombre.rsplit(" (", 1)[0], nombre.rsplit("(", 1)[1].rstrip(")")
        unidad = "%" if unidad == "%" else f" {unidad}"
        ini, fin = float(s[c].iloc[0]), float(s[c].iloc[-1])
        varias = len(s) > 1
        avance.append([titulo, f"{ini:.1f}{unidad}", f"{fin:.1f}{unidad}", con_signo(fin - ini, unidad) if varias else "-"])
        if c == "peso_kg":
            a, b = imc(ini, est), imc(fin, est)
            if a and b:
                avance.append(["IMC", f"{a:.1f}", f"{b:.1f}", con_signo(b - a, "") if varias else "-"])
        if varias:
            graficas.append(_grafica_pdf(titulo, unidad, list(zip(s["fecha"], s[c].astype(float))),
                                         meta if c == "peso_kg" else None, ancho / 2 - 4))
    partes = [_cabecera_pdf("Expediente del paciente", ancho), ficha]
    if avance:
        partes += [Paragraph("Avance", e_t), tabla(
            [[Paragraph(x, e_h) for x in ("MEDIDA", "AL INICIO", "ACTUAL", "CAMBIO")]]
            + [[Paragraph(x, e_b if i == 3 else e_c) for i, x in enumerate(f)] for f in avance], [ancho * .37] + [ancho * .21] * 3)]
    # Todas las mediciones
    cols = [(k, c) for k, c in METRICAS.items() if med[c].notna().any()]
    notas = med["notas"].fillna("").astype(str).str.strip() if "notas" in med else pd.Series("", index=med.index)
    hay_notas = (notas != "").any()
    cortos = {"cintura_cm": "ABDOMEN (cm)"}
    filas = [[Paragraph(x, e_h) for x in ["FECHA"] + [cortos.get(c, k.upper().replace("(KG)", "(kg)").replace("(CM)", "(cm)"))
                                                     for k, c in cols] + (["NOTAS"] if hay_notas else [])]]
    for i, f in med.iterrows():
        filas.append([Paragraph(f"{f['fecha']:%d/%m/%Y}", e_c)]
                     + [Paragraph("" if pd.isna(f[c]) else f"{f[c]:.1f}", e_c) for _, c in cols]
                     + ([Paragraph(_para_pdf(notas[i]).replace("\n", "<br/>"), e)] if hay_notas else []))
    a_fecha, a_notas = 62, ancho * .3 if hay_notas else 0
    detalle = tabla(filas, [a_fecha] + [(ancho - a_fecha - a_notas) / max(len(cols), 1)] * len(cols) + ([a_notas] if hay_notas else []))
    partes += [CondPageBreak(110), Paragraph("Mediciones", e_t), detalle]
    if graficas:
        graficas += [""] * (len(graficas) % 2)
        filas_g = [Table([graficas[i:i + 2]], colWidths=[ancho / 2] * 2, style=[
            ("LEFTPADDING", (0, 0), (0, 0), 0), ("RIGHTPADDING", (0, 0), (0, 0), 4), ("LEFTPADDING", (1, 0), (1, 0), 4),
            ("RIGHTPADDING", (1, 0), (1, 0), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])
            for i in range(0, len(graficas), 2)]
        partes += [KeepTogether([Paragraph("Gráficas", e_t), filas_g[0]]), *filas_g[1:]]

    def pie(lienzo, doc):
        lienzo.setFont("Helvetica", 8)
        lienzo.setFillColor(colors.HexColor("#6B7A70"))
        lienzo.drawString(30, 20, f"Generado el {ahora_mx():%d/%m/%Y}")
        lienzo.drawRightString(letter[0] - 30, 20, f"Página {doc.page}")

    salida = BytesIO()
    SimpleDocTemplate(salida, pagesize=letter, leftMargin=24, rightMargin=24, topMargin=26, bottomMargin=36,
                      title=f"Expediente {paciente.get('nombre', '')}").build(partes, onFirstPage=pie, onLaterPages=pie)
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
    "Grafito": {"arriba": "#171B1E", "abajo": "#2A3136", "texto": "#FFFFFF", "acento": "#F28C28",
                "suave": "#A9B2B8", "circulo": "#20262A", "recta": True},  # letra recta y diagonales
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
            tarjetas.boton_compartir_html(png, nombre_archivo, "image/png"),
            height=tarjetas.ALTO_COMPARTIR if es_celular() else 95,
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

    d["comidas"] = len(de_paciente("Registro", pid))
    agua = de_paciente("Agua", pid)
    if not agua.empty:
        d["agua"] = int(en_ml(agua).sum())
    d["consultas"] = consultas_de(pid)
    return d


@st.cache_data(show_spinner=False, max_entries=60)
def tarjeta_png(d: dict, paleta: str, resultados: tuple, disponibles: tuple = None):
    """resultados: lo que la paciente eligió mostrar, [(valor, etiqueta)]. El primero va en grande.
    Con disponibles [(opción, valor, etiqueta)] regresa las piezas para armarla en el celular (editor_html)."""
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
    if c.get("recta"):
        dc.polygon([(820, 0), (1080, 0), (1080, 480)], fill=rgb(c["acento"]) + (255,))
        dc.polygon([(700, 0), (790, 0), (1080, 535), (1080, 700)], fill=(255, 255, 255, 16))
    else:
        dc.ellipse((640, -220, 1320, 460), fill=rgb(c["acento"]) + (34,))
        dc.ellipse((-260, 1380, 420, 2060), fill=rgb(c["acento"]) + (26,))
    img = Image.alpha_composite(img.convert("RGBA"), capa)
    dib = ImageDraw.Draw(img)

    texto, acento, suave = rgb(c["texto"]), rgb(c["acento"]), rgb(c["suave"])
    serif = lambda t, v="Medium": _fuente("Lora-Variable.ttf", t, v)  # noqa: E731
    titular = (lambda t, v="": _fuente("Poppins-Bold.ttf", round(t * .84))) if c.get("recta") else serif  # noqa: E731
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
    dib.text((x0, 360), "Mi progreso", font=titular(118, "SemiBold"), fill=texto)
    sub = d.get("nombre", "")
    if d.get("inicio") is not None:
        ini = d["inicio"]
        sub += f" · desde {MESES_LARGOS[ini.month - 1]} {ini.year}"
    dib.text((x0, 505), sub, font=sans(38), fill=suave)

    # --- Número principal
    def principal(res):
        if res:
            grande, etiqueta = res[0]
            return (grande, "de cambio en mi peso" if etiqueta in ("peso", "de mi peso") else f"de cambio en mi {etiqueta}",
                    "desde que empecé mi plan")
        if d.get("racha_mejor", 0) >= 2:
            return f"{d['racha_mejor']} días", "mi mejor racha", "cumpliendo mi menú"
        if d.get("comidas", 0) > 0:
            return f"{d['comidas']}", "comidas cumplidas", "de mi plan de alimentación"
        if d.get("dias_plan", 0) >= 2:
            return f"{d['dias_plan']} días", "en mi plan", "con mi nutrióloga"
        return "Día 1", "empezando mi plan", "con mi nutrióloga"

    def pinta_principal(dib, res, dy=0):
        grande, l1, l2 = principal(res)
        fg = sans_b(210)
        while dib.textlength(grande, font=fg) > ancho - 2 * x0 and fg.size > 90:
            fg = sans_b(fg.size - 10)
        dib.text((x0 - 6, 590 + dy), grande, font=fg, fill=acento)
        dib.text((x0, 845 + dy), l1, font=sans_m(44), fill=texto)
        dib.text((x0, 905 + dy), l2, font=sans(40), fill=suave)

    # --- Mis números (estilo ranking)
    def nombre_fila(e):
        return "Cambio de peso" if e == "de mi peso" else e.capitalize()

    def filas_de(res):
        filas = [(nombre_fila(e), v) for v, e in res[1:]]
        if d.get("racha_mejor"):
            filas.append(("Racha más larga", f"{d['racha_mejor']} días"))
        if d.get("comidas"):
            filas.append(("Comidas cumplidas", f"{d['comidas']}"))
        if d.get("agua"):
            filas.append(("Agua que he tomado", ml_texto(round(d["agua"], -2) if d["agua"] >= 1000 else d["agua"])))
        if d.get("consultas"):
            filas.append(("Consultas", f"{d['consultas']}"))
        if d.get("dias_plan") and principal(res)[1] != "en mi plan":
            filas.append(("Días en mi plan", f"{d['dias_plan']}"))
        return filas[:5]

    def pinta_fila(dib, y, etiqueta, valor):
        dib.text((x0 + 80, y + 4), etiqueta, font=sans(42), fill=texto)
        fv = sans_b(46)
        dib.text((ancho - x0 - dib.textlength(valor, font=fv), y), valor, font=fv, fill=texto)

    filas = filas_de(resultados)
    if filas:
        espaciado((x0, 1020), "MIS NÚMEROS", sans_m(28), suave, 6)
    else:
        fq = titular(76, "Medium")
        dib.text((x0, 1140), "Este es el comienzo", font=fq, fill=texto)
        dib.text((x0, 1240), "de algo muy bueno.", font=fq, fill=texto)
    if disponibles is None:
        pinta_principal(dib, resultados)
        for i, (etiqueta, valor) in enumerate(filas):
            y = 1090 + 98 * i
            dib.text((x0, y - 10), str(i + 1), font=titular(66, "Bold"), fill=acento)
            pinta_fila(dib, y, etiqueta, valor)
            if i:
                dib.line([(x0 + 80, y - 22), (ancho - x0, y - 22)], fill=suave, width=1)

    # --- Logros
    ganadas = [(dias, txt) for dias, txt in LOGROS_TARJETA if d.get("racha_mejor", 0) >= dias]
    y = 1600
    r = 66
    if ganadas and y + 130 + r <= 1810:
        espaciado((x0, y), "MIS LOGROS", sans_m(28), suave, 6)
        cx, cy = x0 + r, y + 130
        for dias, txt in ganadas[:5]:
            dib.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb(c["circulo"]), outline=acento, width=4)
            num, uni = (str(dias), "días") if dias < 30 else (("1", "mes") if dias == 30 else ("2", "meses"))
            fn, fu = titular(52, "Bold"), sans_m(22)
            dib.text((cx - dib.textlength(num, font=fn) / 2, cy - 48), num, font=fn, fill=acento)
            dib.text((cx - dib.textlength(uni, font=fu) / 2, cy + 12), uni, font=fu, fill=texto)
            cx += 2 * r + 30

    # --- Pie
    pie = MARCA_NOMBRE + " · Nutrióloga"
    fp = sans(28)
    dib.text(((ancho - dib.textlength(pie, font=fp)) / 2, 1846), pie, font=fp, fill=suave)

    if disponibles is not None:
        def suelta(alto_p, pinta):
            capa_p = Image.new("RGBA", (ancho, alto_p), texto + (0,))
            pinta(ImageDraw.Draw(capa_p))
            return tarjetas.en_datos(capa_p)

        def fila_suelta(etiqueta, valor):
            return suelta(98, lambda dp: pinta_fila(dp, 30, etiqueta, valor))

        return {
            "estilos": [{"nombre": "Mi progreso", "capa": tarjetas.en_datos(img, 95), "ranking": {
                "grande": suelta(400, lambda dp: pinta_principal(dp, (), -560)),
                "fijas": [fila_suelta(*f) for f in filas_de(())],
                "fijas2": [fila_suelta(*f) for f in filas_de((("", "peso"),))],
                "numeros": [suelta(98, lambda dp, n=n: dp.text((x0, 20), str(n), font=titular(66, "Bold"), fill=acento))
                            for n in range(1, 6)],
                "linea": "rgb({},{},{})".format(*suave),
            }}],
            "resultados": [{
                "texto": f"{opcion} {valor}",
                "grande": suelta(400, lambda dp, r=(valor, etiqueta): pinta_principal(dp, (r,), -560)),
                "fila": fila_suelta(nombre_fila(etiqueta), valor),
            } for opcion, valor, etiqueta in disponibles],
        }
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


def es_celular() -> bool:
    return tipo_dispositivo() != "otro"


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
        '<div class="instalar"><div class="i-tit">📲 Guarda la app en tu celular</div>'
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
# Un PIN solo tiene 10,000 combinaciones: cada 5 fallos la espera crece, para que no se pueda adivinar probando
ESPERAS_PIN = [15 * 60, 60 * 60, 24 * 60 * 60]


@st.cache_resource
def _intentos() -> dict:
    """{cuenta: [fallos, bloqueada hasta, veces que se bloqueó]}. Se comparte: recargar la página no lo reinicia."""
    return {}


def segundos_bloqueo(cuenta: str) -> int:
    return max(0, math.ceil(_intentos().get(cuenta, [0, 0, 0])[1] - time.time()))


def espera_texto(segundos: int) -> str:
    if segundos <= 60:
        return plural(segundos, "segundo", "segundos")
    minutos = math.ceil(segundos / 60)
    return plural(minutos, "minuto", "minutos") if minutos < 60 else plural(math.ceil(minutos / 60), "hora", "horas")


def anotar_intento(cuenta: str, bien: bool, esperas: list = (BLOQUEO_SEG,)):
    if bien:
        _intentos().pop(cuenta, None)
        return
    fallos, _, veces = _intentos().get(cuenta, [0, 0, 0])
    if fallos + 1 >= MAX_INTENTOS:
        _intentos()[cuenta] = [0, time.time() + esperas[min(veces, len(esperas) - 1)], veces + 1]
    else:
        _intentos()[cuenta] = [fallos + 1, 0, veces]


def entrar_paciente(usuario: str, pin: str) -> str:
    """Abre la sesión y regresa vacío, o regresa el aviso que hay que mostrar."""
    posibles = buscar_usuario(usuario)
    espera = max((segundos_bloqueo(x) for x in posibles["id_paciente"]), default=0)
    if espera:
        return f"Demasiados intentos. Espera {espera_texto(espera)} o pídele a tu nutrióloga que restablezca tu PIN."
    hallados = []
    for _, f in posibles.iterrows():
        guardado, p = str(f["contrasena"]), f.to_dict()
        es_pin = guardado.endswith("$pin")
        temporal = str(p.get("cambiar_pwd", "")).strip().upper() == "SI" or not es_pin
        if verificar(pin, guardado):
            hallados.append({**p, "cambiar_pwd": "SI" if temporal else "NO",
                             "confirmar_celular": es_pin and temporal})
        elif not es_pin and pin == PIN_TEMPORAL and celular_de(p):  # aún tenía contraseña de las de antes
            hallados.append({**p, "cambiar_pwd": "SI", "confirmar_celular": True})
    if not hallados:
        for x in posibles["id_paciente"]:
            anotar_intento(x, False, ESPERAS_PIN)
        return "Usuario o PIN incorrectos."
    if len(hallados) > 1:  # dos pacientes con la misma terminación y el mismo PIN
        if len({celular_de(p) for p in hallados}) > 1:
            return "Escribe tu celular completo (10 dígitos) en Usuario."
        return f"Ese celular lo usan dos pacientes. Entra con tu código, por ejemplo {hallados[0]['id_paciente'].lstrip('P')}. Pídeselo a tu nutrióloga."
    anotar_intento(hallados[0]["id_paciente"], True)
    st.session_state.paciente = hallados[0]
    return ""


def pantalla_login():
    st.html(
        logo_vertical() + f'<div class="frutas">{"".join(fruta(x, 40) for x in FRUTAS)}</div>'
        '<div class="hero-sub">Tu menú, tu progreso y tus logros en un solo lugar.</div>'
    )
    tab_pac, tab_nut = st.tabs(["🙋‍♀️ Soy paciente", "🩺 Soy la nutrióloga"])

    with tab_pac:
        with st.form("login"):
            usuario = st.text_input("Usuario", placeholder="Últimos 4 dígitos de tu celular", key="num_usuario")
            pin = st.text_input("PIN", type="password", placeholder="4 dígitos", key="num_pin")
            entrar = st.form_submit_button("Entrar", type="primary", width="stretch")
        teclado_numerico()
        if entrar and not (usuario.strip() and pin):
            st.error("Escribe tu usuario y tu PIN.")
        elif entrar:
            aviso = entrar_paciente(usuario, pin.strip())
            if aviso:
                st.error(aviso)
            else:
                st.rerun()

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
    with st.container(border=True, height=300):
        st.markdown(texto_aviso())
    # Sin casilla: en el celular costaba atinarle, y el botón seguía apagado hasta que la app respondía
    st.markdown("Al tocar **Acepto y continuar**, confirmo que leí el aviso de privacidad y doy mi consentimiento expreso "
                "para el tratamiento de mis datos personales, incluidos mis datos de salud.")
    if st.button("Acepto y continuar", type="primary", width="stretch", key="acepto_aviso"):
        idx = idx_paciente(p["id_paciente"])
        momento = ahora_mx().strftime("%Y-%m-%d %H:%M")
        actualizar_celda("Pacientes", idx, "acepto_aviso", momento)
        st.session_state.paciente["acepto_aviso"] = momento
        st.rerun()
    boton_salir("salir_aviso")


def formulario_pin(p: dict, pedir_actual: bool, clave: str) -> bool:
    confirmar = not pedir_actual and bool(p.get("confirmar_celular"))
    with st.form(clave, clear_on_submit=False):
        actual = st.text_input("PIN actual", type="password", key=f"num_a_{clave}") if pedir_actual else ""
        celular = st.text_input("Tu celular completo (10 dígitos)", key=f"num_c_{clave}",
                                help="Para confirmar que eres tú.") if confirmar else ""
        nueva = st.text_input("PIN nuevo (4 dígitos)", type="password", key=f"num_n_{clave}").strip()
        otra = st.text_input("Repite el PIN nuevo", type="password", key=f"num_r_{clave}").strip()
        enviar = st.form_submit_button("Guardar PIN", type="primary", width="stretch")
    teclado_numerico()
    if not enviar:
        return False
    idx = idx_paciente(p["id_paciente"])
    ficha = leer("Pacientes").loc[idx]
    cuenta = f"confirmar {p['id_paciente']}"
    if segundos_bloqueo(cuenta):
        st.error(f"Demasiados intentos. Espera {espera_texto(segundos_bloqueo(cuenta))} o habla con tu nutrióloga.")
    elif not re.fullmatch(r"[0-9]{4}", nueva):
        st.error("El PIN debe ser de 4 números.")
    elif nueva != otra:
        st.error("Los dos PIN no son iguales.")
    elif pin_debil(nueva, ficha):
        st.error("Ese PIN es muy fácil de adivinar. Elige otro.")
    elif pedir_actual and not verificar(actual.strip(), str(ficha["contrasena"])):
        anotar_intento(cuenta, False, ESPERAS_PIN)
        st.error("Tu PIN actual no es correcto.")
    elif confirmar and (not celular_de(ficha) or re.sub(r"\D", "", celular)[-10:] != celular_de(ficha)):
        anotar_intento(cuenta, False, ESPERAS_PIN)
        st.error("Ese celular no es el que tiene registrado tu nutrióloga.")
    else:
        anotar_intento(cuenta, True)
        bd.actualizar_celdas("Pacientes", idx, {"contrasena": crear_hash(nueva), "cambiar_pwd": "NO"})
        st.session_state.paciente["cambiar_pwd"] = "NO"
        return True
    return False


def pantalla_primer_pin():
    p = st.session_state.paciente
    st.html(
        '<div class="hero"><div class="logo">🔑</div><h1>Crea tu PIN</h1>'
        "<p>Son 4 números que solo tú conozcas. Con ellos entrarás a la app.</p></div>"
    )
    if formulario_pin(p, pedir_actual=False, clave="primer_pin"):
        st.toast("PIN guardado ✅")
        st.rerun()
    boton_salir("salir_pwd")


# ================================================================ Vista paciente
@por_version("Registro")
def comidas_hechas(pid: str, fecha: str) -> set:
    r = de_paciente("Registro", pid)
    return set(r.loc[r["fecha"].apply(fecha_iso) == fecha, "comida"]) if not r.empty else set()


def al_marcar(pid: str, fecha: str, comida: str):
    """La acción del botón "Ya lo comí": marca la comida, o la desmarca si ya estaba."""
    def marcar():
        if comida in comidas_hechas(pid, fecha):
            borrar_donde("Registro", espera=False, quien=pid, id_paciente=pid, fecha=fecha, comida=comida)
        else:
            agregar_filas("Registro", [{"id_paciente": pid, "fecha": fecha, "comida": comida, "kcal": ""}],
                          espera=False, quien=pid)
    return marcar


def anotar_agua(pid: str, fecha: str, antes: int, ahora_ml: int):
    st.session_state.setdefault("agua_antes", []).append((fecha, antes))
    guardar_agua(pid, fecha, ahora_ml)


def deshacer_agua(pid: str, fecha: str):
    historial = st.session_state.get("agua_antes", [])
    if historial and historial[-1][0] == fecha:
        guardar_agua(pid, fecha, historial.pop()[1])


def cuadro_agua(pid: str, fecha: str, meta: int):
    ml = agua_de(pid, fecha)
    cumplida = ml >= meta
    with st.container(key="cuadro_agua"):
        st.html(f'<div class="cuadro-n">{ml_texto(ml)} de {ml_texto(meta)}</div>'
                f'<div class="cuadro-t">{"¡Cumpliste tu meta de agua!" if cumplida else "de agua hoy"}</div>'
                f'<div class="agua-barra"><div style="width:{min(100, round(ml / meta * 100))}%"></div></div>')
        if not cumplida:
            for col, cantidad in zip(st.columns(3), (250, 500, 1000)):
                col.button(f"+ {ml_texto(cantidad)}", key=f"agua_{cantidad}", width="stretch",
                           on_click=anotar_agua, args=(pid, fecha, ml, ml + cantidad))
            st.button("Ya cumplí mi meta", key="agua_meta", width="stretch",
                      on_click=anotar_agua, args=(pid, fecha, ml, meta))
        if any(f == fecha for f, _ in st.session_state.get("agua_antes", [])[-1:]):
            st.button("Deshacer lo último", key="agua_menos", width="stretch", on_click=deshacer_agua, args=(pid, fecha))
        elif ml:
            st.button("Quitar 250 ml", key="agua_menos", width="stretch",
                      on_click=guardar_agua, args=(pid, fecha, ml - 250))


def cuadro_cita(proxima: pd.DataFrame):
    if proxima.empty:
        titulo, detalle = "Tu cita", "aún no agendas"
    else:
        c = proxima.iloc[0]
        titulo = f'{DIAS[c["inicio"].weekday()][:3]} {c["inicio"].day} {MESES[c["inicio"].month - 1]}'
        detalle = f'tu cita, {c["hora"]}'
    with st.container(key="cuadro_cita"):
        izq, der = st.columns(2)
        izq.html(f'<div class="cuadro-n">{titulo}</div><div class="cuadro-t">{detalle}</div>')
        der.button("Agendar" if proxima.empty else "Ver cita", key="ir_citas", width="stretch", on_click=ir_a, args=("Citas",))


def ir_a(seccion: str, tarjeta: str = ""):
    st.session_state["nav_pac"] = seccion
    ver_tarjetas(tarjeta)


def proximas_de(pid: str, citas: pd.DataFrame, ahora: datetime) -> pd.DataFrame:
    return citas[
        (citas["id_paciente"] == pid) & (citas["estado"] == "agendada") & (citas["inicio"] > ahora)
    ].sort_values("inicio")


CITAS_EN_APP = False  # True: los pacientes vuelven a ver "Citas" y pueden agendar desde su app
SECCIONES = ["Inicio", "Menú", "Progreso", "Logros"] + (["Citas"] if CITAS_EN_APP else [])
ICONOS = {"Inicio": "home", "Menú": "restaurant", "Progreso": "bar_chart", "Logros": "star", "Citas": "calendar_month"}


def vista_paciente():
    p = st.session_state.paciente
    # La lista del súper conserva lo palomeado aunque cambie de sección
    for k in [k for k in st.session_state if str(k).startswith("super_")]:
        st.session_state[k] = st.session_state[k]

    racha = constancia(p["id_paciente"])["racha"]
    st.html(f'<div class="cabeza"><div class="c-marca">{hoja_svg(30, 3)}{MARCA_NOMBRE}</div>'
            + (f'<div class="c-racha">{plural(racha, "día seguido", "días seguidos")}</div>' if racha else "") + "</div>")
    if st.session_state.get("nav_pac") not in SECCIONES:
        st.session_state["nav_pac"] = "Inicio"
    seccion = st.radio("Sección", SECCIONES, horizontal=True, width="stretch",
                       label_visibility="collapsed", key="nav_pac", on_change=ver_tarjetas, args=("",),
                       format_func=lambda x: f":material/{ICONOS[x]}: {x}")
    {"Inicio": pac_inicio, "Menú": pac_menu, "Progreso": pac_progreso,
     "Logros": pac_logros, "Citas": pac_citas}[seccion](p, p["id_paciente"], ahora_mx())

    st.write("")
    with st.expander("⚙️ Mi cuenta"):
        st.markdown("**Cambiar PIN**")
        if formulario_pin(p, pedir_actual=True, clave="cambiar_pin"):
            st.success("PIN actualizado ✅")
    boton_salir("salir_paciente")


def anotar_dias(pid: str, dias: list):
    """dias: [(fecha, comidas que sí hizo)]. Agrega solo las que faltaban y no se vuelve a preguntar por esos días."""
    filas = [{"id_paciente": pid, "fecha": str(d), "comida": c, "kcal": "", "despues": "SI"}
             for d, comidas in dias for c in comidas if c not in comidas_hechas(pid, str(d))]
    if filas:
        agregar_filas("Registro", filas, espera=False, quien=pid)
    listos = dias_cumplidos(pid)
    contestar(pid, [d for d, _ in dias if str(d) not in listos], "parcial")
    racha = constancia(pid)["racha"]
    if any(str(d) in listos for d, _ in dias):
        st.toast(f"¡{'Día sumado' if len(dias) == 1 else 'Días sumados'}! Llevas {plural(racha, 'día seguido', 'días seguidos')}", icon="🎉")
    else:
        st.toast("Listo, quedó anotado. Cada comida cuenta.", icon="💚")


def contestar(pid: str, dias: list, respuesta: str):
    if dias:
        agregar_filas("Respuestas", [{"id_paciente": pid, "fecha": str(d), "respuesta": respuesta} for d in dias],
                      espera=False, quien=pid)


def dia_no_seguido(pid: str, dia):
    contestar(pid, [dia], "no")
    st.toast("Gracias por contarlo. Hoy es un buen día para retomarlo.", icon="💚")


def guardar_parcial(pid: str, dia, clave: str):
    anotar_dias(pid, [(dia, st.session_state.get(clave) or [])])


def ponte_al_dia(pid: str, ahora: datetime):
    """Si se le pasó registrar días recientes, le pregunta si siguió su plan. Un día a la vez."""
    pendientes = dias_pendientes(pid)
    if not pendientes:
        return
    dia, comidas, hechas = pendientes[0]
    ayer = (ahora.date() - dia).days == 1
    cual = "ayer" if ayer else f"el {DIAS[dia.weekday()].lower()} {dia.day}"
    nota = f"Marcaste {len(hechas)} de {len(comidas)} comidas. " if hechas else "Se te pasó registrarlo, y todavía estás a tiempo. "
    c = constancia(pid)
    con_todos = rec.calcular_racha(set(c["dias"]) | {d for d, _, _ in pendientes}, c["libres"], ahora.date())["racha"]
    if c["racha"]:
        nota += "Tu racha sigue en pie."
    elif con_todos > 1:
        nota += f"Puedes llegar a {con_todos} días seguidos."
    f = str(dia)
    with st.container(key="ponte_al_dia"):
        st.html(f'<div class="cuadro-n">¿Seguiste tu plan {cual}?</div><div class="cuadro-t">{nota}</div>')
        st.button("Sí, lo seguí", key=f"dia_si_{f}", type="primary", width="stretch", on_click=anotar_dias, args=(pid, [(dia, comidas)]))
        faltan = [x for x in comidas if x not in hechas]
        izq, der = st.columns(2) if len(faltan) > 1 else (None, st.container())  # con una sola comida no hay "una parte"
        parcial = izq is not None and izq.toggle("Solo una parte", key=f"dia_parte_{f}")
        der.button("Ese día no", key=f"dia_no_{f}", width="stretch", on_click=dia_no_seguido, args=(pid, dia))
        if parcial:
            clave = f"dia_comidas_{f}"
            st.pills("¿Qué otras comidas hiciste?" if hechas else "¿Qué comidas hiciste?", faltan, selection_mode="multi", key=clave)
            st.button("Guardar esas comidas", key=f"dia_guardar_{f}", width="stretch", on_click=guardar_parcial, args=(pid, dia, clave))
        elif len(pendientes) > 1:
            n = len(pendientes)
            if [(ahora.date() - d).days for d, _, _ in pendientes] == list(range(1, n + 1)):
                cuales = f"los últimos {n} días"
            else:  # hay días de en medio que sí registró: se dicen por su nombre
                nombres = [f"el {DIAS[d.weekday()].lower()}" for d, _, _ in pendientes]
                cuales = ", ".join(nombres[:-1]) + " y " + nombres[-1]
            st.button(f"Seguí mi plan {cuales}", key="dia_todos", width="stretch",
                      on_click=anotar_dias, args=(pid, [(d, x) for d, x, _ in pendientes]))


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
        titular = f"{nombre}, " + ("empecemos el día" if ahora.hour < 12 else "¿cómo vas hoy?" if ahora.hour < 19 else "¿cómo te fue hoy?")
    elif len(hechas) < len(comidas):
        titular = f"{nombre}, ya llevas {len(hechas)} de tus {len(comidas)} comidas"
    else:
        titular = f"{nombre}, ¡completaste tu menú de hoy!"
    objetivo = str(p.get("objetivo", "")).strip()
    if objetivo.isupper():
        objetivo = objetivo.capitalize()
    st.html(f'<div class="titular">{titular}</div>'
            + (f'<div class="suave">Tu objetivo: {html.escape(objetivo)}</div>' if objetivo else ""))
    aviso_instalar(p)
    ponte_al_dia(pid, ahora)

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

    cuadro_agua(pid, hoy_iso, meta_agua_menu(m) or meta_agua_de(p))
    if CITAS_EN_APP:
        cuadro_cita(proximas_de(pid, citas_todas(), ahora))
    if tarjetas:
        st.button(":material/photo_camera: Crear mi tarjeta para Instagram", key="ir_tarjetas", type="primary",
                  width="stretch", on_click=ir_a, args=("Logros", "elegir"))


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
        clave_menu = (pid, str(elegido), bd.version("Menus"))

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
            st.html(bd.recordar(("semana", *clave_menu), lambda: menu_semana_html(m)))

        else:  # Súper
            secciones, libres = bd.recordar(("super", *clave_menu), lambda: lista_super(m))
            if not secciones:
                vacio("🛒", "No pude armar la lista con este menú.")
            else:
                st.caption("Lo que pide tu menú para una semana. Lo que palomeas se queda mientras la app esté abierta.")
                for sec, items in secciones.items():
                    st.subheader(sec)
                    with st.container(border=True):
                        for it in items:
                            st.checkbox(f"**{it['nombre']}**  \n:gray[{it['detalle']}]", key=f"super_{slug(it['nombre'])}")
                if libres:
                    st.caption("Tu plan tiene comidas libres o a elegir: agrega lo que vayas a preparar esos días.")

        if vista in ("Por día", "Semana") and not m.empty:
            d1, d2 = st.columns(2)
            try:
                d1.download_button(
                    "📥 Descargar en Excel",
                    bd.recordar(("excel", *clave_menu), lambda: menu_excel(m, str(p["nombre"]), elegido)),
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
                    bd.recordar(("pdf", *clave_menu, bd.version("Mediciones"), bd.version("Pacientes")),
                                   lambda: menu_pdf(m, p, elegido, ultimo_peso(pid))),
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
        resumen = []
        for nombre, c, uni in (("Peso", "peso_kg", " kg"), ("Grasa", "grasa_pct", "%"), ("Abdomen", "cintura_cm", " cm")):
            if pd.isna(ultima[c]):
                resumen.append((nombre, "—"))
                continue
            valor = f"{ultima[c]:.1f}{uni}"
            if len(med) > 1 and not pd.isna(primera[c]):
                cambio = ultima[c] - primera[c]
                valor += f"</b><em>{'−' if cambio < 0 else '+'}{abs(cambio):.1f}{uni}</em><b hidden>"
            resumen.append((nombre, valor))
        st.html(minis_html(resumen))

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
    return tarjetas.datos_foto(total, este_mes, racha, fecha, nombre, resultados)


@por_version("Mediciones")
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


def poner_editor(datos: dict, archivo: str, pid: str, con_foto: bool = False):
    import streamlit.components.v1 as components

    alto = tarjetas.ALTO_EDITOR if con_foto else 800  # el editor lo ajusta solo a lo que ocupa
    components.html(tarjetas.editor_html(datos, archivo, pid, con_foto, MAX_RESULTADOS), height=alto)


def tarjeta_progreso(p: dict, pid: str, disponibles: tuple):
    paleta = st.segmented_control(
        "Color de tu tarjeta", list(PALETAS_TARJETA), default="Bosque", key="paleta_tarjeta"
    ) or "Bosque"
    d = datos_tarjeta(pid, p)
    try:
        if tarjetas:
            poner_editor(tarjeta_png(d, paleta, (), disponibles), "mi_progreso.png", pid)
        else:
            mostrar_tarjeta(tarjeta_png(d, paleta, elegir_resultados(pid)), "mi_progreso.png")
    except Exception:
        st.caption("No pude generar la tarjeta en este momento.")


@st.cache_data(show_spinner=False, max_entries=60)
def piezas_calendario(nombre, anio, mes, fechas, disponibles, version):
    return tarjetas.datos_calendario(nombre, anio, mes, MESES_LARGOS[mes - 1], fechas, disponibles)


@st.cache_data(show_spinner=False, max_entries=60)
def capas_cambio(total, disponibles, version):
    return tarjetas.datos_cambio(total, disponibles)


@st.cache_data(show_spinner=False, max_entries=60)
def capas_avance(peso, medidas, periodo, cedula, emoji, version):
    return tarjetas.datos_avance(peso, medidas, periodo, cedula, emoji)


def emoji_avance(ini: float, fin: float, meta, objetivo: str) -> str:
    """🎉 llegó a su meta, 💪 va avanzando, 🌱 apenas empieza o va parejo."""
    if meta and (abs(fin - meta) < 0.1 or (ini - meta) * (fin - meta) < 0):
        return "🎉"
    if meta:
        avanzo = abs(ini - meta) - abs(fin - meta)
    else:
        subir = re.search(r"m[uú]sculo|masa|subir|ganar|aumentar", objetivo.lower())
        avanzo = fin - ini if subir else ini - fin
    return "💪" if avanzo >= 0.1 else "🌱"


@st.fragment
def imagen_avance(pid: str, paciente: dict, med: pd.DataFrame):
    """La imagen que la nutrióloga le manda a su paciente."""
    peso = med[["fecha", "peso_kg"]].dropna()
    if not tarjetas or len(peso) < 2:
        st.caption("La imagen para compartir aparece cuando el paciente tiene dos mediciones de peso.")
        return
    if not st.toggle("📲 Crear imagen de su avance para compartir", key=f"imagen_{pid}"):
        return
    medidas = {}
    for nombre, c, unidad in (("Abdomen", "cintura_cm", " cm"), ("Cadera", "cadera_cm", " cm"), ("Grasa", "grasa_pct", "%"),
                              ("Músculo", "musculo_pct", "%"), ("Músculo (kg)", "musculo_kg", " kg")):
        serie = med[c].dropna()
        if len(serie) > 1:
            medidas[nombre] = (nombre, round(float(serie.iloc[0]), 1), round(float(serie.iloc[-1]), 1), unidad)
    elegidas = []
    if medidas:
        elegidas = st.pills("Medidas que salen además del peso (máximo 3)", list(medidas), selection_mode="multi",
                            default=list(medidas)[:3], key=f"medidas_img_{pid}") or []
        if len(elegidas) > 3:
            st.caption("Solo caben 3. Quita una para cambiarla por otra.")
        elegidas = [x for x in medidas if x in elegidas][:3]
    a, b = peso["fecha"].iloc[0], peso["fecha"].iloc[-1]
    corta = lambda f: f"{f.day} {MESES[f.month - 1]} {f.year}"  # noqa: E731
    kilos = tuple(((f - a).days, round(float(v), 1)) for f, v in zip(peso["fecha"], peso["peso_kg"]))
    emoji = emoji_avance(kilos[0][1], kilos[-1][1], numero(paciente.get("meta_peso", "")), str(paciente.get("objetivo", "") or ""))
    nombre = normalizar_nombre(str(paciente.get("nombre", pid))).replace(" ", "_") or pid
    poner_editor(capas_avance(kilos, tuple(medidas[x] for x in elegidas), f"{corta(a)} al {corta(b)}", CEDULA, emoji,
                              version_tarjetas()), f"avance_{nombre}.png", f"panel_{pid}")


def _persona(x: float, ropa: str, ancho: int = 21) -> str:
    return (f'<g transform="translate({x} 0)"><path d="M{-ancho} 100c0-26 6-36 {ancho}-36s{ancho} 10 {ancho} 36Z" fill="{ropa}"/>'
            '<rect x="-5" y="52" width="10" height="16" rx="4" fill="#C98F6A"/><ellipse cy="42" rx="12" ry="15" fill="#D9A07C"/>'
            '<path d="M-13 41c-2-15 5-21 13-21s15 6 13 21c-2-7-5-10-9-11-5 2-12 1-14 1-2 3-3 6-3 10Z" fill="#3A2A22"/></g>')


OPCIONES_TARJETA = {  # nombre: (explicación, dibujo de 140 x 100)
    "Una foto": ("De hoy, con tus días", '<rect width="140" height="100" fill="#F6D9B8"/><circle cx="112" cy="24" r="17" fill="#fff" opacity=".5"/>'
                 + _persona(70, "#1F6B3E", 24) + '<rect x="16" y="82" width="108" height="12" rx="5" fill="#17452A"/><rect x="24" y="86" width="42" height="4" rx="2" fill="#fff"/>'),
    "Antes y después": ("Con dos fotos", '<rect width="140" height="100" fill="#CFC8BB"/><path d="M80 0h60v100H60Z" fill="#A9CDBE"/>'
                        + _persona(34, "#7D8A91", 23) + _persona(106, "#1C2B36", 20) + '<path d="M79 0h3L62 100h-3Z" fill="#F28C28"/>'),
    "Mi mes": ("Los días que cumpliste", '<rect width="140" height="100" fill="#F7F5EF"/><rect x="22" y="12" width="52" height="9" rx="4" fill="#2F4A34"/>'
               + "".join(f'<circle cx="{28 + 14 * (n % 7)}" cy="{36 + 14 * (n // 7)}" r="5" fill="{"#D9DED6" if n in (5, 11, 16, 24, 25, 26, 27, 28, 29, 30) else "#2F6B45"}"/>' for n in range(31))),
    "Mi progreso": ("Tus números", '<rect width="140" height="100" fill="#2F5A40"/><circle cx="126" cy="8" r="34" fill="#fff" opacity=".08"/>'
                    '<rect x="20" y="16" width="58" height="20" rx="6" fill="#CFE6D5"/>'
                    + "".join(f'<rect x="20" y="{52 + 14 * n}" width="{a}" height="5" rx="2.5" fill="#fff" opacity=".6"/><rect x="104" y="{52 + 14 * n}" width="16" height="5" rx="2.5" fill="#fff"/>'
                              for n, a in enumerate((52, 40, 58)))),
}


def ver_tarjetas(que: str = "elegir"):
    """Qué se ve en Logros: "" sus logros, "elegir" las opciones, o el nombre de una tarjeta."""
    st.session_state["paso_tarjeta"] = que


def elegir_tarjeta(c: dict):
    st.button("‹ Volver", key="volver_logros", type="tertiary", on_click=ver_tarjetas, args=("",))
    st.html('<div class="titular">¿Qué quieres compartir?</div>')
    # Sin días cumplidos todavía no hay con qué armar "Una foto" ni "Mi mes"
    opciones = [x for x in OPCIONES_TARJETA if c["total"] or x in ("Antes y después", "Mi progreso")]
    with st.container(key="opciones_tarjeta"):
        for n in range(0, len(opciones), 2):
            for col, x in zip(st.columns(2), opciones[n:n + 2]):
                detalle, dibujo = OPCIONES_TARJETA[x]
                with col.container(key=f"op_{slug(x)}"):
                    st.html(f'<div class="opcion">{imagen_svg(dibujo, 140, 140, alto=100)}<b>{x}</b><span>{detalle}</span></div>')
                    st.button(f"{x}: {detalle}", key=f"elige_{slug(x)}", width="stretch", on_click=ver_tarjetas, args=(x,))


def crear_tarjeta(que: str, p: dict, pid: str, c: dict):
    st.button("‹ Volver", key="volver_opciones", type="tertiary", on_click=ver_tarjetas)
    disponibles = tuple((opcion, *vals) for opcion, vals in resultados_de(pid).items())
    nombre = (str(p.get("nombre", "")).split() or ["Paciente"])[0].title()
    if que == "Mi progreso":
        tarjeta_progreso(p, pid, disponibles)
    elif que == "Antes y después":
        poner_editor(capas_cambio(c["total"], disponibles, version_tarjetas()), "mi_cambio.jpg", pid, con_foto=True)
    elif que == "Mi mes":
        meses = sorted({(f.year, f.month) for f in c["dias"]}, reverse=True)
        anio, mes = meses[0]
        if len(meses) > 1:
            anio, mes = st.selectbox("Mes", meses, key="mes_tarjeta",
                                     format_func=lambda x: f"{MESES_LARGOS[x[1] - 1].capitalize()} {x[0]}")
        poner_editor(piezas_calendario(nombre, anio, mes, tuple(c["dias"]), disponibles, version_tarjetas()),
                     f"mi_plan_{MESES_LARGOS[mes - 1]}_{anio}.png", pid)
    else:
        dia = c["dias"][-1]  # el último día cumplido, para que los números coincidan con la fecha
        mes = MESES_LARGOS[dia.month - 1]
        fecha = {"corta": f"{DIAS[dia.weekday()][:3]} {dia.day} de {mes}", "mini": f"{dia.day} {MESES[dia.month - 1]}",
                 "mes": mes}
        poner_editor(capas_foto(c["total"], rec.del_mes(c["dias"], dia), c["racha"], fecha, nombre, disponibles,
                                version_tarjetas()), f"mi_dia_{c['total']}.jpg", pid, con_foto=True)


@st.fragment  # pasar de una pantalla a otra solo vuelve a cargar esta parte
def pac_logros(p: dict, pid: str, ahora: datetime):
    c = constancia(pid)
    paso = st.session_state.get("paso_tarjeta", "")
    if tarjetas and paso in OPCIONES_TARJETA and (c["total"] or paso in ("Antes y después", "Mi progreso")):
        crear_tarjeta(paso, p, pid, c)
        return
    if tarjetas and paso:
        elegir_tarjeta(c)
        return

    icono, nombre_nivel, faltan = rec.nivel(c["total"])
    siguiente = next((n for d, _, n in rec.NIVELES if d > c["total"]), None)
    if c["racha"]:
        arriba, grande = "Llevas", plural(c["racha"], "día seguido", "días seguidos")
    elif c["total"]:
        arriba, grande = "Ya sumaste", plural(c["total"], "día cumplido", "días cumplidos")
    else:
        arriba, grande = "Tu primer logro", "está a un día"
    nivel = (f"Nivel {nombre_nivel}, te {'falta' if faltan == 1 else 'faltan'} {plural(faltan, 'día', 'días')} para {siguiente}"
             if faltan else f"Nivel {nombre_nivel}, el más alto")
    st.html(f'<div class="nivel"><i>{icono}</i><div>{arriba}<b class="n-grande">{grande}</b>{nivel}</div></div>')
    if tarjetas:
        st.button("Crear tarjeta para Instagram", key="crear_tarjeta", type="primary", width="stretch", on_click=ver_tarjetas)

    falta = rec.META_RETO - c["mes"]
    texto = "¡Reto cumplido!" if falta <= 0 else f"Te {'falta' if falta == 1 else 'faltan'} {plural(falta, 'día', 'días')}"
    st.html(f'<div class="caja"><div class="fila-n"><b>Reto de {MESES_LARGOS[ahora.month - 1]}</b>'
            f'<b>{c["mes"]}/{rec.META_RETO}</b></div>{barra_html(c["mes"], rec.META_RETO)}'
            f'<div class="suave">{texto}</div></div>')

    por_fecha, vigente = menus_de(pid)
    meta_agua = (meta_agua_menu(por_fecha[vigente]) if por_fecha else None) or meta_agua_de(p)
    todas = rec.insignias(c["dias"], c["mejor"], dias_con_agua(pid, meta_agua), consultas_de(pid))
    ganadas = [x for x in todas if x[2] >= x[3]]
    st.subheader("Mis insignias")
    if ganadas:
        st.html('<div class="ganadas">' + "".join(f"<div><i>{e}</i>{n}</div>" for e, n, _, _ in ganadas[-4:]) + "</div>")
    proxima = max((x for x in todas if x[2] < x[3]), key=lambda x: x[2] / x[3], default=None)
    if proxima:
        e, n, a, m = proxima
        st.html(f'<div class="proxima">Tu próxima insignia<b>{e} {n}</b>Llevas {a} de {m}</div>')
    with st.expander(f"Ver las {len(todas)} insignias"):
        st.html('<div class="medallas">' + "".join(
            f'<div class="medalla{"" if n >= m else " falta"}"><i>{e}</i><div><b>{t}</b>'
            f'<span class="suave">{"Lograda" if n >= m else f"{n} de {m}"}</span></div></div>' for e, t, n, m in todas) + "</div>")
    with st.expander("¿Cómo se cuentan mis días?"):
        st.html(minis_html([("Racha", plural(c["racha"], "día", "días")),
                            ("Mejor racha", plural(c["mejor"], "día", "días")), ("Días cumplidos", c["total"])]))
        st.caption(
            "Un día cuenta cuando marcas al menos el 80% de tus comidas. "
            f"Cada {rec.DIAS_POR_DESCANSO} días de racha ganas un descanso: si un día no puedes, tu racha sigue. "
            f"¿Se te pasó registrar? En Inicio puedes anotar hasta {rec.DIAS_AL_DIA} días atrás. "
            + ("Tienes 1 descanso guardado." if c["descansos"] == 1 else f"Tienes {c['descansos']} descansos guardados.")
        )


def pac_citas(p: dict, pid: str, ahora: datetime):
    citas = citas_todas()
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
                actuales = citas_limpias(vivo("Citas"))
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
@por_version("Citas", "Mediciones")
def consultas_de(pid: str) -> int:
    """Días distintos con cita atendida o con medición (lo de antes de la app solo tiene medición)."""
    citas = citas_todas()
    atendidas = citas[(citas["id_paciente"] == pid) & (citas["estado"] == "atendida")]
    return len(set(atendidas["fecha"]) | {str(f.date()) for f in mediciones_de(pid)["fecha"]})


def alertas_seguimiento(pacientes: pd.DataFrame, citas: pd.DataFrame, ahora: datetime) -> list:
    """[(id, nombre, [motivos])] de pacientes activas que necesitan seguimiento."""
    if pacientes.empty:
        return []
    registro = leer("Registro")
    hace7 = str(ahora.date() - timedelta(days=6))
    marcaron = set() if registro.empty else set(registro.loc[registro["fecha"].apply(fecha_iso) >= hace7, "id_paciente"])
    citas_por = dict(tuple(citas.dropna(subset=["inicio"]).groupby("id_paciente"))) if not citas.empty else {}
    resultado = []
    for _, fila in pacientes.iterrows():
        if str(fila.get("activo", "")).upper() != "SI":
            continue
        pid = fila["id_paciente"]
        motivos = []
        suyas = citas_por.get(pid, citas.iloc[0:0])
        proxima = suyas[(suyas["estado"] == "agendada") & (suyas["inicio"] > ahora)]
        fechas = [*suyas.loc[suyas["estado"] == "atendida", "inicio"], *mediciones_de(pid)["fecha"]]
        if proxima.empty:
            if not fechas:
                motivos.append("sin consultas registradas")
            else:
                dias = (ahora - max(fechas)).days
                if dias > 30:
                    motivos.append(f"{dias} días sin cita")
        por_fecha, vigente = menus_de(pid)
        if not por_fecha:
            motivos.append("sin menú")
        else:
            dias_menu = (pd.Timestamp(ahora.date()) - vigente).days
            if dias_menu > 45:
                motivos.append(f"menú de hace {dias_menu} días")
            if pid not in marcaron:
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

        def reescribir(ws):
            ws.clear()
            ws.append_rows([["dia_semana", "hora"]] + filas, value_input_option="RAW")

        bd.con_hoja("Horarios", reescribir)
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
        .mark_bar(color=VERDE, cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=34)
        .encode(
            x=alt.X("mes:N", sort=alt.SortField("orden"), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("total:Q", title=None, axis=alt.Axis(format="$,.0f")),
            tooltip=[alt.Tooltip("mes:N", title="Mes"), alt.Tooltip("total:Q", title="Ingresos", format="$,.0f")],
        )
        .properties(height=220, background="transparent", padding={"left": 14, "right": 16, "top": 8, "bottom": 5})
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor="#6b7a70", labelFont="Fredoka",
                        gridColor="#E8EFE8",
                        domain=False, ticks=False)
    )
    st.altair_chart(grafica, width="stretch")

    precio = numero(st.secrets.get("precio_consulta", "")) or None
    metodos = ["Efectivo", "Transferencia", "Tarjeta"]

    # Citas atendidas sin pago
    citas = citas_todas()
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
                st.error("Elige al paciente y escribe el monto.")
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


# ================================================================ Panel: subir pacientes con su historial
COLUMNAS_IMPORTAR = {
    "Pacientes": [  # (encabezado en el Excel, columna del Sheet, ejemplo)
        ("Nombre completo", "nombre", "EJEMPLO Ana Pérez López"), ("Código (solo si ya tiene)", "codigo", ""),
        ("Teléfono", "telefono", "8112345678"), ("Correo", "correo", ""), ("Objetivo", "objetivo", "Bajar grasa"),
        ("Meta de peso (kg)", "meta_peso", 62), ("Fecha de nacimiento", "fecha_nacimiento", "15/03/1992"),
        ("Estatura (m)", "estatura_m", 1.62), ("Fecha en que inició", "fecha_alta", "10/02/2026"),
        ("Agua al día (ml)", "meta_agua", 2000),
    ],
    "Mediciones": [
        ("Nombre completo o código", "quien", "EJEMPLO Ana Pérez López"), ("Fecha", "fecha", "10/02/2026"),
        ("Peso (kg)", "peso_kg", 70.5), ("Circunferencia abdominal (cm)", "cintura_cm", 88),
        ("Cadera (cm)", "cadera_cm", 102), ("Grasa (%)", "grasa_pct", 34.2), ("Músculo (%)", "musculo_pct", 28.1),
        ("Notas para el paciente", "notas", ""),
    ],
}
# Hojas opcionales. "Registro diario" se lee si viene en el archivo, pero no sale en la plantilla:
# de antes de la app no hay comidas marcadas; sirve para pruebas o para traer datos de otra app.
OPCIONALES = {
    "Menus": [
        ("Nombre completo o código", "quien", "EJEMPLO Ana Pérez López"), ("Vigente desde", "fecha", "10/12/2026"),
        ("Día (o Todos)", "dia", "Todos"), ("Tiempo de comida", "comida", "Desayuno"),
        ("Platillo", "platillo", "2 huevos + 2 tortillas de maíz"), ("Kcal diarias", "kcal_dia", 1600),
    ],
    "Registro diario": [
        ("Nombre completo o código", "quien", ""), ("Fecha", "fecha", ""),
        ("Comidas cumplidas", "comidas", ""), ("Agua (ml)", "agua_ml", ""),
    ],
}
TODAS_HOJAS = {**COLUMNAS_IMPORTAR, **OPCIONALES}
# Fuera de estos límites se marca como duda en vez de subirlo
LIMITES = {"peso_kg": (20, 350), "meta_peso": (20, 350), "cintura_cm": (30, 250), "cadera_cm": (30, 250),
           "grasa_pct": (2, 75), "musculo_pct": (5, 75), "estatura_m": (1.0, 2.3), "meta_agua": (250, 8000), "kcal_dia": (600, 6000), "agua_ml": (0, 10000)}


def tabla_html(encabezados: list, filas: list) -> str:
    cab = "".join(f"<th>{html.escape(str(x))}</th>" for x in encabezados)
    cuerpo = "".join("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in f) + "</tr>" for f in filas)
    return f'<div class="lista"><table><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table></div>'


def excel_de(hojas: dict) -> bytes:
    """{hoja: (encabezados, filas)} -> archivo de Excel."""
    from io import BytesIO

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    for nombre, (encabezados, filas) in hojas.items():
        ws = wb.create_sheet(nombre)
        ws.append(encabezados)
        for f in filas:
            ws.append([re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x) if isinstance(x, str) else x for x in f])
            for c in ws[ws.max_row]:
                if c.data_type == "f":  # un texto que empieza con "=" es texto, no una fórmula
                    c.data_type = "s"
        for n, c in enumerate(ws[1], start=1):
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F6B3E")
            c.alignment = Alignment(wrap_text=True, vertical="center")
            largo = max(len(str(x)) for x in [encabezados[n - 1], *(f[n - 1] for f in filas)])
            ws.column_dimensions[get_column_letter(n)].width = min(max(14, largo + 2), 60)
        ws.freeze_panes = "A2"
    salida = BytesIO()
    wb.save(salida)
    return salida.getvalue()


def plantilla_importar() -> bytes:
    return excel_de({h: ([c[0] for c in cols], [[c[2] for c in cols]]) for h, cols in {**COLUMNAS_IMPORTAR, "Menus": OPCIONALES["Menus"]}.items()})


def fecha_excel(valor):
    """Fecha de Excel, 'DD/MM/AAAA' o 'AAAA-MM-DD'. Si no es clara, None (no se adivina)."""
    if isinstance(valor, datetime):
        return valor.date()
    t = str(valor).strip()
    for formato in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(t, formato).date()
        except ValueError:
            pass
    return None


def leer_importacion(archivo, pacientes: pd.DataFrame) -> dict:
    """Revisa el Excel. No escribe nada: separa lo que se puede subir de lo que tiene dudas."""
    libro = pd.read_excel(archivo, sheet_name=None, dtype=object)
    hojas_x = {sin_acentos(h): df for h, df in libro.items()}
    dudas, datos = [], {}
    for h, cols in TODAS_HOJAS.items():
        df = hojas_x.get(sin_acentos(h))
        if df is None:
            if h == "Pacientes":
                dudas.append((h, "—", "Falta esta hoja en el archivo."))
            datos[h] = []
            continue
        por_nombre = {normalizar_nombre(c): c for c in df.columns}
        faltan = [c[0] for c in cols if normalizar_nombre(c[0]) not in por_nombre]
        if faltan:
            dudas.append((h, 1, "No encontré estas columnas: " + ", ".join(faltan)))
        renglones = []
        for n, fila in df.iterrows():
            r = {}
            for titulo, campo, _ in cols:
                v = fila[por_nombre[normalizar_nombre(titulo)]] if normalizar_nombre(titulo) in por_nombre else ""
                v = "" if pd.isna(v) else v
                if isinstance(v, float) and v.is_integer() and campo in ("telefono", "codigo", "quien"):
                    v = int(v)
                r[campo] = v.strip() if isinstance(v, str) else v
            if any(str(v) != "" for v in r.values()) and not str(r[cols[0][1]]).upper().startswith("EJEMPLO"):
                renglones.append((n + 2, r))  # número de renglón como se ve en Excel
        datos[h] = renglones

    hoy = ahora_mx().date()

    def revisar(h, n, r, campos_num, campos_fecha):
        """Convierte números y fechas; lo que no cuadra se anota y regresa False."""
        bien = True
        titulo = {campo: t for t, campo, _ in TODAS_HOJAS[h]}
        for c in campos_num:
            if str(r[c]) == "":
                continue
            v = numero(r[c])
            if c == "estatura_m" and v and v > 3:
                v = v / 100  # la escribieron en cm
            lo, hi = LIMITES[c]
            if v is None or not lo <= v <= hi:
                dudas.append((h, n, f"{titulo[c]}: «{r[c]}» no parece correcto."))
                bien = False
            else:
                r[c] = round(v, 2)
        for c in campos_fecha:
            if str(r[c]) == "":
                continue
            f = fecha_excel(r[c])
            if f is None or f > hoy or f.year < 1920:
                dudas.append((h, n, f"{titulo[c]}: «{r[c]}» no es una fecha válida (usa DD/MM/AAAA)."))
                bien = False
            else:
                r[c] = str(f)
        return bien

    existentes, repetidos_app = {}, set()
    for _, x in pacientes.iterrows():
        clave = normalizar_nombre(x["nombre"])
        if clave in existentes:
            repetidos_app.add(clave)
        existentes[clave] = x["id_paciente"]
    codigos = set(pacientes["id_paciente"]) if not pacientes.empty else set()
    nombre_de = dict(zip(pacientes["id_paciente"], pacientes["nombre"])) if not pacientes.empty else {}

    nuevos, ya_estaban, vistos, malos = [], {}, set(), set()
    for n, r in datos["Pacientes"]:
        clave, codigo = normalizar_nombre(r["nombre"]), str(r["codigo"]).strip().upper()
        if codigo:
            if codigo not in codigos:
                dudas.append(("Pacientes", n, f"El código {codigo} no existe en la app."))
                malos.add(clave)
            else:
                ya_estaban[codigo] = nombre_de[codigo]
                existentes[clave] = codigo
                repetidos_app.discard(clave)
            continue
        if not clave:
            dudas.append(("Pacientes", n, "Falta el nombre."))
        elif clave in vistos:
            dudas.append(("Pacientes", n, f"«{r['nombre']}» está repetido en el archivo."))
        elif clave in repetidos_app:
            dudas.append(("Pacientes", n, f"En la app hay más de un «{r['nombre']}»: escribe su código."))
            malos.add(clave)
        elif clave in existentes:
            ya_estaban[existentes[clave]] = nombre_de[existentes[clave]]
        elif revisar("Pacientes", n, r, ("meta_peso", "estatura_m", "meta_agua"), ("fecha_nacimiento", "fecha_alta")):
            nuevos.append({**r, "clave": clave})
        else:
            malos.add(clave)
        vistos.add(clave)

    claves_nuevas = {x["clave"] for x in nuevos}
    previas = leer("Mediciones")
    ya_medidas = set(zip(previas["id_paciente"], previas["fecha"].apply(fecha_iso))) if not previas.empty else set()
    mediciones, omitidas, en_archivo = [], 0, set()

    def de_quien(h, n, r):
        """Código si ya está en la app, clave si es nuevo en este archivo, o None (y queda anotado)."""
        texto, clave = str(r["quien"]).strip().upper(), normalizar_nombre(r["quien"])
        if texto in codigos:
            quien = texto
        elif clave in claves_nuevas:
            quien = clave
        elif clave in repetidos_app:
            dudas.append((h, n, f"En la app hay más de un «{r['quien']}»: escribe su código."))
            return None
        elif clave in existentes:
            quien = existentes[clave]
        else:
            motivo = "tiene una duda en la hoja Pacientes" if clave in malos else "no está en la hoja Pacientes ni en la app"
            dudas.append((h, n, f"«{r['quien']}» {motivo}."))
            return None
        if str(r["fecha"]) == "":
            dudas.append((h, n, "Falta la fecha."))
            return None
        return quien

    for n, r in datos["Mediciones"]:
        quien = de_quien("Mediciones", n, r)
        if quien is None:
            continue
        medidas = ("peso_kg", "cintura_cm", "cadera_cm", "grasa_pct", "musculo_pct")
        if not revisar("Mediciones", n, r, medidas, ("fecha",)):
            continue
        if all(str(r[c]) == "" for c in medidas):
            dudas.append(("Mediciones", n, "No trae ninguna medida."))
        elif (quien, r["fecha"]) in ya_medidas:
            omitidas += 1
        elif (quien, r["fecha"]) in en_archivo:
            dudas.append(("Mediciones", n, f"«{r['quien']}» ya tiene otra medición con esa fecha en el archivo."))
        else:
            en_archivo.add((quien, r["fecha"]))
            mediciones.append({**r, "quien": quien})

    # --- Menús: si ya tiene uno con esa misma fecha, se respeta el de la app
    def claves_de(hoja_n, *cols):
        df = leer(hoja_n)
        if df.empty:
            return set()
        return set(zip(*[df[c].apply(fecha_iso) if c.startswith("fecha") else df[c] for c in ("id_paciente", *cols)]))

    con_menu, menus, casillas = claves_de("Menus", "fecha_inicio"), [], set()
    for n, r in datos["Menus"]:
        quien = de_quien("Menus", n, r)
        if quien is None or not revisar("Menus", n, r, ("kcal_dia",), ("fecha",)):
            continue
        dia = next((d for d in ["Todos", *DIAS] if sin_acentos(d) == sin_acentos(str(r["dia"] or "Todos").strip())), None)
        comida = next((c for c in [*ORDEN_COMIDAS, "Agua"] if sin_acentos(c) == sin_acentos(str(r["comida"]).strip())), None)
        if dia is None or comida is None:
            dudas.append(("Menus", n, f"No reconozco «{r['dia'] if dia is None else r['comida']}»."))
        elif not str(r["platillo"]).strip():
            dudas.append(("Menus", n, "Falta el platillo."))
        elif (quien, r["fecha"], dia, comida) in casillas:
            dudas.append(("Menus", n, f"Ya hay otro renglón para {comida}, {dia}, en ese menú."))
        elif (quien, r["fecha"]) in con_menu:
            omitidas += 1
        else:
            casillas.add((quien, r["fecha"], dia, comida))
            menus.append({"quien": quien, "fecha_inicio": r["fecha"], "dia": dia, "comida": comida, "titulo": "",
                          "platillo": str(r["platillo"]).strip(), "notas": "", "kcal_dia": r["kcal_dia"]})

    # --- Comidas marcadas y agua de cada día
    ya_reg, ya_agua, registros, aguas = claves_de("Registro", "fecha", "comida"), claves_de("Agua", "fecha"), [], []
    for n, r in datos["Registro diario"]:
        quien = de_quien("Registro diario", n, r)
        if quien is None or not revisar("Registro diario", n, r, ("agua_ml",), ("fecha",)):
            continue
        for nombre_c in [x.strip() for x in str(r["comidas"]).split(",") if x.strip()]:
            comida = next((c for c in ORDEN_COMIDAS[:-1] if sin_acentos(c) == sin_acentos(nombre_c)), None)
            if comida is None:
                dudas.append(("Registro diario", n, f"No reconozco «{nombre_c}»."))
            elif (quien, r["fecha"], comida) in ya_reg:
                omitidas += 1
            else:
                ya_reg.add((quien, r["fecha"], comida))
                registros.append({"quien": quien, "fecha": r["fecha"], "comida": comida, "kcal": ""})
        if r["agua_ml"]:
            if (quien, r["fecha"]) in ya_agua:
                omitidas += 1
            else:
                ya_agua.add((quien, r["fecha"]))
                aguas.append({"quien": quien, "fecha": r["fecha"], "ml": int(r["agua_ml"])})
    return {"nuevos": nuevos, "ya_estaban": ya_estaban, "mediciones": mediciones, "menus": menus,
            "registros": registros, "aguas": aguas, "omitidas": omitidas, "dudas": dudas}


def acceso_nuevo(p: dict) -> dict:
    """Lo que se guarda al dar acceso con el PIN temporal. Sin celular no hay acceso: se guarda un PIN imposible."""
    import secrets

    return {"contrasena": crear_hash(PIN_TEMPORAL if celular_de(p) else secrets.token_hex(16)), "cambiar_pwd": "SI"}


def subir_importacion(plan: dict):
    """Escribe pacientes, mediciones, menús y registros."""
    primera = {}
    for x in plan["mediciones"]:
        primera[x["quien"]] = min(primera.get(x["quien"], x["fecha"]), x["fecha"])
    vivos = vivo("Pacientes")
    ids = vivos["id_paciente"] if not vivos.empty else pd.Series(dtype=str)
    siguiente = int(siguiente_id(ids, "P")[1:])
    codigo_de, accesos, filas = {}, [], []
    for k, x in enumerate(plan["nuevos"]):
        pid = f"P{siguiente + k:03d}"
        codigo_de[x["clave"]] = pid
        accesos.append({"codigo": pid, "nombre": x["nombre"], "telefono": str(x["telefono"]), "id_paciente": pid})
        filas.append({
            "id_paciente": pid, "nombre": x["nombre"], "telefono": str(x["telefono"]), "correo": x["correo"],
            "objetivo": x["objetivo"],
            "fecha_alta": x["fecha_alta"] or primera.get(x["clave"], str(ahora_mx().date())), "activo": "SI",
            "meta_peso": x["meta_peso"], "fecha_nacimiento": x["fecha_nacimiento"], "estatura_m": x["estatura_m"],
            "meta_agua": x["meta_agua"] or 2000, "acepto_aviso": "", **acceso_nuevo(x),
        })
    if filas:
        agregar_filas("Pacientes", filas)
    # Antes de seguir: si fallaran las mediciones, la lista de accesos no se pierde
    st.session_state.importado = {"accesos": accesos, "mediciones": 0}
    for clave, hoja_n in (("mediciones", "Mediciones"), ("menus", "Menus"), ("registros", "Registro"), ("aguas", "Agua")):
        if not plan[clave]:
            continue
        orden = "fecha_inicio" if clave == "menus" else "fecha"
        agregar_filas(hoja_n, [
            {"id_paciente": codigo_de.get(x["quien"], x["quien"]), **{c: v for c, v in x.items() if c != "quien"}}
            for x in sorted(plan[clave], key=lambda x: (x["quien"], x[orden]))
        ])
        st.session_state.importado[clave] = len(plan[clave])
    st.session_state.importado["resumen"] = resumen_importar(plan)


def resumen_importar(plan: dict) -> str:
    menus = len({(x["quien"], x["fecha_inicio"]) for x in plan["menus"]})
    dias = len({(x["quien"], x["fecha"]) for x in plan["registros"] + plan["aguas"]})
    partes = []
    if plan["nuevos"]:
        partes.append(plural(len(plan["nuevos"]), "paciente nuevo", "pacientes nuevos"))
    if plan["mediciones"]:
        partes.append(plural(len(plan["mediciones"]), "medición", "mediciones"))
    if menus:
        partes.append(plural(menus, "menú", "menús"))
    if dias:
        partes.append(plural(dias, "día con comidas y agua", "días con comidas y agua"))
    if len(partes) < 2:
        return partes[0] if partes else "nada nuevo"
    return ", ".join(partes[:-1]) + " y " + partes[-1]


def mensaje_acceso(a: dict) -> str:
    dominio = os.environ.get("RAILWAY_PUBLIC_DOMAIN")  # Railway pone aquí la dirección de la app
    liga = f"https://{dominio}/" if dominio else str(st.secrets.get("url_app", "https://sofiagauna-nutricion.streamlit.app/"))
    return (f"Hola {str(a['nombre']).split()[0].title()}, ya puedes ver tu menú y tu progreso en la app: {liga}\n"
            f"Tu usuario: {usuario_de(a)} (los últimos 4 dígitos de tu celular)\nTu PIN temporal: {PIN_TEMPORAL}\n"
            "Al entrar te pedirá tu celular completo y crear tu propio PIN 🌿")


def mostrar_importado():
    hecho = st.session_state.importado
    st.success(f"Listo: {hecho['resumen']}." if "resumen" in hecho else
               "Se crearon los pacientes, pero no se terminó de subir lo demás. Sube el mismo archivo otra vez: no se duplica nada.")
    if hecho["accesos"]:
        st.caption("Su usuario son los últimos 4 dígitos de su celular y su PIN temporal es "
                   f"**{PIN_TEMPORAL}**. Mándales su acceso para que creen el suyo.")
        sin_cel = [a["nombre"] for a in hecho["accesos"] if not celular_de(a)]
        if sin_cel:
            st.warning("Sin celular de 10 dígitos no pueden entrar. Agrégalo en Editar paciente y luego toca "
                       f"Restablecer PIN: {', '.join(sin_cel)}.")
        st.download_button(
            "📥 Descargar accesos", excel_de({"Accesos": (
                ["Código", "Nombre", "Teléfono", "Usuario", "PIN temporal", "Mensaje"],
                [[a["codigo"], a["nombre"], a["telefono"], usuario_de(a), PIN_TEMPORAL, mensaje_acceso(a)]
                 for a in hecho["accesos"] if celular_de(a)],
            )}), file_name="accesos_pacientes.xlsx", key="bajar_accesos", type="primary",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        for a in hecho["accesos"]:
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(f"**{a['codigo']}** · {a['nombre']} · " + (f"usuario `{usuario_de(a)}`" if celular_de(a) else "sin celular"))
            enlace = link_whatsapp(a["telefono"], mensaje_acceso(a)) if celular_de(a) else None
            if enlace:
                c2.link_button("💬 Enviar acceso", enlace, width="stretch")
    if st.button("Terminé", key="cerrar_importado"):
        st.session_state.pop("importado")
        st.rerun()


def seccion_importar(pacientes: pd.DataFrame):
    if "importado" in st.session_state:
        mostrar_importado()
        return
    st.markdown("Crea de una vez a los pacientes que ya atiendes, con sus mediciones anteriores y su menú actual. "
                f"Entran con los últimos 4 dígitos de su celular y el PIN temporal {PIN_TEMPORAL}.")
    st.download_button("📄 Descargar plantilla", plantilla_importar(), file_name="plantilla_pacientes.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="plantilla_importar")
    archivo = st.file_uploader("Sube aquí la plantilla llena", type=["xlsx"], key="archivo_importar")
    if not archivo:
        return
    try:
        plan = leer_importacion(archivo, pacientes)
    except Exception:
        st.error("No pude leer el archivo. Usa la plantilla y guárdala como .xlsx.")
        return
    st.markdown(f"Listo para subir: **{resumen_importar(plan)}**.")
    if plan["nuevos"]:
        cuantas = pd.Series([x["quien"] for x in plan["mediciones"]], dtype=str).value_counts()
        st.html(tabla_html(["Nombre", "Teléfono", "Inició", "Mediciones"], [
            [x["nombre"], x["telefono"] or "—", x["fecha_alta"] or "con su primera medición", int(cuantas.get(x["clave"], 0))]
            for x in plan["nuevos"]]))
    if plan["ya_estaban"]:
        st.info("Ya están en la app, no se crean otra vez (solo se agrega lo que les falte): "
                + ", ".join(f"{n} ({c})" for c, n in plan["ya_estaban"].items()))
    if plan["omitidas"]:
        st.caption(f"{plural(plan['omitidas'], 'dato ya estaba guardado', 'datos ya estaban guardados')} y no se repite.")
    if plan["dudas"]:
        st.warning(f"{plural(len(plan['dudas']), 'renglón con duda', 'renglones con dudas')}: esto **no** se sube. "
                   "Corrígelo en el Excel y vuelve a subir el archivo; lo que ya se guardó no se duplica.")
        st.html(tabla_html(["Hoja", "Renglón", "Qué revisar"], plan["dudas"]))
    if any(plan[k] for k in ("nuevos", "mediciones", "menus", "registros", "aguas")) and st.button("Subir a la app", type="primary", key="subir_importar"):
        with st.spinner("Subiendo…"):
            subir_importacion(plan)
        st.rerun()


# ================================================================ Panel: inicio
@por_version("Registro", "Menus")
def cumplimiento_de(pids: tuple) -> dict:
    """{paciente: (comidas marcadas, comidas del plan, días con registro)} de los últimos 7 días, solo con menú."""
    hoy = ahora_mx().date()
    dias = [hoy - timedelta(days=n) for n in range(7)]
    recientes = {str(d) for d in dias}
    salida = {}
    for pid in pids:
        por_fecha, vigente = menus_de(pid)
        if not por_fecha:
            continue
        por_dia = comidas_por_dia(pid, vigente)
        plan = sum(por_dia[DIAS[d.weekday()]] for d in dias)
        r = de_paciente("Registro", pid)
        marcadas = {(f, c) for f, c in zip(r["fecha"].apply(fecha_iso), r["comida"]) if f in recientes} if not r.empty else set()
        salida[pid] = (len(marcadas), plan, len({f for f, _ in marcadas}))
    return salida


def pct(hechas: int, plan: int) -> int:
    return min(100, round(hechas / plan * 100)) if plan else 0


HOJAS_RESPALDO = ["Pacientes", "Mediciones", "Menus", "Registro", "Agua", "Respuestas", "Citas", "Pagos",
                  "NotasPrivadas", "Horarios", "Bloqueos"]
DIAS_RESPALDO = 7  # cada cuántos días se le recuerda


def archivo_respaldo() -> bytes:
    """Todo lo guardado, en un Excel con una hoja por cada pestaña. Los PIN no van, ni cifrados: se podrían adivinar."""
    bd._en_fila(bd._cargar, HOJAS_RESPALDO)  # lo más reciente, en una sola lectura
    hojas = {}
    for n in HOJAS_RESPALDO:
        t = leer(n).drop(columns="contrasena", errors="ignore")
        if len(t.columns):
            hojas[n] = (list(t.columns), [["" if pd.isna(v) else v for v in f] for f in t.astype(object).values.tolist()])
    return excel_de(hojas)


def ultimo_respaldo():
    r = leer("Respaldos")
    f = pd.to_datetime(r["fecha"], errors="coerce").dropna() if not r.empty else []
    return f.max().date() if len(f) else None


def anotar_respaldo(pacientes: int):
    agregar_filas("Respaldos", [{"fecha": ahora_mx().strftime("%Y-%m-%d %H:%M"), "pacientes": pacientes}], espera=False, quien="panel")


def cuadro_respaldo(ultimo, pacientes: int):
    with st.container(border=True):
        st.markdown("**💾 Respaldo de tus datos**  \n" + (
            f"Última copia: {ultimo:%d/%m/%Y}." if ultimo else "Aún no has descargado ninguna copia."))
        if st.button("Preparar respaldo", key="preparar_respaldo", width="stretch"):
            try:
                with st.spinner("Juntando todo…"):
                    st.session_state["respaldo"] = (archivo_respaldo(), f"respaldo_sofia_gauna_{ahora_mx():%Y-%m-%d}.xlsx")
            except Exception:
                st.session_state.pop("respaldo", None)
                st.error("No se pudo preparar. Revisa tu conexión e inténtalo otra vez.")
        if "respaldo" in st.session_state:
            datos, nombre = st.session_state["respaldo"]
            st.download_button("📥 Descargar respaldo (Excel)", datos, file_name=nombre, key="bajar_respaldo", type="primary",
                               width="stretch", on_click=anotar_respaldo, args=(pacientes,),
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            st.caption("Lleva datos de salud y tus notas privadas: guárdalo solo donde tú entres. "
                       "No incluye los PIN ni los archivos de menú que subiste.")


def panel_inicio(pacientes: pd.DataFrame, nombres: dict, telefonos: dict):
    ahora = ahora_mx()
    citas = citas_todas()
    agendadas = citas[citas["estado"] == "agendada"].dropna(subset=["inicio"])
    hoy = agendadas[agendadas["inicio"].dt.date == ahora.date()].sort_values("inicio")
    activas = pacientes[pacientes["activo"].astype(str).str.strip().str.upper() == "SI"]

    pagos = leer("Pagos")
    ingresos = 0.0
    if not pagos.empty:
        este_mes = pagos["fecha"].apply(fecha_iso).str[:7] == ahora.strftime("%Y-%m")
        ingresos = pd.to_numeric(pagos.loc[este_mes, "monto"], errors="coerce").fillna(0).sum()
    st.html(minis_html([("Citas hoy", len(hoy)), ("Pacientes activos", len(activas)),
                        ("Ingresos del mes", f"${ingresos:,.0f}")]))

    ultimo = ultimo_respaldo()
    # Cuando ya toca, sale arriba; si no, hasta abajo. Mientras lo descarga no cambia de lugar
    arriba = not pacientes.empty and (ultimo is None or (ahora.date() - ultimo).days >= DIAS_RESPALDO or "respaldo" in st.session_state)
    if arriba:
        cuadro_respaldo(ultimo, len(pacientes))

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
                + ("Cuando gustes agenda tu siguiente cita en la app 🌿" if CITAS_EN_APP else
                 "Cuando gustes escríbeme para agendar tu siguiente cita 🌿"),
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
        datos = cumplimiento_de(tuple(activas["id_paciente"]))
        if not datos:
            st.caption("Aparecerán aquí cuando tengan un menú asignado.")
        for pid_c, (hechas, plan, _) in sorted(datos.items(), key=lambda x: -pct(x[1][0], x[1][1])):
            st.html(f'<div class="caja"><div class="fila-n"><b>{html.escape(str(nombres.get(pid_c, pid_c)))}</b>'
                    f'<b>{pct(hechas, plan)}%</b></div>{barra_html(hechas, plan)}'
                    f'<div class="suave">{hechas} de {plan} comidas</div></div>')
    if not arriba:
        cuadro_respaldo(ultimo, len(pacientes))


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


def subir_menu(pid: str, nombre_pac: str):
    """Subir el menú ya hecho (PDF o imágenes) para que el paciente lo vea tal cual."""
    aviso = st.session_state.pop("aviso_archivo", None)
    if aviso:
        st.success(aviso)
    vuelta = st.session_state.get("vuelta_archivo", 0)  # al guardar cambia, para que el cuadro quede vacío
    subidos = st.file_uploader(
        f"Sube el menú de {nombre_pac}", type=["pdf", "png", "jpg", "jpeg"], accept_multiple_files=True,
        key=f"archivo_menu_{pid}_{vuelta}", help="Si es tu PDF de Canva, la app lee el menú. Las imágenes se guardan solo como archivo.")
    leido, como_menu, inicio = None, False, None
    if len(subidos or []) == 1 and subidos[0].name.lower().endswith(".pdf"):
        try:
            leido = leer_menu_pdf(subidos[0].getvalue())
        except Exception:
            leido = None
        if leido is None:
            st.info("No pude leer este PDF como tabla, así que se guardará solo como archivo.")
    if leido:
        suyo, elegido = set(normalizar_nombre(leido["paciente"]).split()), set(normalizar_nombre(nombre_pac).split())
        if suyo and elegido and not (suyo <= elegido or elegido <= suyo):
            st.warning(f"El archivo dice **{leido['paciente']}** y lo vas a guardar a **{nombre_pac}**. Revisa que sea el correcto.")
        como_menu = st.radio(
            "¿Cómo lo guardo?", ["Como menú de la app", "Solo el archivo"], horizontal=True, key=f"como_archivo_{pid}_{vuelta}",
        ) != "Solo el archivo"
        if como_menu:
            st.caption("El paciente podrá marcar sus comidas y tendrá su lista del súper. Si hay que corregir algo, "
                       "después de guardarlo lo cambias en **Capturar menú**.")
            if leido["dudas"]:
                st.warning("Revisa esto:\n" + "\n".join(f"- {d}" for d in leido["dudas"]))
            st.markdown("**Así lo leí. Compáralo con tu PDF:**")
            st.html(menu_semana_html(pd.DataFrame(leido["filas"])))
            inicio = st.date_input("Vigente a partir de", value=ahora_mx().date(), format="DD/MM/YYYY",
                                   key=f"inicio_archivo_{pid}_{vuelta}",
                                   help=f"El PDF dice {leido['fecha']}." if leido["fecha"] else None)
    if subidos and st.button(f"Guardar menú de {nombre_pac}", type="primary", width="stretch", key=f"guardar_archivo_{pid}"):
        try:
            with st.spinner("Guardando…"):
                if como_menu:
                    guardar_menu(pid, str(inicio), leido["filas"])
                    try:  # el archivo anterior ya no corresponde a este menú
                        for a in listar_subidos():
                            if a["id_paciente"] == pid:
                                bd.borrar_archivo(a["clave"])
                    except Exception:
                        pass
                else:
                    datos = preparar_archivo(subidos)
                    nombre = re.sub(r"\.(pdf|png|jpe?g)$", "", subidos[0].name, flags=re.I)[:120] + ".pdf"
                    bd.guardar_archivo(pid, nombre, datos)
        except ValueError as e:
            st.error(str(e))
        except Exception:
            st.error("No se pudo guardar. Revisa tu conexión e inténtalo otra vez.")
        else:
            bd.olvidar("archivos")
            st.session_state["vuelta_archivo"] = vuelta + 1
            if como_menu:  # para que Capturar menú muestre el nuevo
                st.session_state[f"ronda_menu_{pid}"] = st.session_state.get(f"ronda_menu_{pid}", 0) + 1
            st.session_state["aviso_archivo"] = (
                f"Listo. {nombre_pac} ya puede ver su menú." if not como_menu or inicio <= ahora_mx().date()
                else f"Listo. El menú de {nombre_pac} empieza el {inicio:%d/%m/%Y}.")
            st.rerun()

    archivo = pdf_de(pid, nombre_pac)
    if archivo:
        fecha_mod = pd.to_datetime(archivo["modifiedTime"]).tz_convert("America/Mexico_City")
        with st.container(border=True):
            st.markdown(f"**El paciente ve este archivo**  \n{archivo['name']} · {fecha_mod:%d/%m/%Y}")
            if st.toggle("Ver archivo", key=f"ver_archivo_{pid}"):
                mostrar_pdf(archivo, f"pdf_admin_{pid}")
            if archivo["id"].startswith("app:"):
                with st.expander("Quitar este archivo"):
                    st.caption("El paciente dejará de verlo.")
                    if st.button("Sí, quitarlo", key=f"quitar_archivo_{pid}"):
                        try:
                            bd.borrar_archivo(archivo["id"].removeprefix("app:"))
                        except Exception:
                            st.error("No se pudo quitar. Inténtalo otra vez.")
                        else:
                            bd.olvidar("archivos")
                            st.session_state["aviso_archivo"] = "Archivo quitado."
                            st.rerun()
    with st.expander("También puedes usar Google Drive"):
        correo_app = st.secrets["gcp_service_account"]["client_email"]
        st.markdown(
            f"""1. Pon el PDF en tu carpeta de menús de Drive, compartida (como Lector) con: `{correo_app}`
2. El nombre debe empezar con el **nombre completo** del paciente (*{nombre_pac or "NOMBRE"}. 10 octubre 2026*)
o con su **código** (*{pid} 10 octubre 2026*).

Si hay uno aquí y otro en Drive, el paciente ve el más reciente."""
        )
        if st.button("🔄 Buscar PDFs nuevos", key=f"buscar_pdf_{pid}"):
            bd.olvidar("pdfs")
            st.rerun()


@st.fragment  # escribir o marcar un cuadro solo recarga esta parte
def captura_menu(pid: str, nombre_pac: str, pacientes: pd.DataFrame):
    if bd.fallo("panel"):
        st.warning("No se guardó tu última marca. Revisa tu conexión y vuelve a ponerla.")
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
    marcar = None
    if version != "nuevo":
        marcar = st.segmented_control(
            "¿Qué le gustó al paciente?", [VERDE_GUSTO, ROJO_GUSTO], key=f"marcar_{pid}",
            help="Elige un color y toca el botón debajo de cada platillo. Se guarda solo y el paciente no lo ve.",
        )
        if marcar:
            st.caption(f"Toca {marcar.split()[0]} debajo de cada platillo. Para terminar, vuelve a tocar "
                       f"**{marcar[2:]}** aquí arriba.")
    filas = capturar_semana(actual, tiempos, k_menu, marcar)
    if marcar:
        import streamlit.components.v1 as components

        components.html(JS_MARCAR, height=0)
    for f in filas:
        f["kcal_dia"] = int(kcal_dia) if kcal_dia else ""
    st.button(
        "🧹 Vaciar todos los cuadros", key=f"vaciar_{k_menu}",
        on_click=vaciar_cuadros, args=(k_menu,),
        help="Deja la semana en blanco para escribir un menú nuevo desde cero",
    )

    agua_meta = meta_agua_menu(pd.DataFrame(filas)) if filas else None
    if agua_meta:
        st.caption(f"💧 Meta de agua en la app del paciente: **{ml_texto(agua_meta)}** al día")

    with st.expander("👀 Vista previa (como lo verá el paciente)"):
        if filas:
            contenido = tuple((f["dia"], f["comida"], f["platillo"], f["kcal_dia"]) for f in filas)
            st.html(bd.recordar(("previa", contenido), lambda: menu_semana_html(pd.DataFrame(filas))))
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
            guardar_menu(pid, str(inicio), filas)
            st.session_state[f"ronda_menu_{pid}"] = ronda + 1  # recargar los cuadros
            st.toast("Menú guardado ✅")
            st.rerun()

    if version != "nuevo":
        if st.toggle(
            f"🗑️ Borrar el menú guardado del {pd.to_datetime(version):%d/%m/%Y}",
            key=f"mostrar_borrar_menu_{k_menu}",
        ):
            st.warning(
                "Se borra ese menú de forma permanente. Si el paciente tiene un menú anterior, "
                "volverá a ver ese."
            )
            if st.button("Sí, borrar este menú", type="primary", key=f"borrar_menu_{k_menu}"):
                borrar_menu(pid, version)
                st.session_state[f"ronda_menu_{pid}"] = ronda + 1
                st.toast("Menú borrado")
                st.rerun()

    if version != "nuevo":
        fila_p = pacientes[pacientes["id_paciente"] == pid].iloc[0].to_dict()
        fecha_v = pd.to_datetime(version)
        con_color = bool(actual["gusto"].isin(list(COLOR_GUSTO)).any()) and st.checkbox(
            "Poner los colores en el PDF", key=f"color_pdf_{pid}", help="Si lo vas a enviar al paciente, déjalo sin marcar")
        try:
            pdf = bd.recordar(
                # Sin colores, marcar un platillo no cambia el PDF: no hay que volver a armarlo
                ("pdf_panel", pid, version, con_color, bd.version("Mediciones"), bd.version("Pacientes"),
                 tuple(map(tuple, (actual if con_color else actual.drop(columns="gusto")).to_numpy()))),
                lambda: menu_pdf(actual, fila_p, fecha_v, ultimo_peso(pid), con_color))
            st.download_button(
                f"📄 Descargar PDF del menú guardado ({fecha_v:%d/%m/%Y})", pdf,
                file_name=f"{nombre_pac.upper()}. {fecha_v:%d-%m-%Y}.pdf",
                mime="application/pdf", width="stretch", key=f"pdf_admin_menu_{pid}",
            )
        except ImportError:
            st.caption("Para el PDF instala: py -m pip install reportlab")


ACCIONES_PAC = ["📋 Lista", "➕ Dar de alta", "✏️ Editar", "📥 Subir Excel", "📝 Notas"]
POR_PAGINA = 15


def editar_desde_lista(pid: str):
    st.session_state["accion_pac"], st.session_state["pac_editar"] = "✏️ Editar", pid


def lista_pacientes(pacientes: pd.DataFrame):
    """Un renglón por paciente, con buscador y su botón de Editar."""
    if pacientes.empty:
        vacio("👥", "Aún no hay pacientes. Toca ➕ Dar de alta.")
        return
    buscar = ""
    if len(pacientes) > 6:
        buscar = st.text_input("Buscar paciente", placeholder="🔎 Busca por nombre, celular o código",
                               label_visibility="collapsed", key="buscar_pac")
    palabras, digitos = normalizar_nombre(buscar).split(), re.sub(r"\D", "", buscar)
    hallados = []
    for _, x in pacientes.iterrows():
        nombre = normalizar_nombre(x["nombre"])
        if (all(w in nombre for w in palabras) or x["id_paciente"] == buscar.strip().upper()
                or (len(digitos) >= 3 and digitos in celular_de(x))):
            hallados.append((nombre, x))
    hallados.sort(key=lambda h: h[0])
    st.caption(plural(len(hallados), "paciente", "pacientes") + (" con esa búsqueda" if buscar.strip() else ""))
    cuantos = POR_PAGINA if buscar.strip() else st.session_state.get("ver_pac", POR_PAGINA)
    for _, x in hallados[:cuantos]:
        pid, med_p = x["id_paciente"], mediciones_de(x["id_paciente"])
        desde = med_p["fecha"].min() if not med_p.empty else pd.to_datetime(fecha_iso(x.get("fecha_alta", "")), errors="coerce")
        if str(x["activo"]).strip().upper() != "SI":
            acceso = '<b class="no">Acceso desactivado</b>'
        elif not celular_de(x):
            acceso = '<b class="no">Falta su celular</b>'
        else:
            acceso = f"Usuario <b>{usuario_de(x)}</b>"
        datos = [acceso, html.escape(str(x.get("objetivo", "") or "").strip().capitalize()),
                 plural(len(med_p), "medición", "mediciones") if len(med_p) else "",
                 f"Desde {desde:%d/%m/%Y}" if not pd.isna(desde) else ""]
        with st.container(key=f"filapac_{pid}"):
            a, b = st.columns([6, 1], vertical_alignment="center")
            a.html(f'<div class="fp-nom">{html.escape(str(x["nombre"]))} <span>{pid}</span></div>'
                   f'<div class="fp-dat">{" · ".join(d for d in datos if d)}</div>')
            b.button("Editar", key=f"edpac_{pid}", on_click=editar_desde_lista, args=(pid,), width="stretch")
    if len(hallados) > cuantos:
        if buscar.strip():
            st.caption("Hay más. Escribe más letras para encontrarlo.")
        elif st.button(f"Ver más ({len(hallados) - cuantos})", key="ver_mas_pac", width="stretch"):
            st.session_state["ver_pac"] = cuantos + POR_PAGINA
            st.rerun()


def borrar_medicion(pid: str, m: pd.Series) -> int:
    """Borra solo ese renglón. Si se guardó dos veces igual, quita una y deja la otra."""
    def criterio(t):
        mask = _igual(t["id_paciente"], pid) & (t["fecha"].apply(fecha_iso) == f"{m['fecha']:%Y-%m-%d}")
        for c in METRICAS.values():
            if c in t.columns:
                v = a_numero(t[c])
                mask &= v.isna() if pd.isna(m[c]) else (v - m[c]).abs() < 0.001
        if "notas" in t.columns:
            mask &= t["notas"].astype(str).str.strip() == str(m.get("notas", "")).strip()
        return mask & (mask.cumsum() == 1)
    return bd.borrar_si("Mediciones", criterio)


def corregir_medicion(pid: str, med: pd.DataFrame):
    """Para cuando se capturó algo mal: corregir un dato o borrar la consulta completa."""
    with st.expander("✏️ Corregir o borrar una consulta"):
        med = med.iloc[::-1]
        firmas = {"|".join([f"{f['fecha']:%Y-%m-%d}", *(str(f[c]) for c in METRICAS.values()), str(i)]): i for i, f in med.iterrows()}

        def nombre(firma):
            f = med.loc[firmas[firma]]
            return f"{f['fecha']:%d/%m/%Y}" + (f" · {f['peso_kg']:g} kg" if not pd.isna(f["peso_kg"]) else "")

        if st.session_state.get(f"cual_med_{pid}") not in firmas:  # la que estaba elegida se corrigió o se borró
            st.session_state.pop(f"cual_med_{pid}", None)
        firma = st.selectbox("¿Cuál consulta?", list(firmas), format_func=nombre, key=f"cual_med_{pid}")
        m = med.loc[firmas[firma]]
        k = f"{pid}_{firma}"
        campos = [("Peso (kg)", "peso_kg"), ("Grasa (%)", "grasa_pct"), ("Músculo (%)", "musculo_pct"),
                  ("Circunferencia abdominal (cm)", "cintura_cm"), ("Cadera (cm)", "cadera_cm")]
        with st.form(f"form_med_{k}"):
            fecha = st.date_input("Fecha", value=m["fecha"].date(), format="DD/MM/YYYY", key=f"mfecha_{k}")
            cols = [*st.columns(3), *st.columns(2)]
            nuevos = {c: col.number_input(t, min_value=0.0, step=0.1, value=None if pd.isna(m[c]) else float(m[c]), key=f"m_{c}_{k}")
                      for col, (t, c) in zip(cols, campos)}
            notas = st.text_area("Notas que ve el paciente", value=str(m.get("notas", "") or ""), key=f"mnotas_{k}")
            guardar = st.form_submit_button("Guardar cambios", type="primary")
        if guardar and not nuevos["peso_kg"]:
            st.error("Al menos deja el peso. Si la consulta está mal completa, bórrala abajo.")
        elif guardar:
            cambios = {c: "" if v is None else v for c, v in nuevos.items()
                       if (v is None) != bool(pd.isna(m[c])) or (v is not None and abs(v - m[c]) > 0.0001)}
            if fecha != m["fecha"].date():
                cambios["fecha"] = str(fecha)
            if notas.strip() != str(m.get("notas", "") or "").strip():
                cambios["notas"] = notas.strip()
            try:
                if cambios:
                    bd.actualizar_celdas("Mediciones", int(firmas[firma]), cambios)
            except Exception:
                invalidar("Mediciones")
                st.error("No se pudo guardar. Espera un momento e inténtalo otra vez.")
            else:
                st.toast("Consulta corregida ✅" if cambios else "No cambiaste nada")
                st.rerun()

        # La casilla y el botón van en un formulario: llegan juntos y basta un clic
        with st.form(f"form_bmed_{k}"):
            seguro = st.checkbox(f"Sí, borrar la consulta del {nombre(firma)}", key=f"bmed_{k}")
            borrar = st.form_submit_button("🗑️ Borrar consulta")
        if borrar and not seguro:
            st.warning("Para borrarla, marca primero la casilla.")
        elif borrar:
            try:
                cuantas = borrar_medicion(pid, m)
            except Exception:
                invalidar("Mediciones")
                st.error("No se pudo borrar. Espera un momento e inténtalo otra vez.")
            else:
                if cuantas:
                    st.toast("Consulta borrada")
                else:
                    invalidar("Mediciones")
                    st.toast("Esa consulta ya había cambiado. Revisa la lista.")
                st.rerun()


def panel_nutriologa():
    col_titulo, col_act, col_salir = st.columns([7, 1, 1], vertical_alignment="center")
    with col_titulo:
        st.html(
            '<div class="saludo" style="margin:0;display:flex;align-items:center;gap:22px;flex-wrap:wrap">'
            + logo_horizontal() + '<div class="s-hola" style="margin-left:auto">Panel general</div></div>'
        )
    with col_act:
        if st.button("🔄", key="actualizar_panel", help="Volver a leer los datos del Google Sheet"):
            for hoja_n in ["Pacientes", "Mediciones", "Menus", "Horarios", "Citas", *HOJAS_NUEVAS]:
                invalidar(hoja_n)
            bd.olvidar("archivos")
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
        citas = citas_todas()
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
        # Las acciones van arriba: con muchos pacientes, abajo de la lista quedarían muy lejos
        ir = st.session_state.pop("ir_accion_pac", None)
        if ir or st.session_state.get("accion_pac") not in ACCIONES_PAC:
            st.session_state["accion_pac"] = ir or ACCIONES_PAC[0]
        accion = st.segmented_control("Pacientes", ACCIONES_PAC, key="accion_pac", label_visibility="collapsed") or ACCIONES_PAC[0]

        if accion == "📋 Lista":
            lista_pacientes(pacientes)

        if accion == "📥 Subir Excel":
            st.subheader("Subir pacientes con su historial")
            seccion_importar(pacientes)

        if accion == "➕ Dar de alta":
            st.subheader("Dar de alta paciente")
            with st.form(f"alta_{st.session_state.get('n_alta', 0)}"):  # al guardar cambia, para que quede en blanco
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
                meta_agua = c7.number_input("Agua al día (ml)", min_value=250, max_value=8000, step=250, value=2000)
                st.caption(f"Entrará con los últimos 4 dígitos de su celular y el PIN temporal **{PIN_TEMPORAL}**.")
                guardar = st.form_submit_button("Guardar paciente", type="primary")
            if guardar:
                if not nombre.strip() or not celular_de({"telefono": telefono}):
                    st.error("Escribe el nombre y el celular a 10 dígitos.")
                else:
                    ids = pacientes["id_paciente"] if not pacientes.empty else pd.Series(dtype=str)
                    nuevo = siguiente_id(ids, "P")
                    agregar_filas("Pacientes", [{
                        "id_paciente": nuevo,
                        "nombre": nombre.strip(),
                        "telefono": telefono.strip(),
                        "correo": correo.strip(),
                        "objetivo": objetivo.strip(),
                        "fecha_alta": str(ahora_mx().date()),
                        "activo": "SI",
                        "meta_peso": meta_peso if meta_peso else "",
                        "fecha_nacimiento": str(nacimiento) if nacimiento else "",
                        "estatura_m": estatura if estatura else "",
                        "meta_agua": meta_agua,
                        "acepto_aviso": "",
                        **acceso_nuevo({"telefono": telefono}),
                    }])
                    alta = {"id_paciente": nuevo, "nombre": nombre.strip(), "telefono": telefono}
                    enlace = link_whatsapp(telefono, mensaje_acceso(alta))
                    st.session_state.aviso_panel = (
                        f"**{nombre.strip()}** ya está en la app. Usuario: **{usuario_de(alta)}** · PIN temporal: **{PIN_TEMPORAL}**"
                        + (f"  \n[💬 Enviarle su acceso por WhatsApp]({enlace})" if enlace else ""))
                    st.session_state["ir_accion_pac"] = "📋 Lista"
                    st.session_state["n_alta"] = st.session_state.get("n_alta", 0) + 1
                    # Dejarla seleccionada en las demás pestañas
                    for clave in ("pac_med", "pac_menu", "pac_editar", "pac_notas"):
                        st.session_state[clave] = nuevo
                    st.rerun()

        if accion == "✏️ Editar":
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
                        "Agua al día (ml)", min_value=250, max_value=8000, step=250,
                        value=min(max(meta_agua_de(fila_p), 250), 8000),
                    )
                    guardar_datos = st.form_submit_button("Guardar datos", type="primary")
                if guardar_datos and tel_n.strip() != str(fila_p.get("telefono", "")).strip() and not celular_de({"telefono": tel_n}):
                    st.error("El celular debe tener 10 dígitos: con los últimos 4 entra a la app.")
                elif guardar_datos:
                    nuevos = {
                        "telefono": tel_n.strip(),
                        "objetivo": obj_n.strip(),
                        "fecha_nacimiento": str(nac_n) if nac_n else "",
                        "estatura_m": est_n if est_n else "",
                        "meta_peso": meta_n if meta_n else "",
                        "meta_agua": agua_n,
                    }
                    cambios = {c: v for c, v in nuevos.items() if str(v) != str(fila_p.get(c, ""))}
                    if not celular_de(fila_p) and celular_de(nuevos):  # apenas va a poder entrar
                        cambios.update(acceso_nuevo(nuevos))
                    if cambios:
                        bd.actualizar_celdas("Pacientes", idx, cambios)
                    st.toast("Datos guardados ✅")
                    st.rerun()

                if celular_de(fila_p):
                    st.markdown(f"**Acceso a la app** · Usuario: **{usuario_de(fila_p)}**")
                    c1, c2 = st.columns(2)
                    if c1.button(f"Restablecer PIN a {PIN_TEMPORAL}", key=f"gpwd_{pid}", width="stretch"):
                        bd.actualizar_celdas("Pacientes", idx, acceso_nuevo(fila_p))
                        for cuenta in (pid, f"confirmar {pid}"):
                            anotar_intento(cuenta, True)  # si estaba bloqueado, ya puede entrar
                        st.success(f"Listo. Entra con {usuario_de(fila_p)} y {PIN_TEMPORAL}, y ahí crea su PIN.")
                    enlace = link_whatsapp(fila_p.get("telefono", ""), mensaje_acceso(fila_p))
                    if enlace:
                        c2.link_button("💬 Enviar acceso", enlace, width="stretch")
                else:
                    st.warning("No tiene un celular de 10 dígitos, así que no puede entrar a la app. Agrégalo arriba y guarda.")
                activa = str(pacientes.loc[idx, "activo"]).upper() == "SI"
                if st.button("Desactivar acceso" if activa else "Activar acceso", key=f"act_{pid}"):
                    actualizar_celda("Pacientes", idx, "activo", "NO" if activa else "SI")
                    st.rerun()

                st.divider()
                if st.toggle("🗑️ Eliminar este paciente", key=f"mostrar_borrar_{pid}"):
                    nombre_p = str(fila_p.get("nombre", pid))
                    st.error(
                        f"Se borrará **{nombre_p}** de forma **permanente**: su ficha, mediciones, "
                        "menús, citas, registro de comidas y agua, y notas privadas. No se puede deshacer."
                    )
                    st.caption(
                        "Si solo quieres que ya no entre a la app, mejor usa **Desactivar acceso**: "
                        "así conservas su historial."
                    )
                    # En un formulario, el código y el botón llegan juntos: basta un solo clic
                    with st.form(f"form_borrar_{pid}", border=False):
                        borrar_pagos = st.checkbox(
                            "También borrar sus pagos (si no, se conservan para tus cuentas)",
                            value=False, key=f"borrar_pagos_{pid}",
                        )
                        confirmacion = st.text_input(
                            f"Para confirmar, escribe su código: {pid}", key=f"confirmar_borrar_{pid}"
                        )
                        eliminar = st.form_submit_button("Eliminar definitivamente", type="primary")
                    if eliminar and confirmacion.strip().upper() != pid:
                        st.warning(f"No se borró nada. El código no coincide: escribe **{pid}** y vuelve a tocar el botón.")
                    elif eliminar:
                        borradas = None
                        try:
                            with st.spinner("Eliminando…"):
                                borradas = eliminar_paciente(pid, borrar_pagos)
                        except Exception as e:
                            print("No se pudo eliminar", pid, repr(e))
                            invalidar("Pacientes")  # por si Google sí alcanzó a borrar
                            st.error("No se pudo eliminar: Google no respondió bien. Espera un minuto e intenta otra vez.")
                        if borradas is not None:
                            for clave in ("pac_med", "pac_menu", "pac_editar", "pac_notas"):
                                st.session_state.pop(clave, None)
                            st.session_state.aviso_panel = f"Se eliminó a **{nombre_p}** ({pid}) y sus datos."
                            st.session_state["ir_accion_pac"] = "📋 Lista"
                            st.rerun()

        if accion == "📝 Notas":
            st.caption("Notas privadas: solo tú las ves.")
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
            datos = cumplimiento_de((pid,)).get(pid)
            if datos:
                hechas, plan, con_registro = datos
                c1, c2, c3 = st.columns(3)
                c1.metric("Comidas marcadas (7 días)", hechas)
                c2.metric("Cumplimiento", f"{pct(hechas, plan)}%")
                c3.metric("Días con registro", con_registro)
                r = de_paciente("Registro", pid)
                if "despues" in r:
                    desde = str(ahora_mx().date() - timedelta(days=6))
                    tarde = int(((r["despues"].astype(str) == "SI") & (r["fecha"].apply(fecha_iso) >= desde)).sum())
                    if tarde:
                        st.caption(f"{tarde} de esas comidas las anotó días después, con «Ponte al día».")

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
                notas = st.text_area("Notas para el paciente (las verá en su app)")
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
                corregir_medicion(pid, med)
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
                nombre_exp = str(fila_p.get("nombre", pid)).strip()
                try:
                    st.download_button(
                        "📄 Descargar expediente (PDF)",
                        bd.recordar(("expediente", pid, str(ahora_mx().date()), bd.version("Mediciones"), bd.version("Pacientes")),
                                    lambda: expediente_pdf(fila_p.to_dict(), med)),
                        file_name=f"EXPEDIENTE {nombre_exp.upper()}. {ahora_mx():%d-%m-%Y}.pdf",
                        mime="application/pdf", width="stretch", key=f"pdf_expediente_{pid}",
                        help="Para imprimir o enviar al paciente. Lleva sus datos, avance, gráficas y mediciones; "
                             "no lleva tus notas privadas.",
                    )
                except ImportError:
                    st.caption("Para el PDF instala: py -m pip install reportlab")
                imagen_avance(pid, fila_p.to_dict(), med)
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
            sub_captura, sub_pdf = st.tabs(["✏️ Capturar menú", "📎 Subir archivo"])

            with sub_captura:
                captura_menu(pid, nombre_pac, pacientes)

            with sub_pdf:
                subir_menu(pid, nombre_pac)

    # ---------------------------------------------------------- Pagos
    with tab_pagos:
        seccion_pagos(pacientes, nombres)


# ================================================================ Arranque
_info, _libro = _credenciales_info()
bd.configurar(lambda: Credentials.from_service_account_info(_info, scopes=SCOPES), _libro,
                 ["Pacientes", "Menus", "Registro", "Agua", "Mediciones", "Citas", "Horarios", "Bloqueos", "Pagos", "NotasPrivadas", "Respuestas", "Respaldos"],
                 HOJAS_NUEVAS)
if st.session_state.get("admin"):
    panel_nutriologa()
elif "paciente" in st.session_state:
    paciente = st.session_state.paciente
    if str(paciente.get("cambiar_pwd", "")).strip().upper() == "SI":  # primero se confirma quién es
        pantalla_primer_pin()
    elif not str(paciente.get("acepto_aviso", "")).strip():
        pantalla_aviso()
    else:
        if bd.fallo(paciente["id_paciente"]):
            st.toast("No se guardó tu último cambio. Revisa tu conexión y vuelve a marcarlo.", icon="⚠️")
        vista_paciente()
else:
    bd.precargar()  # mientras escriben su contraseña, los datos ya vienen en camino
    try:
        listar_pdfs(espera=False)
        listar_subidos(espera=False)
    except Exception:
        pass
    pantalla_login()
