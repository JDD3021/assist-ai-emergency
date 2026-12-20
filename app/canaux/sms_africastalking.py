"""Canal SMS via Africa's Talking (sandbox) et simulateur SMS (page /).

Reçoit les SMS sur POST /sms et répond avec Africa's Talking si AT_API_KEY est défini
(sinon, la réponse est seulement affichée dans la console).
"""
import os

from dotenv import load_dotenv
from fastapi import APIRouter, Form

from app.noyau.messages import avec_choix_chiffres

load_dotenv()
AT_USERNAME = os.getenv("AT_USERNAME")
AT_API_KEY = os.getenv("AT_API_KEY")
AT_SHORTCODE = os.getenv("AT_SHORTCODE")


def envoyer_sms(telephone: str, texte: str) -> None:
    texte = avec_choix_chiffres(texte)
    if AT_API_KEY:
        import africastalking
        africastalking.initialize(AT_USERNAME, AT_API_KEY)
        africastalking.SMS.send(texte, [telephone], sender_id=AT_SHORTCODE)
    print(f"  SMS -> {telephone} : {texte}")


def creer_routes(traiter) -> APIRouter:
    """`traiter(telephone, texte, envoyer)` = la logique commune (voir app/main.py)."""
    router = APIRouter()

    @router.post("/sms")
    def recevoir_sms(from_: str = Form(..., alias="from"), text: str = Form(...)) -> dict:
        """Africa's Talking (sandbox) et le simulateur SMS."""
        return traiter(from_, text, envoyer_sms)

    return router
