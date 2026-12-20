"""Ce qu'un nouveau venu reçoit : .env.example, numéro d'urgence vide, script de la voix."""
import importlib
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

from app.noyau import messages
from outils import installer_voix

RACINE = Path(__file__).resolve().parents[1]


def test_toutes_les_variables_sont_dans_env_example():
    lues = set()
    for fichier in list((RACINE / "app").rglob("*.py")) + list((RACINE / "eval").glob("*.py")) + list((RACINE / "outils").glob("*.py")):
        lues |= set(re.findall(r'(?:getenv|environ\.get)\(\s*"([A-Z_]+)"', fichier.read_text(encoding="utf-8")))
    assert not lues - set(dotenv_values(RACINE / ".env.example", encoding="utf-8"))


def test_toutes_les_valeurs_de_env_example_sont_vides():
    assert not any(dotenv_values(RACINE / ".env.example", encoding="utf-8").values())


def test_variables_vides_valeurs_par_defaut():
    """Un .env recopié tel quel : tout est vide, rien ne doit planter."""
    vides = dict.fromkeys(dotenv_values(RACINE / ".env.example", encoding="utf-8"), "")
    code = ("from app.noyau import cerveau; from app.audio import whisper_local, synthese;"
            "print(cerveau.MODELE, cerveau.IA_TIMEOUT_FOND, whisper_local.WHISPER_MODELE, synthese.DOSSIER_CACHE)")
    sortie = subprocess.run([sys.executable, "-c", code], cwd=RACINE, env={**os.environ, **vides},
                            capture_output=True, text=True, check=True)
    assert sortie.stdout.split()[-4:] == ["gemma3:4b", "60.0", "base", "audio_cache"]


def test_numero_d_urgence_vide(monkeypatch):
    monkeypatch.setenv("NUMERO_URGENCE", "")
    try:
        assert "le numéro d'urgence local" in importlib.reload(messages).ALERTE_ROUGE
    finally:
        monkeypatch.undo()
        importlib.reload(messages)


def test_voix_deja_presente_pas_de_telechargement(tmp_path):
    (tmp_path / "v.onnx").write_bytes(b"x")
    assert installer_voix.telecharger("v.onnx", tmp_path) is False
