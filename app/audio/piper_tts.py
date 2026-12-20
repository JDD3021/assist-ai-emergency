"""Moteur de synthèse 1 : Piper (piper-tts), gratuit et hors ligne.

La voix (2 fichiers) se télécharge une fois, depuis
  https://huggingface.co/rhasspy/piper-voices/tree/main/fr/fr_FR/siwis/medium
  - fr_FR-siwis-medium.onnx
  - fr_FR-siwis-medium.onnx.json
et se range dans le dossier  voix/  à la racine du projet (ignoré par git).
Pour une autre voix : PIPER_VOIX=chemin/vers/autre_voix.onnx dans .env.
"""
import os
import wave

VOIX_PAR_DEFAUT = os.path.join("voix", "fr_FR-siwis-medium.onnx")
_voix = None


def _charger_voix():
    global _voix
    if _voix is None:
        from piper import PiperVoice
        chemin = os.getenv("PIPER_VOIX") or VOIX_PAR_DEFAUT
        if not os.path.exists(chemin):
            raise FileNotFoundError(f"Voix Piper introuvable : {chemin} (voir app/audio/piper_tts.py)")
        print(f"Chargement de la voix Piper ({chemin})...")
        _voix = PiperVoice.load(chemin)
    return _voix


def synthetiser_wav(texte: str, chemin_wav: str) -> None:
    voix = _charger_voix()
    with wave.open(chemin_wav, "wb") as f:
        if hasattr(voix, "synthesize_wav"):      # piper-tts >= 1.3
            voix.synthesize_wav(texte, f)
        else:                                    # piper-tts 1.2
            voix.synthesize(texte, f)
