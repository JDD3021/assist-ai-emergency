"""Le canal WhatsApp (API officielle WhatsApp Cloud de Meta) : texte ET notes vocales.

Comment ça marche :
  le patient écrit au numéro de test WhatsApp -> Meta fait un POST sur /whatsapp (webhook)
  -> si c'est une note vocale : on la télécharge et Whisper la transcrit
  -> la MÊME classe Conversation répond -> on renvoie la réponse via l'API Graph

Réglages dans le fichier .env (valeurs dans developers.facebook.com > ton app > WhatsApp > API Setup) :
    WHATSAPP_TOKEN=EAAG...            (jeton temporaire, valable 24 h, SECRET)
    WHATSAPP_PHONE_ID=123456789012345 (Phone number ID, 15 chiffres)
    WHATSAPP_VERIFY=un_mot_de_passe_que_tu_inventes

Règle WhatsApp à connaître : on ne peut répondre librement que dans les 24 h qui suivent
le dernier message du patient. Ici c'est toujours le patient qui écrit en premier, donc pas de souci.
"""
import os

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Query, Request
from fastapi.responses import PlainTextResponse

from app.noyau.messages import BOUTONS
from app.noyau.position import depuis_whatsapp

load_dotenv()
TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")
VERIFY = os.getenv("WHATSAPP_VERIFY", "")
GRAPH = "https://graph.facebook.com/v24.0"
ENTETES = {"Authorization": f"Bearer {TOKEN}"}


def envoyer_message(numero: str, texte: str) -> None:
    print(f"  WHATSAPP -> {numero} : {texte}")
    r = httpx.post(f"{GRAPH}/{PHONE_ID}/messages", headers=ENTETES, timeout=15, json={
        "messaging_product": "whatsapp", "recipient_type": "individual",
        "to": numero, "type": "text", "text": {"body": texte}})
    if r.status_code != 200:
        print("  ERREUR WhatsApp :", r.text)   # souvent : jeton expiré (24 h)


def message_boutons(numero: str, question: str) -> dict:
    """Message interactif à boutons de réponse (format de l'API WhatsApp Cloud)."""
    return {
        "messaging_product": "whatsapp", "recipient_type": "individual", "to": numero,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": question},
            "action": {"buttons": [{"type": "reply", "reply": {"id": f"reponse_{i}", "title": titre}}
                                   for i, titre in enumerate(BOUTONS[question], 1)]},
        },
    }


def envoyer(numero: str, texte: str) -> None:
    """Avec des boutons pour une question fermée ; en texte simple si l'envoi interactif échoue."""
    if texte not in BOUTONS:
        envoyer_message(numero, texte)
        return
    print(f"  WHATSAPP (boutons) -> {numero} : {texte}")
    try:
        r = httpx.post(f"{GRAPH}/{PHONE_ID}/messages", headers=ENTETES, timeout=15,
                       json=message_boutons(numero, texte))
        if r.status_code == 200:
            return
        print("  ERREUR WhatsApp (boutons) :", r.text)
    except httpx.HTTPError as erreur:
        print(f"  ERREUR WhatsApp (boutons) : {erreur!r}")
    envoyer_message(numero, texte)


def texte_du_message(message: dict) -> str | None:
    """Le texte tapé, ou le titre du bouton touché ; None pour un autre type de message."""
    if message.get("type") == "text":
        return message["text"]["body"]
    if message.get("type") == "interactive" and message["interactive"].get("type") == "button_reply":
        return message["interactive"]["button_reply"]["title"]
    return None


def envoyer_note_vocale(numero: str, textes: list[str]) -> None:
    """UNE note vocale qui enchaîne tous les textes. Envoi en 2 temps : upload, puis message "audio"."""
    from app.audio import synthese
    chemin = synthese.parler_plusieurs(textes)
    try:
        with open(chemin, "rb") as f:
            r = httpx.post(f"{GRAPH}/{PHONE_ID}/media", headers=ENTETES, timeout=30,
                           data={"messaging_product": "whatsapp", "type": "audio/ogg"},
                           files={"file": ("reponse.ogg", f, "audio/ogg")})
        r.raise_for_status()
        r2 = httpx.post(f"{GRAPH}/{PHONE_ID}/messages", headers=ENTETES, timeout=15, json={
            "messaging_product": "whatsapp", "recipient_type": "individual",
            "to": numero, "type": "audio", "audio": {"id": r.json()["id"]}})
        r2.raise_for_status()
    finally:
        synthese.liberer(chemin)


def envoyer_note_vocale_sure(numero: str, textes: list[str]) -> None:
    """La note vocale est un bonus (les textes sont déjà partis) : si elle échoue, on continue."""
    if not textes:
        return
    try:
        envoyer_note_vocale(numero, textes)
    except Exception as e:
        print(f"  Note vocale non envoyée ({e!r}) : les textes ont été envoyés")


def telecharger_audio(media_id: str) -> str:
    """Les notes vocales WhatsApp se téléchargent en 2 temps : on demande l'URL, puis le fichier."""
    import tempfile
    infos = httpx.get(f"{GRAPH}/{media_id}", headers=ENTETES, timeout=15).json()
    audio = httpx.get(infos["url"], headers=ENTETES, timeout=30, follow_redirects=True)
    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
        f.write(audio.content)
        return f.name


def creer_routes(traiter) -> APIRouter:
    router = APIRouter()

    @router.get("/whatsapp")
    def verification(mode: str = Query("", alias="hub.mode"),
                     token: str = Query("", alias="hub.verify_token"),
                     challenge: str = Query("", alias="hub.challenge")):
        """Meta vérifie que ce webhook est bien à toi : on renvoie le 'challenge' si le mot de passe est bon."""
        if mode == "subscribe" and token == VERIFY:
            return PlainTextResponse(challenge)
        return PlainTextResponse("interdit", status_code=403)

    def traiter_message(message: dict) -> None:
        numero = message["from"]
        position = None
        en_voix = message.get("type") == "audio"   # le patient parle -> on lui répond aussi à voix haute
        if en_voix:
            from app.audio.transcription import transcrire
            envoyer_message(numero, "🎧 J'écoute votre message vocal...")
            chemin = telecharger_audio(message["audio"]["id"])
            try:
                transcription = transcrire(chemin)
            finally:
                os.remove(chemin)
            texte = transcription.texte
            print(f"  Transcription ({transcription.langue}) : {texte!r}")
            if not texte:
                envoyer_message(numero, "Je n'ai pas compris. Pouvez-vous répéter ou écrire ?")
                return
        elif message.get("type") == "location":
            position, texte = depuis_whatsapp(message.get("location", {})), ""
        else:
            texte = texte_du_message(message)
            if texte is None:
                envoyer_message(numero, "Merci d'écrire ou d'envoyer une note vocale.")
                return
        envoyes: list[str] = []

        def envoyer_une_phrase(_id, t):
            envoyer(numero, t)       # un message par phrase, tout de suite
            envoyes.append(t)

        if position:
            traiter(f"wa:{numero}", texte, envoyer_une_phrase, position)
        else:
            traiter(f"wa:{numero}", texte, envoyer_une_phrase)
        if en_voix:
            envoyer_note_vocale_sure(numero, envoyes)   # puis UNE note vocale pour toutes les phrases

    deja_vus: set[str] = set()   # identifiants des messages déjà traités

    @router.post("/whatsapp")
    async def webhook(requete: Request, taches: BackgroundTasks) -> dict:
        """On répond 200 TOUT DE SUITE à Meta, et on traite le message en arrière-plan.

        Pourquoi ? Si on met trop de temps à répondre (Whisper + Ollama = plusieurs secondes),
        Meta croit que le message est perdu et le RENVOIE : le patient recevrait 2 réponses.
        Par sécurité, on ignore aussi les messages dont on a déjà vu l'identifiant.
        """
        donnees = await requete.json()
        for entree in donnees.get("entry", []):
            for changement in entree.get("changes", []):
                # "messages" = un message du patient ; "statuses" = accusés de lecture (ignorés)
                for message in changement.get("value", {}).get("messages", []):
                    if message.get("id") in deja_vus:
                        continue
                    deja_vus.add(message.get("id"))
                    taches.add_task(traiter_message, message)
        return {}

    return router
