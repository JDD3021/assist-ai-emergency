"""Questions fermées : boutons WhatsApp, chiffres par SMS et appel. Aucun envoi réel."""
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main
from app.canaux import sms_africastalking, sms_android, voix, whatsapp_bot
from app.noyau import conversation as conv_mod, stockage
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import BOUTONS_REPONSE, CHOIX_CHIFFRES, QUESTION_AGE, QUESTION_DANGER, QUESTION_NOM

COMPLET = "je tousse depuis 2 jours, 30 ans, Tokoin"


@pytest.fixture(autouse=True)
def faux_modele(monkeypatch):
    monkeypatch.setattr(conv_mod, "tour_de_parole", lambda h: ReponseAgent(
        message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["toux"])))


@pytest.fixture
def api(monkeypatch):
    """Faux appels HTTP vers WhatsApp ; `codes` donne la réponse de chaque envoi."""
    envois, codes = [], []

    def post(url, **k):
        envois.append((url, k["json"]))
        code = codes.pop(0) if codes else 200
        if isinstance(code, Exception):
            raise code
        return SimpleNamespace(status_code=code, text="erreur")
    monkeypatch.setattr(whatsapp_bot.httpx, "post", post)
    return envois, codes


def test_titres_de_20_caracteres_maximum():
    assert BOUTONS_REPONSE == ["Oui", "Non", "Je ne sais pas"] and max(map(len, BOUTONS_REPONSE)) <= 20


def test_json_exact_envoye_a_l_api(api):
    envois, _ = api
    whatsapp_bot.envoyer("22890000000", QUESTION_DANGER)
    [(url, corps)] = envois
    assert url == f"{whatsapp_bot.GRAPH}/{whatsapp_bot.PHONE_ID}/messages"
    assert corps == {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": "22890000000",
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": QUESTION_DANGER},
            "action": {"buttons": [
                {"type": "reply", "reply": {"id": "reponse_1", "title": "Oui"}},
                {"type": "reply", "reply": {"id": "reponse_2", "title": "Non"}},
                {"type": "reply", "reply": {"id": "reponse_3", "title": "Je ne sais pas"}},
            ]},
        },
    }


def test_question_ouverte_en_texte(api):
    envois, _ = api
    whatsapp_bot.envoyer("22890000000", QUESTION_AGE)
    assert [c["type"] for _, c in envois] == ["text"]


@pytest.mark.parametrize("echec", [400, 500, httpx.ConnectTimeout("trop long")])
def test_echec_des_boutons_renvoie_la_question_en_texte(api, echec):
    envois, codes = api
    codes.append(echec)
    whatsapp_bot.envoyer("22890000000", QUESTION_DANGER)
    assert [c["type"] for _, c in envois] == ["interactive", "text"]
    assert envois[1][1]["text"] == {"body": QUESTION_DANGER}


def bouton(titre, identifiant="reponse_2"):
    return {"from": "22890000000", "id": f"wamid.{titre}", "type": "interactive",
            "interactive": {"type": "button_reply", "button_reply": {"id": identifiant, "title": titre}}}


def recevoir(message):
    """Poste le message sur le webhook comme le ferait Meta ; renvoie le texte transmis."""
    recus = []
    application = FastAPI()
    application.include_router(whatsapp_bot.creer_routes(lambda i, t, e: recus.append((i, t))))
    TestClient(application).post("/whatsapp", json={"entry": [{"changes": [{"value": {"messages": [message]}}]}]})
    return recus


def test_webhook_lit_button_reply(api):
    assert recevoir(bouton("Je ne sais pas", "reponse_3")) == [("wa:22890000000", "Je ne sais pas")]


def test_webhook_lit_toujours_le_texte_tape(api):
    message = {"from": "22890000000", "id": "wamid.texte", "type": "text", "text": {"body": "oui svp"}}
    assert recevoir(message) == [("wa:22890000000", "oui svp")]


def a_la_question_de_danger():
    c = conv_mod.Conversation()
    assert c.repondre(COMPLET) == [QUESTION_DANGER]
    return c


@pytest.mark.parametrize("reponse,priorite", [
    ("1", "rouge"), ("un", "rouge"), ("Oui", "rouge"), ("2", "verte"), ("2.", "verte"), ("deux", "verte"),
    ("non", "verte"), ("3", "orange"), ("Trois.", "orange"), ("Je ne sais pas", "orange"),
])
def test_chiffres_mots_et_texte_a_la_question_de_danger(reponse, priorite):
    c = a_la_question_de_danger()
    c.repondre(reponse)
    if not c.termine:
        assert c.champ_demande == "nom"
    assert c.fiche.priorite == priorite


def test_un_chiffre_reste_un_chiffre_aux_autres_questions():
    c = conv_mod.Conversation()
    assert c.repondre("je tousse") == [QUESTION_AGE]
    c.repondre("3")
    assert c.fiche.age == 3


@pytest.mark.parametrize("module", [sms_africastalking, sms_android])
def test_sms_ajoute_les_chiffres(monkeypatch, capsys, module):
    monkeypatch.setattr(sms_africastalking, "AT_API_KEY", None)          # jamais de vrai SMS
    monkeypatch.setattr(sms_android.httpx, "post", lambda *a, **k: None)
    module.envoyer_sms("+22890000000", QUESTION_DANGER)
    assert f"{QUESTION_DANGER} {CHOIX_CHIFFRES}" in capsys.readouterr().out
    module.envoyer_sms("+22890000000", QUESTION_NOM)
    assert CHOIX_CHIFFRES not in capsys.readouterr().out


def test_appel_vocal_lit_les_chiffres(monkeypatch):
    monkeypatch.setattr(voix, "transcrire_url", lambda url: SimpleNamespace(texte=COMPLET, langue="fr"))
    stockage.conversations["voix:+22890000000"] = conv_mod.Conversation()
    xml = voix.appel_vocal(sessionId="s", isActive="1", callerNumber="+22890000000", recordingUrl="x").body.decode()
    stockage.conversations.pop("voix:+22890000000")
    assert CHOIX_CHIFFRES in xml


def test_simulateur_recoit_les_boutons():
    stockage.conversations.pop("sms:+22890000009", None)
    dire = lambda texte: main.traiter_sms("+22890000009", texte, lambda t, m: None)
    r = dire(COMPLET)
    assert r["reponses"] == [QUESTION_DANGER] and r["boutons"] == BOUTONS_REPONSE
    assert dire("2")["boutons"] == []
    stockage.conversations.pop("sms:+22890000009")
