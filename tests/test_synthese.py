"""Synthèse vocale avec un faux moteur (aucun réseau, pas besoin de Piper)."""
import math
import struct
import wave

import pytest

from app.audio import synthese
from app.canaux import whatsapp_bot
from app.noyau import messages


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


def _infos(chemin):
    import av
    with av.open(chemin) as c:
        flux = c.streams.audio[0]
        return flux.codec_context.name, float(c.duration) / 1_000_000


def test_sortie_ogg_opus(faux):
    chemin = synthese.parler("Une phrase libre.")
    try:
        with open(chemin, "rb") as f:
            assert f.read(4) == b"OggS"
        assert _infos(chemin)[0] == "opus"
    finally:
        synthese.liberer(chemin)


def test_plusieurs_textes_une_seule_note(faux):
    un = synthese.parler("Premier.")
    deux = synthese.parler_plusieurs(["Premier.", "Deuxième."])
    try:
        assert _infos(deux)[1] > 1.7 * _infos(un)[1]      # deux phrases enchaînées dans UN fichier
    finally:
        synthese.liberer(un)
        synthese.liberer(deux)


def test_phrase_fixe_en_cache(faux):
    synthese.liberer(synthese.parler(messages.ACCUEIL))
    synthese.liberer(synthese.parler(messages.ACCUEIL))
    assert faux == [messages.ACCUEIL]        # synthétisée une seule fois


def test_precacher_ne_plante_pas_sans_piper(monkeypatch, tmp_path):
    def absent(texte, chemin):
        raise FileNotFoundError("voix absente")
    monkeypatch.setitem(synthese.MOTEURS, "piper", absent)
    monkeypatch.setenv("SYNTHESE_MOTEUR", "piper")
    monkeypatch.setattr(synthese, "DOSSIER_CACHE", str(tmp_path / "cache"))
    synthese.precacher()                      # ne lève rien


def test_precacher_remplit_le_cache(faux):
    synthese.precacher()
    assert faux == [synthese._nettoyer_pour_voix(p) for p in messages.PHRASES_FIXES]


def test_synthese_en_panne_les_textes_sont_deja_partis(monkeypatch):
    def panne(numero, textes):
        raise RuntimeError("Piper en panne")
    monkeypatch.setattr(whatsapp_bot, "envoyer_note_vocale", panne)
    whatsapp_bot.envoyer_note_vocale_sure("228", ["Bonjour"])     # ne lève rien


def test_une_seule_note_pour_plusieurs_messages(monkeypatch):
    textes, notes = [], []
    monkeypatch.setattr(whatsapp_bot, "envoyer_message", lambda n, t: textes.append(t))
    monkeypatch.setattr(whatsapp_bot, "envoyer_note_vocale", lambda n, t: notes.append(t))
    routes = whatsapp_bot.creer_routes(lambda i, t, envoyer: [envoyer(i, "A"), envoyer(i, "B")])
    traiter_message = next(c for c in routes.routes if c.path == "/whatsapp" and "POST" in c.methods)
    # on appelle la fonction interne via la fermeture de la route
    f = traiter_message.endpoint
    interne = next(v for v in f.__closure__ if callable(v.cell_contents)
                   and v.cell_contents.__name__ == "traiter_message").cell_contents
    interne({"from": "228", "type": "text", "text": {"body": "x"}})
    assert textes == ["A", "B"] and notes == []          # patient qui écrit : pas de voix

    from app.audio import transcription
    monkeypatch.setattr(whatsapp_bot, "telecharger_audio", lambda _id: _fichier_vide())
    monkeypatch.setattr(transcription, "transcrire", lambda c: transcription.Transcription("x", "x", "fr"))
    textes.clear()
    interne({"from": "228", "type": "audio", "audio": {"id": "1"}})
    assert textes[-2:] == ["A", "B"]
    assert notes == [["A", "B"]]                         # patient qui parle : UNE note pour A et B


def _fichier_vide():
    import tempfile
    fd, chemin = tempfile.mkstemp(suffix=".ogg")
    import os
    os.close(fd)
    return chemin
