"""Sans quartier reconnu : le centre le plus proche de la position envoyée."""
from datetime import datetime

import pytest

from app.noyau.fiche import FicheUrgence
from app.noyau.orientation import DONNEES, FUSEAU, distance_km, message_orientation, orienter
from tests.test_position import dire, fiches  # noqa: F401  (base en mémoire, modèle factice)

MIDI = datetime(2026, 3, 2, 12, 0, tzinfo=FUSEAU)
NUIT = datetime(2026, 3, 2, 23, 0, tzinfo=FUSEAU)
PRES = {"nord": (6.2230, 1.2050), "ouest": (6.1800, 1.1600), "est": (6.1600, 1.3100), "centre": (6.1300, 1.2320)}


def fiche(priorite, zone, quartier=None):
    latitude, longitude = PRES[zone]
    return FicheUrgence(priorite=priorite, quartier=quartier, latitude=latitude, longitude=longitude)


def nom(priorite, zone, moment=MIDI, quartier=None):
    return orienter(fiche(priorite, zone, quartier), moment)["nom"].replace(" (fictif)", "")


def test_chaque_centre_est_dans_lome():
    for centre in DONNEES["centres"]:
        assert 6.10 < centre["latitude"] < 6.26 and 1.13 < centre["longitude"] < 1.35


def test_distance():
    assert distance_km(6.0, 1.0, 7.0, 1.0) == pytest.approx(111.2, abs=0.1)
    assert distance_km(6.1, 1.2, 6.1, 1.2) == 0


@pytest.mark.parametrize("priorite, zone, attendu", [
    ("rouge", "nord", "Hôpital Nord"), ("rouge", "est", "Hôpital Central"), ("rouge", "ouest", "Hôpital Nord"),
    ("orange", "est", "Centre de santé Est"), ("orange", "ouest", "Centre de santé Ouest"),
    ("verte", "nord", "Centre de santé Nord"), ("verte", "centre", "Centre de santé Centre"),
])
def test_centre_adapte_le_plus_proche(priorite, zone, attendu):
    assert nom(priorite, zone) == attendu


def test_la_nuit_orange_vers_l_hopital_le_plus_proche_verte_vers_le_centre_le_plus_proche():
    assert nom("orange", "est", NUIT) == "Hôpital Central"
    assert nom("verte", "est", NUIT) == "Centre de santé Est"


def test_le_quartier_reconnu_reste_prioritaire():
    f = fiche("rouge", "nord", quartier="baguida")
    assert "Hôpital Central" in message_orientation(f, MIDI) and "km" not in message_orientation(f, MIDI)


def test_quartier_inconnu_la_position_sert():
    assert nom("rouge", "nord", quartier="près de l'église") == "Hôpital Nord"


def test_distance_dans_le_message():
    f = FicheUrgence(priorite="verte", latitude=6.1600 + 2.3 / 111.195, longitude=1.2980)
    assert "Centre de santé Est (fictif), à environ 2,3 km (ouvert maintenant" in message_orientation(f, MIDI)


def test_jamais_zero_km():
    f = FicheUrgence(priorite="verte", latitude=6.1600, longitude=1.2980)
    assert "à environ 0,1 km" in message_orientation(f, MIDI)


def test_sans_position_pas_de_distance():
    assert "km" not in message_orientation(FicheUrgence(priorite="verte"), MIDI)


def test_alerte_sans_quartier_puis_position(dire):  # noqa: F811
    dire("au secours")
    r = dire("https://maps.google.com/?q=6.2230,1.2050")
    assert "Hôpital Nord" in r["reponses"][1] and "à environ" in r["reponses"][1]
    assert fiches()[0]["centre"] == "Hôpital Nord (fictif)"


def test_position_apres_la_fiche_rouge_redit_ou_aller(dire):  # noqa: F811
    for texte in ("au secours", "je ne sais pas", "je ne sais pas"):
        dire(texte)
    r = dire("https://maps.google.com/?q=6.2230,1.2050")
    assert "Hôpital Nord" in r["reponses"][1]
    assert fiches()[0]["centre"] == "Hôpital Nord (fictif)"


def test_urgence_apres_une_fiche_verte_garde_la_position(dire):  # noqa: F811
    for texte in ("https://maps.google.com/?q=6.2230,1.2050", "je tousse depuis 2 jours, 30 ans", "non", "Koffi"):
        dire(texte)
    r = dire("au secours il ne respire plus")
    assert any("Hôpital Nord" in m for m in r["reponses"])


def test_urgence_avec_position_connue_ne_demande_pas_le_quartier(dire):  # noqa: F811
    dire("https://maps.google.com/?q=6.2230,1.2050")
    r = dire("au secours")
    assert r["termine"] and "Hôpital Nord" in r["reponses"][1] and "à environ" in r["reponses"][1]
