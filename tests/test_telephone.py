"""Bouton « Rappeler » : un vrai numéro, sans le préfixe du canal."""
import sqlite3

import pytest

from app import main
from app.noyau import stockage
from app.noyau.telephone import numero_appel, numero_lisible


@pytest.mark.parametrize("contact, attendu", [
    ("wa:22890000036", "+22890000036"),
    ("voix:+22890000036", "+22890000036"),
    ("+22890000036", "+22890000036"),
    ("0022890000036", "+22890000036"),
    ("90000036", "+22890000036"),
    ("wa:33612345678", "+33612345678"),
    ("tg:123456789", None),
    ("terminal", None),
    ("", None),
    (None, None),
])
def test_numero_appel(contact, attendu):
    assert numero_appel(contact) == attendu


def test_numero_lisible():
    assert numero_lisible("+22890000036") == "+228 90 00 00 36"
    assert numero_lisible("+33612345678") == "+33612345678"
    assert numero_lisible(None) is None


def test_fiches_et_tableau(monkeypatch):
    base = sqlite3.connect(":memory:", check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", base)
    base.execute("INSERT INTO fiches (telephone, priorite, statut) VALUES ('wa:22890000036', 'rouge', 'nouveau')")
    [f] = stockage.lister_fiches()
    assert (f["numero_appel"], f["numero_lisible"]) == ("+22890000036", "+228 90 00 00 36")
    assert f["telephone"] == "wa:22890000036"            # la donnée d'origine ne change pas

    page = (main.WEB / "tableau.html").read_text(encoding="utf-8")
    assert 'href="tel:${texte(f.numero_appel)}"' in page and "f.numero_lisible" in page
