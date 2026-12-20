"""Télécharge la voix française de Piper dans voix/ (environ 63 Mo).

    python outils/installer_voix.py
"""
import json
import sys
from pathlib import Path

import httpx

VOIX = "fr_FR-siwis-medium"
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium"
DOSSIER = Path(__file__).resolve().parent.parent / "voix"


def telecharger(nom: str, dossier: Path = DOSSIER) -> bool:
    """Télécharge un fichier s'il manque. Renvoie True s'il a été téléchargé."""
    cible = dossier / nom
    if cible.exists() and cible.stat().st_size > 0:
        return False
    dossier.mkdir(parents=True, exist_ok=True)
    partiel = dossier / (nom + ".partiel")          # jamais de voix à moitié écrite
    with httpx.stream("GET", f"{BASE}/{nom}", follow_redirects=True, timeout=60) as reponse:
        reponse.raise_for_status()
        with partiel.open("wb") as f:
            for morceau in reponse.iter_bytes():
                f.write(morceau)
    partiel.replace(cible)
    return True


def main() -> int:
    try:
        for nom in (f"{VOIX}.onnx.json", f"{VOIX}.onnx"):
            print(f"{nom} : {'téléchargé' if telecharger(nom) else 'déjà présent'}")
        json.loads((DOSSIER / f"{VOIX}.onnx.json").read_text(encoding="utf-8"))
    except (httpx.HTTPError, OSError, ValueError) as erreur:
        print(f"Échec : {type(erreur).__name__} : {erreur}")
        return 1
    print(f"Voix installée dans {DOSSIER}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
