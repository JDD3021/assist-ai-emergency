"""Chute ou coup à la tête suivi de somnolence ou de vomissements (à valider par un soignant)."""
import pytest

from app.noyau.cerveau import detecter_dangers
from app.noyau.priorite import decider_priorite


def p(*textes):
    dangers = [d for t in textes for d in detecter_dangers(t)]
    return decider_priorite(list(textes), 30, "depuis hier", dangers, False)


@pytest.mark.parametrize("textes", [
    ("mon oncle est tombé d'une échelle et il dort beaucoup",),
    ("il a reçu un coup sur la tête", "maintenant il est somnolent"),
    ("elle s'est cogné la tête et ne se réveille pas bien",),
    ("après une chute il vomit",),
])
def test_rouge(textes):
    assert p(*textes) == "rouge"


@pytest.mark.parametrize("texte", ["il est tombé mais il ne vomit pas", "chute sans vomissements",
                                   "il est tombé malade et il dort beaucoup", "il dort beaucoup",
                                   "il est tombé, il a mal au genou"])
def test_pas_rouge(texte):
    assert p(texte) != "rouge"
