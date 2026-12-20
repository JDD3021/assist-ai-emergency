"""Captures d'écran pour le README, avec des données FICTIVES.

    pip install playwright && playwright install chromium
    python outils/captures.py          # Ollama doit tourner

L'application est copiée dans un dossier temporaire : votre fiches.db et votre .env ne sont pas touchés.
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parent.parent
DOCS = RACINE / "docs"
PORT = 8799
ADRESSE = f"http://127.0.0.1:{PORT}"


def fiches_fictives() -> list[dict]:
    maintenant = datetime.now().replace(second=0, microsecond=0)
    demain = (maintenant + timedelta(days=1)).replace(hour=9, minute=0)
    commun = {"canal": "message", "statut": "nouveau", "signes_de_danger": [], "notes": [], "besoin_transport": 0}
    return [
        commun | {"nom": "Afi Exemple", "age": 34, "telephone": "wa:22890000003", "priorite": "verte",
                  "symptomes": ["toux légère"], "debut_symptomes": "depuis 2 jours", "quartier": "Tokoin",
                  "centre": "Centre de santé Centre (fictif)", "rendez_vous": demain.isoformat(timespec="minutes"),
                  "recu_le": (maintenant - timedelta(minutes=50)).isoformat()},
        commun | {"nom": "Kossi Exemple", "age": 4, "telephone": "wa:22890000004", "priorite": "orange",
                  "symptomes": ["fièvre et vomissements"], "debut_symptomes": "depuis hier",
                  "quartier": "Adidogomé", "centre": "Centre de santé Ouest (fictif)",
                  "recu_le": (maintenant - timedelta(minutes=20)).isoformat()},
        commun | {"nom": "Ama Exemple", "age": 27, "telephone": "wa:22890000005", "priorite": "rouge",
                  "symptomes": ["ne respire presque plus"], "signes_de_danger": ["difficulté à respirer"],
                  "quartier": "Agbalépédo", "centre": "Hôpital Central (fictif)", "besoin_transport": 1,
                  "notes": ["Nous sommes devant la pharmacie (exemple fictif)."],
                  "recu_le": (maintenant - timedelta(minutes=2)).isoformat()},
    ]


def remplir(base: Path) -> None:
    with sqlite3.connect(base) as db:
        for fiche in fiches_fictives():
            ligne = {c: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for c, v in fiche.items()}
            db.execute(f"INSERT INTO fiches ({', '.join(ligne)}) VALUES ({', '.join('?' * len(ligne))})",
                       list(ligne.values()))
    db.close()


def attendre_le_serveur() -> None:
    for _ in range(90):
        try:
            urllib.request.urlopen(ADRESSE + "/tableau", timeout=2)
            return
        except OSError:
            time.sleep(1)
    raise RuntimeError("Le serveur ne démarre pas.")


def photographier() -> None:
    DOCS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": 1100, "height": 800}, locale="fr-FR")
        page.goto(ADRESSE + "/tableau")
        page.wait_for_selector(".fiche.rouge")
        page.wait_for_load_state("networkidle", timeout=15000)
        page.screenshot(path=DOCS / "tableau-de-bord.png", full_page=True)
        page.locator(".fiche.rouge").screenshot(path=DOCS / "fiche-urgente.png", animations="disabled")

        page = navigateur.new_page(viewport={"width": 760, "height": 760}, locale="fr-FR")
        page.goto(ADRESSE + "/")
        telephones = page.locator(".tel")
        for numero, messages in enumerate((["je tousse depuis 2 jours, 30 ans, à Tokoin"],
                                           ["au secours, il ne respire plus", "je suis à Baguida"])):
            tel = telephones.nth(numero)
            for message in messages:
                avant = tel.locator(".lui").count()
                tel.locator("input").fill(message)
                tel.locator("form button").click()
                tel.locator(".lui").nth(avant).wait_for(timeout=120000)
        page.wait_for_timeout(1500)
        page.screenshot(path=DOCS / "simulateur.png")
        navigateur.close()


def main() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier:
        copie = Path(dossier)
        for nom in ("app", "donnees"):
            shutil.copytree(RACINE / nom, copie / nom, ignore=shutil.ignore_patterns("__pycache__"))
        journal = (copie / "serveur.log").open("w", encoding="utf-8")
        serveur = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
                                   cwd=copie, stdout=journal, stderr=journal,
                                   env={**os.environ, "PYTHONIOENCODING": "utf-8", "AT_API_KEY": ""})
        try:
            attendre_le_serveur()
            remplir(copie / "fiches.db")
            photographier()
        finally:
            serveur.terminate()
            serveur.wait(timeout=30)
            journal.close()
    print("Captures enregistrées dans", DOCS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
