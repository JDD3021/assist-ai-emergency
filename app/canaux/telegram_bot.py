"""Le canal Telegram : de vrais téléphones (iPhone ou Android), texte ET notes vocales.

Comment ça marche :
  le patient écrit au bot  ->  Telegram fait un POST sur /telegram (webhook)
  -> si c'est une note vocale : on la télécharge et Whisper la transcrit
  -> la MÊME classe Conversation répond -> on renvoie la réponse avec sendMessage

Réglages dans le fichier .env :
    TELEGRAM_TOKEN=123456:ABC...              (donné par @BotFather, SECRET)
    URL_PUBLIQUE=https://xxxx.ngrok-free.app  (ton adresse ngrok)

Puis, une seule fois (et à chaque fois que l'adresse ngrok change) :
    python telegram_bot.py
"""
import os

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN", "")
API = f"https://api.telegram.org/bot{TOKEN}"
URL_PUBLIQUE = os.getenv("URL_PUBLIQUE", "").rstrip("/")


def envoyer_message(chat_id: str, texte: str) -> None:
    print(f"  TELEGRAM -> {chat_id} : {texte}")
    httpx.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": texte}, timeout=15)


def url_note_vocale(file_id: str) -> str:
    """Telegram donne un identifiant de fichier ; on demande son chemin pour le télécharger."""
    infos = httpx.get(f"{API}/getFile", params={"file_id": file_id}, timeout=15).json()
    return f"https://api.telegram.org/file/bot{TOKEN}/{infos['result']['file_path']}"


def creer_routes(traiter) -> APIRouter:
    """`traiter(identifiant, texte, envoyer)` = la logique commune (voir app/main.py)."""
    router = APIRouter()

    def traiter_message(message: dict) -> dict:
        chat_id = str(message["chat"]["id"])
        if "voice" in message:
            from app.audio.transcription import transcrire_url
            envoyer_message(chat_id, "🎧 J'écoute votre message vocal...")
            transcription = transcrire_url(url_note_vocale(message["voice"]["file_id"]))
            texte = transcription.texte
            print(f"  Transcription ({transcription.langue}) : {texte!r}")
            if not texte:
                envoyer_message(chat_id, "Je n'ai pas compris. Pouvez-vous répéter ou écrire ?")
                return {}
        else:
            texte = message.get("text", "")
        if texte.startswith("/start"):   # 1er message automatique de Telegram : on (re)commence
            from app.noyau.conversation import ACCUEIL
            from app.noyau.stockage import conversations
            conversations.pop(f"sms:tg:{chat_id}", None)
            envoyer_message(chat_id, ACCUEIL + " (Vous pouvez écrire ou envoyer une note vocale.)")
            return {}
        return traiter(f"tg:{chat_id}", texte, lambda _id, t: envoyer_message(chat_id, t))

    @router.post("/telegram")
    async def webhook(requete: Request) -> dict:
        mise_a_jour = await requete.json()
        message = mise_a_jour.get("message")
        if not message:
            return {}
        # Ollama et Whisper sont lents et synchrones : on les lance dans un thread.
        await run_in_threadpool(traiter_message, message)
        return {}

    return router


if __name__ == "__main__":
    r = httpx.post(f"{API}/setWebhook", json={"url": f"{URL_PUBLIQUE}/telegram"}, timeout=15)
    print(r.json())
