"""Moteur 2 : une API externe de transcription (modèle générique, à adapter).

Variables d'environnement :
  TRANSCRIPTION_API_URL  adresse de l'API
  TRANSCRIPTION_API_KEY  clé d'accès

Toute erreur (réseau, délai de 15 s dépassé, réponse inattendue) lève une exception :
c'est app/audio/transcription.py qui rattrape et bascule sur Whisper.
"""
import os

import httpx

from app.audio.modele import Transcription

DELAI_SECONDES = 15


def _traduire_en_francais(texte: str, langue: str) -> str:
    """TODO : traduire `texte` (éwé, mina...) vers le français.
    Options possibles : l'API de transcription le fait déjà, une API de traduction, ou un modèle local.
    Pour l'instant on renvoie le texte tel quel (le cerveau recevra de l'éwé non traduit !)."""
    return texte


def transcrire(chemin_audio: str) -> Transcription:
    url = os.getenv("TRANSCRIPTION_API_URL", "")
    cle = os.getenv("TRANSCRIPTION_API_KEY", "")
    if not url:
        raise RuntimeError("TRANSCRIPTION_API_URL n'est pas défini")

    # TODO : adapter l'authentification (ici : « Authorization: Bearer <clé> »).
    entetes = {"Authorization": f"Bearer {cle}"}

    with open(chemin_audio, "rb") as f:
        # TODO : adapter le nom du champ du fichier ("file" ?) et les paramètres éventuels
        # (langue attendue, format...) à la documentation de l'API.
        reponse = httpx.post(url, headers=entetes, files={"file": f}, timeout=DELAI_SECONDES)
    reponse.raise_for_status()
    donnees = reponse.json()

    # TODO : adapter les noms des champs de la réponse JSON à la documentation de l'API.
    texte_original = (donnees.get("text") or "").strip()
    langue = donnees.get("language") or "fr"

    # TODO : adapter si l'API renvoie des codes différents (ex. "ewe" au lieu de "ee").
    if langue == "fr":
        texte = texte_original
    else:
        texte = _traduire_en_francais(texte_original, langue)
    return Transcription(texte=texte, texte_original=texte_original, langue=langue)
