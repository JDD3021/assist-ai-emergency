"""Position, notes après une fiche rouge, besoin de transport. Base en mémoire, aucun envoi réel."""
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main
from app.audio.whisper_local import VOCABULAIRE
from app.canaux import whatsapp_bot
from app.noyau import cerveau, conversation as conv_mod, stockage
from app.noyau.fiche import CHAMPS_DU_CODE, FicheUrgence, ReponseAgent
from app.noyau.messages import (ALERTE_ROUGE, AVEC_PLAISIR, BESOIN_TRANSPORT, DEMANDE_LOCALISATION,
                                LOCALISATION_RECUE, NOTE_AJOUTEE, QUESTION_AGE, QUESTION_NOUVEAU_PROBLEME,
                                QUESTION_QUARTIER, QUESTION_SYMPTOMES, TRANSMIS_EQUIPE)
from app.noyau.position import depuis_whatsapp, extraire_position
from app.noyau.transport import demande_transport

TEL = "+22890000005"
LIEN = "https://maps.google.com/?q=6.1319,1.2228"


@pytest.fixture
def dire(monkeypatch):
    base = sqlite3.connect(":memory:", check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", base)
    monkeypatch.setattr(conv_mod, "tour_de_parole", lambda h: ReponseAgent(
        message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["toux"])))
    stockage.conversations.clear()
    main.fin_conversation.clear()
    return lambda texte, position=None: main.traiter_sms(TEL, texte, lambda t, m: None, position)


def fiches():
    return stockage.lister_fiches()


def fiche_rouge(dire):
    dire("au secours")
    dire("Tokoin")
    assert [f["priorite"] for f in fiches()] == ["rouge"]


def fiche_verte(dire):
    for texte in ("je tousse depuis 2 jours, 30 ans, Tokoin", "non", "Koffi"):
        dire(texte)


# 1. Localisation
@pytest.mark.parametrize("texte", [
    LIEN, "https://www.google.com/maps?q=6.1319,1.2228", "http://maps.google.com/maps?ll=6.1319,1.2228&z=16",
    "https://www.google.com/maps/place/Chez+moi/@6.1319,1.2228,17z",
    "https://www.google.com/maps/search/?api=1&query=6.1319%2C1.2228",
])
def test_liens_google_maps(texte):
    position, reste = extraire_position(f"je suis ici {texte}")
    assert (position["latitude"], position["longitude"], reste) == (6.1319, 1.2228, "je suis ici")


def test_lien_court_garde_tel_quel():
    position, _ = extraire_position("https://maps.app.goo.gl/AbC123xyz")
    assert position["latitude"] is None and position["lien_carte"] == "https://maps.app.goo.gl/AbC123xyz"


@pytest.mark.parametrize("texte", ["https://exemple.com/?q=6.1,1.2", "j'ai mal", "https://evil.com/maps.google.com"])
def test_autres_liens_ignores(texte):
    assert extraire_position(texte)[0] is None


def test_webhook_location(dire):
    recus = []
    application = FastAPI()
    application.include_router(whatsapp_bot.creer_routes(lambda *a: recus.append(a)))
    message = {"from": "22890000000", "id": "wamid.loc", "type": "location",
               "location": {"latitude": 6.1319, "longitude": 1.2228, "name": "Carrefour", "address": "Totsi"}}
    TestClient(application).post("/whatsapp", json={"entry": [{"changes": [{"value": {"messages": [message]}}]}]})
    [(identifiant, texte, _envoyer, position)] = recus
    assert (identifiant, texte) == ("wa:22890000000", "")
    assert position == {"latitude": 6.1319, "longitude": 1.2228, "lieu": "Carrefour, Totsi", "lien_carte": LIEN}


def test_position_enregistree_et_affichee(dire):
    dire("je tousse depuis 2 jours, 30 ans")
    r = dire("", depuis_whatsapp({"latitude": 6.1319, "longitude": 1.2228, "address": "Totsi"}))
    assert r["reponses"][0] == LOCALISATION_RECUE and QUESTION_QUARTIER not in r["reponses"]
    dire("non")
    dire("Koffi")
    [f] = fiches()
    assert (f["latitude"], f["longitude"], f["lien_carte"], f["quartier"]) == (6.1319, 1.2228, LIEN, "totsi")
    assert "Voir sur la carte" in (main.WEB / "tableau.html").read_text(encoding="utf-8")


def test_position_seule_au_debut_puis_apres_une_fiche_rouge(dire):
    assert dire(LIEN)["reponses"] == [LOCALISATION_RECUE, QUESTION_SYMPTOMES]
    dire("au secours")
    [f] = fiches()
    assert f["lien_carte"] == LIEN and f["priorite"] == "rouge"
    reponses = dire("https://maps.google.com/?q=6.2,1.3")["reponses"]
    assert reponses[0] == LOCALISATION_RECUE and "Hôpital Central" in reponses[1]   # quartier inconnu
    assert [f["latitude"] for f in fiches()] == [6.2]


def test_position_cachee_au_modele():
    schema = cerveau.schema_reponse()["$defs"]["FicheUrgence"]["properties"]
    assert not set(CHAMPS_DU_CODE) & set(schema)


# 2. Notes après une fiche rouge
@pytest.mark.parametrize("texte", ["il s'appelle Kossi", "la porte est bleue", "il a aussi de la fièvre"])
def test_apres_rouge_tout_est_note(dire, texte):
    fiche_rouge(dire)
    stockage.changer_statut(fiches()[0]["id"], "pris en charge")
    r = dire(texte)
    assert r["reponses"] == [TRANSMIS_EQUIPE]
    [f] = fiches()
    assert f["notes"] == [texte] and f["statut"] == "nouveau"


def test_apres_rouge_une_urgence_repete_l_alerte_sans_nouvelle_fiche(dire):
    fiche_rouge(dire)
    assert dire("il ne respire plus")["reponses"] == [ALERTE_ROUGE, TRANSMIS_EQUIPE]
    assert len(fiches()) == 1


def test_apres_rouge_merci_reste_une_politesse(dire):
    fiche_rouge(dire)
    assert dire("merci")["reponses"] == [AVEC_PLAISIR] and fiches()[0]["notes"] == []


def test_alerte_sans_quartier_les_messages_sont_notes(dire):
    dire("au secours")
    dire("il est par terre")
    assert fiches()[0]["notes"] == ["il est par terre"]


# 3. Transport
@pytest.mark.parametrize("texte", ["venez me chercher", "envoyez quelqu'un svp", "je ne peux pas y aller",
                                   "je ne peux pas appeler", "il ne peut pas se déplacer", "envoyez une ambulance",
                                   "je peux pas marcher", "on n'a pas de transport"])
def test_phrases_de_transport(texte):
    assert demande_transport(texte)


@pytest.mark.parametrize("texte", ["je peux y aller", "venez vite", "je ne peux pas dormir",
                                   "je ne peux pas bouger le bras", "il ne peut pas aller aux toilettes"])
def test_pas_une_demande_de_transport(texte):
    assert not demande_transport(texte)


def test_transport_au_debut_au_tableau_tout_de_suite_sans_rendez_vous(dire):
    r = dire("je tousse, je ne peux pas y aller")
    assert r["reponses"] == [BESOIN_TRANSPORT, DEMANDE_LOCALISATION, QUESTION_AGE]
    [f] = fiches()
    assert f["besoin_transport"] == 1 and f["rendez_vous"] is None


def test_transport_puis_fin_de_conversation_prend_le_rendez_vous(dire):
    dire("je tousse, je ne peux pas y aller")
    for texte in ("30 ans", "depuis 2 jours", "Tokoin", "non", "Koffi"):
        dire(texte)
    [f] = fiches()
    assert f["besoin_transport"] == 1 and f["centre"]
    assert f["rendez_vous"] or "Hôpital" in f["centre"]


def test_transport_apres_une_fiche_en_haut_du_tableau(dire):
    fiche_verte(dire)
    stockage.changer_statut(fiches()[0]["id"], "pris en charge")
    stockage._db.execute("INSERT INTO fiches (priorite, statut, symptomes) VALUES ('rouge', 'nouveau', '[]')")
    r = dire("venez me chercher")
    assert r["reponses"] == [BESOIN_TRANSPORT, DEMANDE_LOCALISATION]
    premiere = fiches()[0]
    assert premiere["besoin_transport"] == 1 and premiere["statut"] == "nouveau" and premiere["priorite"] == "verte"
    assert "BESOIN DE TRANSPORT" in (main.WEB / "tableau.html").read_text(encoding="utf-8")


def test_pas_de_localisation_redemandee_si_deja_envoyee(dire):
    dire(LIEN)
    r = dire("venez me chercher")
    assert BESOIN_TRANSPORT in r["reponses"] and DEMANDE_LOCALISATION not in r["reponses"]


def test_jamais_de_promesse_d_ambulance():
    assert "ambulance" not in (BESOIN_TRANSPORT + DEMANDE_LOCALISATION).lower()
    assert "ne peux pas vous promettre" in BESOIN_TRANSPORT


# 4. Après une fiche non rouge
@pytest.mark.parametrize("texte", ["je m'appelle Koffi Mensah", "j'ai 31 ans en fait", "maison à côté de l'école",
                                   "pas de fièvre"])
def test_precision_ajoutee_en_note(dire, texte):
    fiche_verte(dire)
    assert dire(texte)["reponses"] == [NOTE_AJOUTEE]
    [f] = fiches()
    assert f["notes"] == [texte]


def test_question_pratique_rappelle_le_centre(dire):
    fiche_verte(dire)
    r = dire("c'est où déjà ?")
    assert r["reponses"][0] == NOTE_AJOUTEE and "Centre" in r["reponses"][1]


@pytest.mark.parametrize("texte", ["j'ai de la fièvre maintenant", "besoin d'aide", "ça ne va pas",
                                   "mon ventre me fait souffrir"])
def test_symptome_ou_detresse_pose_la_question(dire, texte):
    fiche_verte(dire)
    assert dire(texte)["reponses"] == [QUESTION_NOUVEAU_PROBLEME]


# 5. Whisper
@pytest.mark.parametrize("quartier", ["Agbalépédo", "Gbadago", "Kégué", "Hédzranawoé", "Totsi", "Adakpamé",
                                      "Kodjoviakopé", "Bè Kpota", "Zorro Bar", "Akodésséwa", "Avédji"])
def test_quartiers_dans_le_vocabulaire_whisper(quartier):
    assert quartier in VOCABULAIRE
