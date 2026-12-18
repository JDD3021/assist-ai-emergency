"""Transformer la voix du patient en texte, avec Whisper en local (gratuit, sans Internet).

faster-whisper est une version rapide de Whisper (le modèle de reconnaissance vocale d'OpenAI)
qui tourne bien sur un PC sans carte graphique.

Test tout seul :  python transcription.py mon_enregistrement.mp3
"""
import os
import sys
import tempfile

import httpx
from faster_whisper import WhisperModel

# "base" = rapide et léger (~150 Mo). "small" = plus précis mais plus lent.
WHISPER_MODELE = os.getenv("WHISPER_MODELE", "base")
_modele = None

# "Indice" donné à Whisper : les mots qu'il risque d'entendre. Il les reconnaît beaucoup mieux
# (surtout les noms de quartiers de Lomé, qu'il n'a presque jamais vus).
VOCABULAIRE = ("Appel au service santé à Lomé, Togo. Quartiers : Agoè, Sogbossito, Légbassito, Togblé, "
               "Zanguéra, Adidogomé, Djidjolé, Sagbado, Avédji, Tokoin, Bè, Kpota, Nyékonakpoè, Hanoukopé, "
               "Amoutivé, Baguida, Avépozo, Akodésséwa. Symptômes : fièvre, maux de tête, mal à la poitrine, "
               "du mal à respirer, nausées, vomissements, j'ai vomi, diarrhée, toux, je tousse beaucoup, forte fièvre, courbatures. J'ai vingt ans, depuis trois jours.")


def _charger_modele() -> WhisperModel:
    """On ne charge le modèle qu'une fois (c'est long), au premier appel."""
    global _modele
    if _modele is None:
        print(f"Chargement de Whisper ({WHISPER_MODELE})...")
        _modele = WhisperModel(WHISPER_MODELE, device="cpu", compute_type="int8")
    return _modele


def precharger() -> None:
    """À appeler au démarrage du serveur : le 1er patient n'attend pas le chargement."""
    _charger_modele()


def transcrire_fichier(chemin: str) -> str:
    segments, _info = _charger_modele().transcribe(
        chemin, language="fr", vad_filter=True, beam_size=5, initial_prompt=VOCABULAIRE)
    return " ".join(s.text.strip() for s in segments).strip()


def transcrire_url(url: str) -> str:
    """Télécharge l'enregistrement d'Africa's Talking puis le transcrit."""
    reponse = httpx.get(url, follow_redirects=True, timeout=30)
    reponse.raise_for_status()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(reponse.content)
        chemin = f.name
    try:
        return transcrire_fichier(chemin)
    finally:
        os.remove(chemin)


if __name__ == "__main__":
    print("Texte reconnu :", transcrire_fichier(sys.argv[1]))
