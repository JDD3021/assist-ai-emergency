"""La position envoyée par le patient : message « location » de WhatsApp ou lien Google Maps.

Les liens courts (maps.app.goo.gl) sont gardés tels quels : on ne les ouvre pas, ils n'ont donc pas
de coordonnées. Le texte du lien est retiré du message avant les règles de triage.
"""
import re

_LIEN = re.compile(r"https?://(?:www\.)?(?:maps\.google\.[a-z.]+|google\.[a-z.]+/maps|maps\.app\.goo\.gl|"
                   r"goo\.gl/maps)[A-Za-z0-9/_\-?=&.,%+@!:]*", re.IGNORECASE)
_NOMBRE = r"(-?\d{1,3}\.\d+)"
_COORDONNEES = [re.compile(m) for m in (
    rf"!3d{_NOMBRE}!4d{_NOMBRE}",                                   # le lieu précis d'une fiche Maps
    rf"[?&](?:q|query|ll|destination)=(?:loc:)?{_NOMBRE}(?:,|%2C)\+?{_NOMBRE}",
    rf"/(?:search|place|dir)/{_NOMBRE},\+?{_NOMBRE}",
    rf"@{_NOMBRE},{_NOMBRE}")]


def _position(latitude, longitude, lieu: str = "", lien: str = "") -> dict:
    try:
        latitude, longitude = float(latitude), float(longitude)
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError
    except (TypeError, ValueError):
        latitude = longitude = None
    if latitude is not None:
        lien = f"https://maps.google.com/?q={latitude},{longitude}"
    return {"latitude": latitude, "longitude": longitude, "lieu": lieu[:200] or None, "lien_carte": lien or None}


def depuis_whatsapp(location: dict) -> dict:
    lieu = ", ".join(str(location[c]) for c in ("name", "address") if location.get(c))
    return _position(location.get("latitude"), location.get("longitude"), lieu)


def extraire_position(texte: str) -> tuple[dict | None, str]:
    """Renvoie (position ou None, texte sans le lien)."""
    trouve = _LIEN.search(texte)
    if not trouve:
        return None, texte
    lien = trouve.group().rstrip(".,!?:")
    latitude = longitude = None
    for motif in _COORDONNEES:
        coordonnees = motif.search(lien)
        if coordonnees:
            latitude, longitude = coordonnees.groups()
            break
    reste = (texte[:trouve.start()] + " " + texte[trouve.start() + len(lien):]).strip(" \n.,:;-")
    return _position(latitude, longitude, lien=lien), reste
