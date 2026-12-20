"""La priorité du patient (rouge / orange / verte), décidée par le CODE, pas par le modèle."""
import re
from collections.abc import Iterable

from app.noyau.negation import morceaux, normaliser, present
from app.noyau.orientation import simplifier

_FIEVRE = r"fievre|febrile|temperature|\bcorps( \w+){0,5}? (chauffe|chaud)|\bpalu\b|paludisme|frisson"
_DOULEUR_FORTE = (r"tres mal|\bmal\b( \w+){0,3}? (tres )?fort|fort mal|forte?s? douleurs?|"
                  r"douleurs?( \w+){0,3}? (forte|intense|insupportable|atroce)|"
                  r"tres douloureu|insupportable|atroce|\bme tue\b|\bbrul\w*( \w+){0,2}? fort\b|"
                  r"arrive (plus|pas) (a )?(ni )?manger ni (a )?dormir")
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
# Nouvelles catégories rouges. Les mots entre deux repères ne doivent pas être « pas ».
_MOTS = r"(?:(?!pas\b)[\w']+ ){0,3}?"
_SERPENT = r"\bserpent"
_MORSURE = r"mordu|morsure|mordre|piqu"
# « j'ai bu mes médicaments » veut dire « j'ai pris mon traitement » : pas une ingestion.
_INGESTION = (r"\b(bu|avalee?)\b( [\w']+){0,5}? "
              r"(petrole|essence|gasoil|javel|produit|poison|insecticide|raticide|acide|soude)|"
              r"(?<!j'ai )\b(bu|avalee?)\b (?!(?:mon|ma|mes|son|sa|ses) )([\w']+ ){0,4}?(medicament|comprime|cachet)|"
              r"(?<!j')\b(a|as) (bu|avalee?)\b (mes|tes) (medicament|comprime|cachet)|"
              r"\bj'ai (bu|avalee?)\b (beaucoup|trop|tous|toute?s?)\b( [\w']+){0,3}? (medicament|comprime|cachet)")
_CONFUSION = (rf"\bconfusion\b|parle {_MOTS}(confus|bizarre|n'importe)|(est|devient) {_MOTS}confus|"
              rf"reconnait (plus|pas)\b|bouche {_MOTS}(tordue|deviee|de travers|sur le cote)|"
              r"bouche (est )?partie sur le cote")
_DIABETE = r"diabet"
_MALAISE_DIABETE = rf"malaise|sueur|\bsue\b|transpir|confus|{_CONFUSION}"
_BRULURE = (r"brulure(?!s? d'estomac)|\b(s'est|me suis|est|ete) brulee?\b|\bbrulee? (avec|par)\b|"
            r"huile (chaude|bouillante)|eau bouillante|ebouillant|"
            r"(renverse|verse)\w*( [\w']+){0,3}? eau chaude|eau chaude (sur|m'a|lui)")
_BRULURE_GRAVE = (r"etendue|(grande|grosse|large) brulure|partout|tout (le|son) (bras|corps|dos|ventre)|"
                  r"toute (la|sa) (jambe|poitrine|cuisse)|visage|figure|\byeux\b|\boeil\b|levres?")
# Bébé sans symptôme venu pour un vaccin ou un contrôle.
_VISITE = re.compile(r"vaccin|(visite|consultation) de controle|\bpesee\b")
_PLAINTE_BEBE = (r"pleure|\bnez\b|respire|malade|chaud|chauffe|diarrh|vomi|\btou(x|sse)|rhume|fievre|"
                 r"bouton|\bmal\b|refuse|\bmou\b|fatigu|gonfl|sang|saign|brul|tomb")
# Chute, ou coup à la tête, suivi de somnolence ou de vomissements. (« tombé malade » n'est pas une chute.)
_CHOC = (r"\btomb(e|ee|es|er)\b(?! (malade|enceinte|amoureu\w*|de sommeil))|\bchute\b|"
         r"\b(coup|choc)\b( [\w']+){0,3}? (tete|crane)|"
         r"\b(cogne|tape|frappe)\w*( [\w']+){0,3}? (tete|crane)")
_SUITE_DE_CHOC = (r"dort (beaucoup|trop|tout le temps|sans arret)|somnol|vomi|"
                  r"reveille (pas|plus|mal|difficilement|peu bien)|(mal|difficile) a (se )?reveiller")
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


def signes_rouges(textes: Iterable[str] | str, age: int | None = None) -> list[str]:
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
    if present(_SERPENT, tout) and present(_MORSURE, tout):
        trouves.append("morsure de serpent")
    if present(_CHOC, tout) and present(_SUITE_DE_CHOC, tout):
        trouves.append("choc avec somnolence ou vomissements")
    if present(_INGESTION, tout):
        trouves.append("produit ou médicament avalé")
    if present(_CONFUSION, tout):
        trouves.append("confusion ou trouble brutal de la parole")
    if present(_DIABETE, tout) and present(_MALAISE_DIABETE, tout):
        trouves.append("malaise chez une personne diabétique")
    if present(_BRULURE, tout) and (present(_BRULURE_GRAVE, tout) or (age is not None and age < 5)):
        trouves.append("brûlure grave")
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


_GRAVITE = {"verte": 0, "orange": 1, "rouge": 2}


def la_plus_grave(regles: str, modele: str | None) -> str:
    """Le modèle peut aggraver la priorité des règles, jamais la baisser."""
    return modele if _GRAVITE.get(modele, -1) > _GRAVITE.get(regles, -1) else regles


def decider_priorite(textes: Iterable[str] | str, age: int | None, duree: str | None,
                     dangers: Iterable[str], doute_danger: bool) -> str:
    """Renvoie "rouge", "orange" ou "verte".

    RÈGLES INDICATIVES, À VALIDER PAR UN SOIGNANT.
    - rouge  : chute ou coup à la tête puis somnolence, réveil difficile ou vomissements ;
    - rouge  : morsure de serpent ; produit ou médicament avalé ; confusion ; diabétique avec
               malaise, sueurs ou confusion ; brûlure étendue, au visage ou avant 5 ans ;
    - rouge  : un signe de danger (trouvé par mots-clés ou par un « oui ») ; un appel à l'aide
               (« au secours », « venez vite », « il va mourir »...) sans rien qui écarte le danger ;
               grossesse avec saignement, même léger, forte douleur, « ça serre » ou contractions ;
               gonflement du visage, des lèvres, de la langue ou de la gorge.
    - orange : au moins un de ces critères : brûlure avec cloques, fièvre (aussi « corps chaud », palu, frissons),
               vomissements ou diarrhée, saignement, femme enceinte, douleur forte, traumatisme (tombé, chute,
               fracture), gonflement sans piqûre (cause inconnue) ou après un coup ou un accident,
               bébé de moins d'un an (d'office, sauf vaccin ou contrôle sans symptôme), enfant de 1 à 5 ans qui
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
    if dangers or signes_rouges(textes, age):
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
    if present(r"cloque", tout) and present(_BRULURE + r"|brul", tout):
        return "orange"
    if age == 0:                      # moins d'un an : prudence, quel que soit le symptôme
        visite = _VISITE.search(texte) and "pas bien" not in texte and not present(_PLAINTE_BEBE, tout)
        return "verte" if visite else "orange"
    if age is not None and age < 5:
        if any(_REFUS_MANGER_BOIRE.search(m) for m in morceaux(tout)) or present(_ENFANT_AFFAIBLI, tout):
            return "orange"
    if age is not None and age > 65:
        return "orange"
    sans_plainte = _SANS_PLAINTE.search(texte) and "pas bien" not in texte and not present(_SYMPTOME, tout)
    if _duree_en_jours(duree) > 7 and not sans_plainte:
        return "orange"
    return "verte"
