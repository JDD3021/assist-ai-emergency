"""Étape 2 : orienter le patient vers le bon centre de santé.

Pas d'IA ici : de la logique Python simple, prévisible et testable.
1. On trouve la ZONE du patient à partir de son quartier.
2. On choisit un centre selon la PRIORITÉ et l'HEURE (voir les horaires dans centres.json) :
   - rouge  -> un centre avec urgences ouvert 24h/24
   - orange -> un centre ouvert maintenant, sinon l'hôpital 24h/24 le plus proche
   - verte  -> un centre de santé de quartier ouvert, sinon celui de la zone avec son heure d'ouverture
3. Si la zone n'a pas le bon centre, on cherche dans les zones voisines.
Sans quartier reconnu mais avec la position du patient : le centre adapté le plus proche à vol d'oiseau.
"""
import difflib
import json
import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.noyau.fiche import FicheUrgence
from app.noyau.messages import PRESENTEZ_VOUS

DONNEES = json.loads((Path(__file__).resolve().parents[2] / "donnees" / "centres.json").read_text(encoding="utf-8"))


# Le Togo est à UTC+0 toute l'année (pas d'heure d'été). Déclaré ici : Windows n'a pas la base des fuseaux.
FUSEAU = timezone(timedelta(0), "Africa/Lome")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def simplifier(texte: str) -> str:
    """'Agoè Sogbossito' -> 'agoe sogbossito' (minuscules, sans accents)."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def _niveau(mot: str, nom: str) -> tuple[int, float]:
    """Qualité de la correspondance entre un mot du patient et un nom de quartier.
    (3, _) mot exact > (2, _) début de mot > (1, ressemblance) faute de frappe > (0, 0) rien.
    Les noms de moins de 4 lettres ("be") ne correspondent qu'à un MOT ENTIER :
    sinon "besoin" ou "beaucoup" seraient pris pour le quartier Bè.
    """
    if mot == nom:
        return (3, 1.0)
    if len(nom) < 4 or len(mot) < 4:
        return (0, 0.0)
    assez_long = len(mot) >= 0.7 * len(nom)            # « kodjo » n'est pas « kodjoviakope »
    if assez_long and (mot.startswith(nom) or nom.startswith(mot)):
        return (2, 1.0)
    ratio = difflib.SequenceMatcher(None, mot, nom).ratio()
    # Fautes de transcription : "togbe" ~ "togble", "bossitant" contient "bossit" de "sogbossito"
    if ratio >= 0.75 or (assez_long and len(mot) >= 6 and len(nom) >= 6 and mot[:6] in nom):
        return (1, ratio)
    return (0, 0.0)


def chercher_quartier(texte: str | None) -> tuple[str, str] | None:
    """Cherche un quartier dans une phrase. Renvoie (zone, nom officiel) ou None.
    On examine TOUS les quartiers et on garde la meilleure correspondance."""
    if not texte:
        return None
    simple = simplifier(texte)
    # 1. lieux connus et noms en plusieurs mots (« grand marché ») : à l'exact, les plus longs d'abord
    exacts = dict(DONNEES["lieux_connus"])
    exacts.update({simplifier(n): z for z, noms in DONNEES["zones"].items() for n in noms if " " in n})
    for nom in sorted(exacts, key=len, reverse=True):
        vu = re.search(r"\b" + r"[\s-]+".join(nom.split()) + r"\b", simple)
        if vu:
            return exacts[nom], DONNEES["noms_officiels"][nom]
    # 2. un mot à la fois, avec tolérance aux fautes
    mots = re.findall(r"[a-z0-9]+", simple)
    meilleur, trouve = (0, 0.0), None
    for zone, quartiers in DONNEES["zones"].items():
        for nom in quartiers:
            nom = simplifier(nom)
            for mot in mots:
                niveau = _niveau(mot, nom)
                if niveau > meilleur:
                    meilleur, trouve = niveau, (zone, DONNEES["noms_officiels"][nom])
    return trouve


def trouver_zone(quartier: str | None) -> str | None:
    trouve = chercher_quartier(quartier)
    return trouve[0] if trouve else None


def convient(centre: dict, priorite: str) -> bool:
    if priorite == "rouge":
        return centre["urgences"]
    if priorite == "verte":
        return not centre["urgences"]
    return True  # orange : tout centre convient


def heure_actuelle() -> datetime:
    return datetime.now(FUSEAU)


def _minutes(heure: str) -> int:
    h, m = heure.split(":")
    return int(h) * 60 + int(m)


def toujours_ouvert(centre: dict) -> bool:
    return (_minutes(centre["ouverture"]), _minutes(centre["fermeture"]), len(centre["jours"])) == (0, 1440, 7)


def est_ouvert(centre: dict, maintenant: datetime) -> bool:
    instant = maintenant.hour * 60 + maintenant.minute
    return (JOURS[maintenant.weekday()] in centre["jours"]
            and _minutes(centre["ouverture"]) <= instant < _minutes(centre["fermeture"]))


def prochaine_ouverture(centre: dict, maintenant: datetime) -> datetime:
    """Le prochain moment où un centre FERMÉ ouvre ses portes."""
    for ecart in range(8):
        jour = maintenant + timedelta(days=ecart)
        ouverture = jour.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
            minutes=_minutes(centre["ouverture"]))
        if JOURS[jour.weekday()] in centre["jours"] and ouverture > maintenant:
            return ouverture
    raise ValueError(f"{centre['nom']} n'ouvre aucun jour")


def _heure(moment: str) -> str:
    """'07:00' -> '7h', '18:30' -> '18h30'."""
    h, m = moment.split(":")
    return f"{int(h)}h" + ("" if m == "00" else m)


def etat_du_centre(centre: dict, maintenant: datetime) -> str:
    if toujours_ouvert(centre):
        return "ouvert maintenant, 24h/24"
    if est_ouvert(centre, maintenant):
        return f"ouvert maintenant, ferme à {_heure(centre['fermeture'])}"
    ouverture = prochaine_ouverture(centre, maintenant)
    ecart = (ouverture.date() - maintenant.date()).days
    jour = {0: "aujourd'hui", 1: "demain"}.get(ecart, JOURS[ouverture.weekday()])
    return f"fermé, ouvre {jour} à {_heure(centre['ouverture'])}"


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance à vol d'oiseau (formule de haversine)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


def position_utile(fiche: FicheUrgence) -> bool:
    """La position ne sert que si aucun quartier n'est reconnu : le quartier reste prioritaire."""
    return (fiche.latitude is not None and fiche.longitude is not None
            and trouver_zone(fiche.quartier) is None)


def _distance(fiche: FicheUrgence, centre: dict) -> float:
    return distance_km(fiche.latitude, fiche.longitude, centre["latitude"], centre["longitude"])


def _le_plus_proche(fiche: FicheUrgence, maintenant: datetime) -> dict | None:
    centres = sorted(DONNEES["centres"], key=lambda c: _distance(fiche, c))
    if fiche.priorite == "rouge":
        return next((c for c in centres if c["urgences"] and toujours_ouvert(c)), None)
    adaptes = [c for c in centres if convient(c, fiche.priorite)]
    return next((c for c in adaptes if est_ouvert(c, maintenant)), adaptes[0] if adaptes else None)


def orienter(fiche: FicheUrgence, maintenant: datetime | None = None) -> dict | None:
    """Renvoie le centre conseillé à l'heure `maintenant` (heure de Lomé), ou None."""
    maintenant = maintenant or heure_actuelle()
    if position_utile(fiche):
        return _le_plus_proche(fiche, maintenant)
    zone = trouver_zone(fiche.quartier) or "centre"  # quartier inconnu : on vise le centre-ville
    # du plus proche au plus loin : la zone, puis les zones voisines
    proches = [c for z in [zone] + DONNEES["voisines"][zone] for c in DONNEES["centres"] if c["zone"] == z]
    if fiche.priorite == "rouge":
        return next((c for c in proches if c["urgences"] and toujours_ouvert(c)), None)
    if fiche.priorite == "orange":
        for z in [zone] + DONNEES["voisines"][zone]:
            ouverts = [c for c in proches if c["zone"] == z and est_ouvert(c, maintenant)]
            if ouverts:
                return sorted(ouverts, key=lambda c: not c["urgences"])[0]   # urgences d'abord
        return next((c for c in proches if c["urgences"] and toujours_ouvert(c)), None)
    de_quartier = [c for c in proches if convient(c, fiche.priorite)]        # on désengorge les urgences
    return next((c for c in de_quartier if est_ouvert(c, maintenant)), de_quartier[0] if de_quartier else None)


def sans_rendez_vous(fiche: FicheUrgence, centre: dict) -> bool:
    """Orange vers un hôpital 24h/24 : on se présente à l'accueil, sans rendez-vous."""
    return fiche.priorite == "orange" and toujours_ouvert(centre)


def message_orientation(fiche: FicheUrgence, maintenant: datetime | None = None) -> str:
    maintenant = maintenant or heure_actuelle()
    centre = orienter(fiche, maintenant)
    if centre is None:
        return "Nous n'avons pas trouvé de centre adapté. Un soignant va vous rappeler."
    distance = ""
    if position_utile(fiche):
        km = max(_distance(fiche, centre), 0.1)          # jamais « à 0,0 km »
        distance = f", à environ {km:.1f} km".replace(".", ",")
    coordonnees = (f"{centre['nom']}{distance} ({etat_du_centre(centre, maintenant)}). "
                   f"Téléphone : {centre['telephone']}.")
    if sans_rendez_vous(fiche, centre):
        return f"{PRESENTEZ_VOUS} {coordonnees}"
    return f"Rendez-vous à : {coordonnees}"
