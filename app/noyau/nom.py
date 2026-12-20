"""Extraction du nom : « je m'appelle X », « mon nom est X », « c'est X qui parle ».

Le nom est aussi retiré du texte : on n'y cherche jamais un quartier (Kodjo n'est pas Kodjoviakopé).
"""
import re

_MOT = r"[^\W\d_]+(?:['-][^\W\d_]+)*"
# mots qui ne font pas partie d'un nom : le nom s'arrête avant
_FIN = (r"(?:et|je|j|il|elle|on|nous|mon|ma|mes|de|du|des|à|a|au|aux|depuis|mais|avec|qui|habite|chez|dans|"
        r"quartier|ici|svp|docteur|bonjour|bonsoir|merci|pas)(?![\w-])")
_NOM = rf"(?!{_FIN}){_MOT}(?:[ \t]+(?!{_FIN}){_MOT}){{0,3}}"
_PRESENTATIONS = [
    re.compile(rf"\b(?:je m'appelle|mon nom est|il s'appelle|elle s'appelle)\s+({_NOM})", re.IGNORECASE),
    re.compile(rf"\bc'est\s+({_NOM})\s+qui\s+parle\b", re.IGNORECASE),
]


def extraire_nom(texte: str) -> tuple[str | None, str]:
    """Renvoie (nom ou None, le texte sans ce nom)."""
    texte = texte.replace("’", "'")
    for motif in _PRESENTATIONS:
        trouve = motif.search(texte)
        if trouve:
            reste = texte[:trouve.start(1)] + " " + texte[trouve.end(1):]
            return trouve.group(1)[:60], reste
    return None, texte
