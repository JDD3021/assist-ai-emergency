"""Étape 4 : l'appel vocal avec Africa's Talking.

Comment se passe un appel :
1. Le patient appelle le numéro vocal. Africa's Talking fait un POST sur /voix.
2. On répond avec du XML qui dit au téléphone quoi faire :
     <Say>  = lire une phrase à voix haute (synthèse vocale)
     <Record> = enregistrer la réponse du patient (il finit par # ou en se taisant)
3. Quand le patient a parlé, Africa's Talking refait un POST sur /voix avec `recordingUrl`.
4. On télécharge l'audio, Whisper le transforme en texte, et on le donne à la MÊME
   classe Conversation que pour les SMS. Puis on recommence à l'étape 2.
5. Quand la conversation est terminée : un <Say> sans <Record> => Africa's Talking raccroche.
"""
import os
import time
import xml.etree.ElementTree as ET

from fastapi import APIRouter, Form
from fastapi.responses import Response

from app.noyau.conversation import Conversation
from app.noyau.messages import ACCUEIL, FIN_APPEL, avec_choix_chiffres
from app.noyau.stockage import conversations, enregistrer_fiche, suivre_avis
from app.canaux.sms_africastalking import envoyer_sms
from app.audio.transcription import transcrire_url

router = APIRouter()

# L'adresse publique de ton serveur (ton adresse ngrok), ex: https://xxxx.ngrok-free.app
URL_PUBLIQUE = os.getenv("URL_PUBLIQUE", "").rstrip("/")


def xml(say: list[str], enregistrer: bool) -> Response:
    """Construit la réponse XML pour Africa's Talking."""
    racine = ET.Element("Response")
    parent = racine
    if enregistrer:
        # Record "partiel" : on lit la question PUIS on enregistre la réponse.
        parent = ET.SubElement(racine, "Record", {
            "finishOnKey": "#",       # le patient peut appuyer sur # quand il a fini
            "maxLength": "20",        # 20 secondes max par réponse
            "timeout": "3",           # ou 3 secondes de silence
            "trimSilence": "true",
            "playBeep": "true",
            "callbackUrl": f"{URL_PUBLIQUE}/voix",
        })
    for phrase in say:
        ET.SubElement(parent, "Say", {"voice": "woman"}).text = avec_choix_chiffres(phrase)
    contenu = '<?xml version="1.0" encoding="UTF-8"?>' + ET.tostring(racine, encoding="unicode")
    print("  XML ->", contenu)
    return Response(content=contenu, media_type="application/xml")


@router.post("/voix")
def appel_vocal(
    sessionId: str = Form(""),
    isActive: str = Form("1"),
    callerNumber: str = Form("inconnu"),
    recordingUrl: str = Form(""),
) -> Response:
    print(f"APPEL <- {callerNumber} (session {sessionId}, actif={isActive}, audio={bool(recordingUrl)})")

    # isActive=0 : l'appel est fini (le patient a raccroché). Africa's Talking ignore notre réponse.
    if isActive == "0":
        conversations.pop(f"voix:{callerNumber}", None)
        return Response(status_code=200)

    cle = f"voix:{callerNumber}"
    if cle not in conversations:
        # Début de l'appel : on accueille et on enregistre la première réponse.
        conversations[cle] = Conversation(telephone=callerNumber)
        # alerte arrivée après coup : envoyée par SMS (l'appelant a peut-être raccroché)
        suivre_avis(conversations[cle], "voix", envoyer_sms)
        return xml([ACCUEIL + " Parlez après le bip, puis appuyez sur dièse."], enregistrer=True)

    conv = conversations[cle]
    if not recordingUrl:
        return xml(["Je ne vous ai pas entendu. Pouvez-vous répéter après le bip ?"], enregistrer=True)

    t0 = time.perf_counter()
    transcription = transcrire_url(recordingUrl)
    texte = transcription.texte
    t1 = time.perf_counter()
    print(f"  Transcription ({transcription.langue}) : {texte!r}   [{t1 - t0:.1f} s]")
    if not texte:
        return xml(["Je n'ai pas compris. Pouvez-vous répéter après le bip ?"], enregistrer=True)

    with conv.verrou:      # l'avis du modèle ne doit pas modifier la fiche pendant ce tour
        # alerte arrivée depuis la dernière phrase : on la lit d'abord
        tardives, conv.messages_tardifs = conv.messages_tardifs, []
        reponses = tardives + conv.repondre(texte)
        print(f"  Réponse prête   [{time.perf_counter() - t1:.1f} s]")
        if conv.termine:
            message_rdv = enregistrer_fiche(conv, canal="voix")
            conversations.pop(cle, None)
            fin_appel = reponses + ([message_rdv.replace("📅 ", "")] if message_rdv else [])
            return xml(fin_appel + [FIN_APPEL], enregistrer=False)
        if conv.alerte_envoyee or conv.fiche.besoin_transport:     # au tableau sans attendre la fin
            enregistrer_fiche(conv, canal="voix")
    return xml(reponses, enregistrer=True)
