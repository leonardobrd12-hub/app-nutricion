"""
Tarjetas de Sofía Gauna, Nutrióloga, para historias de Instagram (1080 x 1920).

- calendario_png: los días que la paciente cumplió su menú en el mes.
- datos_cambio: antes y después, con dos fotos.
- estilos_foto y editor_html: una foto (su platillo o ella) con su avance. La tarjeta se arma
  en su celular; la foto no se sube ni se guarda en ningún lado.
El peso y las medidas solo salen si la paciente los elige (medidas); si no, nunca aparecen.
"""
import base64
import calendar
import json
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

VERSION = 10  # app.py revisa este número para no quedarse con una versión vieja en memoria
ANCHO, ALTO = 1080, 1920
VERDE, CREMA, MENTA = "#2F4A34", "#F7F5EF", "#CFE6D5"
SUAVE, GRIS, LINEA = "#4F6B57", "#6B7A70", "#5E8B6C"
GRAFITO, BLANCO, ACERO, NARANJA = "#171B1E", "#FFFFFF", "#A9B2B8", "#F28C28"  # diseño Grafito
MARINO, HIELO, ROJO = "#0F2238", "#8CCBF2", "#F0524F"  # diseños Marcador y Dorsal
ZONA_DORSAL, ZONA_DORSAL_CORTA = (70, 250, 940, 1060), (70, 250, 940, 900)
MARCA = "Sofía Gauna"
INSTAGRAM = "@sofy.nutriologa"  # sale debajo del nombre en todas las tarjetas

# Frase según los días cumplidos del mes: (desde cuántos días, frase). Puedes cambiar números y frases.
FRASES = [(0, "Empezando"), (3, "En marcha"), (8, "Constante"), (15, "Imparable"), (22, "Ejemplar")]
CARPETA = Path(__file__).parent
ZONA_ARCO = (150, 270, 780, 980)  # x, y, ancho y alto de la foto en el estilo Arco
ZONA_ARCO_CORTA = (150, 270, 780, 850)  # con resultados, para que quepan abajo

ALTO_COMPARTIR = 215  # px que ocupa boton_compartir_html en la página
# Una página web no puede entregarle la imagen a Instagram (eso solo lo hacen las apps instaladas): el botón abre la cámara
# de historias y la paciente elige la tarjeta de su galería. Solo sale en celulares.
AYUDA_INSTAGRAM = """
<details id="ig" hidden style="margin-top:4px;text-align:center"><summary style="font:500 14px Fredoka,-apple-system,BlinkMacSystemFont,sans-serif;
color:#1F5B3A;padding:10px;cursor:pointer">¿No ves Instagram al compartir?</summary>
<p style="font:13px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#4F6B57;margin:0 0 8px" class="s">En Compartir
elige <b>Guardar imagen</b> y luego toca aquí. Tu tarjeta será la más reciente de tu galería.</p>
<a href="instagram://story-camera" target="_blank" rel="noopener" style="display:block;box-sizing:border-box;width:100%;padding:12px 16px;
border-radius:999px;border:1px solid #2F4A34;background:#fff;color:#2F4A34;text-decoration:none;
font:700 16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif">Abrir Instagram</a></details>
<script>if (/iPhone|iPad|Android/i.test(navigator.userAgent)) document.getElementById("ig").hidden = false;</script>"""

# Colores para cuando la app está en modo oscuro
OSCURO = """<style>body,#a,.z,#ig .s{color:#CFE3D5!important}
.b.c,.e button[aria-pressed=false],#ig a{background:#26332C!important;color:#E4ECE6!important;border-color:#3D5045!important}
.b:not(.c),.e button[aria-pressed=true]{background:#6FA07E;border-color:#6FA07E;color:#10251A}
#c{background:#6FA07E!important;color:#10251A!important}</style>"""


def _ruta(nombre: str) -> str:
    """Busca el archivo en assets/ o junto a app.py."""
    en_assets = CARPETA / "assets" / nombre
    return str(en_assets if en_assets.exists() else CARPETA / nombre)


def _sans(tam: int, peso: str = "Regular"):
    try:
        return ImageFont.truetype(_ruta(f"Poppins-{peso}.ttf"), tam)
    except Exception:
        return ImageFont.load_default(tam)


def _bold(tam: int):
    return _sans(tam, "Bold")


def _titular(tam: int):
    try:
        f = ImageFont.truetype(_ruta("Lora-Variable.ttf"), tam)
        f.set_variation_by_axes([600])
        return f
    except Exception:
        return _sans(tam, "Medium")


def frase_del_mes(dias: int) -> str:
    return next((f for desde, f in reversed(FRASES) if dias >= desde), FRASES[0][1])


def _dias(n: int) -> str:
    return "1 día" if n == 1 else f"{n} días"


def _seguidos(racha: int) -> str:
    return "1 día seguido" if racha == 1 else f"{racha} días seguidos"


def _ajustar(d, texto, hacer_fuente, tam, ancho):
    """La fuente más grande (hasta tam) con la que el texto cabe en ese ancho."""
    f = hacer_fuente(tam)
    while d.textlength(texto, font=f) > ancho and tam > 24:
        tam -= 4
        f = hacer_fuente(tam)
    return f


def _hoja(d, x, y, alto, color):
    """La hoja del logo en un solo color; x es la orilla izquierda, y la de abajo. Regresa su ancho."""
    try:
        hoja = Image.open(_ruta("hoja_blanca.png")).convert("RGBA").getchannel("A")
        hoja = hoja.crop(hoja.getbbox())
    except Exception:
        return 0
    hoja = hoja.resize((round(hoja.width * alto / hoja.height), alto), Image.LANCZOS)
    d.bitmap((x, y - alto), hoja, fill=color)
    return hoja.width


def _marca(d, x, y, tam, color, derecha=False):
    """Hoja, nombre y usuario de Instagram; y es la línea base del nombre."""
    f = _titular(tam)
    largo = d.textlength(MARCA, font=f)
    f2 = _ajustar(d, INSTAGRAM, lambda t: _sans(t, "Medium"), round(tam * 0.68), largo + tam * 0.3)
    alto = round(tam * 1.7)
    if derecha:
        x -= round(alto * 0.52) + round(tam * 0.4) + largo
    ancho = _hoja(d, round(x), y + round(tam * 0.75), alto, color)
    x += ancho + round(tam * 0.4) if ancho else 0
    d.text((x, y), MARCA, font=f, fill=color, anchor="ls")
    d.text((x, y + round(tam * 0.8)), INSTAGRAM, font=f2, fill=color, anchor="ls")


def _medidas(d, x, y, ancho, medidas, color, suave):
    """Los resultados que eligió la paciente (máximo 3): [(valor, etiqueta)]. y es la línea base del encabezado."""
    d.text((x, y), "Desde que empecé mi plan", font=_sans(28), fill=suave, anchor="ls")
    paso = ancho / 3
    for i, (valor, etiqueta) in enumerate(medidas[:3]):
        cx = x + round(paso * i)
        d.text((cx, y + 60), valor, font=_ajustar(d, valor, _bold, 50, paso - 16), fill=color, anchor="ls")
        d.text((cx, y + 100), etiqueta, font=_sans(29), fill=suave, anchor="ls")


def _png(img) -> bytes:
    salida = BytesIO()
    img.convert("RGB").save(salida, "PNG")
    return salida.getvalue()


def calendario_png(nombre: str, anio: int, mes: int, nombre_mes: str, fechas: list, medidas=(), grafito=False) -> bytes:
    """fechas: los días en que cumplió su menú."""
    tinta, claro, apagado, acento, titular = (BLANCO, ACERO, "#7C868D", NARANJA, _bold) if grafito else (VERDE, SUAVE, GRIS, LINEA, _titular)
    img = Image.new("RGB", (ANCHO, ALTO), GRAFITO if grafito else CREMA)
    d = ImageDraw.Draw(img)
    cumplio = {f.day for f in fechas if (f.year, f.month) == (anio, mes)}
    n = len(cumplio)

    titulo = nombre_mes.capitalize()
    d.text((84, 400), titulo, font=_ajustar(d, titulo, titular, 150 if grafito else 176, 910), fill=tinta, anchor="ls")
    frase = f"Así cumplió {nombre} su plan este mes"
    d.text((90, 516), frase, font=_ajustar(d, frase, _sans, 44, 900), fill=claro, anchor="ls")

    semanas = calendar.Calendar(firstweekday=0).monthdayscalendar(anio, mes)
    paso = 130 if len(semanas) <= 5 else 110  # los meses de 6 semanas van un poco más juntos
    radio = 58 if len(semanas) <= 5 else 50

    def centro(c):
        return 144 + 132 * c

    for c, letra in enumerate("LMMJVSD"):
        d.text((centro(c), 626), letra, font=_sans(34, "Medium"), fill=claro, anchor="mm")
    # Los círculos se dibujan al triple y se reducen, para que el borde quede liso
    lado = radio * 2
    punto = Image.new("L", (lado * 3, lado * 3), 0)
    ImageDraw.Draw(punto).rounded_rectangle((0, 0, lado * 3 - 1, lado * 3 - 1), radius=54 if grafito else lado * 1.5, fill=255)
    punto = punto.resize((lado, lado), Image.LANCZOS)
    for fila, semana in enumerate(semanas):
        for c, dia in enumerate(semana):
            if not dia:
                continue
            x, y = centro(c), 722 + paso * fila
            if dia in cumplio:
                img.paste(NARANJA if grafito else VERDE, (x - radio, y - radio), punto)
            d.text((x, y), str(dia), font=_sans(44, "Bold" if dia in cumplio else "Regular"),
                   fill=(GRAFITO if grafito else "#FFFFFF") if dia in cumplio else apagado, anchor="mm")

    base = 1494 if medidas else 1562
    f = _bold(180 if medidas else 220)
    d.text((82, base), str(n), font=f, fill=tinta, anchor="ls")
    x = 82 + d.textlength(str(n), font=f) + 22
    d.text((x, base - 62), "día" if n == 1 else "días", font=_sans(48, "Medium"), fill=tinta, anchor="ls")
    d.text((x, base), "cumplidos" if n != 1 else "cumplido", font=_sans(48, "Medium"), fill=tinta, anchor="ls")
    d.text((990, base), frase_del_mes(n), font=_bold(50) if grafito else _titular(60), fill=acento, anchor="rs")
    if medidas:
        _medidas(d, 90, 1568, 900, medidas, tinta, claro)
    _marca(d, 90, 1764 if medidas else 1690, 46, tinta)
    return _png(img)


def _degradado(puntos, color):
    """Capa de un color cuya opacidad cambia de arriba a abajo. puntos: [(altura de 0 a 1, opacidad de 0 a 1)]."""
    columna = Image.new("L", (1, ALTO))
    for y in range(ALTO):
        t = y / (ALTO - 1)
        for (t0, a0), (t1, a1) in zip(puntos, puntos[1:]):
            if t0 <= t <= t1:
                columna.putpixel((0, y), round(255 * (a0 + (a1 - a0) * (t - t0) / (t1 - t0))))
                break
    img = Image.new("RGBA", (ANCHO, ALTO), color)
    img.putalpha(columna.resize((ANCHO, ALTO)))
    return img


def _estilo_recuadro(total, este_mes, racha, fecha, nombre, medidas):
    x, y, ancho, alto = (80, 1040, 920, 640) if medidas else (80, 1180, 920, 480)
    molde = Image.new("L", (ancho * 2, alto * 2), 0)
    ImageDraw.Draw(molde).rounded_rectangle((0, 0, ancho * 2 - 1, alto * 2 - 1), radius=96, fill=255)
    placa = Image.new("RGB", (ancho, alto), VERDE)
    d = ImageDraw.Draw(placa)
    _marca(d, 56, 90, 42, CREMA)
    d.text((ancho - 56, 90), fecha["corta"], font=_sans(28), fill=MENTA, anchor="rs")
    titulo = f"Día {total}, cumplido."
    d.text((54, 232), titulo, font=_ajustar(d, titulo, _titular, 92, ancho - 112), fill=CREMA, anchor="ls")
    d.line((56, 278, ancho - 56, 278), fill=LINEA, width=3)
    datos = [(str(este_mes), "este mes")]
    if racha:
        datos.append((str(racha), "seguido" if racha == 1 else "seguidos"))
    for (valor, etiqueta), cx in zip(datos, (56, 280)):
        d.text((cx, 368), valor, font=_bold(62), fill=CREMA, anchor="ls")
        d.text((cx, 418), etiqueta, font=_sans(32), fill=MENTA, anchor="ls")
    frase = frase_del_mes(este_mes)
    d.text((ancho - 56, 400), frase, font=_ajustar(d, frase, _titular, 58, 330), fill=MENTA, anchor="rs")
    if medidas:
        d.line((56, 452, ancho - 56, 452), fill=LINEA, width=3)
        _medidas(d, 56, 502, ancho - 112, medidas, CREMA, MENTA)
    img = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    img.paste(placa, (x, y), molde.resize((ancho, alto), Image.LANCZOS))
    return img


def _estilo_arco(total, este_mes, racha, fecha, nombre, medidas):
    img = Image.new("RGB", (ANCHO, ALTO), CREMA)
    x, y, w, h = ZONA_ARCO_CORTA if medidas else ZONA_ARCO
    dy = h - ZONA_ARCO[3]

    def arco(margen):  # figura del arco al doble, para que el borde quede liso
        m = Image.new("L", (ANCHO * 2, ALTO * 2), 0)
        dm = ImageDraw.Draw(m)
        x0, y0, x1, y1 = (x - margen) * 2, (y - margen) * 2, (x + w + margen) * 2, (y + h + margen) * 2
        dm.pieslice((x0, y0, x1, y0 + (x1 - x0)), 180, 360, fill=255)
        dm.rectangle((x0, y0 + (x1 - x0) // 2, x1, y1), fill=255)
        return m.resize((ANCHO, ALTO), Image.LANCZOS)

    img.paste(LINEA, (0, 0), arco(30))
    img.paste(CREMA, (0, 0), arco(25))
    d = ImageDraw.Draw(img)
    titulo = f"Día {total}, cumplido."
    d.text((122, 1414 + dy), titulo, font=_ajustar(d, titulo, _titular, 100, 836), fill=VERDE, anchor="ls")
    detalle = f"{_dias(este_mes)} este mes" + (f" · {_seguidos(racha)}" if racha else "")
    d.text((122, 1494 + dy), detalle, font=_ajustar(d, detalle, _sans, 40, 836), fill=SUAVE, anchor="ls")
    if medidas:
        _medidas(d, 122, 1446, 836, medidas, VERDE, SUAVE)
    _marca(d, 122, 1640, 46, VERDE)
    d.text((958, 1640), fecha["corta"], font=_sans(32), fill=SUAVE, anchor="rs")
    img.putalpha(ImageOps.invert(arco(0)))  # hueco por donde se ve la foto
    return img


def _estilo_portada(total, este_mes, racha, fecha, nombre, medidas):
    dy = -150 if medidas else 0  # con resultados, todo sube para dejarles lugar
    fondo = [(0, .72), (.3, 0), (.42, 0), (.62, .82), (1, .92)] if medidas else [(0, .72), (.3, 0), (.5, 0), (.72, .82), (1, .9)]
    img = _degradado(fondo, "#14251A")
    d = ImageDraw.Draw(img)
    d.text((68, 238), f"Edición de {fecha['mes']}", font=_sans(34, "Medium"), fill=CREMA, anchor="ls")
    d.text((1012, 238), f"Núm. {total}", font=_sans(34, "Medium"), fill=CREMA, anchor="rs")
    d.text((60, 424), "Mi plan", font=_ajustar(d, "Mi plan", _titular, 220, 956), fill=CREMA, anchor="ls")
    titulo = f"{nombre}, {frase_del_mes(este_mes).lower()}"
    d.text((68, 1330 + dy), titulo, font=_ajustar(d, titulo, _titular, 108, 944), fill=CREMA, anchor="ls")
    d.line((68, 1390 + dy, 1012, 1390 + dy), fill=MENTA, width=3)
    d.text((68, 1466 + dy), _dias(este_mes), font=_bold(44), fill=CREMA, anchor="ls")
    d.text((68, 1522 + dy), f"en {fecha['mes']}", font=_sans(40), fill=CREMA, anchor="ls")
    if racha:
        d.text((564, 1466 + dy), _dias(racha), font=_bold(44), fill=CREMA, anchor="ls")
        d.text((564, 1522 + dy), "seguido" if racha == 1 else "seguidos", font=_sans(40), fill=CREMA, anchor="ls")
    if medidas:
        _medidas(d, 68, 1450, 944, medidas, CREMA, MENTA)
    _marca(d, 68, 1650, 46, MENTA)
    return img


def _estilo_numero(total, este_mes, racha, fecha, nombre, medidas):
    dy = -150 if medidas else 0
    fondo = [(0, .6), (.26, 0), (.36, 0), (.64, .9), (1, 1)] if medidas else [(0, .6), (.26, 0), (.42, 0), (.72, .9), (1, 1)]
    img = _degradado(fondo, VERDE)
    d = ImageDraw.Draw(img)
    _marca(d, 80, 290, 52, CREMA)
    d.text((66, 1492 + dy), str(total), font=_ajustar(d, str(total), _bold, 400, 620), fill=CREMA, anchor="ls")
    d.text((80, 1572 + dy), "día cumplido" if total == 1 else "días cumplidos", font=_bold(54), fill=CREMA, anchor="ls")
    detalle = f"{este_mes} este mes" + (f", {_seguidos(racha)}" if racha else "")
    d.text((80, 1638 + dy), detalle, font=_ajustar(d, detalle, _sans, 40, 740), fill=MENTA, anchor="ls")
    d.text((1000, 1638 + dy), fecha["mini"], font=_sans(40), fill=MENTA, anchor="rs")
    d.text((1000, 1480 + dy), frase_del_mes(este_mes), font=_titular(56), fill=MENTA, anchor="rs")
    if medidas:
        _medidas(d, 80, 1570, 920, medidas, CREMA, MENTA)
    return img


def _corte(img, izquierda, derecha):
    """Bloque grafito con corte en diagonal y una franja naranja en la orilla. Al doble, para que el borde quede liso."""
    for color, sube in ((NARANJA, 18), (GRAFITO, 0)):
        m = Image.new("L", (ANCHO * 2, ALTO * 2), 0)
        ImageDraw.Draw(m).polygon([(0, (izquierda - sube) * 2), (ANCHO * 2, (derecha - sube) * 2),
                                   (ANCHO * 2, ALTO * 2), (0, ALTO * 2)], fill=255)
        img.paste(color, (0, 0), m.resize((ANCHO, ALTO), Image.LANCZOS))


def _estilo_grafito(total, este_mes, racha, fecha, nombre, medidas):
    """El más sobrio: foto en blanco y negro (eso lo hace el editor), corte diagonal y letra recta."""
    dy = -150 if medidas else 0
    img = Image.new("RGBA", (ANCHO, ALTO), GRAFITO + "00")
    _corte(img, 1030 + dy, 1210 + dy)
    d = ImageDraw.Draw(img)
    titulo = f"Día {total}"
    d.text((72, 1386 + dy), titulo, font=_ajustar(d, titulo, _bold, 230, 900), fill=BLANCO, anchor="ls")
    d.text((80, 1468 + dy), frase_del_mes(este_mes), font=_bold(58), fill=NARANJA, anchor="ls")
    detalle = f"{_dias(este_mes)} este mes" + (f", {_seguidos(racha)}" if racha else "")
    d.text((80, 1534 + dy), detalle, font=_ajustar(d, detalle, _sans, 40, 920), fill=ACERO, anchor="ls")
    if medidas:
        _medidas(d, 80, 1470, 920, medidas, BLANCO, ACERO)
    _marca(d, 80, 1660, 44, BLANCO)
    d.text((1000, 1660), fecha["corta"], font=_sans(30), fill=ACERO, anchor="rs")
    return img


def _estilo_marcador(total, este_mes, racha, fecha, nombre, medidas):
    """Como el marcador de un partido: los números en casillas."""
    x, y, ancho, alto = (60, 1010, 960, 680) if medidas else (60, 1190, 960, 500)
    placa = Image.new("RGB", (ancho, alto), MARINO)
    d = ImageDraw.Draw(placa)
    d.rectangle((0, 0, ancho, 84), fill=HIELO)
    d.text((ancho - 40, 57), fecha["mini"], font=_sans(34, "Medium"), fill=MARINO, anchor="rs")
    titulo = f"{nombre}, {frase_del_mes(este_mes).lower()}"
    d.text((40, 58), titulo, font=_ajustar(d, titulo, _bold, 42, 700), fill=MARINO, anchor="ls")
    casillas = [(str(total), "día cumplido" if total == 1 else "días cumplidos"), (str(este_mes), "este mes")]
    if racha:
        casillas.append((str(racha), "seguido" if racha == 1 else "seguidos"))
    paso = ancho / len(casillas)
    for i, (valor, etiqueta) in enumerate(casillas):
        cx = round(paso * (i + .5))
        d.text((cx, 246), valor, font=_ajustar(d, valor, _bold, 150, paso - 50), fill=BLANCO, anchor="ms")
        d.text((cx, 304), etiqueta, font=_sans(32), fill=HIELO, anchor="ms")
        if i:
            d.line((round(paso * i), 124, round(paso * i), 306), fill="#35506C", width=3)
    d.line((40, 346, ancho - 40, 346), fill="#35506C", width=3)
    if medidas:
        _medidas(d, 40, 400, ancho - 80, medidas, BLANCO, ACERO)
        d.line((40, 530, ancho - 40, 530), fill="#35506C", width=3)
    _marca(d, 40, alto - 78, 42, BLANCO)
    img = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    img.paste(placa, (x, y))
    return img


def _estilo_dorsal(total, este_mes, racha, fecha, nombre, medidas):
    """Foto en un marco oscuro y el número grande encima, como el de una playera."""
    x, y, w, h = ZONA_DORSAL_CORTA if medidas else ZONA_DORSAL
    img = Image.new("RGBA", (ANCHO, ALTO), GRAFITO)
    img.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    d = ImageDraw.Draw(img)
    base = y + h + 96
    f = _ajustar(d, str(total), _bold, 360, 600)
    d.text((76, base), str(total), font=f, fill=BLANCO, anchor="ls", stroke_width=16, stroke_fill=GRAFITO)
    cx = 76 + d.textlength(str(total), font=f) + 34
    d.text((cx, base - 52), "día" if total == 1 else "días", font=_sans(46, "Medium"), fill=BLANCO, anchor="ls")
    d.text((cx, base), "cumplido" if total == 1 else "cumplidos", font=_sans(46, "Medium"), fill=BLANCO, anchor="ls")
    d.text((80, base + 90), frase_del_mes(este_mes), font=_bold(56), fill=ROJO, anchor="ls")
    detalle = f"{_dias(este_mes)} este mes" + (f", {_seguidos(racha)}" if racha else "")
    d.text((80, base + 148), detalle, font=_ajustar(d, detalle, _sans, 38, 920), fill=ACERO, anchor="ls")
    if medidas:
        _medidas(d, 80, 1456, 920, medidas, BLANCO, ACERO)
    _marca(d, 80, 1660, 44, BLANCO)
    d.text((1000, 1660), fecha["corta"], font=_sans(30), fill=ACERO, anchor="rs")
    return img


def estilos_foto(total: int, este_mes: int, racha: int, fecha: dict, nombre: str, medidas=()) -> list:
    """
    Los diseños para poner sobre la foto: [{nombre, capa, zona}]. capa es una imagen transparente y zona,
    la parte de la tarjeta que cubre la foto. fecha: {"corta": "Mar 22 de diciembre", "mini": "22 dic", "mes": "diciembre"}.
    medidas: lo que ella eligió mostrar, [(valor, etiqueta)], ej. [("−2.0 kg", "peso")].
    """
    completa = (0, 0, ANCHO, ALTO)
    lista = [("Recuadro", _estilo_recuadro, completa), ("Arco", _estilo_arco, ZONA_ARCO_CORTA if medidas else ZONA_ARCO),
             ("Portada", _estilo_portada, completa), ("Número", _estilo_numero, completa),
             ("Grafito", _estilo_grafito, completa),
             ("Marcador", _estilo_marcador, completa),
             ("Dorsal", _estilo_dorsal, ZONA_DORSAL_CORTA if medidas else ZONA_DORSAL)]
    return [{"nombre": n, "zona": zona, "capa": hacer(total, este_mes, racha, fecha, nombre, medidas)}
            for n, hacer, zona in lista]


# ---------------------------------------------------------------- Antes y después
def _etiqueta(d, x, y, texto, fondo, color, derecha=False):
    """Letrero sobre la foto; x es la orilla y la de abajo."""
    f = _bold(38)
    ancho = round(d.textlength(texto, font=f)) + 52
    x = x - ancho if derecha else x
    d.rectangle((x, y - 72, x + ancho, y), fill=fondo)
    d.text((x + 26, y - 23), texto, font=f, fill=color, anchor="ls")


def _frase_plan(total):
    return f"{_dias(total)} cumpliendo mi plan" if total else "Con mi plan de alimentación"


def _cambio_lado(total, medidas):
    y1 = 1190 if medidas else 1330
    img = Image.new("RGBA", (ANCHO, ALTO), CREMA)
    d = ImageDraw.Draw(img)
    d.text((76, 382), "Mi cambio", font=_titular(136), fill=VERDE, anchor="ls")
    hueco = Image.new("L", (ANCHO * 2, ALTO * 2), 0)
    dh = ImageDraw.Draw(hueco)
    zonas = [(80, 450, 450, y1 - 450), (550, 450, 450, y1 - 450)]
    for (x, y, w, h), texto in zip(zonas, ("Antes", "Ahora")):
        dh.rounded_rectangle((x * 2, y * 2, (x + w) * 2, (y + h) * 2), radius=72, fill=255)
        d.text((x + w // 2, y1 + 66), texto, font=_sans(46, "Medium"), fill=VERDE, anchor="ms")
    img.putalpha(ImageOps.invert(hueco.resize((ANCHO, ALTO), Image.LANCZOS)))
    d = ImageDraw.Draw(img)
    frase = _frase_plan(total)
    d.text((80, y1 + 166), frase, font=_ajustar(d, frase, _titular, 56, 920), fill=LINEA, anchor="ls")
    if medidas:
        _medidas(d, 80, 1436, 920, medidas, VERDE, SUAVE)
    _marca(d, 80, 1660, 46, VERDE)
    return img, [("antes", zonas[0], None), ("ahora", zonas[1], None)]


def _cambio_diagonal(total, medidas):
    y1 = 1130 if medidas else 1260
    img = Image.new("RGBA", (ANCHO, ALTO), GRAFITO + "00")
    grande = Image.new("L", (ANCHO * 2, ALTO * 2), 0)
    ImageDraw.Draw(grande).polygon([(660 * 2, 0), (676 * 2, 0), (420 * 2, y1 * 2), (404 * 2, y1 * 2)], fill=255)
    img.paste(NARANJA, (0, 0), grande.resize((ANCHO, ALTO), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    d.rectangle((0, y1, ANCHO, ALTO), fill=GRAFITO)
    _etiqueta(d, 0, y1, "Antes", GRAFITO, ACERO)
    _etiqueta(d, ANCHO, y1, "Ahora", NARANJA, GRAFITO, derecha=True)
    d.text((74, y1 + 164), "Mi cambio", font=_bold(136), fill=BLANCO, anchor="ls")
    frase = _frase_plan(total)
    d.text((80, y1 + 240), frase, font=_ajustar(d, frase, _bold, 48, 920), fill=NARANJA, anchor="ls")
    if medidas:
        _medidas(d, 80, 1446, 920, medidas, BLANCO, ACERO)
    _marca(d, 80, 1660, 44, BLANCO)
    return img, [("antes", (0, 0, 668, y1), [(0, 0), (668, 0), (412, y1), (0, y1)]),
                 ("ahora", (412, 0, 668, y1), [(668, 0), (1080, 0), (1080, y1), (412, y1)])]


def _cambio_destacada(total, medidas):
    dy = -150 if medidas else 0
    fondo = [(0, .35), (.2, 0), (.48, 0), (.68, .88), (1, .96)] if medidas else [(0, .35), (.2, 0), (.56, 0), (.76, .88), (1, .96)]
    img = _degradado(fondo, "#14251A")
    d = ImageDraw.Draw(img)
    x, y, w, h = 80, 840 + dy, 270, 360  # abajo, para no tapar la cara
    d.rectangle((x - 12, y - 12, x + w + 11, y + h + 83), fill=CREMA)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(0, 0, 0, 0))
    d.text((x + w // 2, y + h + 56), "Antes", font=_bold(42), fill=VERDE, anchor="ms")
    d.text((74, 1440 + dy), "Ahora", font=_titular(170), fill=CREMA, anchor="ls")
    frase = _frase_plan(total)
    d.text((80, 1530 + dy), frase, font=_ajustar(d, frase, _sans, 46, 920), fill=MENTA, anchor="ls")
    if medidas:
        _medidas(d, 80, 1456, 920, medidas, CREMA, MENTA)
    _marca(d, 80, 1660, 46, CREMA)
    return img, [("ahora", (0, 0, ANCHO, ALTO), None), ("antes", (x, y, w, h), None)]


def datos_cambio(total, resultados) -> dict:
    """Lo que necesita editor_html para el antes y después. Los huecos van de atrás hacia adelante: (foto, zona, contorno)."""
    lista = [("Lado a lado", _cambio_lado, (80, 1436, 920), "oscuro"), ("Diagonal", _cambio_diagonal, (80, 1446, 920), "grafito"),
             ("Destacada", _cambio_destacada, (80, 1456, 920), "claro")]
    sin = [hacer(total, ()) for _, hacer, _, _ in lista]
    con = [hacer(total, [("", "")]) for _, hacer, _, _ in lista] if resultados else []
    with ThreadPoolExecutor(2) as hilos:
        capas = list(hilos.map(en_datos, [img for img, _ in sin + con])) + [""] * len(lista)
    return {"resultados": _piezas_resultados(resultados), "estilos": [
        {"nombre": n, "capa": capas[i], "capa2": capas[i + len(lista)], "huecos": sin[i][1],
         "huecos2": con[i][1] if con else None, "lugares": _lugares(*lugar), "tono": tono}
        for i, (n, _, lugar, tono) in enumerate(lista)]}


ALTO_EDITOR = 900  # px que ocupa editor_html con foto, sin contar los botones de resultados
ALTO_RESULTADOS = 235  # lo que ocupan esos botones en un celular


def pieza(ancho, alto, textos, base="#FFFFFF"):
    """Imagen transparente solo con textos: [(x, y, texto, fuente, color)], y es la línea base."""
    img = Image.new("RGBA", (ancho, alto), base + "00")
    d = ImageDraw.Draw(img)
    for x, y, texto, fuente, color in textos:
        d.text((x, y), texto, font=fuente, fill=color, anchor="ls")
    return img


def en_datos(img, calidad=None) -> str:
    """La imagen lista para ponerla en la página. Con calidad pesa menos (para fondos)."""
    salida = BytesIO()
    if calidad:
        img.convert("RGB").save(salida, "WEBP", quality=calidad)
    else:
        img.save(salida, "WEBP", lossless=True, method=1, quality=20)
    return "data:image/webp;base64," + base64.b64encode(salida.getvalue()).decode()


def _piezas_resultados(resultados) -> list:
    """Cada resultado dibujado por separado, para que ponerlo o quitarlo sea inmediato en el celular."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    lista = []
    for opcion, valor, etiqueta in resultados:
        f = _ajustar(d, valor, _bold, 50, 252)
        lista.append({"texto": f"{opcion} {valor}", **{
            tono: en_datos(pieza(300, 100, [(0, 46, valor, f, c1), (0, 86, etiqueta, _sans(29), c2)], c1))
            for tono, c1, c2 in (("claro", CREMA, MENTA), ("oscuro", VERDE, SUAVE), ("grafito", BLANCO, ACERO))}})
    return lista


def _lugares(x, y, ancho):
    return [[x + round(ancho / 3 * i), y + 14] for i in range(3)]


def datos_foto(total, este_mes, racha, fecha, nombre, resultados) -> dict:
    """Todo lo que necesita editor_html para la tarjeta con foto. resultados: [(opción, valor, etiqueta)]."""
    sin = estilos_foto(total, este_mes, racha, fecha, nombre)
    con = estilos_foto(total, este_mes, racha, fecha, nombre, [("", "")]) if resultados else sin
    lugares = {"Recuadro": (136, 1542, 808), "Arco": (122, 1446, 836), "Portada": (68, 1450, 944), "Número": (80, 1570, 920),
               "Grafito": (80, 1470, 920), "Marcador": (100, 1410, 880), "Dorsal": (80, 1456, 920)}

    with ThreadPoolExecutor(2) as hilos:  # se comprimen de dos en dos
        capas = list(hilos.map(en_datos, [e["capa"] for e in sin + (con if resultados else [])]))
    capas += [""] * (2 * len(sin) - len(capas))
    return {"resultados": _piezas_resultados(resultados), "estilos": [
        {"nombre": a["nombre"], "zona": a["zona"], "zona2": b["zona"], "capa": c1, "capa2": c2,
         "lugares": _lugares(*lugares[a["nombre"]]),
         "gris": a["nombre"] == "Grafito",
         "tono": {"Arco": "oscuro", "Grafito": "grafito", "Marcador": "grafito", "Dorsal": "grafito"}.get(a["nombre"], "claro")} for a, b, c1, c2 in zip(sin, con, capas, capas[len(sin):])]}


def datos_calendario(nombre, anio, mes, nombre_mes, fechas, resultados) -> dict:
    def capa(medidas, grafito):
        return en_datos(Image.open(BytesIO(calendario_png(nombre, anio, mes, nombre_mes, fechas, medidas, grafito))))

    return {"resultados": _piezas_resultados(resultados), "estilos": [
        {"nombre": n, "capa": capa((), g), "capa2": capa([("", "")], g) if resultados else "",
         "lugares": _lugares(90, 1568, 900), "tono": tono}
        for n, g, tono in (("Clásico", False, "oscuro"), ("Grafito", True, "grafito"))]}


# ---------------------------------------------------------------- Mi avance (la que manda la nutrióloga)
AVANCE = {
    "Colores": {"fondo": "#FFFFFF", "tinta": "#1D3327", "suave": "#55695D", "caja": "#DDEFD8", "numero": "#1F5B3A", "texto": "#1D3327",
                "linea": "#1F6B3E", "cuadros": ("#DCEEFB", "#FFF0B8", "#FFE4DB"), "c_tinta": "#1D3327", "c_suave": "#44584C", "marca": "#1F5B3A"},
    "Verde y negro": {"fondo": "#0F1311", "tinta": "#FFFFFF", "suave": "#A7B5AC", "caja": "#1F5B3A", "numero": "#FFFFFF", "texto": "#DDEFD8",
                      "linea": "#DDEFD8", "cuadros": ("#1D2420",) * 3, "c_tinta": "#DDEFD8", "c_suave": "#A7B5AC", "marca": "#FFFFFF"},
}


def _con_signo(v, unidad):
    return "Sin cambio" if abs(v) < 0.05 else f"{'−' if v < 0 else '+'}{abs(v):.1f}{unidad}"


def _avance(c, peso, medidas, periodo, cedula):
    """peso: [(días desde la primera, kg)]. medidas: hasta 3 de (nombre, inicio, actual, unidad)."""
    img = Image.new("RGB", (ANCHO, ALTO), c["fondo"])
    n = len(medidas)
    y1 = 1130 if n else 1440
    # Figuras al doble de tamaño, para que las curvas queden lisas
    capa = Image.new("RGBA", (ANCHO * 2, ALTO * 2))
    d2 = ImageDraw.Draw(capa)
    d2.rounded_rectangle((120, 1000, 2040, y1 * 2), radius=112, fill=c["caja"])
    w = (960 - 22 * (n - 1)) / n if n else 0
    xs = [60 + i * (w + 22) for i in range(n)]
    for x, color in zip(xs, c["cuadros"]):
        d2.rounded_rectangle((x * 2, 2320, (x + w) * 2, 2900), radius=96, fill=color)
    valores = [v for _, v in peso]
    bajo, alto, dias = min(valores), max(valores), peso[-1][0] or 1
    arriba, abajo = 850, y1 - 80
    pts = [(135 + 810 * x / dias, abajo - (abajo - arriba) * ((v - bajo) / (alto - bajo) if alto > bajo else 0.5)) for x, v in peso]
    d2.line([(x * 2, y * 2) for x, y in pts], fill=c["linea"], width=18, joint="curve")
    r = 26 if len(pts) < 16 else 16
    for x, y in pts:
        d2.ellipse((x * 2 - r, y * 2 - r, x * 2 + r, y * 2 + r), fill=c["linea"], outline=c["caja"], width=7)
    capa = capa.resize((ANCHO, ALTO), Image.LANCZOS)
    img.paste(capa, (0, 0), capa)

    d = ImageDraw.Draw(img)
    d.text((70, 370), "Mi avance", font=_bold(150), fill=c["tinta"], anchor="ls")
    d.text((78, 440), periodo, font=_sans(38), fill=c["suave"], anchor="ls")
    ini, fin = valores[0], valores[-1]
    cambio = _con_signo(fin - ini, " kg")
    d.text((108, 660), cambio, font=_ajustar(d, cambio, _bold, 136, 640), fill=c["numero"], anchor="ls")
    d.text((116, 724), f"De {ini:.1f} a {fin:.1f} kg", font=_sans(40, "Medium"), fill=c["texto"], anchor="ls")
    for (x, y), v in ((pts[0], ini), (pts[-1], fin)):
        d.text((x, y - 28), f"{v:.1f}", font=_bold(32), fill=c["numero"], anchor="ms")
    for x, (nombre, a, b, u) in zip(xs, medidas):
        d.text((x + 34, 1226), nombre, font=_ajustar(d, nombre, lambda k: _sans(k, "Medium"), 34, w - 50), fill=c["c_tinta"], anchor="ls")
        texto = _con_signo(b - a, u)
        d.text((x + 34, 1326), texto, font=_ajustar(d, texto, _bold, 60, w - 60), fill=c["c_tinta"], anchor="ls")
        d.text((x + 34, 1392), f"{a:g} a {b:g}{u}", font=_sans(30), fill=c["c_suave"], anchor="ls")
    _marca(d, 78, 1600, 46, c["marca"])
    d.text((1000, 1600), f"Céd. Prof. {cedula}", font=_sans(30), fill=c["suave"], anchor="rs")
    return img


def datos_avance(peso, medidas, periodo, cedula, emoji) -> dict:
    # El emoji lo dibuja el navegador, porque el servidor no tiene esa letra
    return {"resultados": [], "ayuda": False, "estilos": [
        {"nombre": n, "capa": en_datos(_avance(c, peso, medidas, periodo, cedula)), "emoji": [emoji, 905, 640, 150]} for n, c in AVANCE.items()]}


def editor_html(datos: dict, nombre_archivo: str, clave: str, con_foto: bool = True, maximo: int = 3) -> str:
    """
    Arma la tarjeta en el navegador del paciente: elegir resultados, diseño y foto es inmediato.
    La foto nunca sale de su celular. clave: su código, para que lo elegido no se mezcle con el de otra persona.
    """
    cambios = {"__DATOS__": json.dumps(datos), "__NOMBRE__": json.dumps(nombre_archivo), "__CLAVE__": json.dumps(clave),
               "__CON_FOTO__": json.dumps(con_foto), "__MAXIMO__": str(maximo)}
    pagina = EDITOR
    for marca, valor in cambios.items():
        pagina = pagina.replace(marca, valor.replace("</", "<\\/"))
    return pagina + (AYUDA_INSTAGRAM if datos.get("ayuda", True) else "") + AJUSTE


# Si el navegador lo permite, el recuadro toma justo el alto que necesita
AJUSTE = """<script>try {
  const marco = window.frameElement, mide = () => { marco.style.height = document.body.scrollHeight + 4 + "px"; };
  if (marco) { new ResizeObserver(mide).observe(document.body); mide(); }
} catch (_) {}</script>"""


EDITOR = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600&display=swap');
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;font:16px Fredoka,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#33433A;text-align:center}
.b{display:block;width:100%;padding:13px 16px;border-radius:999px;border:1px solid #1F6B3E;font:inherit;font-weight:700;
background:#1F6B3E;color:#fff;cursor:pointer;margin:0 0 10px;-webkit-appearance:none}
.c{background:#fff;color:#2F4A34;border-color:#C9D8C9}
.b:disabled{opacity:.45;cursor:default}
input[type=file]{position:absolute;width:1px;height:1px;opacity:0}
input[type=file]:focus-visible+label,.b:focus-visible,#v:focus-visible{outline:3px solid #7FA88A;outline-offset:2px}
#v{display:block;width:214px;height:380px;margin:4px auto 14px;border-radius:14px;box-shadow:0 3px 14px rgba(0,0,0,.18);background:#C3D8C7}
#v.lista{touch-action:none;cursor:grab}
.e{display:flex;gap:10px;margin:0 0 12px;padding:4px 3px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.e::-webkit-scrollbar{display:none}
.e button{flex:none;width:72px;padding:0;border:0;background:none;color:#55695D;font:inherit;font-size:12.5px;cursor:pointer;-webkit-appearance:none;touch-action:manipulation}
.e button:first-child{margin-left:auto}.e button:last-child{margin-right:auto}
.e canvas{display:block;width:64px;height:114px;margin:2px auto 7px;border-radius:11px;background:#C3D8C7;box-shadow:0 0 0 1px #C9D8C9}
.e button[aria-pressed=true]{color:#1F5B3A;font-weight:600}
.e button[aria-pressed=true] canvas{box-shadow:0 0 0 2px #fff,0 0 0 5px #1F6B3E}
.e button:focus-visible{outline:3px solid #7FA88A;outline-offset:2px;border-radius:12px}
.z{display:flex;align-items:center;gap:12px;font-size:14px;height:44px;margin-bottom:4px}
.z input{flex:1;accent-color:#1F6B3E;height:44px}
.r{text-align:left;margin:0 0 12px;background:#EFF6EC;border-radius:18px;padding:13px 14px}
.r p{margin:0 0 8px;font-size:15px}
.r .n{font-size:13px;color:#55695D;margin:8px 0 0}
.r div{display:flex;flex-wrap:wrap;gap:6px}
.r button{min-height:44px;padding:0 13px;border-radius:16px;border:1px solid #C9DCC6;background:#fff;color:#1F5B3A;font:inherit;
font-size:14.5px;cursor:pointer;-webkit-appearance:none;touch-action:manipulation}
.r button[aria-pressed=true]{background:#DDEFD8;border-color:#1F6B3E;font-weight:600}
.r button:focus-visible{outline:3px solid #7FA88A;outline-offset:2px}
.t{display:flex;gap:8px;position:relative}
.t.dos .b{padding:13px 4px;font-size:15px}
#h,#h2{text-align:left;background:#EFF6EC;border-radius:18px;padding:12px 16px;margin:0 0 10px;font-size:14.5px;line-height:1.4;color:#1D3327}
#h ol,#h2 ol{margin:0;padding-left:20px}
#h li+li,#h2 li+li{margin-top:5px}
.p{font-size:13.5px;color:#55695D;margin:0 0 4px}
.p button{border:0;background:none;font:inherit;font-weight:600;color:#1F5B3A;padding:12px 6px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.t{flex-wrap:wrap;gap:0 8px}.t .b{flex:1 1 40%;width:auto;padding:13px 6px}
.falta .t:not(.dos) #l,.t.dos #m{flex-basis:100%}
@media (pointer:coarse){#zl{display:none!important}}
.falta #c,.falta #d,.falta #zl,.falta #ig{display:none!important}
#d{border-color:transparent;margin-bottom:0}
#a{font-size:13px;color:#4F6B57;margin:0 0 8px}
#a:empty{display:none}
</style>
<canvas id="v" width="1080" height="1920" tabindex="0" aria-label="Vista previa de tu tarjeta. Con foto, muévela con el dedo o las flechas."></canvas>
<p id="a" role="status"></p>
<div class="e" id="e" role="group" aria-label="Diseño de la tarjeta"></div>
<label class="z" id="zl"><span id="zt">Acercar</span> <input type="range" id="z" min="1" max="3" step="any" value="1" disabled></label>
<div class="t" id="t"><input type="file" id="f" accept="image/*"><label class="b" for="f" id="l">Poner mi foto</label>
<input type="file" id="f2" accept="image/*" hidden><label class="b" for="f2" id="l2" hidden>Foto de ahora</label>
<button type="button" class="b c" id="m" aria-expanded="false" aria-controls="r" hidden>+ Mis resultados</button></div>
<div class="r" id="r" hidden><p id="rt">Elige cuáles quieres mostrar</p><div id="rb" role="group" aria-labelledby="rt"></div>
<p class="n" id="rn" role="status"></p></div>
<button class="b" id="c" disabled>Compartir</button>
<button class="b c" id="d" disabled>Descargar imagen</button>
<p class="p" id="pv">🔒 <span id="pt">Tu foto es privada: no sale de tu celular ni se guarda.</span><br><button type="button" id="q" aria-expanded="false" aria-controls="h">¿Cómo se usa?</button></p>
<div id="h2" hidden><ol><li>Toca <b>Foto de antes</b> y <b>Foto de ahora</b> para elegirlas.</li>
<li>Mueve cada una con un dedo. Con dos dedos la acercas o alejas.</li>
<li>Se ven mejor con la misma pose y buena luz.</li>
<li>Toca <b>Compartir</b> y elige Instagram.</li></ol></div>
<div id="h" hidden><ol><li>Toca <b>Poner mi foto</b> y usa la cámara o tu galería.</li>
<li>Muévela con un dedo. Con dos dedos la acercas o alejas.</li>
<li>Desliza los diseños y toca el que más te guste.</li>
<li>Toca <b>Compartir</b> y elige Instagram.</li></ol></div>
<script>
const $ = i => document.getElementById(i), v = $("v"), g = v.getContext("2d"), W = 1080, H = 1920;
const datos = __DATOS__, estilos = datos.estilos, conFoto = __CON_FOTO__, MAX = __MAXIMO__, clave = __CLAVE__;
// Lo elegido se recuerda mientras la app siga abierta, solo en este dispositivo
let memoria = {};
try { const p = window.parent; if (!p.__tarjeta || p.__tarjeta.clave !== clave) p.__tarjeta = {clave}; memoria = p.__tarjeta; } catch (_) {}
let elegidos = (memoria.elegidos || []).filter(t => datos.resultados.some(r => r.texto === t));
const imagen = src => { const i = new Image(); i.onload = () => cambia(); i.src = src; return i; };
const quien = t => datos.resultados.find(r => r.texto === t);
const dos = !!estilos[0].huecos;  // antes y después
const claves = dos ? ["antes", "ahora"] : ["foto"];
// Cada foto con su acomodo. activa: la que mueve el control de Acercar
const fotos = {};
claves.forEach(k => { fotos[k] = {foto: null, x: 0.5, y: 0.5, z: 1}; });
let activa = claves[0];
// Los lugares de la tarjeta donde va una foto, de atrás hacia adelante: [cuál, zona, contorno]
const huecos = (s = estilo) => dos ? (elegidos.length && s.huecos2) || s.huecos
  : [["foto", (elegidos.length && s.zona2) || s.zona || [0, 0, W, H], null]];
const faltan = () => claves.filter(k => !fotos[k].foto);
let estilo = estilos[0];
let listo = null, espera = 0, turno = 0, pedido = false;
const di = t => { $("a").textContent = t; };
// Silueta de una persona, para que se entienda que ahí va una foto
function silueta(g, zx, zy, zw, zh) {
  const u = Math.min(zw, zh * 0.8), cx = zx + zw / 2, cy = zy + zh * 0.4;
  g.fillStyle = "rgba(47,74,52,.22)";
  g.beginPath(); g.arc(cx, cy, u * 0.13, 0, 7); g.fill();
  g.beginPath(); g.ellipse(cx, cy + u * 0.42, u * 0.27, u * 0.24, 0, Math.PI, 0); g.fill();
}
function pinta() { pedido = false; pintaEn(g, estilo); }
function minis() {
  if (estilos.length > 1) estilos.forEach((s, i) => {
    const c = $("e").children[i].firstChild.getContext("2d");
    c.setTransform(c.canvas.width / W, 0, 0, c.canvas.height / H, 0, 0); c.imageSmoothingQuality = "high"; pintaEn(c, s);
  });
}
function pintaEn(g, estilo) {
  const dibuja = (i, x, y) => { if (i && i.complete && i.naturalWidth) g.drawImage(i, x, y); };
  g.fillStyle = "#C3D8C7"; g.fillRect(0, 0, W, H);
  if (conFoto) huecos(estilo).forEach(([k, [zx, zy, zw, zh], contorno]) => {
    const {foto, x, y, z} = fotos[k];
    g.save(); g.beginPath();
    if (contorno) contorno.forEach(q => g.lineTo(...q)); else g.rect(zx, zy, zw, zh);
    g.clip();
    if (foto) {
      const e = Math.max(zw / foto.width, zh / foto.height) * z, w = zw / e, h = zh / e;
      g.drawImage(foto, (foto.width - w) * x, (foto.height - h) * y, w, h, zx, zy, zw, zh);
    } else {  // todavía no hay foto
      g.fillStyle = k === "antes" ? "#A9C2AE" : "#C3D8C7"; g.fillRect(zx, zy, zw, zh);
      silueta(g, zx, zy, zw, zh);
    }
    if (foto && estilo.gris) {  // foto en blanco y negro
      g.globalCompositeOperation = "saturation"; g.fillStyle = "#808080"; g.fillRect(zx, zy, zw, zh);
    }
    g.restore();
  });
  const r = estilo.ranking;
  if (r) {  // tarjeta Mi progreso: el primero va en grande y los demás en la lista
    dibuja(estilo.img, 0, 0);
    dibuja(elegidos.length ? quien(elegidos[0]).iGrande : r.iGrande, 0, 560);
    const filas = [...elegidos.slice(1).map(t => quien(t).iFila), ...(elegidos.length ? r.iFijas2 : r.iFijas)].slice(0, 5);
    filas.forEach((f, i) => {
      dibuja(r.iNumeros[i], 0, 1060 + 98 * i); dibuja(f, 0, 1060 + 98 * i);
      if (i) { g.fillStyle = r.linea; g.fillRect(170, 1068 + 98 * i, 820, 1); }
    });
  } else {
    dibuja(elegidos.length ? estilo.img2 : estilo.img, 0, 0);
    elegidos.forEach((t, i) => dibuja(quien(t).tonos[estilo.tono], ...estilo.lugares[i]));
    if (estilo.emoji) {
      const [cual, ex, ey, tam] = estilo.emoji;
      g.save(); g.font = `${tam}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
      g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#000"; g.fillText(cual, ex, ey); g.restore();
    }
  }
}
// Deja lista la imagen final en cuanto el paciente suelta la foto: así Compartir abre al instante
function cambia() {
  if (!pedido) { pedido = true; requestAnimationFrame(pinta); }
  listo = null; $("c").disabled = $("d").disabled = true;
  const falta = conFoto && faltan().length > 0;
  document.body.classList.toggle("falta", falta);
  clearTimeout(espera);
  if (falta) { espera = setTimeout(minis, 120); return; }
  const mio = ++turno;
  espera = setTimeout(() => { pinta(); minis(); v.toBlob(b => {
    if (mio !== turno || !b) return;
    listo = new File([b], __NOMBRE__, {type: b.type});
    $("c").disabled = $("d").disabled = false;
  }, conFoto ? "image/jpeg" : "image/png", 0.92); }, 180);
}
estilos.forEach(s => {
  s.img = imagen(s.capa);
  if (s.capa2) s.img2 = imagen(s.capa2);
  if (s.ranking) {
    const r = s.ranking;
    r.iGrande = imagen(r.grande); r.iFijas = r.fijas.map(imagen); r.iFijas2 = r.fijas2.map(imagen); r.iNumeros = r.numeros.map(imagen);
  }
  const b = document.createElement("button");
  const mini = document.createElement("canvas"); mini.width = 192; mini.height = 342;
  b.type = "button"; b.append(mini, s.nombre); b.setAttribute("aria-pressed", s === estilo);
  b.addEventListener("click", () => {
    estilo = s; memoria.estilo = s.nombre;
    [...$("e").children].forEach(o => o.setAttribute("aria-pressed", o === b));
    $("e").scrollTo({left: b.offsetLeft - $("e").clientWidth / 2 + 34, behavior: "smooth"});
    cambia();
  });
  $("e").appendChild(b);
});
if (memoria.estilo) { const i = estilos.findIndex(s => s.nombre === memoria.estilo); if (i > 0) $("e").children[i].click(); }
if (dos) {
  $("t").classList.add("dos"); $("f2").hidden = $("l2").hidden = false; $("pt").textContent = "Tus fotos son privadas: no salen de tu celular ni se guardan.";
  $("l").textContent = "Foto de antes"; $("q").setAttribute("aria-controls", "h2");
}
if (!conFoto) { $("f").hidden = $("l").hidden = $("pv").hidden = $("zl").hidden = true; v.setAttribute("aria-label", "Vista previa de tu tarjeta"); di(""); }
$("e").hidden = estilos.length < 2;
$("q").addEventListener("click", () => {
  const ayuda = $(dos ? "h2" : "h"), abrir = ayuda.hidden;
  ayuda.hidden = !abrir; $("q").setAttribute("aria-expanded", abrir); $("q").textContent = abrir ? "Cerrar ayuda" : "¿Cómo se usa?";
});
datos.resultados.forEach(r => {
  if (r.claro) r.tonos = {claro: imagen(r.claro), oscuro: imagen(r.oscuro), grafito: imagen(r.grafito)};
  if (r.grande) { r.iGrande = imagen(r.grande); r.iFila = imagen(r.fila); }
  const b = document.createElement("button");
  b.type = "button"; b.textContent = r.texto;
  b.addEventListener("click", () => {
    if (elegidos.includes(r.texto)) elegidos = elegidos.filter(t => t !== r.texto);
    else if (elegidos.length >= MAX) { $("rn").textContent = `Caben ${MAX}: quita uno para poner otro.`; return; }
    else elegidos = [...elegidos, r.texto];
    memoria.elegidos = elegidos; marca(); cambia();
  });
  $("rb").appendChild(b);
});
$("m").addEventListener("click", () => {
  $("r").hidden = !$("r").hidden; $("m").setAttribute("aria-expanded", !$("r").hidden); marca();
});
function marca() {
  $("m").textContent = $("r").hidden ? (elegidos.length ? `Mis resultados (${elegidos.length})` : "+ Mis resultados") : "Listo";
  [...$("rb").children].forEach(b => b.setAttribute("aria-pressed", elegidos.includes(b.textContent)));
  $("rn").textContent = elegidos.length ? `${elegidos.length} de ${MAX} elegidos.` : `Elige hasta ${MAX}. Si no eliges ninguno, tu tarjeta no muestra peso ni medidas.`;
}
if (datos.resultados.length) { $("m").hidden = false; marca(); }
cambia();
function activar(k) {
  activa = k; $("z").value = fotos[k].z; $("z").disabled = !fotos[k].foto;
  if (dos) $("zt").textContent = `Acercar ${k}`;
}
function conLaFoto(k) {
  activar(k); v.className = "lista";
  $(k === "ahora" ? "l2" : "l").classList.add("c");
  $(k === "ahora" ? "l2" : "l").textContent = dos ? `Cambiar ${k}` : "Cambiar foto";
  const f = faltan();
  di(f.length ? `Falta tu foto de ${f[0]}.` : dos ? "Mueve cada foto con un dedo; con dos la acercas." : "Muévela con un dedo; con dos la acercas.");
  cambia();
}
if (dos) activar("antes");
const guardadas = memoria.fotos = memoria.fotos || {};
if (conFoto) claves.filter(k => guardadas[k]).forEach(k => {  // regresó de otra tarjeta: su foto sigue aquí
  const i = new Image();
  i.onload = () => {
    const c = document.createElement("canvas"); c.width = i.naturalWidth; c.height = i.naturalHeight;
    c.getContext("2d").drawImage(i, 0, 0);
    Object.assign(fotos[k], guardadas[k].lugar, {foto: c}); conLaFoto(k);
  };
  i.src = guardadas[k].src;
});
function recibe(entrada, k) {
  const archivo = entrada.files[0];
  if (!archivo) return;
  di("Preparando tu foto…");
  const url = URL.createObjectURL(archivo), img = new Image();
  img.onload = () => {
    // Copia más chica, para que moverla sea fluido aunque la foto sea enorme
    const n = Math.min(1, Math.max(W * 1.6 / img.naturalWidth, H * 1.6 / img.naturalHeight) * (dos ? 0.75 : 1));
    const c = document.createElement("canvas");
    c.width = Math.round(img.naturalWidth * n); c.height = Math.round(img.naturalHeight * n);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    URL.revokeObjectURL(url);
    fotos[k] = {foto: c, x: 0.5, y: 0.5, z: 1};
    try { guardadas[k] = {src: c.toDataURL("image/jpeg", 0.9), lugar: {}}; } catch (_) {}
    conLaFoto(k);
  };
  img.onerror = () => { URL.revokeObjectURL(url); di("No se pudo abrir esa foto. Prueba con otra en JPG o PNG."); };
  img.src = url;
  entrada.value = "";
}
$("f").addEventListener("change", () => recibe($("f"), claves[0]));
$("f2").addEventListener("change", () => recibe($("f2"), "ahora"));
function acomodo() {
  const {x, y, z} = fotos[activa];
  if (guardadas[activa]) guardadas[activa].lugar = {x, y, z};
  cambia();
}
$("z").addEventListener("input", () => { fotos[activa].z = +$("z").value; acomodo(); });
const limita = n => Math.min(1, Math.max(0, n));
function mueve(dx, dy) {  // en pixeles de la vista previa
  const p = fotos[activa], [, [, , zw, zh]] = huecos().find(q => q[0] === activa);
  if (!p.foto) return;
  const e = Math.max(zw / p.foto.width, zh / p.foto.height) * p.z, f = W / v.clientWidth / e;
  const sx = p.foto.width - zw / e, sy = p.foto.height - zh / e;
  if (sx > 1) p.x = limita(p.x - dx * f / sx);
  if (sy > 1) p.y = limita(p.y - dy * f / sy);
  acomodo();
}
// Qué foto está debajo del dedo
function tocada(e) {
  const r = v.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width, py = (e.clientY - r.top) * H / r.height;
  const h = [...huecos()].reverse().find(([, [zx, zy, zw, zh], contorno]) => {
    const c = new Path2D();
    if (contorno) contorno.forEach(q => c.lineTo(...q)); else c.rect(zx, zy, zw, zh);
    return g.isPointInPath(c, px, py);
  });
  return h && h[0];
}
if (conFoto) v.addEventListener("click", e => { const k = dos ? tocada(e) : "foto"; if (k && !fotos[k].foto) $(k === "ahora" ? "f2" : "f").click(); });
// Un dedo mueve la foto; dos dedos la acercan, la alejan y también la mueven
const dedos = new Map();
const medio = () => { const p = [...dedos.values()]; return [p.reduce((t, q) => t + q[0], 0) / p.length, p.reduce((t, q) => t + q[1], 0) / p.length]; };
const abertura = () => { const p = [...dedos.values()]; return p.length < 2 ? 0 : Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]); };
v.addEventListener("pointerdown", e => {
  if (dedos.size > 1) return;
  if (!dedos.size) {
    const k = dos ? tocada(e) : "foto";
    if (!k || !fotos[k].foto) return;
    if (k !== activa) activar(k);
  }
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  try { v.setPointerCapture(e.pointerId); } catch (_) {}
});
v.addEventListener("pointermove", e => {
  if (!dedos.has(e.pointerId)) return;
  const m = medio(), d = abertura();
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  const n = medio(), d2 = abertura();
  if (d > 10 && d2 > 10) $("z").value = fotos[activa].z = Math.min(3, Math.max(1, fotos[activa].z * d2 / d));
  mueve(n[0] - m[0], n[1] - m[1]);
});
["pointerup", "pointercancel"].forEach(t => v.addEventListener(t, e => { dedos.delete(e.pointerId); }));
v.addEventListener("keydown", e => {
  const p = {ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8]}[e.key];
  if (p && fotos[activa].foto) { e.preventDefault(); mueve(...p); }
});
$("c").addEventListener("click", async () => {
  if (!listo) return;
  if (!(navigator.canShare && navigator.canShare({files: [listo]}))) {
    di("Este navegador no permite compartir directo. Descarga la imagen y compártela desde ahí."); return;
  }
  try { await navigator.share({files: [listo]}); }
  catch (e) { if (e.name !== "AbortError") di("No se pudo abrir Compartir. Descarga la imagen y compártela desde ahí."); }
});
$("d").addEventListener("click", () => {
  if (!listo) return;
  const a = document.createElement("a"), url = URL.createObjectURL(listo);
  a.href = url; a.download = listo.name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
});
</script>"""


def boton_compartir_html(imagen: bytes, nombre_archivo: str, tipo: str, oscuro: bool = False) -> str:
    """Botón que abre el menú Compartir del celular (Instagram, WhatsApp, guardar imagen)."""
    datos = base64.b64encode(imagen).decode()
    suave = "#9FB3A6" if oscuro else SUAVE
    return f"""
<button id="c" style="width:100%;padding:13px 16px;border:none;border-radius:999px;background:{VERDE};color:#fff;
font:700 16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;cursor:pointer">Compartir</button>
<div id="a" role="status" style="font:13px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:{suave};
margin-top:6px;text-align:center"></div>
<script>
const bin = atob("{datos}"), bytes = Uint8Array.from(bin, ch => ch.charCodeAt(0));
const archivo = new File([bytes], {json.dumps(nombre_archivo)}, {{type: {json.dumps(tipo)}}});
const aviso = document.getElementById("a");
document.getElementById("c").addEventListener("click", async () => {{
  if (!(navigator.canShare && navigator.canShare({{files: [archivo]}}))) {{
    aviso.textContent = "Este navegador no permite compartir directo. Descarga la imagen y compártela desde ahí.";
    return;
  }}
  try {{ await navigator.share({{files: [archivo]}}); }}
  catch (e) {{ if (e.name !== "AbortError") aviso.textContent = "No se pudo abrir Compartir. Descarga la imagen y compártela desde ahí."; }}
}});
</script>""" + (OSCURO if oscuro else "") + AYUDA_INSTAGRAM
