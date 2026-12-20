"""Le serveur : SMS (étape 3) + appels vocaux (étape 4).

Lancement :
    pip install -r requirements.txt
    python -m uvicorn app.main:app --reload
"""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # AVANT les autres imports, pour que URL_PUBLIQUE etc. soient lus

import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

from fastapi import FastAPI, Form, UploadFile  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.canaux import sms_africastalking, sms_android, telegram_bot, whatsapp_bot  # noqa: E402
from app.canaux.voix import router as routes_voix  # noqa: E402
from app.noyau.conversation import Conversation  # noqa: E402
from app.noyau.messages import ACCUEIL, BOUTONS, LOCALISATION_RECUE  # noqa: E402
from app.noyau.orientation import DONNEES  # noqa: E402
from app.noyau.position import extraire_position  # noqa: E402
from app.noyau.suivi import suite  # noqa: E402
from app.noyau.stockage import (changer_statut, conversations, enregistrer_fiche, lister_fiches,  # noqa: E402
                                rappeler_equipe, suivre_avis)  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / "web"

app = FastAPI(title="Assistant santé par SMS et appel")
app.include_router(routes_voix)
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")
app.include_router(sms_africastalking.creer_routes(lambda t, x, e: traiter_sms(t, x, e)))
app.include_router(sms_android.creer_routes(lambda t, x: traiter_sms(t, x, sms_android.envoyer_sms)))
app.include_router(telegram_bot.creer_routes(lambda i, t, e: traiter_sms(i, t, e)))
app.include_router(whatsapp_bot.creer_routes(lambda *a: traiter_sms(*a)))


@app.on_event("startup")
def demarrage() -> None:
    from app.audio.transcription import precharger
    precharger()  # Whisper est chargé AVANT le premier appel
    # Audio des phrases fixes : en arrière-plan (ne bloque pas le démarrage, ignore l'absence de Piper).
    from app.audio.synthese import precacher
    threading.Thread(target=precacher, daemon=True).start()

# Dossier où le simulateur d'appel dépose les enregistrements (comme le ferait Africa's Talking).
ENREGISTREMENTS = RACINE / "enregistrements"
ENREGISTREMENTS.mkdir(exist_ok=True)
app.mount("/enregistrements", StaticFiles(directory=ENREGISTREMENTS), name="enregistrements")

verrous: dict[str, threading.Lock] = {}     # un verrou par patient
fin_conversation: dict[str, float] = {}     # heure de fin de la dernière conversation
DELAI_NOUVELLE = 30 * 60                     # 30 min : après, un message = nouvelle conversation
messages_tardifs: dict[str, list[str]] = {}  # alertes arrivées après coup, lues par le simulateur


def traiter_sms(telephone: str, texte: str, envoyer, position: dict | None = None) -> dict:
    """Logique commune à TOUS les canaux texte (SMS, Android, Telegram, WhatsApp).
    `envoyer` est la fonction qui sait envoyer un message avec CE canal.

    Le verrou garantit qu'on traite les messages d'un même patient UN PAR UN, dans l'ordre.
    Sans lui, 3 messages envoyés vite étaient traités en même temps et se mélangeaient.
    """
    cle = f"sms:{telephone}"
    with verrous.setdefault(cle, threading.Lock()):
        print(f"SMS <- {telephone} : {texte}")
        conv = conversations.get(cle)
        if position is None:
            position, texte = extraire_position(texte)

        dangers, quartier, ancienne_position = [], None, None
        recente = time.time() - fin_conversation.get(cle, 0) < DELAI_NOUVELLE
        if conv and conv.termine and (texte or recente):          # voir noyau/suivi.py
            if position:
                conv.noter_position(position)
            notes = len(conv.fiche.notes)
            if texte:
                reponses, texte_suivant, dangers = suite(conv, texte, recente)
            else:
                reponses, texte_suivant = conv.apres_position(), ""
            if reponses is not None:
                if position and texte:
                    reponses = [LOCALISATION_RECUE] + conv.centre_selon_position() + reponses
                if conv.numero_fiche is not None:           # note, position ou transport
                    enregistrer_fiche(conv, canal="message")
                    if conv.fiche.priorite == "rouge" and len(conv.fiche.notes) > notes:
                        rappeler_equipe(conv.numero_fiche)
                    fin_conversation[cle] = time.time()
                for r in reponses:
                    envoyer(telephone, r)
                return {"reponses": reponses, "fiche": conv.fiche.model_dump(), "termine": True,
                        "boutons": BOUTONS.get(reponses[-1], [])}
            texte = texte_suivant
            if dangers:                    # urgence : on garde quartier et position pour orienter tout de suite
                quartier = conv.fiche.quartier
                if conv.fiche.lien_carte:
                    ancienne_position = {c: getattr(conv.fiche, c)
                                         for c in ("latitude", "longitude", "lieu", "lien_carte")}

        nouveau = conv is None or conv.termine
        if nouveau:
            conv = conversations[cle] = Conversation(telephone=telephone)
            suivre_avis(conv, "message", _envoyer_apres_coup(envoyer))
            conv.dangers |= set(dangers)
            conv.fiche.quartier = quartier
            if ancienne_position:
                conv.noter_position(ancienne_position)

        with conv.verrou:      # l'avis du modèle attend que la réponse normale soit partie
            if position:
                conv.noter_position(position)
            if position and not texte:
                reponses = conv.apres_position()
            else:
                reponses = conv.repondre(texte)
                if nouveau and not reponses:
                    reponses = [ACCUEIL]
                if position:
                    reponses = [LOCALISATION_RECUE] + reponses
            for r in reponses:
                envoyer(telephone, r)
            # une urgence ou un besoin de transport va au tableau tout de suite
            if (conv.termine or conv.alerte_envoyee or conv.fiche.besoin_transport
                    or conv.numero_fiche is not None):
                message_rdv = enregistrer_fiche(conv, canal="message")   # alerte le centre + rendez-vous
                if message_rdv:
                    envoyer(telephone, message_rdv)
                    reponses.append(message_rdv)
            if conv.termine:
                fin_conversation[cle] = time.time()
            boutons = BOUTONS.get(reponses[-1], []) if reponses else []
            return {"reponses": reponses, "fiche": conv.fiche.model_dump(), "termine": conv.termine,
                    "boutons": boutons}


def _envoyer_apres_coup(envoyer):
    def envoyer_et_noter(telephone: str, texte: str) -> None:
        messages_tardifs.setdefault(telephone, []).append(texte)
        fin_conversation[f"sms:{telephone}"] = time.time()
        envoyer(telephone, texte)
    return envoyer_et_noter


@app.get("/api/messages")
def api_messages(telephone: str) -> list[str]:
    """Le simulateur SMS vient chercher les alertes arrivées après la réponse."""
    if not telephone.startswith("+2289000000"):      # numéros FICTIFS du simulateur seulement
        return []
    return messages_tardifs.pop(telephone, [])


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
    return (WEB / "tableau.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def simulateur() -> str:
    return (WEB / "simulateur.html").read_text(encoding="utf-8")


# --- Simulateur d'appel (sans Africa's Talking) ------------------------------------------
@app.get("/appel", response_class=HTMLResponse)
def simulateur_appel() -> str:
    return (WEB / "appel.html").read_text(encoding="utf-8")


@app.post("/appel/audio")
async def recevoir_audio(audio: UploadFile) -> dict:
    """Le navigateur envoie l'enregistrement du micro ; on le rend téléchargeable par une URL,
    exactement comme le `recordingUrl` d'Africa's Talking."""
    nom = f"{uuid.uuid4().hex}.webm"
    (ENREGISTREMENTS / nom).write_bytes(await audio.read())
    return {"nom": nom}
