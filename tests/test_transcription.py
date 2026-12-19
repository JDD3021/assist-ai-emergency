"""Le repli sur Whisper quand l'API de transcription est en panne (faux moteurs, aucun réseau)."""
from app.audio import transcription
from app.audio.modele import Transcription


def _faux_whisper(chemin):
    return Transcription(texte="j'ai de la fièvre", texte_original="j'ai de la fièvre", langue="fr")


def test_repli_sur_whisper_si_api_en_panne(monkeypatch):
    monkeypatch.setenv("TRANSCRIPTION_MOTEUR", "api")

    def api_en_panne(chemin):
        raise TimeoutError("pas de réponse en 15 s")

    monkeypatch.setattr(transcription.api_externe, "transcrire", api_en_panne)
    monkeypatch.setattr(transcription.whisper_local, "transcrire", _faux_whisper)
    assert transcription.transcrire("audio.mp3").texte == "j'ai de la fièvre"


def test_api_utilisee_quand_elle_marche(monkeypatch):
    monkeypatch.setenv("TRANSCRIPTION_MOTEUR", "api")
    monkeypatch.setattr(transcription.api_externe, "transcrire",
                        lambda c: Transcription("j'ai mal", "me dzi", "ee"))
    monkeypatch.setattr(transcription.whisper_local, "transcrire", _faux_whisper)
    r = transcription.transcrire("audio.mp3")
    assert (r.texte, r.texte_original, r.langue) == ("j'ai mal", "me dzi", "ee")


def test_whisper_par_defaut(monkeypatch):
    monkeypatch.delenv("TRANSCRIPTION_MOTEUR", raising=False)

    def api_interdite(chemin):
        raise AssertionError("l'API ne doit pas être appelée")

    monkeypatch.setattr(transcription.api_externe, "transcrire", api_interdite)
    monkeypatch.setattr(transcription.whisper_local, "transcrire", _faux_whisper)
    assert transcription.transcrire("audio.mp3").langue == "fr"
