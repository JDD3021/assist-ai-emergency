"""Étape 3 : le serveur SMS (FastAPI).

Le parcours d'un SMS :
  téléphone du patient -> fournisseur SMS -> POST /sms sur CE serveur
  -> Conversation.repondre() -> on renvoie la réponse par SMS.

Deux modes :
- SIMULATEUR (par défaut, sans compte) : ouvre http://localhost:8000 ;
  la page imite deux téléphones et parle au même endpoint /sms.
- AFRICA'S TALKING (plus tard) : mets AT_USERNAME=sandbox et AT_API_KEY
  dans le fichier .env, et indique https://<ton-tunnel>/sms comme callback.

Lancement :
    pip install -r requirements.txt
    uvicorn serveur:app --reload
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

from conversation import ACCUEIL, Conversation

load_dotenv()  # lit le fichier .env (enfin utile !)

app = FastAPI(title="Assistant santé par SMS")

# Une conversation par numéro de téléphone. (En mémoire : tout est perdu si le serveur redémarre.
# À l'étape 5 on mettra une vraie base de données.)
conversations: dict[str, Conversation] = {}
fiches_terminees: list[dict] = []

AT_USERNAME = os.getenv("AT_USERNAME")
AT_API_KEY = os.getenv("AT_API_KEY")
AT_SHORTCODE = os.getenv("AT_SHORTCODE")  # le code court créé dans la sandbox


def envoyer_sms(telephone: str, texte: str) -> None:
    """Envoie un SMS au patient. Sans clé Africa's Talking, on l'affiche seulement."""
    if AT_API_KEY:
        import africastalking
        africastalking.initialize(AT_USERNAME, AT_API_KEY)
        africastalking.SMS.send(texte, [telephone], sender_id=AT_SHORTCODE)
    print(f"  SMS -> {telephone} : {texte}")


@app.post("/sms")
def recevoir_sms(from_: str = Form(..., alias="from"), text: str = Form(...)) -> dict:
    """Appelé par le fournisseur (ou le simulateur) à chaque SMS reçu.

    Africa's Talking envoie un formulaire avec les champs `from`, `to`, `text`...
    `from` est un mot réservé en Python, d'où le nom `from_` + alias.
    """
    print(f"SMS <- {from_} : {text}")
    nouveau = from_ not in conversations or conversations[from_].termine
    if nouveau:
        conversations[from_] = Conversation(telephone=from_)
    conv = conversations[from_]

    reponses = conv.repondre(text)
    if nouveau and not reponses:
        reponses = [ACCUEIL]
    for r in reponses:
        envoyer_sms(from_, r)

    if conv.termine:
        fiches_terminees.append({"telephone": from_, "debut": conv.debut, **conv.fiche.model_dump()})
    return {"reponses": reponses, "fiche": conv.fiche.model_dump(), "termine": conv.termine}


@app.get("/fiches")
def lister_fiches() -> list[dict]:
    """Les fiches terminées (servira au tableau de bord de l'étape 5)."""
    return fiches_terminees


@app.get("/", response_class=HTMLResponse)
def simulateur() -> str:
    return (Path(__file__).parent / "simulateur.html").read_text(encoding="utf-8")
