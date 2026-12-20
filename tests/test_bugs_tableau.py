"""Bugs vus au tableau : nom pris pour un quartier, nom officiel, « depuis depuis »."""
import sqlite3

import pytest

from app import main
from app.noyau import stockage
from app.noyau.nom import extraire_nom
from app.noyau.orientation import DONNEES, chercher_quartier, simplifier, trouver_zone
from tests.test_position import dire, fiches  # noqa: F401  (base en mémoire, modèle factice)


# 1a. Le nom
@pytest.mark.parametrize("texte, nom", [
    ("Je m'appelle Kodjo", "Kodjo"), ("je m’appelle kodjo mensah et j'ai mal", "kodjo mensah"),
    ("Mon nom est Akossiwa.", "Akossiwa"), ("c'est Kodjo qui parle", "Kodjo"),
    ("Il s'appelle Jean-Paul, 4 ans", "Jean-Paul"), ("je m'appelle Ama à Tokoin", "Ama"),
    ("c'est grave", None), ("j'ai mal au ventre", None),
])
def test_extraire_nom(texte, nom):
    assert extraire_nom(texte)[0] == nom


@pytest.mark.parametrize("texte", ["Je m'appelle Kodjo", "mon nom est Baguida", "c'est Tokoin qui parle"])
def test_pas_de_quartier_dans_le_nom(dire, texte):  # noqa: F811
    r = dire(texte)
    assert r["fiche"]["quartier"] is None and r["fiche"]["nom"]


def test_quartier_a_cote_du_nom(dire):  # noqa: F811
    r = dire("je m'appelle Kodjo, j'habite à Agbalepedo")
    assert (r["fiche"]["nom"], r["fiche"]["quartier"]) == ("Kodjo", "Agbalépédo")


def test_reponse_a_la_question_du_nom(dire):  # noqa: F811
    for texte in ("je tousse depuis 2 jours, 30 ans", "nulle part", "nulle part", "non"):
        dire(texte)
    r = dire("Tokoin")                       # la personne s'appelle ainsi
    assert (r["fiche"]["nom"], r["fiche"]["quartier"]) == ("Tokoin", None)


# 1b. Début de mot : au moins 70 % du nom
@pytest.mark.parametrize("mot", ["kodjo", "kodjov", "kodjovi", "adido", "sogbo"])
def test_debut_trop_court(mot):
    assert chercher_quartier(mot) is None


@pytest.mark.parametrize("mot, officiel", [("kodjoviako", "Kodjoviakopé"), ("sogbossit", "Sogbossito"),
                                           ("adidogom", "Adidogomé")])
def test_debut_assez_long(mot, officiel):
    assert chercher_quartier(mot)[1] == officiel


# 2. Nom officiel
@pytest.mark.parametrize("texte, officiel", [
    ("je suis à agbalepedo", "Agbalépédo"), ("AGOE", "Agoè"), ("vers be kpota", "Bè Kpota"),
    ("au grand marche", "Grand Marché"), ("hedzranawoe", "Hédzranawoé"), ("togbe", "Togblé"),
])
def test_nom_officiel(texte, officiel):
    assert chercher_quartier(texte)[1] == officiel


def test_chaque_quartier_a_un_nom_officiel_dans_la_meme_zone():
    for zone, noms in DONNEES["zones"].items():
        for nom in noms:
            officiel = DONNEES["noms_officiels"][simplifier(nom)]
            assert trouver_zone(officiel) == zone


def test_nom_officiel_enregistre(dire):  # noqa: F811
    for texte in ("je tousse depuis 2 jours, 30 ans, agbalepedo", "non", "Koffi"):
        dire(texte)
    assert fiches()[0]["quartier"] == "Agbalépédo"


# 3. « depuis depuis »
@pytest.mark.parametrize("duree, affiche", [
    ("depuis 2 jours", "depuis 2 jours"), ("Depuis hier", "Depuis hier"), ("il y a 3 jours", "il y a 3 jours"),
    ("2 jours", "depuis 2 jours"), ("hier", "depuis hier"), (None, None),
])
def test_duree_lisible(monkeypatch, duree, affiche):
    base = sqlite3.connect(":memory:", check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", base)
    base.execute("INSERT INTO fiches (debut_symptomes, priorite, statut) VALUES (?, 'verte', 'nouveau')", (duree,))
    assert stockage.lister_fiches()[0]["duree_lisible"] == affiche


def test_tableau_n_ajoute_pas_depuis():
    page = (main.WEB / "tableau.html").read_text(encoding="utf-8")
    assert "f.duree_lisible" in page and '" · depuis "' not in page
