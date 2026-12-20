"""Horaires des centres, à heures fixes (données fictives)."""
import sqlite3
from datetime import datetime

import pytest

from app.noyau import orientation, stockage
from app.noyau.conversation import Conversation
from app.noyau.fiche import FicheUrgence
from app.noyau.orientation import DONNEES, FUSEAU, message_orientation, orienter


def le(jour, heure, minute=0):
    """Décembre 2026 : le lundi est le 14, le dimanche le 20."""
    return datetime(2026, 12, jour, heure, minute, tzinfo=FUSEAU)


DIX_HEURES, VINGT_HEURES, DEUX_HEURES, DIMANCHE = le(14, 10), le(14, 20), le(15, 2), le(20, 10)
MOMENTS = [DIX_HEURES, VINGT_HEURES, DEUX_HEURES, DIMANCHE]


def fiche(priorite, quartier="Adidogomé"):
    return FicheUrgence(priorite=priorite, quartier=quartier)


def test_tous_les_centres_ont_des_horaires_structures():
    for c in DONNEES["centres"]:
        assert c["ouverture"] < c["fermeture"] and c["jours"]
        assert orientation.toujours_ouvert(c) == c["urgences"]


@pytest.mark.parametrize("moment", MOMENTS)
def test_rouge_toujours_urgences_24h(moment):
    centre = orienter(fiche("rouge"), moment)
    assert centre["urgences"] and orientation.toujours_ouvert(centre)


@pytest.mark.parametrize("moment,nom,etat", [
    (DIX_HEURES, "Centre de santé Ouest", "ouvert maintenant, ferme à 19h"),
    (VINGT_HEURES, "Hôpital Central", "ouvert maintenant, 24h/24"),
    (DEUX_HEURES, "Hôpital Central", "ouvert maintenant, 24h/24"),
    (DIMANCHE, "Centre de santé Ouest", "ouvert maintenant, ferme à 19h"),
])
def test_orange_un_centre_ouvert(moment, nom, etat):
    message = message_orientation(fiche("orange"), moment)
    assert nom in message and etat in message


@pytest.mark.parametrize("moment,etat", [
    (DIX_HEURES, "ouvert maintenant, ferme à 19h"),
    (VINGT_HEURES, "fermé, ouvre demain à 7h"),
    (DEUX_HEURES, "fermé, ouvre aujourd'hui à 7h"),
    (le(14, 19), "fermé, ouvre demain à 7h"),
    (le(14, 7), "ouvert maintenant"),
])
def test_verte_centre_de_la_zone(moment, etat):
    message = message_orientation(fiche("verte"), moment)
    assert "Centre de santé Ouest" in message and etat in message


@pytest.fixture
def ferme_le_dimanche(monkeypatch):
    """Variante des données : le centre Ouest ne travaille pas le dimanche."""
    centre = next(c for c in DONNEES["centres"] if c["nom"].startswith("Centre de santé Ouest"))
    monkeypatch.setitem(centre, "jours", centre["jours"][:6])
    return centre


def test_dimanche_ferme_on_prend_un_voisin_ouvert(ferme_le_dimanche):
    assert "Centre de santé Centre" in message_orientation(fiche("verte"), DIMANCHE)
    assert "Hôpital Central" in message_orientation(fiche("orange"), DIMANCHE)
    assert orientation.etat_du_centre(ferme_le_dimanche, le(19, 20)) == "fermé, ouvre lundi à 7h"


@pytest.fixture
def base(monkeypatch):
    memoire = sqlite3.connect(":memory:", check_same_thread=False)
    memoire.row_factory = sqlite3.Row
    memoire.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", memoire)
    return memoire


@pytest.mark.parametrize("moment", [DIX_HEURES, VINGT_HEURES, DEUX_HEURES])
def test_verte_creneau_inchange(base, moment):
    centre = orienter(fiche("verte"), moment)
    assert stockage._prochain_creneau(centre, "verte", moment) == datetime(2026, 12, 15, 7, 0)


@pytest.mark.parametrize("moment,attendu", [
    (DIX_HEURES, datetime(2026, 12, 14, 10, 0)),          # le jour même
    (le(14, 10, 5), datetime(2026, 12, 14, 10, 30)),
    (le(14, 18, 45), datetime(2026, 12, 15, 7, 0)),       # plus de créneau : le lendemain matin
    (DIMANCHE, datetime(2026, 12, 20, 10, 0)),
])
def test_orange_centre_ouvert_premier_creneau_libre(base, moment, attendu):
    centre = orienter(fiche("orange"), moment)
    assert stockage._prochain_creneau(centre, "orange", moment) == attendu


def test_orange_saute_un_creneau_pris(base):
    centre = orienter(fiche("orange"), DIX_HEURES)
    base.execute("INSERT INTO fiches (centre, rendez_vous) VALUES (?, ?)", (centre["nom"], "2026-12-14T10:00"))
    assert stockage._prochain_creneau(centre, "orange", DIX_HEURES) == datetime(2026, 12, 14, 10, 30)


def enregistrer(monkeypatch, priorite, moment):
    monkeypatch.setattr(stockage, "heure_actuelle", lambda: moment)
    conv = Conversation()
    conv.fiche = fiche(priorite)
    conv.etat = "termine"
    message = stockage.enregistrer_fiche(conv, "message")
    [ligne] = stockage.lister_fiches()
    return message, ligne


@pytest.mark.parametrize("moment", [VINGT_HEURES, DEUX_HEURES])
def test_orange_la_nuit_sans_rendez_vous(base, monkeypatch, moment):
    message, ligne = enregistrer(monkeypatch, "orange", moment)
    assert message is None and ligne["rendez_vous"] is None and "Hôpital Central" in ligne["centre"]
    texte = message_orientation(fiche("orange"), moment)
    assert texte.startswith("Présentez-vous à l'accueil de l'hôpital dès que possible, aujourd'hui.")
    assert "Rendez-vous" not in texte and "Hôpital Central" in texte


def test_orange_le_jour_reserve_aujourdhui(base, monkeypatch):
    message, ligne = enregistrer(monkeypatch, "orange", DIX_HEURES)
    assert ligne["rendez_vous"] == "2026-12-14T10:00" and "14/12 à 10h00" in message


def test_creneaux_pris_et_jour_ferme(base, ferme_le_dimanche):
    samedi_soir = le(19, 20)
    lundi = datetime(2026, 12, 21, 7, 0)
    assert stockage._prochain_creneau(ferme_le_dimanche, "verte", samedi_soir) == lundi
    for heure in range(7, 19):
        for minute in (0, 30):
            base.execute("INSERT INTO fiches (centre, rendez_vous) VALUES (?, ?)",
                         (ferme_le_dimanche["nom"], f"2026-12-21T{heure:02d}:{minute:02d}"))
    assert stockage._prochain_creneau(ferme_le_dimanche, "verte", samedi_soir) == datetime(2026, 12, 22, 7, 0)
