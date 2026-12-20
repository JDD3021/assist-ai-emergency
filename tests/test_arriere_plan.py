"""L'avis du modèle arrive APRÈS la réponse au patient."""
import sqlite3
import threading

import pytest

from app import main
from app.noyau import conversation as conv_mod, stockage
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import ALERTE_ROUGE, QUESTION_AGE


@pytest.fixture
def serveur(monkeypatch):
    """Base de données en mémoire (jamais fiches.db), et un modèle qui attend qu'on le libère."""
    base = sqlite3.connect(":memory:", check_same_thread=False)
    base.row_factory = sqlite3.Row
    base.execute(stockage._db.execute("SELECT sql FROM sqlite_master WHERE name = 'fiches'").fetchone()["sql"])
    monkeypatch.setattr(stockage, "_db", base)
    stockage.conversations.clear()
    main.messages_tardifs.clear()
    liberer, avis = threading.Event(), {}

    def faux(historique):
        liberer.wait(5)
        return ReponseAgent(message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["malaise"]),
                            gravite_estimee=avis["gravite"], raison="raison du modèle")
    monkeypatch.setattr(conv_mod, "tour_de_parole", faux)
    envoyes: list[str] = []

    def dire(texte):
        return main.traiter_sms("+22890000001", texte, lambda _t, m: envoyes.append(m))

    def avis_arrive(gravite):
        avis["gravite"] = gravite
        envoyes.clear()
        liberer.set()
        stockage.conversations["sms:+22890000001"].attendre_modele()
    return dire, avis_arrive, envoyes


def test_rouge_apres_coup_alerte_le_patient_et_le_tableau(serveur):
    dire, avis_arrive, envoyes = serveur
    assert dire("je me sens drôle, je suis à Tokoin")["reponses"] == [QUESTION_AGE]
    assert stockage.lister_fiches() == []                     # conversation pas finie
    avis_arrive("rouge")
    assert envoyes[0] == ALERTE_ROUGE and "Hôpital Central" in envoyes[1]
    [fiche] = stockage.lister_fiches()
    assert fiche["priorite"] == "rouge" and fiche["statut"] == "nouveau"
    assert fiche["raison_modele"] == "rouge : raison du modèle" and fiche["rendez_vous"] is None
    assert main.api_messages("+22890000001") == envoyes       # visible dans le simulateur


def test_rouge_apres_la_fin_de_la_conversation_met_la_meme_fiche_en_rouge(serveur):
    dire, avis_arrive, envoyes = serveur
    for texte in ("je me sens drôle depuis 2 jours, 30 ans, Tokoin", "non", "Koffi"):
        dire(texte)
    [avant] = stockage.lister_fiches()
    assert avant["priorite"] == "verte" and avant["rendez_vous"]
    stockage.changer_statut(avant["id"], "terminé")
    avis_arrive("rouge")
    assert envoyes[0] == ALERTE_ROUGE and "Hôpital Central" in envoyes[1]
    [apres] = stockage.lister_fiches()
    assert (apres["id"], apres["priorite"], apres["statut"]) == (avant["id"], "rouge", "nouveau")
    assert apres["rendez_vous"] is None


def test_orange_apres_coup_met_la_fiche_a_jour_sans_message(serveur):
    dire, avis_arrive, envoyes = serveur
    for texte in ("je me sens drôle depuis 2 jours, 30 ans, Tokoin", "non", "Koffi"):
        dire(texte)
    [avant] = stockage.lister_fiches()
    avis_arrive("orange")
    assert envoyes == [] and main.api_messages("+22890000001") == []
    [apres] = stockage.lister_fiches()
    assert apres["priorite"] == "orange" and apres["raison_modele"] == "orange : raison du modèle"
    assert apres["rendez_vous"] == avant["rendez_vous"]
