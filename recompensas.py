"""
Rachas, niveles, reto del mes e insignias de la app de nutrición.

Todo se calcula con lo que la paciente ya marca (hojas Registro y Agua); no guarda nada aparte.
A propósito no hay premios por peso ni medidas: solo por constancia.
Aquí no hay Streamlit ni Google Sheets: solo cuentas.
"""
from collections import Counter
from datetime import date, timedelta

VERSION = 2  # app.py revisa este número para no quedarse con una versión vieja en memoria

# ---- Lo que puedes cambiar a tu gusto ----
META_RETO = 20          # días cumplidos en el mes para completar el reto
DIAS_POR_DESCANSO = 5   # cada cuántos días de racha se gana un descanso
MAX_DESCANSOS = 2       # descansos que se pueden tener guardados
DIAS_AL_DIA = 5         # hasta cuántos días atrás se le pregunta a la paciente si siguió su plan

NIVELES = [  # (días cumplidos en total, emoji, nombre). El nivel nunca baja.
    (0, "🤍", "Por empezar"), (1, "🌰", "Semilla"), (7, "🌱", "Brote"),
    (20, "🌿", "Raíz"), (45, "🌷", "Flor"), (90, "🌳", "Árbol"),
]


def nivel(dias: int):
    """(emoji, nombre, días que faltan para el siguiente nivel o None)"""
    actual, faltan = NIVELES[0], None
    for n in NIVELES:
        if dias >= n[0]:
            actual = n
        else:
            faltan = n[0] - dias
            break
    return actual[1], actual[2], faltan


def calcular_racha(cumplidos, sin_menu, hoy: date) -> dict:
    """
    cumplidos: fechas en que marcó al menos el 80% de sus comidas.
    sin_menu: fechas en que su plan no tenía comidas (no cuentan ni a favor ni en contra).
    - El día de hoy no rompe la racha.
    - Los días por los que todavía se le puede preguntar tampoco la rompen (vienen en sin_menu).
    - Un día sin cumplir gasta un descanso; sin descansos, la racha vuelve a cero.
    """
    cumplidos = {d for d in cumplidos if d <= hoy}
    racha = mejor = descansos = 0
    if cumplidos:
        d = min(cumplidos)
        while d <= hoy:
            if d in cumplidos:
                racha += 1
                mejor = max(mejor, racha)
                if racha % DIAS_POR_DESCANSO == 0:
                    descansos = min(MAX_DESCANSOS, descansos + 1)
            elif d == hoy or d in sin_menu:
                pass
            elif descansos:
                descansos -= 1
            else:
                racha = descansos = 0
            d += timedelta(days=1)
    return {"racha": racha, "mejor": mejor, "descansos": descansos, "hoy": hoy in cumplidos}


def del_mes(fechas, dia: date) -> int:
    return sum(1 for d in set(fechas) if (d.year, d.month) == (dia.year, dia.month) and d <= dia)


def insignias(cumplidos, mejor_racha: int, dias_agua: int, consultas: int) -> list:
    """Regresa [(emoji, nombre, avance, meta)]."""
    total = len(set(cumplidos))
    meses = Counter((f.year, f.month) for f in set(cumplidos))
    lista = [
        ("✨", "Primer día cumplido", total, 1), ("🌱", "3 días seguidos", mejor_racha, 3),
        ("🥉", "7 días seguidos", mejor_racha, 7), ("🥈", "15 días seguidos", mejor_racha, 15),
        ("🥇", "30 días seguidos", mejor_racha, 30), ("🏆", "60 días seguidos", mejor_racha, 60),
        ("💚", "50 días cumplidos", total, 50), ("👑", "100 días cumplidos", total, 100),
        ("💧", "7 días con tu meta de agua", dias_agua, 7),
        ("🌊", "30 días con tu meta de agua", dias_agua, 30),
        ("📅", f"{META_RETO} días en un mes", max(meses.values(), default=0), META_RETO),
        ("🩺", "5 consultas", consultas, 5),
    ]
    return [(e, n, min(a, m), m) for e, n, a, m in lista]
