"""Moteur 1 : Whisper en local (gratuit, sans Internet).

faster-whisper est une version rapide de Whisper (le modèle de reconnaissance vocale d'OpenAI)
qui tourne bien sur un PC sans carte graphique.
"""
import os

from app.audio.modele import Transcription

# "base" = rapide et léger (~150 Mo). "small" = plus précis mais plus lent.
WHISPER_MODELE = os.getenv("WHISPER_MODELE") or "base"
_modele = None

# "Indice" donné à Whisper : les mots qu'il risque d'entendre. Il les reconnaît beaucoup mieux
# (surtout les noms de quartiers de Lomé, qu'il n'a presque jamais vus).
# Limite de Whisper : 223 « tokens ». Au-delà, le DÉBUT est coupé sans erreur : mesurer avant d'ajouter.
VOCABULAIRE = ("Santé à Lomé, Togo. Quartiers : Agoè, Sogbossito, Légbassito, Togblé, Zanguéra, Adidogomé, "
               "Djidjolé, Sagbado, Avédji, Totsi, Agbalépédo, Tokoin, Gbadago, Bè, Bè Kpota, Nyékonakpoè, "
               "Hanoukopé, Kodjoviakopé, Amoutivé, Baguida, Avépozo, Akodésséwa, Adakpamé, Kégué, Hédzranawoé, "
               "Zorro Bar, Soted, Grand marché. Fièvre, mal à la poitrine, du mal à respirer, vomissements, "
               "diarrhée, toux. J'ai vingt ans, depuis trois jours.")


def _charger_modele():
    """On ne charge le modèle qu'une fois (c'est long), au premier appel."""
    global _modele
    if _modele is None:
        from faster_whisper import WhisperModel
        print(f"Chargement de Whisper ({WHISPER_MODELE})...")
        _modele = WhisperModel(WHISPER_MODELE, device="cpu", compute_type="int8")
    return _modele


def precharger() -> None:
    """À appeler au démarrage du serveur : le 1er patient n'attend pas le chargement."""
    _charger_modele()


def transcrire(chemin_audio: str) -> Transcription:
    segments, _info = _charger_modele().transcribe(
        chemin_audio, language="fr", vad_filter=True, beam_size=5, initial_prompt=VOCABULAIRE)
    texte = " ".join(s.text.strip() for s in segments).strip()
    return Transcription(texte=texte, texte_original=texte, langue="fr")
