"""
Tarjetas de Sofía Gauna, Nutrióloga, para historias de Instagram (1080 x 1920).

- calendario_png: los días que la paciente cumplió su menú en el mes.
- estilos_foto y editor_html: una foto (su platillo o ella) con su avance. La tarjeta se arma
  en su celular; la foto no se sube ni se guarda en ningún lado.
El peso y las medidas solo salen si la paciente los elige (medidas); si no, nunca aparecen.
"""
import base64
import calendar
import json
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

VERSION = 3  # app.py revisa este número para no quedarse con una versión vieja en memoria
ANCHO, ALTO = 1080, 1920
VERDE, CREMA, MENTA = "#2F4A34", "#F7F5EF", "#CFE6D5"
SUAVE, GRIS, LINEA = "#4F6B57", "#6B7A70", "#5E8B6C"
MARCA = "Sofía Gauna"

# Frase según los días cumplidos del mes: (desde cuántos días, frase). Puedes cambiar números y frases.
FRASES = [(0, "Empezando"), (3, "En marcha"), (8, "Constante"), (15, "Imparable"), (22, "Ejemplar")]
CARPETA = Path(__file__).parent
ZONA_ARCO = (150, 270, 780, 980)  # x, y, ancho y alto de la foto en el estilo Arco
ZONA_ARCO_CORTA = (150, 270, 780, 850)  # con resultados, para que quepan abajo

ALTO_COMPARTIR = 215  # px que ocupa boton_compartir_html en la página
# Una página web no puede entregarle la imagen a Instagram (eso solo lo hacen las apps instaladas): el botón abre la cámara
# de historias y la paciente elige la tarjeta de su galería. Solo sale en celulares.
AYUDA_INSTAGRAM = """
<div id="ig" hidden style="border-top:1px solid #C9D8C9;margin-top:6px;padding-top:10px;text-align:center">
<p style="font:13px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#4F6B57;margin:0 0 8px" class="s">¿No ves Instagram? En Compartir
elige <b>Guardar imagen</b> y luego toca aquí. Tu tarjeta será la más reciente de tu galería.</p>
<a href="instagram://story-camera" target="_blank" rel="noopener" style="display:block;box-sizing:border-box;width:100%;padding:12px 16px;
border-radius:999px;border:1px solid #2F4A34;background:#fff;color:#2F4A34;text-decoration:none;
font:700 16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif">Abrir Instagram</a></div>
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
    """Hoja, nombre y NUTRIÓLOGA; y es la línea base del nombre."""
    f, f2 = _titular(tam), _sans(round(tam * 0.42), "Medium")
    alto = round(tam * 1.7)
    if derecha:
        x -= round(alto * 0.52) + round(tam * 0.4) + d.textlength(MARCA, font=f)
    ancho = _hoja(d, round(x), y + round(tam * 0.75), alto, color)
    x += ancho + round(tam * 0.4) if ancho else 0
    d.text((x, y), MARCA, font=f, fill=color, anchor="ls")
    for ch in "NUTRIÓLOGA":
        d.text((x, y + round(tam * 0.68)), ch, font=f2, fill=color, anchor="ls")
        x += d.textlength(ch, font=f2) + tam * 0.13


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


def _png_transparente(img) -> bytes:
    salida = BytesIO()
    img.save(salida, "PNG")
    return salida.getvalue()


def calendario_png(nombre: str, anio: int, mes: int, nombre_mes: str, fechas: list, medidas=()) -> bytes:
    """fechas: los días en que cumplió su menú."""
    img = Image.new("RGB", (ANCHO, ALTO), CREMA)
    d = ImageDraw.Draw(img)
    cumplio = {f.day for f in fechas if (f.year, f.month) == (anio, mes)}
    n = len(cumplio)

    titulo = nombre_mes.capitalize()
    d.text((84, 400), titulo, font=_ajustar(d, titulo, _titular, 176, 910), fill=VERDE, anchor="ls")
    frase = f"Así cumplió {nombre} su plan este mes"
    d.text((90, 516), frase, font=_ajustar(d, frase, _sans, 44, 900), fill=SUAVE, anchor="ls")

    semanas = calendar.Calendar(firstweekday=0).monthdayscalendar(anio, mes)
    paso = 130 if len(semanas) <= 5 else 110  # los meses de 6 semanas van un poco más juntos
    radio = 58 if len(semanas) <= 5 else 50

    def centro(c):
        return 144 + 132 * c

    for c, letra in enumerate("LMMJVSD"):
        d.text((centro(c), 626), letra, font=_sans(34, "Medium"), fill=SUAVE, anchor="mm")
    # Los círculos se dibujan al triple y se reducen, para que el borde quede liso
    lado = radio * 2
    punto = Image.new("L", (lado * 3, lado * 3), 0)
    ImageDraw.Draw(punto).ellipse((0, 0, lado * 3 - 1, lado * 3 - 1), fill=255)
    punto = punto.resize((lado, lado), Image.LANCZOS)
    for fila, semana in enumerate(semanas):
        for c, dia in enumerate(semana):
            if not dia:
                continue
            x, y = centro(c), 722 + paso * fila
            if dia in cumplio:
                img.paste(VERDE, (x - radio, y - radio), punto)
            d.text((x, y), str(dia), font=_sans(44, "Bold" if dia in cumplio else "Regular"),
                   fill="#FFFFFF" if dia in cumplio else GRIS, anchor="mm")

    base = 1494 if medidas else 1562
    f = _bold(180 if medidas else 220)
    d.text((82, base), str(n), font=f, fill=VERDE, anchor="ls")
    x = 82 + d.textlength(str(n), font=f) + 22
    d.text((x, base - 62), "día" if n == 1 else "días", font=_sans(48, "Medium"), fill=VERDE, anchor="ls")
    d.text((x, base), "cumplidos" if n != 1 else "cumplido", font=_sans(48, "Medium"), fill=VERDE, anchor="ls")
    d.text((990, base), frase_del_mes(n), font=_titular(60), fill=LINEA, anchor="rs")
    if medidas:
        _medidas(d, 90, 1568, 900, medidas, VERDE, SUAVE)
    _marca(d, 90, 1764 if medidas else 1690, 46, VERDE)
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


def estilos_foto(total: int, este_mes: int, racha: int, fecha: dict, nombre: str, medidas=()) -> list:
    """
    Los diseños para poner sobre la foto: [{nombre, capa, zona}]. capa es un PNG transparente y zona,
    la parte de la tarjeta que cubre la foto. fecha: {"corta": "Mar 22 de diciembre", "mini": "22 dic", "mes": "diciembre"}.
    medidas: lo que ella eligió mostrar, [(valor, etiqueta)], ej. [("−2.0 kg", "peso")].
    """
    completa = (0, 0, ANCHO, ALTO)
    lista = [("Recuadro", _estilo_recuadro, completa), ("Arco", _estilo_arco, ZONA_ARCO_CORTA if medidas else ZONA_ARCO),
             ("Portada", _estilo_portada, completa), ("Número", _estilo_numero, completa)]
    return [{"nombre": n, "zona": zona, "capa": _png_transparente(hacer(total, este_mes, racha, fecha, nombre, medidas))}
            for n, hacer, zona in lista]


ALTO_EDITOR = 880  # px que ocupa editor_html con foto, sin contar los botones de resultados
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
        img.save(salida, "WEBP", lossless=True, method=2)
    return "data:image/webp;base64," + base64.b64encode(salida.getvalue()).decode()


def _piezas_resultados(resultados) -> list:
    """Cada resultado dibujado por separado, para que ponerlo o quitarlo sea inmediato en el celular."""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    lista = []
    for opcion, valor, etiqueta in resultados:
        f = _ajustar(d, valor, _bold, 50, 252)
        lista.append({"texto": f"{opcion} {valor}", **{
            tono: en_datos(pieza(300, 100, [(0, 46, valor, f, c1), (0, 86, etiqueta, _sans(29), c2)], c1))
            for tono, c1, c2 in (("claro", CREMA, MENTA), ("oscuro", VERDE, SUAVE))}})
    return lista


def _lugares(x, y, ancho):
    return [[x + round(ancho / 3 * i), y + 14] for i in range(3)]


def datos_foto(total, este_mes, racha, fecha, nombre, resultados) -> dict:
    """Todo lo que necesita editor_html para la tarjeta con foto. resultados: [(opción, valor, etiqueta)]."""
    sin = estilos_foto(total, este_mes, racha, fecha, nombre)
    con = estilos_foto(total, este_mes, racha, fecha, nombre, [("", "")]) if resultados else sin
    lugares = {"Recuadro": (136, 1542, 808), "Arco": (122, 1446, 836), "Portada": (68, 1450, 944), "Número": (80, 1570, 920)}

    def capa(png):
        return en_datos(Image.open(BytesIO(png)))

    return {"resultados": _piezas_resultados(resultados), "estilos": [
        {"nombre": a["nombre"], "zona": a["zona"], "zona2": b["zona"], "capa": capa(a["capa"]),
         "capa2": capa(b["capa"]) if resultados else "", "lugares": _lugares(*lugares[a["nombre"]]),
         "tono": "oscuro" if a["nombre"] == "Arco" else "claro"} for a, b in zip(sin, con)]}


def datos_calendario(nombre, anio, mes, nombre_mes, fechas, resultados) -> dict:
    def capa(medidas):
        return en_datos(Image.open(BytesIO(calendario_png(nombre, anio, mes, nombre_mes, fechas, medidas))))

    return {"resultados": _piezas_resultados(resultados), "estilos": [
        {"nombre": "Mi mes", "capa": capa(()), "capa2": capa([("", "")]) if resultados else "",
         "lugares": _lugares(90, 1568, 900), "tono": "oscuro"}]}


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
    return pagina + AYUDA_INSTAGRAM + AJUSTE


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
.b{display:block;width:100%;padding:13px 16px;border-radius:999px;border:1px solid #2F4A34;font:inherit;font-weight:700;
background:#2F4A34;color:#fff;cursor:pointer;margin:0 0 10px;-webkit-appearance:none}
.c{background:#fff;color:#2F4A34;border-color:#C9D8C9}
.b:disabled{opacity:.45;cursor:default}
input[type=file]{position:absolute;width:1px;height:1px;opacity:0}
input[type=file]:focus-visible+label,.b:focus-visible,canvas:focus-visible{outline:3px solid #7FA88A;outline-offset:2px}
canvas{display:block;width:236px;height:420px;margin:4px auto 10px;border-radius:14px;box-shadow:0 3px 14px rgba(0,0,0,.18);background:#C3D8C7}
canvas.lista{touch-action:none;cursor:grab}
.e{display:flex;gap:6px;margin:0 0 10px}
.e button{flex:1;min-width:0;height:44px;padding:0 2px;border-radius:999px;border:1px solid #C9D8C9;background:#fff;color:#2F4A34;
font:inherit;font-size:13px;font-weight:700;cursor:pointer;-webkit-appearance:none}
.e button[aria-pressed=true]{background:#2F4A34;color:#fff;border-color:#2F4A34}
.e button:focus-visible{outline:3px solid #7FA88A;outline-offset:2px}
.z{display:flex;align-items:center;gap:12px;font-size:14px;height:44px;margin-bottom:4px}
.z input{flex:1;accent-color:#2F4A34;height:44px}
.r{text-align:left;margin:0 0 12px}
.r p{margin:0 0 8px;font-size:15px}
.r .n{font-size:13px;color:#55695D;margin:8px 0 0}
.r div{display:flex;flex-wrap:wrap;gap:6px}
.r button{min-height:44px;padding:0 13px;border-radius:16px;border:1px solid #C9DCC6;background:#fff;color:#1F5B3A;font:inherit;
font-size:14.5px;cursor:pointer;-webkit-appearance:none;touch-action:manipulation}
.r button[aria-pressed=true]{background:#DDEFD8;border-color:#1F6B3E;font-weight:600}
.r button:focus-visible{outline:3px solid #7FA88A;outline-offset:2px}
.t{display:flex;gap:8px;position:relative}
.t #l{flex:1}
.t #q{flex:none;width:48px;padding:0;font-size:19px}
#h{text-align:left;background:#EFF6EC;border-radius:18px;padding:12px 16px;margin:0 0 10px;font-size:14.5px;line-height:1.4;color:#1D3327}
#h ol{margin:0;padding-left:20px}
#h li+li{margin-top:5px}
#a{font-size:13px;color:#4F6B57;min-height:36px;margin:0}
</style>
<div class="r" id="r" hidden><p id="rt">¿Quieres agregar tus resultados?</p><div id="rb" role="group" aria-labelledby="rt"></div>
<p class="n" id="rn" role="status"></p></div>
<div class="t" id="t"><input type="file" id="f" accept="image/*"><label class="b" for="f" id="l">Tomar o elegir foto</label>
<button type="button" class="b c" id="q" aria-expanded="false" aria-controls="h" aria-label="Ayuda para poner tu foto">?</button></div>
<div id="h" hidden><ol><li>Toca <b>Tomar o elegir foto</b> y usa la cámara o tu galería.</li>
<li>Muévela con un dedo. Con dos dedos la acercas o alejas.</li>
<li>Elige el diseño y, si quieres, tus resultados.</li>
<li>Toca <b>Compartir</b> y elige Instagram.</li></ol></div>
<div class="e" id="e" role="group" aria-label="Diseño de la tarjeta"></div>
<canvas id="v" width="1080" height="1920" tabindex="0" aria-label="Vista previa de tu tarjeta. Con foto, muévela con el dedo o las flechas."></canvas>
<label class="z" id="zl">Acercar <input type="range" id="z" min="1" max="3" step="any" value="1" disabled></label>
<button class="b" id="c" disabled>Compartir</button>
<button class="b c" id="d" disabled>Descargar imagen</button>
<p id="a" role="status">Tu foto no sale de tu celular: la tarjeta se arma aquí mismo.</p>
<script>
const $ = i => document.getElementById(i), v = $("v"), g = v.getContext("2d"), W = 1080, H = 1920;
const datos = __DATOS__, estilos = datos.estilos, conFoto = __CON_FOTO__, MAX = __MAXIMO__, clave = __CLAVE__;
// Lo elegido se recuerda mientras la app siga abierta, solo en este dispositivo
let memoria = {};
try { const p = window.parent; if (!p.__tarjeta || p.__tarjeta.clave !== clave) p.__tarjeta = {clave}; memoria = p.__tarjeta; } catch (_) {}
let elegidos = (memoria.elegidos || []).filter(t => datos.resultados.some(r => r.texto === t));
const imagen = src => { const i = new Image(); i.onload = () => cambia(); i.src = src; return i; };
const dibuja = (i, x, y) => { if (i && i.complete && i.naturalWidth) g.drawImage(i, x, y); };
const quien = t => datos.resultados.find(r => r.texto === t);
const zona = () => (elegidos.length && estilo.zona2) || estilo.zona || [0, 0, W, H];
let estilo = estilos[0];
let foto = null, x = 0.5, y = 0.5, listo = null, espera = 0, turno = 0, pedido = false;
const di = t => { $("a").textContent = t; };
function pinta() {
  pedido = false;
  const [zx, zy, zw, zh] = zona();
  g.fillStyle = "#C3D8C7"; g.fillRect(0, 0, W, H);
  if (foto) {
    const e = Math.max(zw / foto.width, zh / foto.height) * $("z").value, w = zw / e, h = zh / e;
    g.drawImage(foto, (foto.width - w) * x, (foto.height - h) * y, w, h, zx, zy, zw, zh);
  }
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
    elegidos.forEach((t, i) => dibuja(quien(t)[estilo.tono === "claro" ? "iClaro" : "iOscuro"], ...estilo.lugares[i]));
  }
}
// Deja lista la imagen final en cuanto el paciente suelta la foto: así Compartir abre al instante
function cambia() {
  if (!pedido) { pedido = true; requestAnimationFrame(pinta); }
  if (conFoto && !foto) return;
  if (foto) { memoria.lugar = [x, y]; memoria.zoom = $("z").value; }
  listo = null; $("c").disabled = $("d").disabled = true;
  const mio = ++turno;
  clearTimeout(espera);
  espera = setTimeout(() => { pinta(); v.toBlob(b => {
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
  b.type = "button"; b.textContent = s.nombre; b.setAttribute("aria-pressed", s === estilo);
  b.addEventListener("click", () => {
    estilo = s; memoria.estilo = s.nombre;
    [...$("e").children].forEach(o => o.setAttribute("aria-pressed", o === b));
    cambia();
  });
  $("e").appendChild(b);
});
if (conFoto && memoria.estilo) { const i = estilos.findIndex(s => s.nombre === memoria.estilo); if (i > 0) $("e").children[i].click(); }
if (!conFoto) { $("t").hidden = $("zl").hidden = true; v.setAttribute("aria-label", "Vista previa de tu tarjeta"); di(""); }
$("e").hidden = estilos.length < 2;
$("q").addEventListener("click", () => {
  const abrir = $("h").hidden;
  $("h").hidden = !abrir; $("q").setAttribute("aria-expanded", abrir); $("q").textContent = abrir ? "×" : "?";
  $("q").setAttribute("aria-label", abrir ? "Cerrar ayuda" : "Ayuda para poner tu foto");
});
datos.resultados.forEach(r => {
  if (r.claro) { r.iClaro = imagen(r.claro); r.iOscuro = imagen(r.oscuro); }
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
function marca() {
  [...$("rb").children].forEach(b => b.setAttribute("aria-pressed", elegidos.includes(b.textContent)));
  $("rn").textContent = elegidos.length ? `${elegidos.length} de ${MAX} elegidos.` : `Elige hasta ${MAX}. Si no eliges ninguno, tu tarjeta no muestra peso ni medidas.`;
}
if (datos.resultados.length) { $("r").hidden = false; marca(); }
cambia();
function conLaFoto() {
  $("z").disabled = false; v.className = "lista"; $("l").textContent = "Cambiar foto";
  di("Muévela con un dedo; con dos la acercas."); cambia();
}
if (conFoto && memoria.foto) {  // regresó de otra tarjeta: su foto sigue aquí
  const i = new Image();
  i.onload = () => {
    foto = document.createElement("canvas"); foto.width = i.naturalWidth; foto.height = i.naturalHeight;
    foto.getContext("2d").drawImage(i, 0, 0);
    [x, y] = memoria.lugar || [0.5, 0.5]; $("z").value = memoria.zoom || 1; conLaFoto();
  };
  i.src = memoria.foto;
}
$("f").addEventListener("change", () => {
  const archivo = $("f").files[0];
  if (!archivo) return;
  di("Preparando tu foto…");
  const url = URL.createObjectURL(archivo), img = new Image();
  img.onload = () => {
    // Copia más chica, para que moverla sea fluido aunque la foto sea enorme
    const k = Math.min(1, Math.max(W * 1.6 / img.naturalWidth, H * 1.6 / img.naturalHeight));
    foto = document.createElement("canvas");
    foto.width = Math.round(img.naturalWidth * k); foto.height = Math.round(img.naturalHeight * k);
    foto.getContext("2d").drawImage(img, 0, 0, foto.width, foto.height);
    URL.revokeObjectURL(url);
    x = y = 0.5; $("z").value = 1; conLaFoto();
    try { memoria.foto = foto.toDataURL("image/jpeg", 0.9); } catch (_) {}
  };
  img.onerror = () => { URL.revokeObjectURL(url); di("No se pudo abrir esa foto. Prueba con otra en JPG o PNG."); };
  img.src = url;
  $("f").value = "";
});
$("z").addEventListener("input", cambia);
const limita = n => Math.min(1, Math.max(0, n));
function mueve(dx, dy) {  // en pixeles de la vista previa
  const [, , zw, zh] = zona();
  const e = Math.max(zw / foto.width, zh / foto.height) * $("z").value, f = W / v.clientWidth / e;
  const sx = foto.width - zw / e, sy = foto.height - zh / e;
  if (sx > 1) x = limita(x - dx * f / sx);
  if (sy > 1) y = limita(y - dy * f / sy);
  cambia();
}
// Un dedo mueve la foto; dos dedos la acercan, la alejan y también la mueven
const dedos = new Map();
const medio = () => { const p = [...dedos.values()]; return [p.reduce((t, q) => t + q[0], 0) / p.length, p.reduce((t, q) => t + q[1], 0) / p.length]; };
const abertura = () => { const p = [...dedos.values()]; return p.length < 2 ? 0 : Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]); };
v.addEventListener("pointerdown", e => {
  if (!foto || dedos.size > 1) return;
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  try { v.setPointerCapture(e.pointerId); } catch (_) {}
});
v.addEventListener("pointermove", e => {
  if (!dedos.has(e.pointerId)) return;
  const m = medio(), d = abertura();
  dedos.set(e.pointerId, [e.clientX, e.clientY]);
  const n = medio(), d2 = abertura();
  if (d > 10 && d2 > 10) $("z").value = Math.min(3, Math.max(1, $("z").value * d2 / d));
  mueve(n[0] - m[0], n[1] - m[1]);
});
["pointerup", "pointercancel"].forEach(t => v.addEventListener(t, e => { dedos.delete(e.pointerId); }));
v.addEventListener("keydown", e => {
  const p = {ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8]}[e.key];
  if (p && foto) { e.preventDefault(); mueve(...p); }
});
$("c").addEventListener("click", async () => {
  if (!listo) return;
  if (!(navigator.canShare && navigator.canShare({files: [listo]}))) {
    di("Este navegador no permite compartir directo. Descarga la imagen y súbela a tu historia."); return;
  }
  try { await navigator.share({files: [listo]}); }
  catch (e) { if (e.name !== "AbortError") di("No se pudo abrir Compartir. Descarga la imagen y súbela a tu historia."); }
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
    aviso.textContent = "Este navegador no permite compartir directo. Descarga la imagen y súbela a tu historia.";
    return;
  }}
  try {{ await navigator.share({{files: [archivo]}}); }}
  catch (e) {{ if (e.name !== "AbortError") aviso.textContent = "No se pudo abrir Compartir. Descarga la imagen y súbela a tu historia."; }}
}});
</script>""" + (OSCURO if oscuro else "") + AYUDA_INSTAGRAM
