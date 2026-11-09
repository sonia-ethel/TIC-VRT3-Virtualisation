# Image de base officielle : Python 3.13 en version allégée
FROM python:3.13-slim

# Dossier de travail dans l'image
WORKDIR /app

# Dépendances d'abord, pour profiter du cache des couches
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis le code de l'appli
COPY app.py .

# L'appli ne tourne pas en root dans le conteneur
RUN useradd --create-home appuser
USER appuser

# Port écouté par gunicorn (documentation pour qui lit le Dockerfile)
EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
