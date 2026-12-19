"""Extraction par le CODE (regex) de l'âge et de la durée dans les messages du patient.

Le modèle d'IA se trompe ou oublie ; une règle simple, testable, non. Le quartier est cherché
de la même façon avec orientation.chercher_quartier.
"""
import re

from app.noyau.orientation import simplifier

_AGE = re.compile(r"(\d{1,3})\s*(ans?|mois|semaines?)\b")
_NON_AGE = re.compile(r"depuis|pendant|il y a|enceinte|dans\s*$")
_DE_A = re.compile(r"\b(de|a|age de|agee de)\s*$")
_NOUVEAU_NE = re.compile(r"nouveau[\s-]*ne|nourrisson")
_DUREE = re.compile(r"\b(depuis|il y a)\s+[^,.;!?\n]+", re.IGNORECASE)
_COUPURE = re.compile(r"\s+(et|mais|donc|alors|avec|je|il|elle|on|nous|j')\b", re.IGNORECASE)
_TEMPS = re.compile(r"\b(hier|avant-hier|ce matin|cette nuit|ce soir|aujourd'?hui|tout a l'heure|ce moment|"
                    r"longtemps)\b")
_DUREE_NUM = re.compile(r"\b(\d+|un|une|deux|trois|quatre|cinq|quelques|plusieurs)\s*"
                        r"(jours?|heures?|semaines?|mois|minutes?|ans?)\b")
_REFUS = re.compile(r"sais pas|sait pas|saurais pas|aucune idee|pas sur|je ne connais pas|sais plus")


def est_refus(texte: str) -> bool:
    """« je ne sais pas », « aucune idée »..."""
    return bool(_REFUS.search(simplifier(texte.replace("’", "'"))))


def extraire_age(texte: str, demande: bool = False) -> int | None:
    """Âge en années ; 0 pour un bébé de moins d'un an. `demande` = on vient de poser la question."""
    t = simplifier(texte.replace("’", "'"))
    for m in _AGE.finditer(t):
        n, unite = int(m.group(1)), m.group(2)
        avant = t[max(0, m.start() - 14):m.start()]
        if _NON_AGE.search(avant):                 # "depuis 2 ans", "enceinte de 7 mois"
            continue
        if unite.startswith("an"):
            return n if 0 < n <= 120 else None
        if _DE_A.search(avant) or demande:         # "bébé de 8 mois", "il a 8 mois"
            return 0
    if _NOUVEAU_NE.search(t):
        return 0
    if demande:
        m = re.fullmatch(r"\D*(\d{1,3})\D*", t)
        if m and 0 < int(m.group(1)) <= 120:
            return int(m.group(1))
    return None


def extraire_duree(texte: str, demande: bool = False) -> str | None:
    """« depuis 2 jours », « depuis hier soir »... Si `demande`, une réponse comme « 2 jours » suffit."""
    t = texte.strip().replace("’", "'")
    m = _DUREE.search(t)
    if m:
        return _COUPURE.split(m.group(0), maxsplit=1)[0].strip()
    bas = simplifier(t)
    m = _TEMPS.search(bas)
    if m:
        return m.group(0)
    if demande and _DUREE_NUM.search(bas) and len(t) <= 60:
        return t
    return None
