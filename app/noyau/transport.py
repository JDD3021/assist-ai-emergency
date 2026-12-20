"""« Je ne peux pas me déplacer » : la fiche passe en BESOIN DE TRANSPORT au tableau de bord."""
import re

from app.noyau.messages import BESOIN_TRANSPORT, DEMANDE_LOCALISATION
from app.noyau.negation import normaliser

_TRANSPORT = re.compile(
    r"\bvene[zs] (me|le|la|nous) (chercher|prendre)|"
    r"\benvoye[zr] (moi |nous )?(quelqu'un|une ambulance|une? (voiture|vehicule|soignant|agent|medecin)|du secours)|"
    r"(peux|peut|pouvons|pouvez) (pas|plus) (y aller|venir|aller (a l'hopital|au centre|la[ -]bas)|"
    r"(me|se|nous) (deplacer|rendre)|m'y rendre|(bouger|marcher)\b(?! (le|la|les|mon|ma|mes|son|sa)\b)|appeler)|"
    r"\b(pas|aucun) (de )?(moyen de )?(transport|deplacement)")


def demande_transport(texte: str) -> bool:
    return bool(_TRANSPORT.search(normaliser(texte)))


def reponses_transport(fiche) -> list[str]:
    return [BESOIN_TRANSPORT] + ([] if fiche.lien_carte else [DEMANDE_LOCALISATION])
