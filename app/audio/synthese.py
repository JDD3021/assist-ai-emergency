"""Transformer du texte en voix (texte -> note vocale), sur le même principe que transcription.py.

    parler(texte) -> chemin d'un fichier .ogg (codec Opus), le format des notes vocales WhatsApp.

Le moteur se choisit avec SYNTHESE_MOTEUR (piper par défaut). Pour en ajouter un : une fonction
`(texte, chemin_wav) -> None` dans MOTEURS.

Les phrases FIXES (PHRASES_FIXES) sont mises en cache dans audio_cache/ (ignoré par git) :
l'audio n'est généré qu'une fois. Les autres fichiers sont temporaires : appelez liberer(chemin) après usage.
"""
import hashlib
import os
import tempfile

from app.audio import piper_tts

DOSSIER_CACHE = os.getenv("SYNTHESE_CACHE", "audio_cache")


def _phrases_fixes() -> list[str]:
    from app.noyau.cerveau import NUMERO_URGENCE, QUESTION_DANGER   # lecture seule
    from app.noyau.conversation import ACCUEIL
    # Même texte que l'alerte rouge de app/noyau/conversation.py : à garder identique.
    alerte = f"C'est une urgence. Appelez immédiatement {NUMERO_URGENCE}. Restez auprès de la personne."
    return [ACCUEIL, QUESTION_DANGER, alerte]


MOTEURS = {"piper": piper_tts.synthetiser_wav}


def _convertir_en_ogg_opus(chemin_wav: str, chemin_ogg: str) -> None:
    """WAV -> OGG/Opus mono 48 kHz, avec la librairie av (déjà installée avec faster-whisper)."""
    import av
    with av.open(chemin_wav) as entree, av.open(chemin_ogg, "w", format="ogg") as sortie:
        flux_in = entree.streams.audio[0]
        flux_out = sortie.add_stream("libopus", rate=48000)
        flux_out.layout = "mono"
        resampler = av.AudioResampler(format="s16", layout="mono", rate=48000, frame_size=960)
        for trame in entree.decode(flux_in):
            for t in resampler.resample(trame):
                sortie.mux(flux_out.encode(t))
        for t in resampler.resample(None):
            sortie.mux(flux_out.encode(t))
        sortie.mux(flux_out.encode(None))


def _fabriquer(texte: str, chemin_ogg: str) -> None:
    moteur = MOTEURS[os.getenv("SYNTHESE_MOTEUR", "piper").strip().lower()]
    fd, wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        moteur(texte, wav)
        _convertir_en_ogg_opus(wav, chemin_ogg)
    finally:
        os.remove(wav)


def parler(texte: str) -> str:
    """Renvoie le chemin d'une note vocale .ogg. Lève une exception si la synthèse échoue."""
    if texte in _phrases_fixes():
        os.makedirs(DOSSIER_CACHE, exist_ok=True)
        nom = hashlib.sha1(texte.encode("utf-8")).hexdigest()[:16] + ".ogg"
        chemin = os.path.join(DOSSIER_CACHE, nom)
        if not os.path.exists(chemin):
            _fabriquer(texte, chemin + ".tmp")
            os.replace(chemin + ".tmp", chemin)       # jamais de fichier à moitié écrit dans le cache
        return chemin
    fd, chemin = tempfile.mkstemp(suffix=".ogg")
    os.close(fd)
    try:
        _fabriquer(texte, chemin)
    except Exception:
        os.remove(chemin)
        raise
    return chemin


def liberer(chemin: str) -> None:
    """Supprime le fichier sauf s'il est dans le cache."""
    if os.path.abspath(os.path.dirname(chemin)) != os.path.abspath(DOSSIER_CACHE):
        try:
            os.remove(chemin)
        except OSError:
            pass
