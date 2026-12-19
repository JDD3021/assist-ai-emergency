"""Synthèse vocale avec un faux moteur (aucun réseau, pas besoin de Piper)."""
import math
import struct
import wave

import pytest

from app.audio import synthese
from app.canaux import whatsapp_bot


def _faux_moteur_factory(appels):
    def faux(texte, chemin_wav):
        appels.append(texte)
        with wave.open(chemin_wav, "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050)
            f.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 10))) for i in range(11025)))
    return faux


@pytest.fixture
def faux(monkeypatch, tmp_path):
    appels = []
    monkeypatch.setitem(synthese.MOTEURS, "faux", _faux_moteur_factory(appels))
    monkeypatch.setenv("SYNTHESE_MOTEUR", "faux")
    monkeypatch.setattr(synthese, "DOSSIER_CACHE", str(tmp_path / "cache"))
    return appels


def test_sortie_ogg_opus(faux):
    chemin = synthese.parler("Une phrase libre.")
    try:
        with open(chemin, "rb") as f:
            assert f.read(4) == b"OggS"
        import av
        with av.open(chemin) as c:
            assert c.streams.audio[0].codec_context.name == "opus"
    finally:
        synthese.liberer(chemin)


def test_phrase_fixe_en_cache(faux):
    phrase = synthese._phrases_fixes()[0]
    assert synthese.parler(phrase) == synthese.parler(phrase)
    assert faux == [phrase]            # générée une seule fois
    synthese.liberer(synthese.parler(phrase))   # le cache n'est pas vidé
    assert faux == [phrase]


def test_synthese_en_panne_le_texte_part_quand_meme(monkeypatch):
    envoyes = []
    monkeypatch.setattr(whatsapp_bot, "envoyer_message", lambda n, t: envoyes.append(t))

    def panne(numero, texte):
        raise RuntimeError("Piper en panne")

    monkeypatch.setattr(whatsapp_bot, "envoyer_note_vocale", panne)
    whatsapp_bot.envoyer_reponse("228", "Bonjour", en_voix=True)
    assert envoyes == ["Bonjour"]


def test_texte_seul_si_le_patient_a_ecrit(monkeypatch):
    monkeypatch.setattr(whatsapp_bot, "envoyer_message", lambda n, t: None)
    monkeypatch.setattr(whatsapp_bot, "envoyer_note_vocale",
                        lambda n, t: pytest.fail("pas de note vocale"))
    whatsapp_bot.envoyer_reponse("228", "Bonjour", en_voix=False)
