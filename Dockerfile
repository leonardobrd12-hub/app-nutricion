# Cómo se arma la app en un servidor propio (Railway lo detecta solo). Streamlit Cloud no usa este archivo.
FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 SERVIDOR_PROPIO=1
COPY requirements.txt .
RUN pip install -r requirements.txt "streamlit==1.66.*"
COPY . .
CMD ["python", "arranque.py"]
