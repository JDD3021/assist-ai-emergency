"""Étape 3 bis : de VRAIS SMS togolais avec un téléphone Android comme passerelle.

Idée : un téléphone Android avec une carte SIM togolaise devient le "numéro du service".
L'application gratuite et open source "SMS Gateway for Android" (https://sms-gate.app) :
  - prévient notre serveur à chaque SMS reçu (webhook "sms:received")
  - envoie les SMS que notre serveur lui demande (API locale sur le port 8080)
Coût : seulement le crédit SMS de la SIM.

Réglages dans le fichier .env :
    ANDROID_URL=http://192.168.1.25:8080      (adresse affichée dans l'appli, onglet Home)
    ANDROID_USER=sms                          (identifiant affiché dans l'appli)
    ANDROID_PASSWORD=xxxxxxxx                 (mot de passe affiché dans l'appli)
    URL_PUBLIQUE=https://xxxx.ngrok-free.app  (ton adresse ngrok)

Puis, une seule fois :  python sms_android.py   (enregistre le webhook sur le téléphone)
"""
import os

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Request

from app.noyau.messages import avec_choix_chiffres

load_dotenv()
ANDROID_URL = os.getenv("ANDROID_URL", "").rstrip("/")
AUTH = (os.getenv("ANDROID_USER", ""), os.getenv("ANDROID_PASSWORD", ""))
URL_PUBLIQUE = os.getenv("URL_PUBLIQUE", "").rstrip("/")


def envoyer_sms(telephone: str, texte: str) -> None:
    """Demande au téléphone Android d'envoyer un SMS."""
    texte = avec_choix_chiffres(texte)
    print(f"  SMS (Android) -> {telephone} : {texte}")
    httpx.post(f"{ANDROID_URL}/3rdparty/v1/messages", auth=AUTH, timeout=15,
               json={"textMessage": {"text": texte}, "phoneNumbers": [telephone]})


def creer_routes(traiter) -> APIRouter:
    router = APIRouter()

    @router.post("/sms-android")
    async def sms_recu(requete: Request) -> dict:
        """Le téléphone Android nous prévient : un SMS vient d'arriver."""
        donnees = await requete.json()
        if donnees.get("event") != "sms:received":
            return {"ignore": True}
        payload = donnees["payload"]
        # traiter() est synchrone (Ollama) : on le lance dans un thread pour ne pas bloquer le serveur
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(traiter, payload["sender"], payload["message"])

    return router


if __name__ == "__main__":
    # Enregistre notre adresse publique auprès du téléphone (à refaire si l'adresse ngrok change).
    r = httpx.post(f"{ANDROID_URL}/3rdparty/v1/webhooks", auth=AUTH, timeout=15,
                   json={"url": f"{URL_PUBLIQUE}/sms-android", "event": "sms:received"})
    print(r.status_code, r.text)
