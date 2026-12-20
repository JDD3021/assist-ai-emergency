"""La négation, au même endroit pour les signes de danger et pour la priorité.

Règles indicatives, à valider par un soignant.
- Une négation (« pas », « sans »...) ne porte que sur les 3 mots qui la suivent.
- « pas trop », « pas bcp », « pas fort » sont des atténuations, pas des négations.
- « pas de fièvre mesurée », « pas pris la température » ne veulent pas dire « pas de fièvre ».
- « un peu » n'annule rien.
- « pas normal », « n'arrête pas de » ne nient pas ce qui suit.
"""
import re

from app.noyau.orientation import simplifier

PORTEE = 3
_NEGATION = re.compile(r"\b(pas|sans|aucun|aucune|jamais|ni)\b")
_COUPURE = re.compile(r"[,.;!?\n]| et | mais | juste | sauf | seulement | par contre | quand meme ")
_REMPLACEMENTS = [
    # température non mesurée : on ne sait pas, ce n'est pas « pas de fièvre »
    (re.compile(r"\bpas (de |la |sa |ma )?(fievre|temperature)( \w+)? (mesuree?|verifiee?|prise?)\b"), "non mesure"),
    (re.compile(r"\b(pas|jamais)( encore)? (pris|mesure|verifie) (la |sa |ma )?(temperature|fievre)\b"), "non mesure"),
    # ces « pas » ne nient pas ce qui suit : « il n'arrête pas de saigner », « pas normal ce sang »
    (re.compile(r"\b(arrete|cesse) pas (de |d')"), "continue de "),
    (re.compile(r"\bpas normale?\b"), "anormal"),
    # « pas mal de sang » veut dire « beaucoup » (« pas mal de tête » reste une négation)
    (re.compile(r"\bpas mal (de |d')(?=sang|fievre|vomi|diarrh)"), "beaucoup de "),
    # « je ne saigne pas », « il ne vomit pas » : la négation suit le verbe (mais « saigne pas beaucoup » = un peu)
    (re.compile(r"\b(saigne(?:nt)?|vomit|vomissent) (pas|plus)\b(?! (beaucoup|bcp|trop|tres|mal)\b)"), r"pas \1"),
    # atténuations
    (re.compile(r"\bpas (tres |trop |si )?forte?s?\b"), "leger"),
    (re.compile(r"\bpas (bcp|beaucoup|trop|tres)\b"), "peu"),
]


def normaliser(texte: str) -> str:
    """Minuscules, sans accents."""
    return simplifier(texte.lower().replace("’", "'").replace("œ", "oe"))


def morceaux(texte: str) -> list[str]:
    """Texte normalisé, atténuations remplacées, découpé en bouts de phrase."""
    texte = normaliser(texte)
    for motif, remplacement in _REMPLACEMENTS:
        texte = motif.sub(remplacement, texte)
    return _COUPURE.split(texte)


def est_nie(morceau: str, trouve: re.Match) -> bool:
    debut_du_mot = morceau.rfind(" ", 0, trouve.start()) + 1
    return bool(_NEGATION.search(" ".join(morceau[:debut_du_mot].split()[-PORTEE:])))


def present(motif: str, texte: str) -> bool:
    """Vrai si le motif apparaît au moins une fois sans être nié."""
    return any(not est_nie(m, t) for m in morceaux(texte) for t in re.finditer(motif, m))
