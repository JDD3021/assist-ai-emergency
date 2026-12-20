"""Essai de l'API Yodi. Doc : https://docs.yodi.tg

    python outils/tester_yodi.py --verifier   # ne fait AUCUN appel
    python outils/tester_yodi.py --appeler    # 3 lectures gratuites, puis AU PLUS 1 traduction (quota : 50/mois)

Réglages dans .env : YODI_API_KEY et YODI_BASE_URL. La clé, l'e-mail et les identifiants sont masqués.
"""
import json
import os
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
CLE = os.getenv("YODI_API_KEY", "").strip()
BASE = os.getenv("YODI_BASE_URL", "").strip().rstrip("/").removesuffix("/v1")

_SECRET = re.compile(r"e-?mail|phone|token|secret|password|api_?key|authorization|address", re.IGNORECASE)
_IDENTIFIANT = re.compile(r"^_?id$|(_|[a-z])(Id|ID)$|_id$|uuid")
_PERSONNE = re.compile(r"name|username|avatar|picture|photo|^ip", re.IGNORECASE)
_VALEURS = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b|"
                      r"\b[0-9a-f]{24,}\b|\+\d{8,15}\b")


def masquer_texte(texte: str) -> str:
    """Retire la clé (et tout morceau de 6 caractères ou plus), les e-mails et les identifiants."""
    for longueur in range(len(CLE), 5, -1):
        for debut in range(len(CLE) - longueur + 1):
            texte = texte.replace(CLE[debut:debut + longueur], "[masqué]")
    return _VALEURS.sub("[masqué]", texte)


def masquer(valeur, personnel: bool, cle: str = ""):
    """`personnel` : réponse sur le compte, on cache aussi les noms."""
    cache = (_SECRET.search(cle) or (_IDENTIFIANT.search(cle) and (personnel or not cle.startswith("operation")))
             or (personnel and _PERSONNE.search(cle)))
    if cache and isinstance(valeur, (str, int)) and not isinstance(valeur, bool) and valeur != "":
        return "[masqué]"
    if isinstance(valeur, dict):
        return {c: masquer(v, personnel, c) for c, v in valeur.items()}
    if isinstance(valeur, list):
        return [masquer(v, personnel, cle) for v in valeur]
    return masquer_texte(valeur) if isinstance(valeur, str) else valeur


def appeler(client: httpx.Client, methode: str, chemin: str, personnel: bool = False, **contenu) -> int:
    """Un appel, jamais répété. Renvoie le code HTTP (0 si le réseau échoue)."""
    entetes = {"Authorization": f"Bearer {CLE}", **contenu.pop("headers", {})}
    try:
        reponse = client.request(methode, BASE + chemin, headers=entetes, **contenu)
    except httpx.HTTPError as erreur:
        print(masquer_texte(f"--- {methode} {chemin} -> erreur réseau {type(erreur).__name__} : {erreur}"))
        return 0
    print(f"--- {methode} {chemin} -> HTTP {reponse.status_code}")
    try:
        print(json.dumps(masquer(reponse.json(), personnel), ensure_ascii=False, separators=(",", ":")))
    except ValueError:
        print(f"(pas du JSON) {masquer_texte(reponse.text[:600])}")
    return reponse.status_code


def main() -> int:
    sur = BASE.startswith("https://") and (urlparse(BASE).hostname or "").endswith("yodi.tg")
    print("clé présente :", bool(CLE), "| base https chez yodi.tg :", sur)
    if not CLE or not sur:
        return 1
    if "--appeler" not in sys.argv:
        return 0
    with httpx.Client(timeout=90) as client:
        moi = appeler(client, "GET", "/v1/auth/me", personnel=True)
        appeler(client, "GET", "/v1/credits/me", personnel=True)
        appeler(client, "GET", "/v1/billing/pricing")
        if moi != 200:
            print("\n/v1/auth/me n'a pas répondu 200 : pas de traduction.")
            return 0
        appeler(client, "POST", "/v1/translations", headers={"Idempotency-Key": str(uuid.uuid4())},
                json={"text": "Ŋkuvi le vevem", "sourceLang": "mina_Latn", "targetLang": "fra_Latn"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
