"""Apparence des interfaces : aucun ${...} affiché brut, mascottes présentes, onglets et compteurs."""
import re
from pathlib import Path

import pytest

from app import main

RACINE = Path(__file__).resolve().parent.parent
PAGES = [main.WEB / "tableau.html", main.WEB / "simulateur.html", main.WEB / "appel.html",
         RACINE / "site" / "index.html"]


def interpolations_brutes(js: str) -> list[str]:
    """Chaînes '...' ou "..." contenant ${ : elles s'afficheraient telles quelles (il faut des backticks)."""
    fautes, pile, i = [], [["code", 0]], 0
    while i < len(js):
        etat, c = pile[-1], js[i]
        if etat[0] == "gabarit":
            if c == "\\":
                i += 1
            elif c == "`":
                pile.pop()
            elif js.startswith("${", i):
                pile.append(["code", 0])
                i += 1
        elif c == "`":
            pile.append(["gabarit", 0])
        elif c in "'\"":
            fin = i + 1
            while js[fin] != c:
                fin += 2 if js[fin] == "\\" else 1
            if "${" in js[i:fin]:
                fautes.append(js[i:fin + 1])
            i = fin
        elif js.startswith("//", i):
            i = js.find("\n", i)
            if i < 0:
                break
        elif c == "{":
            etat[1] += 1
        elif c == "}":
            if etat[1] == 0 and len(pile) > 1:
                pile.pop()
            else:
                etat[1] -= 1
        i += 1
    return fautes


def test_le_controle_detecte_une_chaine_fautive():
    assert interpolations_brutes("""x = a ? '<b>${icone("ambulance")}</b>' : "";""")
    assert not interpolations_brutes("""x = `<a href="tel:${n}">${ok ? `${y}` : ""}</a>`;""")


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_aucune_interpolation_brute(page):
    html = page.read_text(encoding="utf-8")
    for script in re.findall(r"<script>(.*?)</script>", html, flags=re.S):
        assert interpolations_brutes(script) == []
    assert "${" not in re.sub(r"<script.*?</script>", "", html, flags=re.S)


@pytest.mark.parametrize("page, noms", [
    ("tableau.html", ["panda-ordi", "panda-lunettes", "panda-surpris", "panda-trophee"]),
    ("simulateur.html", ["panda-ordi", "panda-salut", "panda-coeur"]),
    ("appel.html", ["panda-ordi", "panda-coeur"]),
])
def test_mascottes(page, noms):
    html = (main.WEB / page).read_text(encoding="utf-8")
    for nom in noms:
        assert nom in html
        for dossier in (main.WEB / "static", RACINE / "site" / "static"):
            image = (dossier / "mascotte" / f"{nom}.png").read_bytes()
            assert image[25] == 6, f"{nom}.png n'est pas transparent"      # type PNG 6 = RGBA
    assert ".svg" not in html


def test_onglets_et_compteur_transport():
    html = (main.WEB / "tableau.html").read_text(encoding="utf-8")
    for attendu in ["À traiter", "En cours", "Terminés", 'id="nTransport"', 'let ongletActif = "nouveau"']:
        assert attendu in html


def test_texte_du_patient_limite_a_deux_lignes():
    html = (main.WEB / "tableau.html").read_text(encoding="utf-8")
    assert "-webkit-line-clamp: 2" in html and "Voir moins" in html
    assert "depliable(`${f.id}-symptomes`" in html and "depliable(`${f.id}-${i}`" in html
