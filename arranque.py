"""
Arranca la app en un servidor propio, como Railway.

Las claves no van en GitHub: se pegan en la variable STREAMLIT_SECRETS del servidor, tal como están en
Streamlit Cloud (Settings > Secrets), y aquí se pasan al archivo que lee Streamlit.
"""
import os
import re
import sys
import tomllib
from pathlib import Path

NECESARIAS = ("gcp_service_account", "sheet_name", "admin_password")


def leer_claves(texto: str) -> str:
    """Regresa el texto listo para guardarse, o termina diciendo qué falta (sin mostrar ninguna clave)."""
    texto = texto.replace("\r\n", "\n").strip()
    # Algunos paneles convierten los \n de la llave de Google en renglones de verdad: se regresan
    arreglado = re.sub(r'(private_key\s*=\s*")([^"]*)(")', lambda m: m[1] + m[2].replace("\n", "\\n") + m[3], texto)
    for intento in (texto, arreglado):
        try:
            datos = tomllib.loads(intento)
        except tomllib.TOMLDecodeError:
            continue
        faltan = [c for c in NECESARIAS if c not in datos]
        if faltan:
            sys.exit(f"En STREAMLIT_SECRETS falta: {', '.join(faltan)}.")
        return intento
    sys.exit("STREAMLIT_SECRETS no se pudo leer. Pégala otra vez completa, respetando los renglones.")


def main():
    texto = os.environ.pop("STREAMLIT_SECRETS", "")
    if not texto.strip():
        sys.exit("Falta la variable STREAMLIT_SECRETS. Agrégala en Variables con las claves de la app.")
    archivo = Path(__file__).parent / ".streamlit" / "secrets.toml"
    archivo.parent.mkdir(exist_ok=True)
    archivo.write_text(leer_claves(texto), encoding="utf-8")
    archivo.chmod(0o600)
    os.execvp(sys.executable, [
        sys.executable, "-m", "streamlit", "run", "app.py",
        "--server.port", os.environ.get("PORT", "8501"), "--server.address", "0.0.0.0", "--server.headless", "true",
        "--server.fileWatcherType", "none", "--server.maxUploadSize", "30", "--browser.gatherUsageStats", "false",
        # Colores de la app para casillas, interruptores y fondo
        "--theme.base", "light", "--theme.primaryColor", "#1F6B3E", "--theme.backgroundColor", "#FFFFFF",
        "--theme.secondaryBackgroundColor", "#F4F9F1", "--theme.textColor", "#1D3327",
    ])


if __name__ == "__main__":
    main()
