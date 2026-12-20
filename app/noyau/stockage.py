"""Étape 5 : les fiches sont enregistrées dans une vraie base de données (SQLite).

SQLite = une base de données dans un simple fichier (fiches.db). Rien à installer :
c'est inclus dans Python. Les fiches survivent maintenant au redémarrage du serveur.

Les conversations EN COURS restent en mémoire (elles ne durent que quelques minutes).
"""
import json
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

from app.noyau.conversation import Conversation
from app.noyau.orientation import (JOURS, _minutes, est_ouvert, heure_actuelle, orienter,
                                   prochaine_ouverture, sans_rendez_vous)
from app.noyau.telephone import numero_appel, numero_lisible

conversations: dict[str, Conversation] = {}   # conversations en cours, clé = canal:numéro

BASE = Path(__file__).resolve().parents[2] / "fiches.db"
_verrou = threading.Lock()
_db = sqlite3.connect(BASE, check_same_thread=False)
_db.row_factory = sqlite3.Row
_db.execute("""
CREATE TABLE IF NOT EXISTS fiches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recu_le TEXT, telephone TEXT, canal TEXT,
    nom TEXT, age INTEGER, symptomes TEXT, debut_symptomes TEXT, signes_de_danger TEXT,
    quartier TEXT, priorite TEXT,
    centre TEXT, telephone_centre TEXT,
    rendez_vous TEXT,                 -- date et heure, ou NULL pour les urgences
    statut TEXT,                      -- 'nouveau' | 'pris en charge' | 'terminé'
    raison_modele TEXT,               -- avis du modèle (filet de sécurité), peut être NULL
    latitude REAL, longitude REAL, lieu TEXT, lien_carte TEXT,
    notes TEXT,                       -- messages du patient après la fiche (liste JSON)
    besoin_transport INTEGER
)""")
_existantes = {c["name"] for c in _db.execute("PRAGMA table_info(fiches)")}
for _colonne in ("raison_modele TEXT", "latitude REAL", "longitude REAL", "lieu TEXT", "lien_carte TEXT",
                 "notes TEXT", "besoin_transport INTEGER"):
    if _colonne.split()[0] not in _existantes:                          # base créée avant
        _db.execute(f"ALTER TABLE fiches ADD COLUMN {_colonne}")
_db.commit()

def _prochain_creneau(centre: dict, priorite: str, maintenant: datetime) -> datetime:
    """Premier créneau libre de 30 min pendant les horaires du centre.
    - orange : dès maintenant (le jour même, sinon à la prochaine ouverture)
    - verte  : centre ouvert => à partir de demain ; centre fermé => dès sa prochaine ouverture"""
    maintenant = maintenant.replace(tzinfo=None)
    if not est_ouvert(centre, maintenant):
        depuis = prochaine_ouverture(centre, maintenant)
    elif priorite == "orange":
        depuis = maintenant
    else:
        depuis = maintenant.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    pris = {r["rendez_vous"] for r in _db.execute(
        "SELECT rendez_vous FROM fiches WHERE centre = ? AND rendez_vous IS NOT NULL", (centre["nom"],))}
    jour = depuis.replace(hour=0, minute=0, second=0, microsecond=0)
    while True:
        if JOURS[jour.weekday()] in centre["jours"]:
            for minute in range(_minutes(centre["ouverture"]), _minutes(centre["fermeture"]), 30):
                creneau = jour + timedelta(minutes=minute)
                if creneau >= depuis and creneau.isoformat(timespec="minutes") not in pris:
                    return creneau
        jour += timedelta(days=1)


def enregistrer_fiche(conv: Conversation, canal: str) -> str | None:
    """Enregistre la fiche, alerte le centre (via le tableau de bord) et réserve un rendez-vous.

    Renvoie le message de rendez-vous à envoyer au patient (None pour une urgence :
    le patient doit y aller TOUT DE SUITE ; et pour un orange envoyé à l'hôpital 24h/24,
    qui se présente à l'accueil sans rendez-vous)."""
    f = conv.fiche
    maintenant = heure_actuelle()
    centre = orienter(f, maintenant) or {}
    if conv.numero_fiche is not None:
        ancienne = _mettre_a_jour(conv.numero_fiche, f, centre)
        # fiche enregistrée avant la fin (transport) : le rendez-vous se prend maintenant
        if not (conv.termine and ancienne["rendez_vous"] is None and f.priorite in ("orange", "verte")
                and centre and not sans_rendez_vous(f, centre)):
            return None
        rdv = _prochain_creneau(centre, f.priorite, maintenant)
        with _verrou:
            _db.execute("UPDATE fiches SET rendez_vous = ? WHERE id = ?",
                        (rdv.isoformat(timespec="minutes"), conv.numero_fiche))
            _db.commit()
        return _message_rdv(rdv, centre, conv.numero_fiche)
    rdv = None
    if conv.termine and f.priorite != "rouge" and centre and not sans_rendez_vous(f, centre):
        rdv = _prochain_creneau(centre, f.priorite, maintenant)
    with _verrou:
        cur = _db.execute(
            "INSERT INTO fiches (recu_le, telephone, canal, nom, age, symptomes, debut_symptomes, "
            "signes_de_danger, quartier, priorite, centre, telephone_centre, rendez_vous, statut, raison_modele) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), conv.telephone, canal, f.nom, f.age,
             json.dumps(f.symptomes, ensure_ascii=False), f.debut_symptomes,
             json.dumps(f.signes_de_danger, ensure_ascii=False), f.quartier, f.priorite,
             centre.get("nom"), centre.get("telephone"),
             rdv.isoformat(timespec="minutes") if rdv else None, "nouveau",
             _raison(f)))
        _db.commit()
        numero = conv.numero_fiche = cur.lastrowid
        _completer(numero, f)
    if rdv is None:
        return None
    return _message_rdv(rdv, centre, numero)


def _message_rdv(rdv: datetime, centre: dict, numero: int) -> str:
    return (f"📅 Rendez-vous réservé : {JOURS[rdv.weekday()]} {rdv:%d/%m} à {rdv:%Hh%M} "
            f"au {centre['nom']}. Votre numéro de dossier : {numero}.")


def _completer(numero: int, f) -> None:
    """Position, notes et transport (à appeler avec _verrou)."""
    _db.execute("UPDATE fiches SET latitude = ?, longitude = ?, lieu = ?, lien_carte = ?, notes = ?, "
                "besoin_transport = ? WHERE id = ?",
                (f.latitude, f.longitude, f.lieu, f.lien_carte, json.dumps(f.notes, ensure_ascii=False),
                 int(f.besoin_transport), numero))
    _db.commit()


def rappeler_equipe(numero: int) -> None:
    """Remet la fiche en « nouveau » : le tableau la remonte et sonne."""
    changer_statut(numero, "nouveau")


def _raison(f) -> str | None:
    return f"{f.gravite_modele} : {f.raison_modele}" if f.raison_modele else None


def _mettre_a_jour(numero: int, f, centre: dict):
    """Le patient a complété sa fiche, ou le modèle a donné son avis après l'enregistrement."""
    with _verrou:
        ancienne = _db.execute("SELECT priorite, rendez_vous, besoin_transport FROM fiches WHERE id = ?",
                               (numero,)).fetchone()
        _db.execute(
            "UPDATE fiches SET nom = ?, age = ?, symptomes = ?, debut_symptomes = ?, signes_de_danger = ?, "
            "quartier = ?, priorite = ?, raison_modele = ? WHERE id = ?",
            (f.nom, f.age, json.dumps(f.symptomes, ensure_ascii=False), f.debut_symptomes,
             json.dumps(f.signes_de_danger, ensure_ascii=False), f.quartier, f.priorite, _raison(f), numero))
        _completer(numero, f)
        if f.priorite == "rouge" or ancienne["rendez_vous"] is None:
            # rouge : centre avec urgences, plus de rendez-vous
            _db.execute("UPDATE fiches SET centre = ?, telephone_centre = ?, rendez_vous = NULL WHERE id = ?",
                        (centre.get("nom"), centre.get("telephone"), numero))
        if f.besoin_transport and not ancienne["besoin_transport"]:
            _db.execute("UPDATE fiches SET statut = 'nouveau' WHERE id = ?", (numero,))
        if f.priorite == "rouge":
            if ancienne["priorite"] != "rouge":
                _db.execute("UPDATE fiches SET statut = 'nouveau' WHERE id = ?", (numero,))
        _db.commit()
    return ancienne


def suivre_avis(conv: Conversation, canal: str, envoyer) -> None:
    """Branche ce qui se passe quand l'avis du modèle arrive après la réponse au patient."""
    def apres_avis(messages: list[str]) -> None:
        with conv.verrou:
            # rouge : la fiche doit être au tableau tout de suite, même si la conversation continue
            if messages or conv.numero_fiche is not None:
                enregistrer_fiche(conv, canal)
        for message in messages:
            envoyer(conv.telephone, message)
    conv.sur_avis = apres_avis


def _duree_lisible(duree: str | None) -> str | None:
    """« depuis 2 jours » reste tel quel ; « 2 jours » ou « hier » reçoivent « depuis »."""
    if not duree or duree.lower().startswith(("depuis", "il y a")):
        return duree
    return f"depuis {duree}"


def lister_fiches(centre: str | None = None) -> list[dict]:
    """Les urgences d'abord, puis les nouvelles fiches, puis les plus récentes."""
    requete = "SELECT * FROM fiches"
    params: tuple = ()
    if centre:
        requete += " WHERE centre = ?"
        params = (centre,)
    requete += (" ORDER BY (IFNULL(besoin_transport, 0) = 1 AND statut != 'terminé') DESC, "
                "(priorite = 'rouge' AND statut = 'nouveau') DESC, (statut = 'nouveau') DESC, "
                "CASE priorite WHEN 'rouge' THEN 0 WHEN 'orange' THEN 1 ELSE 2 END, recu_le DESC")
    lignes = []
    for r in _db.execute(requete, params):
        d = dict(r)
        d["symptomes"] = json.loads(d["symptomes"] or "[]")
        d["signes_de_danger"] = json.loads(d["signes_de_danger"] or "[]")
        d["notes"] = json.loads(d["notes"] or "[]")
        d["duree_lisible"] = _duree_lisible(d["debut_symptomes"])
        d["numero_appel"] = numero_appel(d["telephone"])
        d["numero_lisible"] = numero_lisible(d["numero_appel"])
        lignes.append(d)
    return lignes


def changer_statut(numero: int, statut: str) -> None:
    with _verrou:
        _db.execute("UPDATE fiches SET statut = ? WHERE id = ?", (statut, numero))
        _db.commit()
