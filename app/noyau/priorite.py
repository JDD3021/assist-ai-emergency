"""La priorité du patient (rouge / orange / verte), décidée par le CODE, pas par le modèle."""
import re
from collections.abc import Iterable

from app.noyau.negation import morceaux, normaliser, present
from app.noyau.orientation import simplifier

_FIEVRE = r"fievre|febrile|temperature|\bcorps( \w+){0,5}? (chauffe|chaud)|\bpalu\b|paludisme|frisson"
_DOULEUR_FORTE = (r"tres mal|\bmal\b( \w+){0,3}? (tres )?fort|fort mal|forte?s? douleurs?|"
                  r"douleurs?( \w+){0,3}? (forte|intense|insupportable|atroce)|"
                  r"tres douloureu|insupportable|atroce")
_CRITERES_DU_TEXTE = {
    "fièvre": _FIEVRE,
    "vomissements ou diarrhée": r"vomi|diarrh|selles liquides",
    "femme enceinte": r"\benceinte\b|grossesse",
    "douleur forte": _DOULEUR_FORTE,
    "traumatisme": r"\btomb(e|ee|es|er)\b|chute|fractur|entorse|luxation",
}
# Enfant de moins de 5 ans. « ne mange plus » contient une négation : cherché tel quel.
_REFUS_MANGER_BOIRE = re.compile(
    r"refuse( \w+){0,2} (manger|boire|teter|sein|biberon)|veut (pas|plus) (manger|boire|teter)|"
    r"\b(mange|boit|tete) (plus|pas)\b|arrive (pas|plus) a (manger|boire|teter)")
_ENFANT_AFFAIBLI = r"\bmou\b|\bmolle\b|fatigu"
# Grossesse : ces signes, même légers pour le saignement, donnent « rouge ».
_SAIGNEMENT = r"\bsang\b|saign"
_PRISE_DE_SANG = re.compile(r"(prise|analyse|test|examen) de sang")
_DOULEUR_GROSSESSE = _DOULEUR_FORTE + r"|\b(ca|sa) (me )?serre|contraction"
# Gonflement : orange sauf après une piqûre ; allergie grave au visage ou à la gorge.
_GONFLEMENT = r"gonfl|enfle"
_PIQURE = (r"piqure|guepe|abeille|moustique|insecte|\b(m'a|l'a|ete|a|ai|as) piqu|\bpiquee? (par|au|a la)\b")
_COUP = r"\bcoups?\b|accident"
_VISAGE_GORGE = r"(visage|figure|levres?|gorge|langue)"
_GONFLEMENT_VISAGE = (rf"\b{_VISAGE_GORGE}\b(\W+\w+){{0,4}}?\W+(gonfl|enfle)|"
                      rf"(gonfl|enfle)\w*(\W+\w+){{0,4}}?\W+{_VISAGE_GORGE}\b")
# Détresse : alerte immédiate, sauf si le message permet d'écarter le danger.
_DETRESSE = (r"au secours|aide[zr][ -]moi|\ba l'aide\b(?! d)|\burgences?\b|\b(il|elle) va mourir|"
             r"\bvene[zs] vite\b|\bvite (svp|s'il (vous|te) plait)")
_DANGER_ECARTE = re.compile(r"(vais|va|me sens) (tres )?bien|joue bien|pas grave|rien de grave|pas urgent|"
                            r"renouvel|ordonnance|vaccin|rendez[ -]vous")
_SANS_PLAINTE = re.compile(r"(me sens|vais|va) (tres )?bien|renouvel|ordonnance")
_SYMPTOME = (r"\bmal\b|douleur|douloureu|\btou(x|sse)|fatigu|faible|vertige|tete qui tourne|rhume|"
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


def signes_rouges(textes: Iterable[str] | str) -> list[str]:
    """Situations « rouge » qui ne sont pas des signes de danger isolés.

    RÈGLES INDICATIVES, À VALIDER PAR UN SOIGNANT.
    """
    if isinstance(textes, str):
        textes = [textes]
    textes = list(textes)
    tout = "\n".join(textes)
    trouves = []
    if any(present(_DETRESSE, t) and not _DANGER_ECARTE.search(normaliser(t)) for t in textes):
        trouves.append("appel à l'aide")
    if present(r"\benceinte\b|grossesse", tout):
        sans_analyses = _PRISE_DE_SANG.sub(" ", normaliser(tout))
        if present(_SAIGNEMENT, sans_analyses) or present(_DOULEUR_GROSSESSE, tout):
            trouves.append("grossesse avec saignement ou forte douleur")
    for t in textes:
        piqure_au_visage = "piqu" in normaliser(t) and re.search(rf"\b{_VISAGE_GORGE}\b", normaliser(t))
        if present(_GONFLEMENT_VISAGE, t) or (piqure_au_visage and present(_GONFLEMENT, t)):
            trouves.append("gonflement du visage ou de la gorge (allergie grave)")
            break
    return trouves


def decider_priorite(textes: Iterable[str] | str, age: int | None, duree: str | None,
                     dangers: Iterable[str], doute_danger: bool) -> str:
    """Renvoie "rouge", "orange" ou "verte".

    RÈGLES INDICATIVES, À VALIDER PAR UN SOIGNANT.
    - rouge  : un signe de danger (trouvé par mots-clés ou par un « oui ») ; un appel à l'aide
               (« au secours », « venez vite », « il va mourir »...) sans rien qui écarte le danger ;
               grossesse avec saignement, même léger, forte douleur, « ça serre » ou contractions ;
               gonflement du visage, des lèvres, de la langue ou de la gorge.
    - orange : au moins un de ces critères : fièvre (aussi « corps chaud », palu, frissons),
               vomissements ou diarrhée, saignement, femme enceinte, douleur forte, traumatisme (tombé, chute,
               fracture), gonflement sans piqûre (cause inconnue) ou après un coup ou un accident,
               bébé de moins d'un an (d'office), enfant de 1 à 5 ans qui
               refuse de manger ou de boire ou qui est mou ou fatigué, âge > 65 ans, durée > 7 jours,
               « je ne sais pas » à la question de danger.
               La durée ne compte pas si le patient dit aller bien ou demande un renouvellement /
               une ordonnance, sans citer de symptôme.
    - verte  : sinon (dont une piqûre avec gonflement local).
    La portée des négations est décrite dans negation.py.
    """
    if isinstance(textes, str):
        textes = [textes]
    textes = list(textes)
    if dangers or signes_rouges(textes):
        return "rouge"
    if doute_danger:
        return "orange"
    tout = "\n".join(textes)
    texte = normaliser(tout)
    if any(present(motif, tout) for motif in _CRITERES_DU_TEXTE.values()):
        return "orange"
    if present(_SAIGNEMENT, _PRISE_DE_SANG.sub(" ", texte)):
        return "orange"              # tout saignement ; abondant ou grossesse => déjà « rouge »
    if present(_GONFLEMENT, tout):
        choc = present(_COUP, re.sub(r"tout a coup|d'un coup", " ", texte))
        if choc or not present(_PIQURE, tout):
            return "orange"
    if age == 0:                      # moins d'un an : prudence, quel que soit le symptôme
        return "orange"
    if age is not None and age < 5:
        if any(_REFUS_MANGER_BOIRE.search(m) for m in morceaux(tout)) or present(_ENFANT_AFFAIBLI, tout):
            return "orange"
    if age is not None and age > 65:
        return "orange"
    sans_plainte = _SANS_PLAINTE.search(texte) and "pas bien" not in texte and not present(_SYMPTOME, tout)
    if _duree_en_jours(duree) > 7 and not sans_plainte:
        return "orange"
    return "verte"
