"""Le serveur : SMS (étape 3) + appels vocaux (étape 4).

Lancement :
    pip install -r requirements.txt
    python -m uvicorn serveur:app --reload
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # AVANT les autres imports, pour que URL_PUBLIQUE etc. soient lus

import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

from fastapi import FastAPI, Form, UploadFile  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from cerveau import NUMERO_URGENCE, detecter_dangers  # noqa: E402
from conversation import ACCUEIL, Conversation  # noqa: E402
from orientation import message_orientation  # noqa: E402
from stockage import changer_statut, conversations, enregistrer_fiche, lister_fiches  # noqa: E402
from orientation import DONNEES  # noqa: E402
from voix import router as routes_voix  # noqa: E402
import sms_android  # noqa: E402
import telegram_bot  # noqa: E402
import whatsapp_bot  # noqa: E402

app = FastAPI(title="Assistant santé par SMS et appel")
app.include_router(routes_voix)
app.include_router(sms_android.creer_routes(lambda t, x: traiter_sms(t, x, sms_android.envoyer_sms)))
app.include_router(telegram_bot.creer_routes(lambda i, t, e: traiter_sms(i, t, e)))
app.include_router(whatsapp_bot.creer_routes(lambda i, t, e: traiter_sms(i, t, e)))


@app.on_event("startup")
def demarrage() -> None:
    from transcription import precharger
    precharger()  # Whisper est chargé AVANT le premier appel

# Dossier où le simulateur d'appel dépose les enregistrements (comme le ferait Africa's Talking).
ENREGISTREMENTS = Path(__file__).parent / "enregistrements"
ENREGISTREMENTS.mkdir(exist_ok=True)
app.mount("/enregistrements", StaticFiles(directory=ENREGISTREMENTS), name="enregistrements")

AT_USERNAME = os.getenv("AT_USERNAME")
AT_API_KEY = os.getenv("AT_API_KEY")
AT_SHORTCODE = os.getenv("AT_SHORTCODE")


def envoyer_sms(telephone: str, texte: str) -> None:
    if AT_API_KEY:
        import africastalking
        africastalking.initialize(AT_USERNAME, AT_API_KEY)
        africastalking.SMS.send(texte, [telephone], sender_id=AT_SHORTCODE)
    print(f"  SMS -> {telephone} : {texte}")


verrous: dict[str, threading.Lock] = {}     # un verrou par patient
fin_conversation: dict[str, float] = {}     # heure de fin de la dernière conversation
DELAI_NOUVELLE = 30 * 60                     # 30 min : après, un message = nouvelle conversation


def traiter_sms(telephone: str, texte: str, envoyer) -> dict:
    """Logique commune à TOUS les canaux texte (SMS, Android, Telegram, WhatsApp).
    `envoyer` est la fonction qui sait envoyer un message avec CE canal.

    Le verrou garantit qu'on traite les messages d'un même patient UN PAR UN, dans l'ordre.
    Sans lui, 3 messages envoyés vite étaient traités en même temps et se mélangeaient.
    """
    cle = f"sms:{telephone}"
    with verrous.setdefault(cle, threading.Lock()):
        print(f"SMS <- {telephone} : {texte}")
        conv = conversations.get(cle)

        # La conversation est finie mais le patient réécrit peu après : on ne recommence PAS à zéro.
        if conv and conv.termine and time.time() - fin_conversation.get(cle, 0) < DELAI_NOUVELLE:
            dangers = detecter_dangers(texte)
            if dangers:
                reponses = [f"Signe de danger : {', '.join(dangers)}. C'est une urgence : appelez "
                            f"immédiatement {NUMERO_URGENCE}.", message_orientation(conv.fiche)]
            else:
                reponses = ["Votre fiche est déjà enregistrée. " + message_orientation(conv.fiche),
                            f"Si votre état s'aggrave, appelez {NUMERO_URGENCE}."]
            for r in reponses:
                envoyer(telephone, r)
            return {"reponses": reponses, "fiche": conv.fiche.model_dump(), "termine": True}

        nouveau = conv is None or conv.termine
        if nouveau:
            conv = conversations[cle] = Conversation(telephone=telephone)

        reponses = conv.repondre(texte)
        if nouveau and not reponses:
            reponses = [ACCUEIL]
        for r in reponses:
            envoyer(telephone, r)
        if conv.termine:
            message_rdv = enregistrer_fiche(conv, canal="message")   # alerte le centre + rendez-vous
            if message_rdv:
                envoyer(telephone, message_rdv)
                reponses.append(message_rdv)
            fin_conversation[cle] = time.time()
        return {"reponses": reponses, "fiche": conv.fiche.model_dump(), "termine": conv.termine}


@app.post("/sms")
def recevoir_sms(from_: str = Form(..., alias="from"), text: str = Form(...)) -> dict:
    """Africa's Talking (sandbox) et le simulateur SMS."""
    return traiter_sms(from_, text, envoyer_sms)


# --- Étape 5 : le tableau de bord des soignants ----------------------------------------------
@app.get("/fiches")
@app.get("/api/fiches")
def api_fiches(centre: str | None = None) -> list[dict]:
    return lister_fiches(centre)


@app.get("/api/centres")
def api_centres() -> list[str]:
    return [c["nom"] for c in DONNEES["centres"]]


@app.post("/api/fiches/{numero}/statut")
def api_statut(numero: int, statut: str = Form(...)) -> dict:
    changer_statut(numero, statut)
    return {"ok": True}


@app.get("/tableau", response_class=HTMLResponse)
def tableau() -> str:
    return (Path(__file__).parent / "tableau.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def simulateur() -> str:
    return (Path(__file__).parent / "simulateur.html").read_text(encoding="utf-8")


# --- Simulateur d'appel (sans Africa's Talking) ------------------------------------------
@app.get("/appel", response_class=HTMLResponse)
def simulateur_appel() -> str:
    return (Path(__file__).parent / "appel.html").read_text(encoding="utf-8")


@app.post("/appel/audio")
async def recevoir_audio(audio: UploadFile) -> dict:
    """Le navigateur envoie l'enregistrement du micro ; on le rend téléchargeable par une URL,
    exactement comme le `recordingUrl` d'Africa's Talking."""
    nom = f"{uuid.uuid4().hex}.webm"
    (ENREGISTREMENTS / nom).write_bytes(await audio.read())
    return {"nom": nom}
