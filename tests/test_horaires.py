"""Horaires des centres, à heures fixes (données fictives)."""
import sqlite3
from datetime import datetime

import pytest

from app.noyau import orientation, stockage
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


@pytest.mark.parametrize("priorite,moment,attendu", [
    ("verte", DIX_HEURES, datetime(2026, 12, 15, 7, 0)),       # ouvert : demain à l'ouverture
    ("verte", VINGT_HEURES, datetime(2026, 12, 15, 7, 0)),     # fermé : prochaine ouverture
    ("verte", DEUX_HEURES, datetime(2026, 12, 15, 7, 0)),      # fermé : le matin même
    ("orange", VINGT_HEURES, datetime(2026, 12, 15, 8, 0)),    # hôpital : consultations de jour
])
def test_creneaux_dans_les_horaires(base, priorite, moment, attendu):
    assert stockage._prochain_creneau(orienter(fiche(priorite), moment), moment) == attendu


def test_creneaux_pris_et_jour_ferme(base, ferme_le_dimanche):
    samedi_soir = le(19, 20)
    assert stockage._prochain_creneau(ferme_le_dimanche, samedi_soir) == datetime(2026, 12, 21, 7, 0)
    for heure in range(7, 19):
        for minute in (0, 30):
            base.execute("INSERT INTO fiches (centre, rendez_vous) VALUES (?, ?)",
                         (ferme_le_dimanche["nom"], f"2026-12-21T{heure:02d}:{minute:02d}"))
    assert stockage._prochain_creneau(ferme_le_dimanche, samedi_soir) == datetime(2026, 12, 22, 7, 0)
