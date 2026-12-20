"""Transformer du texte en voix (texte -> note vocale), sur le même principe que transcription.py.

    parler(texte) -> chemin d'un fichier .ogg (codec Opus), le format des notes vocales WhatsApp.

Le moteur se choisit avec SYNTHESE_MOTEUR (piper par défaut). Pour en ajouter un : une fonction
`(texte, chemin_wav) -> None` dans MOTEURS.

Les phrases FIXES (PHRASES_FIXES) sont mises en cache dans audio_cache/ (ignoré par git) :
leur WAV n'est généré qu'une fois. L'OGG renvoyé est temporaire : appelez liberer(chemin) après usage.
"""
import hashlib
import os
import re
import tempfile

from app.audio import piper_tts

DOSSIER_CACHE = os.getenv("SYNTHESE_CACHE") or "audio_cache"


def _phrases_fixes() -> list[str]:
    from app.noyau.messages import PHRASES_FIXES   # les phrases ne sont écrites que dans messages.py
    return PHRASES_FIXES


MOTEURS = {"piper": piper_tts.synthetiser_wav}


def _nettoyer_pour_voix(texte: str) -> str:
    """Enlève ce qui ne se prononce pas (emojis comme 📅...)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.,;:!?'’()/-]", " ", texte)).strip()


def _encoder_ogg_opus(chemins_wav: list[str], chemin_ogg: str) -> None:
    """Un ou plusieurs WAV, mis bout à bout -> UN SEUL OGG/Opus mono 48 kHz (librairie av)."""
    import av
    with av.open(chemin_ogg, "w", format="ogg") as sortie:
        flux_out = sortie.add_stream("libopus", rate=48000)
        flux_out.layout = "mono"
        # 1er resampler (par fichier) : format commun. 2e (global) : trames de 960 pour Opus.
        global_ = av.AudioResampler(format="s16", layout="mono", rate=48000, frame_size=960)
        for chemin in chemins_wav:
            with av.open(chemin) as entree:
                par_fichier = av.AudioResampler(format="s16", layout="mono", rate=48000)
                for trame in entree.decode(entree.streams.audio[0]):
                    for t in par_fichier.resample(trame):
                        t.pts = None
                        for u in global_.resample(t):
                            sortie.mux(flux_out.encode(u))
        for u in global_.resample(None):
            sortie.mux(flux_out.encode(u))
        sortie.mux(flux_out.encode(None))


def _wav_pour(texte: str) -> tuple[str, bool]:
    """Renvoie (chemin du WAV, est_dans_le_cache). Les phrases fixes ne sont synthétisées qu'une fois."""
    moteur = MOTEURS[(os.getenv("SYNTHESE_MOTEUR") or "piper").strip().lower()]
    fixe = texte in _phrases_fixes()
    if fixe:
        os.makedirs(DOSSIER_CACHE, exist_ok=True)
        chemin = os.path.join(DOSSIER_CACHE, hashlib.sha1(texte.encode("utf-8")).hexdigest()[:16] + ".wav")
        if not os.path.exists(chemin):
            moteur(_nettoyer_pour_voix(texte), chemin + ".tmp")
            os.replace(chemin + ".tmp", chemin)      # jamais de fichier à moitié écrit dans le cache
        return chemin, True
    fd, chemin = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        moteur(_nettoyer_pour_voix(texte), chemin)
    except Exception:
        os.remove(chemin)
        raise
    return chemin, False


def parler_plusieurs(textes: list[str]) -> str:
    """UNE note vocale (.ogg) qui enchaîne tous les textes. Lève une exception si la synthèse échoue.
    Le fichier est temporaire : appelez liberer(chemin) après l'envoi."""
    wavs, a_supprimer = [], []
    fd, ogg = tempfile.mkstemp(suffix=".ogg")
    os.close(fd)
    try:
        for texte in textes:
            chemin, cache = _wav_pour(texte)
            wavs.append(chemin)
            if not cache:
                a_supprimer.append(chemin)
        _encoder_ogg_opus(wavs, ogg)
    except Exception:
        os.remove(ogg)
        raise
    finally:
        for c in a_supprimer:
            os.remove(c)
    return ogg


def parler(texte: str) -> str:
    """Renvoie le chemin d'une note vocale .ogg (temporaire : voir liberer)."""
    return parler_plusieurs([texte])


def liberer(chemin: str) -> None:
    try:
        os.remove(chemin)
    except OSError:
        pass


def precacher() -> None:
    """Prépare l'audio des phrases fixes (au démarrage, en arrière-plan). Ne plante jamais :
    sans Piper ou sans la voix, on le note et on continue (les réponses restent en texte)."""
    try:
        for phrase in _phrases_fixes():
            _wav_pour(phrase)
        print(f"Cache audio prêt ({len(_phrases_fixes())} phrases fixes).")
    except Exception as e:
        print(f"Cache audio non préparé ({e!r}) : réponses en texte seulement.")
