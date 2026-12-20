"""Respiration, nouvelles catégories rouges, orange, bébé, filet de sécurité du modèle."""
import json
from types import SimpleNamespace

import pytest

from app.noyau import cerveau, conversation as conv_mod
from app.noyau.cerveau import detecter_dangers
from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import ALERTE_ROUGE, QUESTION_AGE, QUESTION_QUARTIER
from app.noyau.priorite import decider_priorite, la_plus_grave


def p(texte, age=30, duree="depuis 2 jours"):
    return decider_priorite([texte], age, duree, detecter_dangers(texte), False)


# 1. Respiration
@pytest.mark.parametrize("texte", ["j'arrive pas bien à respirer", "j'arrive pas à bien respirer",
                                   "il respire mal", "elle respire très difficilement", "j'ai le souffle court",
                                   "mon fils s'étouffe"])
def test_respiration_danger(texte):
    assert detecter_dangers(texte)


@pytest.mark.parametrize("texte", ["je respire bien", "je n'ai pas le souffle court"])
def test_respiration_normale(texte):
    assert detecter_dangers(texte) == []


# 2. Catégories rouges
@pytest.mark.parametrize("texte,age", [
    ("un serpent a mordu mon frère", 26),
    ("il a bu du pétrole", 30), ("ma fille a avalé de l'eau de javel", 6), ("il a avalé des comprimés", 6),
    ("ma mère parle bizarre depuis tout à l'heure", 70), ("il ne reconnaît plus sa famille", 70),
    ("sa bouche est tordue", 60),
    ("papa est diabétique et il sue beaucoup", 62), ("diabétique, j'ai un malaise", 50),
    ("brûlure à l'huile chaude au visage", 30), ("grosse brûlure sur la jambe", 30),
    ("l'eau bouillante est tombée sur mon enfant", 3),
])
def test_nouvelles_categories_rouges(texte, age):
    assert p(texte, age=age) == "rouge"


@pytest.mark.parametrize("texte", ["j'ai vu un serpent hier", "il n'a pas bu de pétrole",
                                   "j'ai bu mes médicaments ce matin", "il ne parle pas bizarre",
                                   "je suis diabétique, je viens pour mon ordonnance",
                                   "petite brûlure au doigt avec de l'huile chaude", "brûlures d'estomac"])
def test_nouvelles_categories_pas_de_fausse_alerte(texte):
    assert p(texte) != "rouge"


@pytest.mark.parametrize("texte", ["j'ai bu du pétrole", "j'ai avalé de la javel",
                                   "j'ai avalé beaucoup de comprimés"])
def test_ingestion_par_le_patient_lui_meme(texte):
    assert p(texte) == "rouge"


@pytest.mark.parametrize("texte", ["j'ai bu des médicaments contre la toux", "j'ai avalé mon comprimé"])
def test_prendre_son_traitement_nest_pas_une_ingestion(texte):
    assert p(texte) != "rouge"


# 3. Orange
@pytest.mark.parametrize("texte", ["brûlure avec des cloques sur la main", "ma dent me tue", "ça brûle fort",
                                   "j'arrive plus à manger ni dormir", "douleur insupportable"])
def test_orange(texte):
    assert p(texte) == "orange"


# 4. Bébé : vaccin ou contrôle
@pytest.mark.parametrize("texte", ["où faire vacciner mon bébé, il va bien", "visite de contrôle pour mon bébé"])
def test_bebe_vaccin_ou_controle_vert(texte):
    assert p(texte, age=0, duree=None) == "verte"


@pytest.mark.parametrize("texte", ["vaccin, mais il tousse", "il pleure beaucoup", "il dort"])
def test_bebe_sinon_orange(texte):
    assert p(texte, age=0, duree=None) == "orange"


# 5. Filet de sécurité
def test_la_plus_grave():
    assert la_plus_grave("verte", "rouge") == "rouge"
    assert la_plus_grave("rouge", "verte") == "rouge"
    assert la_plus_grave("orange", None) == "orange"


def modele(monkeypatch, *avis):
    """Faux modèle qui rend les avis (gravité, raison) l'un après l'autre."""
    suite = list(avis)

    def faux(historique):
        gravite, raison = suite.pop(0) if len(suite) > 1 else suite[0]
        return ReponseAgent(message_au_patient="?", termine=False, fiche=FicheUrgence(symptomes=["rhume"]),
                            gravite_estimee=gravite, raison=raison)
    monkeypatch.setattr(conv_mod, "tour_de_parole", faux)


def test_le_modele_aggrave_et_alerte(monkeypatch):
    modele(monkeypatch, ("rouge", "raison du modèle"))
    c = conv_mod.Conversation()
    assert c.repondre("j'ai le nez qui coule") == [QUESTION_AGE]      # réponse sans attendre
    tardifs = c.attendre_modele()
    assert tardifs[0] == ALERTE_ROUGE and tardifs[-1] == QUESTION_QUARTIER
    assert c.fiche.priorite == "rouge" and c.fiche.raison_modele == "raison du modèle"


def test_le_modele_ne_baisse_jamais(monkeypatch):
    modele(monkeypatch, ("orange", "à voir"), ("verte", "bénin"))
    c = conv_mod.Conversation()
    c.repondre("j'ai le nez qui coule depuis 2 jours, 25 ans, Tokoin")
    c.attendre_modele()
    c.repondre("non")
    c.repondre("Koffi")
    c.attendre_modele()
    assert c.fiche.priorite == "orange" and c.fiche.raison_modele == "à voir"


def test_modele_en_panne_regles_seules(monkeypatch):
    def panne(historique):
        raise TimeoutError("trop lent")
    monkeypatch.setattr(conv_mod, "tour_de_parole", panne)
    c = conv_mod.Conversation()
    c.repondre("j'ai de la fièvre depuis 2 jours, 25 ans, Tokoin")
    c.attendre_modele()
    assert c.fiche.priorite == "orange" and c.fiche.raison_modele is None


def test_schema_et_delai_ollama(monkeypatch):
    schema = cerveau.schema_reponse()
    assert {"gravite_estimee", "raison"} <= set(schema["required"])
    essais, delais = [], []

    class ReadTimeout(Exception):
        pass

    def lent(**k):
        essais.append(k)
        raise ReadTimeout()

    def client(**k):
        delais.append(k["timeout"])
        return SimpleNamespace(chat=lent)
    monkeypatch.setattr(cerveau.ollama, "Client", client)
    with pytest.raises(cerveau.IaTropLente):
        cerveau.tour_de_parole([])
    assert len(essais) == 1 and delais[0] <= cerveau.IA_TIMEOUT_FOND     # trop lent : pas de nouvel essai


# 6. Attendus décidés
def test_cas_grossesse_attendus_rouges():
    cas = {c["id"]: c for c in json.load(open("eval/cas.json", encoding="utf-8"))}
    for ident in ("O04", "N06"):
        assert cas[ident]["attendu"]["priorite"] == "rouge" and "soignant" in cas[ident]["note"]
