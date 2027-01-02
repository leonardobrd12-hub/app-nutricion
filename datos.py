"""
Lectura y escritura del Google Sheet, pensada para que la app no se detenga a esperar a Google.

- Todas las hojas se leen juntas en UNA llamada y se quedan en memoria, compartidas entre todos.
- Al guardar, el cambio se anota también en la memoria: ya no se vuelve a leer la hoja completa.
- Pasados FRESCO segundos se vuelve a leer, pero por detrás: nadie espera.
- Lo que se marca a cada rato (comidas y agua) se guarda por detrás; si falla, se avisa.

Todo lo que habla con el Sheet pasa por una sola fila (_cola), una cosa a la vez y en orden.
Aquí no hay Streamlit.
"""
import base64
import re
import threading
import time
import uuid
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pandas as pd

VERSION = 3  # app.py revisa este número para no quedarse con una versión vieja en memoria
FRESCO = 120   # segundos: después de esto se actualiza por detrás
MAXIMO = 900   # segundos: más viejo que esto, sí se espera a leerlo de nuevo

_cola = ThreadPoolExecutor(max_workers=1, thread_name_prefix="sheet")
_aparte = ThreadPoolExecutor(max_workers=2, thread_name_prefix="aparte")
_candado = threading.RLock()
_conf = {}
_tablas = {}      # {hoja: {"valores", "df", "version", "hora", "sucia"}}
_pestanas = {}    # {hoja: worksheet}
_pendientes = {}  # {hoja: cambios anotados aquí que aún no llegan a Google}
_fallos = []      # a quién no se le pudo guardar algo
_memo = OrderedDict()
_varios = {}
_estado = {"libro": None, "refrescando": False, "contador": 0}


def configurar(credenciales, nombre_libro: str, hojas: list, nuevas: dict):
    """credenciales: función que regresa las de Google. nuevas: {hoja: encabezados} de las que se crean solas."""
    _conf.update(credenciales=credenciales, libro=nombre_libro, hojas=list(hojas), nuevas=dict(nuevas))


def _en_fila(funcion, *args):
    """Ejecuta en la fila y espera el resultado."""
    if threading.current_thread().name.startswith("sheet"):
        return funcion(*args)
    return _cola.submit(funcion, *args).result()


def _reintentar(funcion, *args, **kwargs):
    for i in range(4):
        try:
            return funcion(*args, **kwargs)
        except Exception as e:
            codigo = getattr(getattr(e, "response", None), "status_code", None)
            if codigo not in (429, 500, 502, 503) or i == 3:
                raise
            time.sleep(2 ** (i + 1))


# ---------------------------------------------------------------- Conexión (solo dentro de la fila)
def _libro():
    if _estado["libro"] is None:
        import gspread

        try:
            cliente = gspread.authorize(_conf["credenciales"](), http_client=gspread.BackOffHTTPClient)
        except (AttributeError, TypeError):
            cliente = gspread.authorize(_conf["credenciales"]())
        try:
            cliente.set_timeout(30)
        except AttributeError:
            pass
        _estado["libro"] = _reintentar(cliente.open, _conf["libro"])
        _ver_pestanas()
    return _estado["libro"]


def _ver_pestanas():
    encontradas = {w.title: w for w in _reintentar(_estado["libro"].worksheets)}
    _pestanas.clear()
    _pestanas.update(encontradas)


def _hoja(nombre: str):
    """La pestaña; si es de las nuevas y no existe, la crea."""
    libro = _libro()
    if nombre not in _pestanas:
        _ver_pestanas()
    if nombre not in _pestanas:
        encabezados = _conf["nuevas"].get(nombre)
        if not encabezados:
            raise KeyError(f"No existe la hoja {nombre} en el Google Sheet")
        ws = _reintentar(libro.add_worksheet, title=nombre, rows=1000, cols=max(6, len(encabezados)))
        _reintentar(ws.append_row, encabezados)
        _pestanas[nombre] = ws
        _poner(nombre, [list(encabezados)])
    return _pestanas[nombre]


# ---------------------------------------------------------------- Tablas en memoria
def _a_tabla(nombre: str, valores: list) -> pd.DataFrame:
    if not valores:
        return pd.DataFrame(columns=_conf["nuevas"].get(nombre, []))
    enc = list(valores[0])
    n = len(enc)
    df = pd.DataFrame([(list(f) + [""] * n)[:n] for f in valores[1:]], columns=enc)
    df = df.loc[:, [c for c in df.columns if c]]
    # Números como números (para teléfonos, kcal, pesos…)
    for c in df.columns:
        texto = df[c].astype(str).str.strip()
        lleno = texto != ""
        if not lleno.any():
            continue
        numeros = pd.to_numeric(df[c], errors="coerce")
        if numeros[lleno].notna().all():
            if (numeros.dropna() % 1 == 0).all():
                numeros = numeros.astype("Int64")
            df[c] = numeros.astype(object).where(lleno, "")
    if "id_paciente" in df.columns:
        df["id_paciente"] = df["id_paciente"].astype(str).str.strip().str.upper()
    return df


def _parejo(valores: list) -> list:
    """Sin celdas vacías al final de cada renglón, para poder comparar dos lecturas."""
    salida = []
    for f in valores:
        f = [_celda(v) for v in f]
        while f and f[-1] == "":
            f.pop()
        salida.append(f)
    while salida and not salida[-1]:
        salida.pop()
    return salida


def _poner(nombre: str, valores: list, leida: bool = True):
    valores = _parejo(valores)
    with _candado:
        t = _tablas.get(nombre)
        if t is None or t["valores"] != valores:
            _estado["contador"] += 1
            df = _a_tabla(nombre, valores)
            t = {"valores": valores, "df": df, "version": _estado["contador"], "hora": t["hora"] if t else 0, "sucia": False}
            _tablas[nombre] = t
        if leida:
            t["hora"], t["sucia"] = time.time(), False


def _cargar(nombres: list):
    """Lee varias hojas en una sola llamada. Si alguien cambió algo mientras tanto, esa hoja no se toca."""
    libro = _libro()
    with _candado:
        antes = {n: (_tablas[n]["version"] if n in _tablas else None) for n in nombres}
    existen = [n for n in nombres if n in _pestanas]
    rangos = _reintentar(libro.values_batch_get, ["'" + n + "'" for n in existen])["valueRanges"] if existen else []
    leidas = {n: r.get("values", []) for n, r in zip(existen, rangos)}
    with _candado:
        for n in nombres:
            ahora = _tablas[n]["version"] if n in _tablas else None
            if ahora == antes[n] and not _pendientes.get(n):
                _poner(n, leidas.get(n, []))


def _refrescar():
    try:
        _cargar(list(dict.fromkeys(_conf["hojas"] + list(_tablas))))
    except Exception:
        pass  # se queda con lo que había; se intentará de nuevo
    finally:
        _estado["refrescando"] = False


def _por_detras():
    with _candado:
        if _estado["refrescando"]:
            return
        _estado["refrescando"] = True
    _cola.submit(_refrescar)


def precargar():
    """Empieza a leer todo sin esperar (por ejemplo, mientras escriben su contraseña)."""
    if not _tablas or min(t["hora"] for t in _tablas.values()) < time.time() - FRESCO:
        _por_detras()


def _al_dia(nombre: str) -> dict:
    t = _tablas.get(nombre)
    if t is None:  # primera vez: todas de una
        def primera():
            if nombre not in _tablas:
                _cargar(list(dict.fromkeys([nombre] + [h for h in _conf["hojas"] if h not in _tablas])))
        _en_fila(primera)
        return _tablas[nombre]
    edad = time.time() - t["hora"]
    if t["sucia"] or edad > MAXIMO:
        _en_fila(_cargar, [nombre] if t["sucia"] else list(_tablas))
        return _tablas[nombre]
    if edad > FRESCO:
        _por_detras()
    return t


def leer(nombre: str) -> pd.DataFrame:
    return _al_dia(nombre)["df"].copy()


def version(nombre: str) -> int:
    """Cambia cada vez que cambia la hoja."""
    return _al_dia(nombre)["version"]


def invalidar(nombre: str):
    """La próxima lectura de esa hoja viene fresca de Google."""
    if nombre in _tablas:
        _tablas[nombre]["sucia"] = True


def vivo(nombre: str) -> pd.DataFrame:
    """Lectura directa de Google, todo como texto (para confirmar justo antes de escribir)."""
    def pedir():
        valores = _reintentar(_hoja(nombre).get_all_values)
        with _candado:
            if not _pendientes.get(nombre):
                _poner(nombre, valores)
        return valores
    return _cruda(_en_fila(pedir))


def _cruda(valores: list) -> pd.DataFrame:
    if len(valores) < 2:
        return pd.DataFrame()
    n = len(valores[0])
    return pd.DataFrame([(list(f) + [""] * n)[:n] for f in valores[1:]], columns=valores[0])


def recordar(clave: tuple, calcular):
    """Guarda en memoria un resultado. La clave debe incluir version() de las hojas que usa."""
    with _candado:
        if clave in _memo:
            _memo.move_to_end(clave)
            return _memo[clave]
    valor = calcular()
    with _candado:
        _memo[clave] = valor
        while len(_memo) > 3000:
            _memo.popitem(last=False)
    return valor


# ---------------------------------------------------------------- Guardar
def _celda(v) -> str:
    return "" if v is None else str(v)


def _columnas(nombre: str, columnas: list) -> list:
    """Encabezados de la hoja; agrega al Sheet los que falten."""
    ws = _hoja(nombre)
    if nombre not in _tablas or _tablas[nombre]["sucia"]:
        _cargar([nombre])
    valores = _tablas[nombre]["valores"]
    enc = list(valores[0]) if valores else []
    faltan = [c for c in columnas if c not in enc]
    if faltan:
        if ws.col_count < len(enc) + len(faltan):
            _reintentar(ws.add_cols, len(enc) + len(faltan) - ws.col_count)
        for k, c in enumerate(faltan):
            _reintentar(ws.update_cell, 1, len(enc) + k + 1, c)
        enc += faltan
        with _candado:
            _poner(nombre, [enc] + [list(f) for f in valores[1:]], leida=False)
    return enc


def _tiene(nombre: str, columnas: list) -> bool:
    t = _tablas.get(nombre)
    return bool(t and not t["sucia"] and t["valores"] and set(columnas) <= set(t["valores"][0]))


def _despachar(nombre: str, en_google, en_memoria, espera: bool, quien):
    """
    Con espera: primero Google y luego la memoria. Sin espera: se ve de inmediato y Google va por detrás.
    """
    if espera:
        def todo():
            en_google()
            with _candado:
                en_memoria()
        try:
            _en_fila(todo)
        except Exception:
            if quien is None:
                raise
            _fallos.append(quien)  # lo de la paciente no detiene la pantalla: se le avisa
            invalidar(nombre)
        return

    with _candado:
        en_memoria()
        _pendientes[nombre] = _pendientes.get(nombre, 0) + 1

    def despues():
        try:
            en_google()
        except Exception:
            _fallos.append(quien)
            invalidar(nombre)  # lo que se vio no se guardó: se vuelve a lo que dice Google
        finally:
            with _candado:
                _pendientes[nombre] -= 1
    _cola.submit(despues)


def agregar_filas(nombre: str, filas: list, espera: bool = True, quien=None):
    claves = list(dict.fromkeys(k for f in filas for k in f))
    if not espera and not _tiene(nombre, claves):
        espera = True  # falta la hoja o una columna: esta vez sí se espera
    previsto = {}

    def renglones(enc):
        return [[f.get(c, "") for c in enc] for f in filas]

    def en_google():
        enc = _columnas(nombre, claves)
        r = _reintentar(_hoja(nombre).append_rows, renglones(enc), value_input_option="RAW")
        # Si cayó en otro renglón (alguien editó el Sheet a mano), la memoria ya no sirve
        m = re.search(r"![A-Z]+(\d+)", str((r or {}).get("updates", {}).get("updatedRange", "")))
        esperado = previsto.get("renglon", len(_tablas[nombre]["valores"]) + 1)
        previsto["bien"] = not m or int(m.group(1)) == esperado

    def en_memoria():
        valores = _tablas[nombre]["valores"]
        previsto["renglon"] = len(valores) + 1
        _poner(nombre, valores + [[_celda(v) for v in f] for f in renglones(valores[0])], leida=False)
        if not previsto.get("bien", True):
            invalidar(nombre)

    def en_google_y_revisa():
        en_google()
        if not previsto["bien"]:
            invalidar(nombre)

    _despachar(nombre, en_google if espera else en_google_y_revisa, en_memoria, espera, quien)


def actualizar_celdas(nombre: str, fila_df: int, cambios: dict, espera: bool = True, quien=None):
    """fila_df: renglón del DataFrame de leer() (0 = renglón 2 del Sheet). cambios: {columna: valor}."""
    t = _tablas.get(nombre)
    fila = fila_df
    if t is not None and (t["sucia"] or time.time() - t["hora"] > FRESCO * 1.5):
        # Hace rato que no se lee: se confirma que el renglón siga siendo el mismo
        anterior = _cruda(t["valores"])
        original = anterior.iloc[fila].to_dict() if fila < len(anterior) else None
        actual = vivo(nombre)
        if original is not None and (fila >= len(actual) or actual.iloc[fila].to_dict() != original):
            iguales = [i for i in range(len(actual)) if actual.iloc[i].to_dict() == original]
            if len(iguales) != 1:
                raise RuntimeError("Ese dato cambió en el Google Sheet. Actualiza la página e intenta de nuevo.")
            fila = iguales[0]
    if not espera and not _tiene(nombre, list(cambios)):
        espera = True

    esperado = {}
    if not espera:
        actual_aqui = _tablas[nombre]["valores"]
        r = actual_aqui[fila + 1] if fila + 1 < len(actual_aqui) else []
        esperado = dict(zip(actual_aqui[0], r + [""] * len(actual_aqui[0])))

    def en_google():
        enc = _columnas(nombre, list(cambios))
        ws = _hoja(nombre)
        if not espera:  # va por detrás: se confirma que el renglón siga siendo el de esa persona
            hay = _reintentar(ws.row_values, fila + 2)
            hay = [_celda(v) for v in hay] + [""] * len(enc)
            if any(hay[enc.index(c)] != v for c, v in esperado.items() if c in enc and c not in cambios):
                raise RuntimeError("El renglón ya no es el mismo")
        import gspread.utils as gu

        _reintentar(ws.batch_update, [
            {"range": gu.rowcol_to_a1(fila + 2, enc.index(c) + 1), "values": [[v]]} for c, v in cambios.items()
        ], value_input_option="RAW")

    def en_memoria():
        t = _tablas[nombre]
        valores = list(t["valores"])  # solo se copia el renglón que cambia
        enc = valores[0]
        while len(valores) < fila + 2:
            valores.append([])
        r = valores[fila + 1] + [""] * (len(enc) - len(valores[fila + 1]))
        for c, v in cambios.items():
            r[enc.index(c)] = _celda(v)
        while r and r[-1] == "":
            r.pop()
        valores[fila + 1] = r
        if len(t["df"]) != len(valores) - 1 or "id_paciente" in cambios:
            _poner(nombre, valores, leida=False)
            return
        # Se rehacen solo las columnas que cambiaron, no la hoja completa
        df = t["df"].copy(deep=False)
        for c in cambios:
            k = enc.index(c)
            df[c] = _a_tabla(nombre, [[c]] + [[f[k] if k < len(f) else ""] for f in valores[1:]])[c].values
        _estado["contador"] += 1
        _tablas[nombre] = {**t, "valores": valores, "df": df, "version": _estado["contador"]}

    _despachar(nombre, en_google, en_memoria, espera, quien)


def _pedidos_borrar(id_hoja, indices: list) -> list:
    grupos = []  # las filas seguidas se borran juntas
    for i in indices:
        if grupos and i == grupos[-1][1]:
            grupos[-1][1] = i + 1
        else:
            grupos.append([i, i + 1])
    return [{"deleteDimension": {"range": {"sheetId": id_hoja, "dimension": "ROWS", "startIndex": a + 1, "endIndex": b + 1}}}
            for a, b in reversed(grupos)]


def borrar_si(nombre: str, criterio, espera: bool = True, quien=None) -> int:
    """Borra las filas donde criterio(tabla) da verdadero. Siempre confirma los renglones en vivo."""
    borradas = {"n": 0}

    def cuales(valores):
        tabla = _cruda(valores)
        return [] if tabla.empty else [i for i, si in enumerate(criterio(tabla)) if bool(si)]

    def en_google():
        libro = _libro()
        if nombre not in _pestanas:
            return
        ws = _pestanas[nombre]
        valores = _reintentar(ws.get_all_values)
        indices = cuales(valores)
        quitar = set(indices)
        borradas["n"], borradas["valores"] = len(indices), [f for i, f in enumerate(valores) if i - 1 not in quitar]
        pedidos = _pedidos_borrar(ws.id, indices)
        if pedidos:
            _reintentar(libro.batch_update, {"requests": pedidos})

    def en_memoria():
        if "valores" in borradas:
            _poner(nombre, borradas["valores"])
        elif nombre in _tablas:
            quitar = set(cuales(_tablas[nombre]["valores"]))
            _poner(nombre, [f for i, f in enumerate(_tablas[nombre]["valores"]) if i - 1 not in quitar], leida=False)

    _despachar(nombre, en_google, en_memoria, espera, quien)
    return borradas["n"]


def borrar_en_varias(nombres: list, criterio) -> dict:
    """
    Borra en varias hojas a la vez, con una lectura y una escritura. O se borra todo o no se borra nada.
    Regresa {hoja: cuántas filas}.
    """
    def todo():
        libro = _libro()
        _ver_pestanas()
        existen = [n for n in nombres if n in _pestanas]
        rangos = _reintentar(libro.values_batch_get, ["'" + n + "'" for n in existen])["valueRanges"]
        pedidos, cuantas, quedan = [], {}, {}
        for n, r in zip(existen, rangos):
            valores = r.get("values", [])
            tabla = _cruda(valores)
            quitar = {i for i, si in enumerate(criterio(tabla)) if bool(si)} if "id_paciente" in tabla.columns else set()
            cuantas[n], quedan[n] = len(quitar), [f for i, f in enumerate(valores) if i - 1 not in quitar]
            pedidos += _pedidos_borrar(_pestanas[n].id, sorted(quitar))
        if ARCHIVOS in _pestanas:  # también los archivos que le subieron
            ids = _rango(f"'{ARCHIVOS}'!A2:A")
            tabla = pd.DataFrame({"id_paciente": [f[0] if f else "" for f in ids]})
            if len(tabla):
                pedidos += _pedidos_borrar(_pestanas[ARCHIVOS].id, [i for i, si in enumerate(criterio(tabla)) if bool(si)])
        if pedidos:
            _reintentar(libro.batch_update, {"requests": pedidos})
        with _candado:
            for n, valores in quedan.items():
                _poner(n, valores)
        return cuantas
    return _en_fila(todo)


def con_hoja(nombre: str, funcion):
    """Para lo especial: ejecuta funcion(pestaña) y luego vuelve a leer esa hoja."""
    resultado = _en_fila(lambda: funcion(_hoja(nombre)))
    invalidar(nombre)
    return resultado


def fallo(quien) -> bool:
    """Si a esa persona no se le pudo guardar algo (avisa una sola vez)."""
    if quien in _fallos:
        _fallos[:] = [f for f in _fallos if f != quien]
        return True
    return False


# ---------------------------------------------------------------- Archivos subidos desde la app
# La cuenta de la app no puede crear archivos en Drive (Google no le da espacio), así que se guardan en la hoja
# Archivos, en pedazos de texto: un renglón por pedazo. Esa hoja no se queda en memoria como las demás, porque pesa.
ARCHIVOS = "Archivos"
COLS_ARCHIVOS = ["id_paciente", "clave", "nombre", "subido", "parte", "total", "datos"]
PEDAZO = 48000  # letras por celda (Google acepta 50,000)
POR_VEZ = 30    # renglones por llamada


def _rango(rango: str) -> list:
    return _reintentar(_libro().values_batch_get, [rango])["valueRanges"][0].get("values", [])


def _quitar_archivos(cual):
    """Borra los renglones donde cual(id_paciente, clave) es verdadero."""
    libro = _libro()
    if ARCHIVOS not in _pestanas:
        return
    filas = [(list(f) + ["", ""])[:2] for f in _rango(f"'{ARCHIVOS}'!A2:B")]
    pedidos = _pedidos_borrar(_pestanas[ARCHIVOS].id, [i for i, (pid, clave) in enumerate(filas) if cual(pid, clave)])
    if pedidos:
        _reintentar(libro.batch_update, {"requests": pedidos})


def archivos() -> list:
    """Los archivos completos, sin su contenido: [{id_paciente, clave, nombre, subido}]."""
    def pedir():
        _libro()
        if ARCHIVOS not in _pestanas:
            return []
        juntos = {}
        for f in _rango(f"'{ARCHIVOS}'!A2:F"):
            if len(f) < 6 or not str(f[5]).isdigit():
                continue
            a = juntos.setdefault(f[1], {**dict(zip(COLS_ARCHIVOS[:4], f)), "total": int(f[5]), "partes": set()})
            a["partes"].add(str(f[4]))
        return [{k: a[k] for k in COLS_ARCHIVOS[:4]} for a in juntos.values() if len(a["partes"]) == a["total"]]
    return _en_fila(pedir)


def guardar_archivo(pid: str, nombre: str, datos: bytes):
    """Guarda el archivo y quita los anteriores de esa persona. Si algo falla, se queda el que ya tenía."""
    texto, clave = base64.b64encode(datos).decode(), uuid.uuid4().hex[:12]
    subido = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")  # igual que las fechas de Drive
    pedazos = [texto[i:i + PEDAZO] for i in range(0, len(texto), PEDAZO)]
    filas = [[pid, clave, nombre, subido, str(i), str(len(pedazos)), t] for i, t in enumerate(pedazos)]

    def todo():
        libro = _libro()
        if ARCHIVOS not in _pestanas:
            _ver_pestanas()
        if ARCHIVOS not in _pestanas:
            ws = _reintentar(libro.add_worksheet, title=ARCHIVOS, rows=50, cols=len(COLS_ARCHIVOS))
            _reintentar(ws.append_row, COLS_ARCHIVOS)
            _pestanas[ARCHIVOS] = ws
        try:
            for i in range(0, len(filas), POR_VEZ):
                _reintentar(_pestanas[ARCHIVOS].append_rows, filas[i:i + POR_VEZ], value_input_option="RAW")
        except Exception:
            try:
                _quitar_archivos(lambda p, c: c == clave)
            except Exception:
                pass  # quedó incompleto: archivos() no lo toma en cuenta
            raise
        try:
            _quitar_archivos(lambda p, c: p == pid and c != clave)
        except Exception:
            pass  # el anterior se queda guardado, pero se muestra el más reciente
    _en_fila(todo)


def leer_archivo(clave: str) -> bytes:
    def pedir():
        filas = [(list(f) + [""] * 5)[:5] for f in _rango(f"'{ARCHIVOS}'!B2:F")]
        renglones = [i + 2 for i, f in enumerate(filas) if f[0] == clave]
        if not renglones:
            raise KeyError("Ese archivo ya no existe")
        total, partes = int(filas[renglones[0] - 2][4]), {}
        for i in range(0, len(renglones), POR_VEZ):
            grupo = renglones[i:i + POR_VEZ]
            leidas = _rango(f"'{ARCHIVOS}'!B{grupo[0]}:G{grupo[-1]}")
            partes.update({int(f[3]): f[5] for f in leidas if len(f) == 6 and f[0] == clave})
        if len(partes) != total:
            raise ValueError("El archivo está incompleto")
        return base64.b64decode("".join(partes[i] for i in range(total)))
    return _en_fila(pedir)


def borrar_archivo(clave: str):
    _en_fila(_quitar_archivos, lambda p, c: c == clave)


# ---------------------------------------------------------------- Otras consultas (Drive)
def refrescable(clave: str, consultar, fresco: int = 300, maximo: int = 3600, espera: bool = True):
    """Lo guardado, actualizándolo por detrás cuando ya tiene rato. Solo la primera vez se espera."""
    v = _varios.get(clave)
    edad = time.time() - v["hora"] if v else None

    def pedir():
        _varios[clave] = {"valor": consultar(), "hora": time.time()}

    def en_camino():
        """La consulta que ya va en camino, o una nueva."""
        with _candado:
            f = _varios.get(clave + "*")
            if f is None or f.done():
                f = _varios[clave + "*"] = _aparte.submit(pedir)
            return f

    if v is None or edad > maximo:
        f = en_camino()
        if not espera:
            return None
        f.result()
        return _varios[clave]["valor"]
    if edad > fresco:
        en_camino()
    return v["valor"]


def olvidar(clave: str):
    _varios.pop(clave, None)
