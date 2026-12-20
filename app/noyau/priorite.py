"""La priorité du patient (rouge / orange / verte), décidée par le CODE, pas par le modèle."""
import re
from collections.abc import Iterable

from app.noyau.orientation import simplifier

_NEGATION = re.compile(r"\b(pas|sans|aucun|aucune|jamais|ni)\b")
_COUPURE = re.compile(r"[,.;!?\n]| et | mais | juste | sauf | seulement | par contre ")

_CRITERES_DU_TEXTE = {
    "fièvre": r"fievre|febrile|temperature",
    "vomissements ou diarrhée": r"vomi|diarrh|selles liquides",
    "femme enceinte": r"enceinte|grossesse",
    "douleur forte": r"tres mal|forte?s? douleurs?|douleurs? (forte|intense|insupportable|atroce)|"
                     r"tres douloureu|insupportable|atroce",
    "traumatisme": r"\btomb(e|ee|es|er)\b|chute|gonfl|fractur|entorse|luxation",
}
_BIEN_PORTANT = re.compile(r"va bien|vont bien|se porte bien|en bonne sante|vaccin")
_SANS_PLAINTE = re.compile(r"(me sens|vais|va) (tres )?bien|renouvel|ordonnance")
_SYMPTOME = re.compile(r"\bmal\b|douleur|douloureu|\btou(x|sse)|fatigu|faible|vertige|tete qui tourne|rhume|"
                       r"bouton|demange|gratte|plaie|saigne|\bsang\b|maigri|brul|nausee|essouffl")
_NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
            "huit": 8, "neuf": 9, "dix": 10, "des": 2, "plusieurs": 2, "quelques": 3}
_DUREE = re.compile(r"(\d+|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|des|plusieurs|quelques)\s*"
                    r"(jours?|semaines?|mois|ans?)\b")
_JOURS_PAR_UNITE = {"jour": 1, "semaine": 7, "mois": 30, "an": 365}


def _jours(unite: str) -> int:
    return _JOURS_PAR_UNITE.get(unite, _JOURS_PAR_UNITE.get(unite.rstrip("s"), 1))


def _duree_en_jours(duree: str | None) -> int:
    if not duree:
        return 0
    d = simplifier(duree)
    if "longtemps" in d:
        return 999
    m = _DUREE.search(d)
    if not m:
        return 0
    n = int(m.group(1)) if m.group(1).isdigit() else _NOMBRES[m.group(1)]
    return n * _jours(m.group(2))


def _a_un_symptome(texte: str) -> bool:
    """Vrai si un symptôme est cité sans être nié avant (« la toux ne passe pas » compte)."""
    for morceau in _COUPURE.split(texte):
        m = _SYMPTOME.search(morceau)
        if m and not _NEGATION.search(morceau[:m.start()]):
            return True
    return False


def decider_priorite(textes: Iterable[str] | str, age: int | None, duree: str | None,
                     dangers: Iterable[str], doute_danger: bool) -> str:
    """Renvoie "rouge", "orange" ou "verte".

    RÈGLES INDICATIVES, À VALIDER PAR UN SOIGNANT.
    - rouge  : au moins un signe de danger (trouvé par mots-clés ou par un « oui »).
    - orange : au moins un de ces critères : fièvre (sauf niée : « pas de fièvre », « sans fièvre »),
               vomissements ou diarrhée, femme enceinte, douleur forte, traumatisme (tombé, chute,
               gonflé, fracture), âge < 5 ans (sauf « va bien » ou vaccin), âge > 65 ans,
               durée > 7 jours, « je ne sais pas » à la question de danger.
               La durée ne compte pas si le patient dit aller bien ou demande un renouvellement /
               une ordonnance, sans citer de symptôme.
    - verte  : sinon.
    Les critères du texte sont ignorés quand le morceau de phrase est nié (« pas de vomissements »).
    """
    if dangers:
        return "rouge"
    if isinstance(textes, str):
        textes = [textes]
    texte = simplifier("\n".join(textes).lower().replace("’", "'").replace("œ", "oe"))

    if doute_danger:
        return "orange"
    for morceau in _COUPURE.split(texte):
        if _NEGATION.search(morceau):
            continue
        if any(re.search(motif, morceau) for motif in _CRITERES_DU_TEXTE.values()):
            return "orange"
    if age is not None and age < 5 and not _BIEN_PORTANT.search(texte):
        return "orange"
    if age is not None and age > 65:
        return "orange"
    sans_plainte = _SANS_PLAINTE.search(texte) and "pas bien" not in texte and not _a_un_symptome(texte)
    if _duree_en_jours(duree) > 7 and not sans_plainte:
        return "orange"
    return "verte"
