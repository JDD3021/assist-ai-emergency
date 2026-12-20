"""Tests de la logique de Conversation, SANS Ollama : le modèle est remplacé par un faux."""
import pytest

from app.noyau import conversation as conv_mod
from app.noyau.extraction import extraire_age, extraire_duree
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import (QUESTION_AGE, QUESTION_DANGER, QUESTION_DUREE, QUESTION_NOM,
                                QUESTION_QUARTIER)


@pytest.fixture
def faux_modele(monkeypatch):
    """Un « modèle » qui se trompe exprès : il invente des dangers, un âge et un quartier."""
    def faux(historique):
        return ReponseAgent(
            message_au_patient="Quel est votre nom ?", termine=False,
            fiche=FicheUrgence(symptomes=["fièvre"], signes_de_danger=["fièvre", "non"], age=99,
                               quartier="Lomé", debut_symptomes="depuis toujours", priorite="rouge"))
    monkeypatch.setattr(conv_mod, "tour_de_parole", faux)


def test_2a_le_modele_ne_remplit_pas_signes_de_danger(faux_modele):
    c = conv_mod.Conversation()
    c.repondre("J'ai de la fièvre")
    c.attendre_modele()
    assert c.fiche.signes_de_danger == []
    assert c.fiche.priorite == "orange"       # « rouge » du modèle sans danger du code => orange
    assert c.fiche.age is None and c.fiche.quartier is None   # âge et quartier du modèle ignorés


def test_2a_un_oui_a_la_question_de_danger_declenche_le_rouge(faux_modele):
    c = conv_mod.Conversation()
    c.repondre("fièvre depuis 2 jours, 30 ans, Tokoin")
    assert c.champ_demande == "danger"
    c.repondre("oui")
    assert c.termine and c.fiche.priorite == "rouge" and c.fiche.signes_de_danger


def test_2b_quartier_age_duree_trouves_dans_le_premier_message(faux_modele):
    c = conv_mod.Conversation()
    r = c.repondre("Mon fils de 3 ans a de la fièvre depuis 2 jours, nous sommes à Sogbossito")
    assert (c.fiche.age, c.fiche.debut_symptomes, c.fiche.quartier) == (3, "depuis 2 jours", "Sogbossito")
    assert r == [QUESTION_DANGER]             # rien n'est redemandé


def test_2b_une_information_trouvee_nest_jamais_redemandee(faux_modele):
    c = conv_mod.Conversation()
    c.repondre("mal de tête, 30 ans, Agoè")
    assert c.champ_demande == "duree"
    r = c.repondre("depuis hier")
    assert r == [QUESTION_DANGER]
    questions = {QUESTION_AGE, QUESTION_QUARTIER}
    assert not questions & set(r)


def test_2b_age_et_duree_regex():
    assert extraire_age("bébé de 8 mois") == 0
    assert extraire_age("ma femme enceinte de 7 mois, 26 ans") == 26
    assert extraire_age("depuis 2 ans j'ai mal") is None      # c'est une durée, pas un âge
    assert extraire_age("35", demande=True) == 35
    assert extraire_duree("fièvre depuis 2 jours et il vomit") == "depuis 2 jours"
    assert extraire_duree("2 jours", demande=True) == "2 jours"
    assert extraire_duree("j'ai mal") is None


def test_2b_danger_avec_quartier_connu_termine_tout_de_suite(faux_modele):
    c = conv_mod.Conversation()
    r = c.repondre("Mon père a mal à la poitrine, on est à Agoè")
    assert c.termine and c.fiche.priorite == "rouge" and len(r) == 2


def test_2b_danger_sans_quartier_demande_le_quartier_puis_oriente(faux_modele):
    c = conv_mod.Conversation()
    r = c.repondre("Mon voisin s'est évanoui")
    assert r[1] == QUESTION_QUARTIER and not c.termine
    c.repondre("On est à Avepozo, on a besoin d'une ambulance")
    assert c.termine and c.fiche.quartier == "Avépozo"


def test_2e_le_nom_est_demande_en_dernier(faux_modele):
    c = conv_mod.Conversation()
    c.repondre("fièvre depuis 2 jours, 30 ans, Tokoin")
    assert c.champ_demande == "danger"
    r = c.repondre("non, rien de tout ça")
    assert r == [QUESTION_NOM]
    c.repondre("Koffi")
    assert c.termine and c.fiche.nom == "Koffi"


def test_2e_apres_deux_je_ne_sais_pas_on_passe_au_champ_suivant(faux_modele):
    c = conv_mod.Conversation()
    r = c.repondre("fièvre, 30 ans, Tokoin")
    assert r == [QUESTION_DUREE]
    assert c.repondre("je ne sais pas") == [QUESTION_DUREE]   # 1er refus : on redemande
    assert c.repondre("je ne sais pas") == [QUESTION_DANGER]  # 2e refus : on passe à la suite


def test_priorite_decidee_par_le_code_pas_par_le_modele(monkeypatch):
    """Le faux modèle dit « rouge » ; le code, lui, trouve un rhume => verte."""
    def faux(historique):
        return ReponseAgent(message_au_patient="?", termine=False,
                            fiche=FicheUrgence(symptomes=["rhume"], priorite="rouge"))
    monkeypatch.setattr(conv_mod, "tour_de_parole", faux)
    c = conv_mod.Conversation()
    c.repondre("J'ai le nez qui coule depuis 2 jours, 25 ans, Tokoin")
    c.repondre("non, rien de tout ça")
    c.repondre("non")
    assert c.termine and c.fiche.priorite == "verte"


def test_conversation_continue_sans_le_modele(monkeypatch):
    def panne(historique):
        raise RuntimeError("prediction aborted, token repeat limit reached")
    monkeypatch.setattr(conv_mod, "tour_de_parole", panne)
    c = conv_mod.Conversation()
    r = c.repondre("Mon enfant de 6 ans a mal au ventre depuis hier, on est à Anfamé")
    assert r == [QUESTION_DANGER]                       # le code a tout extrait : question fixe
    assert c.fiche.symptomes and c.fiche.quartier == "Anfamé" and c.fiche.age == 6
    c.attendre_modele()
    c.repondre("je ne sais pas")
    c.repondre("non")
    assert c.termine and c.fiche.priorite == "orange" and not c.modele_disponible


def test_appel_ollama_options_et_un_seul_reessai(monkeypatch):
    from types import SimpleNamespace

    from app.noyau import cerveau
    appels = []

    def faux_chat(**kwargs):
        appels.append(kwargs)
        if len(appels) == 1:
            raise RuntimeError("token repeat limit reached")
        contenu = ReponseAgent(message_au_patient="ok", fiche=FicheUrgence(), termine=False).model_dump_json()
        return SimpleNamespace(message=SimpleNamespace(content=contenu))
    def brancher(fonction):
        monkeypatch.setattr(cerveau.ollama, "Client", lambda **k: SimpleNamespace(chat=fonction))
    brancher(faux_chat)
    assert cerveau.tour_de_parole([]).message_au_patient == "ok"
    assert len(appels) == 2
    assert appels[0]["options"]["repeat_penalty"] == 1.15 and appels[0]["options"]["num_predict"] == 400

    appels.clear()
    brancher(lambda **k: (appels.append(k), 1 / 0)[1])
    with pytest.raises(ZeroDivisionError):
        cerveau.tour_de_parole([])
    assert len(appels) == 2                              # 1 essai + 1 réessai, pas plus
