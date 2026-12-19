"""Tests de la détection des dangers. Chaque bug trouvé en vrai devient un test,
pour qu'il ne revienne JAMAIS. Lancement : python test_dangers.py"""
from app.noyau.cerveau import detecter_dangers as d

DOIT_ALERTER = [
    "Mon père a une forte douleur à la poitrine et il a du mal à respirer",
    "Non juste des douleurs à la poitrine",          # bug du 18/12 (WhatsApp)
    "j'ai mal à la poitrine",
    "il s'est évanoui",
    "Oui, il a très mal à la poitrine et il respire difficilement",
    "non rien sauf que j'étouffe",
]
NE_DOIT_PAS_ALERTER = [
    "Non, je respire bien, pas de douleur à la poitrine et je n'ai pas perdu connaissance",
    "J'ai un peu de fièvre",
    "non rien de tout ça mais j'ai envie de vomir",
    "Je n'ai pas mal à la poitrine",
]

if __name__ == "__main__":
    erreurs = 0
    for t in DOIT_ALERTER:
        if not d(t):
            print("❌ RATÉ (aurait dû alerter) :", t); erreurs += 1
    for t in NE_DOIT_PAS_ALERTER:
        if d(t):
            print("❌ FAUSSE ALERTE :", t, d(t)); erreurs += 1
    print("Tous les tests passent ✅" if not erreurs else f"{erreurs} erreur(s)")


def test_expressions_avec_negation_integree():
    assert d("il arrive pas à respirer")
    assert d("il arrive pas a respirer")
    assert d("il ne respire presque plus")
    assert d("elle ne respire plus")
    assert d("mon fils ne répond plus")


def test_vraie_negation_pas_de_danger():
    assert d("je n'ai pas de mal à respirer") == []
