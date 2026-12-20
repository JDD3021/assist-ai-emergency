"""Le patient n'attend jamais le modèle : il travaille en arrière-plan."""
import time
from types import SimpleNamespace

from app.noyau import cerveau, conversation as conv_mod
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import QUESTION_AGE, QUESTION_DANGER, QUESTION_DUREE


def test_modele_lent_question_fixe_en_moins_de_7_s(monkeypatch, capsys):
    def lent(**k):
        time.sleep(10)
        raise AssertionError("trop tard")
    monkeypatch.setattr(cerveau.ollama, "Client", lambda **k: SimpleNamespace(chat=lent))
    monkeypatch.setattr(cerveau, "IA_TIMEOUT_FOND", 6)
    c = conv_mod.Conversation()
    debut = time.monotonic()
    reponses = c.repondre("j'ai mal au ventre")
    assert time.monotonic() - debut < 1      # pas même les 6 s
    assert reponses == [QUESTION_AGE] and c.fiche.symptomes == ["j'ai mal au ventre"]
    assert c.attendre_modele() == []
    assert "IA : abandon après 6 s (plan B)" in capsys.readouterr().out


def test_les_deux_essais_partagent_le_delai(monkeypatch):
    def erreur_puis_lent(**k):
        erreur_puis_lent.appels += 1
        time.sleep(0.6 if erreur_puis_lent.appels == 1 else 5)
        raise RuntimeError("token repeat limit reached")
    erreur_puis_lent.appels = 0
    monkeypatch.setattr(cerveau.ollama, "Client", lambda **k: SimpleNamespace(chat=erreur_puis_lent))
    monkeypatch.setattr(cerveau, "IA_TIMEOUT_FOND", 1)
    debut = time.monotonic()
    try:
        cerveau.tour_de_parole([])
    except cerveau.IaTropLente:
        pass
    assert time.monotonic() - debut < 1.5 and erreur_puis_lent.appels == 2


def test_pas_dappel_pour_une_reponse_courte(monkeypatch, capsys):
    appels = []

    def faux(historique):
        appels.append(1)
        return ReponseAgent(message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["toux"]))
    monkeypatch.setattr(conv_mod, "tour_de_parole", faux)
    c = conv_mod.Conversation()
    assert c.repondre("je tousse") == [QUESTION_AGE]
    assert c.repondre("30 ans") == [QUESTION_DUREE]
    c.repondre("2 jours")
    assert c.repondre("Tokoin") == [QUESTION_DANGER]
    c.attendre_modele()
    assert len(appels) == 1
    sortie = capsys.readouterr().out
    assert sortie.count("IA : ") == 4 and "IA : non appelée (les règles suffisent)" in sortie
    c.repondre("non mais depuis ce matin il dort beaucoup et parle peu")   # nouvelle description
    c.attendre_modele()
    assert len(appels) == 2
