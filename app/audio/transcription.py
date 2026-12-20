"""Point d'entrée unique de la transcription (voix -> texte). Les canaux n'utilisent que ce fichier.

Le moteur se choisit avec TRANSCRIPTION_MOTEUR=whisper|api (whisper par défaut).
Si le moteur "api" échoue ou met plus de 15 s, on revient automatiquement à Whisper.

Test tout seul :  python -m app.audio.transcription mon_enregistrement.mp3
"""
import os
import sys
import tempfile

import httpx

from app.audio import api_externe, whisper_local
from app.audio.modele import Transcription

__all__ = ["Transcription", "transcrire", "transcrire_url", "precharger"]


def precharger() -> None:
    """À appeler au démarrage du serveur : Whisper est toujours chargé (il sert aussi de secours)."""
    whisper_local.precharger()


def transcrire(chemin_audio: str) -> Transcription:
    if (os.getenv("TRANSCRIPTION_MOTEUR") or "whisper").strip().lower() == "api":
        try:
            return api_externe.transcrire(chemin_audio)
        except Exception as e:
            print(f"  API de transcription indisponible ({e!r}) -> repli sur Whisper")
    return whisper_local.transcrire(chemin_audio)


def transcrire_url(url: str) -> Transcription:
    """Télécharge l'enregistrement (Africa's Talking, Telegram) puis le transcrit."""
    reponse = httpx.get(url, follow_redirects=True, timeout=30)
    reponse.raise_for_status()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(reponse.content)
        chemin = f.name
    try:
        return transcrire(chemin)
    finally:
        os.remove(chemin)


if __name__ == "__main__":
    print("Texte reconnu :", transcrire(sys.argv[1]))
