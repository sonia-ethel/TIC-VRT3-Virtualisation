import os
import socket

import psycopg
from flask import Flask

app = Flask(__name__)


def connexion():
    # Les paramètres viennent des variables d'environnement définies dans docker-compose.yml
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


@app.route("/")
def accueil():
    with connexion() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS visites ("
            "id SERIAL PRIMARY KEY, date TIMESTAMP DEFAULT now())"
        )
        conn.execute("INSERT INTO visites DEFAULT VALUES")
        total = conn.execute("SELECT count(*) FROM visites").fetchone()[0]
    return (
        "<h1>TIC-VRT3 : étape 5</h1>"
        f"<p>Nombre de visites : {total}</p>"
        f"<p>Page servie par le conteneur {socket.gethostname()}</p>"
    )


@app.route("/health")
def health():
    return "OK"
