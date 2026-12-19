"""Étape 2 : orienter le patient vers le bon centre de santé.

Pas d'IA ici : de la logique Python simple, prévisible et testable.
1. On trouve la ZONE du patient à partir de son quartier.
2. On choisit un centre dans cette zone selon la PRIORITÉ :
   - rouge  -> obligatoirement un centre AVEC urgences
   - orange -> un centre avec urgences si possible, sinon un centre de santé
   - verte  -> un centre de santé de quartier (on désengorge les urgences)
3. Si la zone n'a pas le bon centre, on cherche dans les zones voisines.
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

from app.noyau.fiche import FicheUrgence

DONNEES = json.loads((Path(__file__).resolve().parents[2] / "donnees" / "centres.json").read_text(encoding="utf-8"))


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
    if mot.startswith(nom) or nom.startswith(mot):
        return (2, 1.0)
    ratio = difflib.SequenceMatcher(None, mot, nom).ratio()
    # Fautes de transcription : "togbe" ~ "togble", "bossitant" contient "bossit" de "sogbossito"
    if ratio >= 0.75 or (len(mot) >= 6 and len(nom) >= 6 and mot[:6] in nom):
        return (1, ratio)
    return (0, 0.0)


def chercher_quartier(texte: str | None) -> tuple[str, str] | None:
    """Cherche un quartier dans une phrase. Renvoie (zone, mot du patient) ou None.
    On examine TOUS les quartiers et on garde la meilleure correspondance."""
    if not texte:
        return None
    mots = re.findall(r"[a-z0-9]+", simplifier(texte))
    meilleur, trouve = (0, 0.0), None
    for zone, quartiers in DONNEES["zones"].items():
        for nom in quartiers:
            nom = simplifier(nom)
            for mot in mots:
                niveau = _niveau(mot, nom)
                if niveau > meilleur:
                    meilleur, trouve = niveau, (zone, mot)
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


def orienter(fiche: FicheUrgence) -> dict | None:
    """Renvoie le centre conseillé, ou None si on ne trouve rien."""
    zone = trouver_zone(fiche.quartier) or "centre"  # quartier inconnu : on vise le centre-ville
    zones_a_essayer = [zone] + DONNEES["voisines"][zone]
    centres = DONNEES["centres"]
    if fiche.priorite == "orange":
        # orange : on préfère un centre avec urgences dans la zone, sinon n'importe lequel
        centres = sorted(centres, key=lambda c: not c["urgences"])
    for z in zones_a_essayer:
        for centre in centres:
            if centre["zone"] == z and convient(centre, fiche.priorite):
                return centre
    return None


def message_orientation(fiche: FicheUrgence) -> str:
    centre = orienter(fiche)
    if centre is None:
        return "Nous n'avons pas trouvé de centre adapté. Un soignant va vous rappeler."
    return (f"Rendez-vous à : {centre['nom']} ({centre['horaires']}). "
            f"Téléphone : {centre['telephone']}.")
