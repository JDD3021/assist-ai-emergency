"""Après une conversation terminée, et quartiers ajoutés. Base en mémoire, aucun envoi réel."""
import sqlite3

import pytest

from app import main
from app.noyau import conversation as conv_mod, stockage
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import (ALERTE_ROUGE, AVEC_PLAISIR, FICHE_DEJA_ENREGISTREE, QUESTION_AGE,
                                QUESTION_NOUVEAU_PROBLEME, QUESTION_QUARTIER, avec_choix_chiffres)
from app.noyau.orientation import trouver_zone

TEL = "+22890000007"


@pytest.fixture
def dire(monkeypatch):
    base = sqlite3.connect(":memory:", check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", base)
    monkeypatch.setattr(conv_mod, "tour_de_parole", lambda h: ReponseAgent(
        message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["toux"])))
    stockage.conversations.clear()
    main.fin_conversation.clear()
    return lambda texte: main.traiter_sms(TEL, texte, lambda t, m: None)


def terminer(dire, debut="je tousse depuis 2 jours, 30 ans, Tokoin"):
    for texte in (debut, "non", "Koffi"):
        r = dire(texte)
    assert r["termine"] and len(stockage.lister_fiches()) == 1


@pytest.mark.parametrize("texte", ["merci", "ok", "Merci beaucoup docteur", "d'accord merci", "👍", "non merci"])
def test_politesse(dire, texte):
    terminer(dire)
    assert dire(texte)["reponses"] == [AVEC_PLAISIR] and len(stockage.lister_fiches()) == 1


@pytest.mark.parametrize("texte", ["au secours", "aidez-moi", "il ne respire plus", "il a bu de la javel"])
def test_urgence_apres_la_fin(dire, texte):
    terminer(dire)
    r = dire(texte)
    assert r["reponses"][0] == ALERTE_ROUGE and "Hôpital Central" in r["reponses"][1]
    assert [f["priorite"] for f in stockage.lister_fiches()][0] == "rouge" and len(stockage.lister_fiches()) == 2


def test_urgence_qui_depend_de_la_fiche_precedente(dire):
    terminer(dire, "je suis enceinte depuis 2 jours, 30 ans, Tokoin")
    assert dire("maintenant je saigne")["reponses"][0] == ALERTE_ROUGE


@pytest.mark.parametrize("texte", ["besoin d'aide", "j'ai de la fièvre maintenant", "mes yeux sont rouges"])
def test_nouveau_message_demande_si_nouveau_probleme(dire, texte):
    terminer(dire)
    r = dire(texte)
    assert r["reponses"] == [QUESTION_NOUVEAU_PROBLEME] and r["boutons"] == ["Oui", "Non"]


@pytest.mark.parametrize("oui", ["Oui", "oui", "1"])
def test_oui_ouvre_une_nouvelle_fiche(dire, oui):
    terminer(dire)
    dire("j'ai de la fièvre maintenant")
    r = dire(oui)
    assert r["reponses"] == [QUESTION_AGE] and not r["termine"]
    assert stockage.conversations[f"sms:{TEL}"].messages_patient == ["j'ai de la fièvre maintenant"]


@pytest.mark.parametrize("non", ["Non", "2", "non merci"])
def test_non_rappelle_la_fiche(dire, non):
    terminer(dire)
    dire("j'ai des boutons")
    r = dire(non)
    assert r["reponses"][0].startswith(FICHE_DEJA_ENREGISTREE) and len(stockage.lister_fiches()) == 1


def test_ok_ne_repond_pas_a_la_question(dire):
    terminer(dire)
    dire("j'ai des boutons")
    assert dire("ok")["reponses"] == [QUESTION_NOUVEAU_PROBLEME]


def test_urgence_sans_quartier_va_au_tableau_tout_de_suite(dire):
    r = dire("au secours")
    assert r["reponses"] == [ALERTE_ROUGE, QUESTION_QUARTIER]
    assert [f["priorite"] for f in stockage.lister_fiches()] == ["rouge"]
    dire("Tokoin")
    assert [f["quartier"] for f in stockage.lister_fiches()] == ["Tokoin"]


def test_sms_choix_oui_non():
    assert avec_choix_chiffres(QUESTION_NOUVEAU_PROBLEME).endswith("Répondez 1 = Oui, 2 = Non")


@pytest.mark.parametrize("texte,zone", [
    ("je suis à Gbadago", "centre"), ("Kégué", "est"), ("Hédzranawoé", "est"), ("à Totsi", "ouest"),
    ("Adakpamé", "est"), ("Akodésséwa", "est"), ("Kodjoviakopé", "centre"), ("Bè Kpota", "centre"),
    ("be-kpota", "centre"), ("Agbalépédo", "ouest"), ("Avédji", "ouest"), ("vers Zorro Bar", "centre"),
    ("près de Soted", "centre"), ("au Grand marché", "centre"), ("Université de Lomé", "centre"),
    ("Stade de Kégué", "est"),
])
def test_quartiers_et_lieux_connus(texte, zone):
    assert trouver_zone(texte) == zone


@pytest.mark.parametrize("texte", ["j'ai besoin de toute sorte d'aide", "il est sorti du marché",
                                   "je vais à l'université", "elle est au bar"])
def test_pas_de_faux_quartier(texte):
    assert trouver_zone(texte) is None
