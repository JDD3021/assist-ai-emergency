"""Tests automatiques de l'orientation. Lancement : python -m pytest  (ou : python test_orientation.py)"""
from app.noyau.fiche import FicheUrgence
from app.noyau.orientation import orienter, trouver_zone


def test_zones():
    assert trouver_zone("Agoè Sogbossito") == "nord"
    assert trouver_zone("agoe sogbossit") == "nord"   # faute de frappe
    assert trouver_zone("Adidogomé") == "ouest"
    assert trouver_zone("Bè Kpota") == "centre"
    assert trouver_zone("Baguida") == "est"
    assert trouver_zone("Paris") is None


def test_rouge_va_aux_urgences():
    c = orienter(FicheUrgence(quartier="Agoè", priorite="rouge"))
    assert c["urgences"] and c["zone"] == "nord"
    # À l'est il n'y a pas d'urgences : on doit aller dans une zone voisine
    c = orienter(FicheUrgence(quartier="Baguida", priorite="rouge"))
    assert c["urgences"] and c["zone"] == "centre"


def test_verte_va_au_centre_de_sante():
    c = orienter(FicheUrgence(quartier="Adidogomé", priorite="verte"))
    assert not c["urgences"] and c["zone"] == "ouest"


if __name__ == "__main__":
    test_zones(); test_rouge_va_aux_urgences(); test_verte_va_au_centre_de_sante()
    print("Tous les tests passent ✅")
