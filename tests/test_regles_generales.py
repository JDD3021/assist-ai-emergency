"""Un test par règle générale (règles indicatives, à valider par un soignant)."""
import pytest

from app.noyau import conversation as conv_mod
from app.noyau.cerveau import detecter_dangers
from app.noyau.messages import ALERTE_ROUGE, QUESTION_QUARTIER
from app.noyau.priorite import decider_priorite


def p(texte, age=30, duree="depuis 2 jours"):
    return decider_priorite([texte], age, duree, detecter_dangers(texte), False)


# 1. Négation
@pytest.mark.parametrize("texte", ["je n'ai pas de fièvre", "sans vomissements", "pas de douleur à la poitrine",
                                   "je n'ai pas mal à la poitrine"])
def test_negation_proche(texte):
    assert p(texte) == "verte"


def test_negation_ne_porte_que_sur_trois_mots():
    assert p("je ne dors pas depuis hier à cause de la fièvre") == "orange"
    assert detecter_dangers("je ne bouge pas depuis ce matin car j'étouffe")


@pytest.mark.parametrize("texte", ["pas bcp de fièvre", "pas trop de diarrhée", "un peu de fièvre"])
def test_attenuation_nest_pas_une_negation(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["pas trop mal à la poitrine", "pas fort mais j'ai mal à la poitrine"])
def test_attenuation_ne_cache_pas_un_danger(texte):
    assert detecter_dangers(texte)


def test_saignement_nie_nest_pas_un_danger():
    texte = "non, pas de saignement abondant ni convulsions"
    assert detecter_dangers(texte) == []
    assert p(texte) == "verte"


def test_enceinte_niee_pas_de_regle_grossesse():
    assert p("je ne suis pas enceinte mais je saigne") != "rouge"


@pytest.mark.parametrize("texte", ["un peu de sang, pas bcp, je suis enceinte",
                                   "je suis enceinte et je n'arrête pas de saigner",
                                   "je suis enceinte, pas normal ce sang"])
def test_enceinte_avec_sang_rouge(texte):
    assert p(texte) == "rouge"


# 2. Détresse
@pytest.mark.parametrize("texte", ["au secours", "aidez-moi svp", "venez vite", "vite svp", "à l'aide", "c'est une urgence",
                                   "il va mourir"])
def test_detresse_rouge(texte):
    assert p(texte) == "rouge"


@pytest.mark.parametrize("texte", ["ce n'est pas une urgence", "je vais bien, répondez vite",
                                   "vite une ordonnance svp"])
def test_detresse_ecartee(texte):
    assert p(texte) == "verte"


@pytest.mark.parametrize("texte", ["je me fatigue vite", "je marche à l'aide d'un bâton"])
def test_vite_seul_nest_pas_une_detresse(texte):
    assert p(texte) == "verte"


@pytest.fixture
def modele_interdit(monkeypatch):
    def interdit(historique):
        raise AssertionError("le modèle ne doit pas être appelé en urgence")
    monkeypatch.setattr(conv_mod, "tour_de_parole", interdit)


@pytest.mark.parametrize("texte", ["aidez-moi", "je suis enceinte et je saigne un peu",
                                   "une abeille m'a piqué et ma gorge gonfle"])
def test_alerte_immediate_puis_quartier(modele_interdit, texte):
    c = conv_mod.Conversation()
    reponses = c.repondre(texte)
    assert reponses == [ALERTE_ROUGE, QUESTION_QUARTIER]
    assert c.fiche.priorite == "rouge"


# 3. Grossesse
@pytest.mark.parametrize("texte", ["enceinte, quelques gouttes de sang", "enceinte avec une forte douleur au dos",
                                   "enceinte et ça serre en bas", "grossesse, j'ai des contractions",
                                   "enceinte, j'ai mal au ventre très fort"])
def test_grossesse_rouge(texte):
    assert p(texte) == "rouge"


@pytest.mark.parametrize("texte", ["je suis enceinte", "enceinte, je viens pour une prise de sang",
                                   "enceinte, mal au dos pas très fort"])
def test_grossesse_seule_orange(texte):
    assert p(texte) == "orange"


# 4. Fièvre
@pytest.mark.parametrize("texte", ["son corps chauffe", "le corps de mon fils est chaud", "je crois que c'est le palu",
                                   "crise de paludisme", "j'ai des frissons",
                                   "pas de fièvre mesurée mais le corps chaud",
                                   "je n'ai pas pris la température, son corps chauffe"])
def test_fievre_en_mots_courants(texte):
    assert p(texte) == "orange"


# 5. Enfant de moins de 5 ans
@pytest.mark.parametrize("texte", ["il tousse", "il joue bien", "je voudrais le faire vacciner"])
def test_moins_dun_an_orange_doffice(texte):
    assert p(texte, age=0) == "orange"


@pytest.mark.parametrize("texte", ["il tousse mais il joue bien", "rhume, il mange bien", "elle tousse, elle va bien"])
def test_enfant_qui_va_bien_reste_vert(texte):
    assert p(texte, age=2) == "verte"


@pytest.mark.parametrize("texte", ["il a de la fièvre", "il vomit", "diarrhée", "il refuse de manger",
                                   "elle ne boit plus", "il est tout mou", "elle est fatiguée"])
def test_enfant_avec_signe_orange(texte):
    assert p(texte, age=2) == "orange"


# 6. Gonflement
@pytest.mark.parametrize("texte", ["ma jambe est gonflée depuis hier", "mon pied a enflé",
                                   "pas de piqûre mais ma main est gonflée",
                                   "ma cheville est gonflée et ça pique"])
def test_gonflement_sans_cause_connue_orange(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["une abeille m'a piqué la main, elle est gonflée",
                                   "piqûre de moustique, ça gonfle un peu",
                                   "un insecte m'a piqué, mon bras a enflé"])
def test_piqure_locale_verte(texte):
    assert p(texte) == "verte"


@pytest.mark.parametrize("texte", ["il a reçu un coup, c'est gonflé", "cheville gonflée après un accident",
                                   "il est tombé et c'est gonflé"])
def test_gonflement_apres_choc_orange(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["mon visage est gonflé", "les lèvres ont gonflé", "gonflement de la gorge",
                                   "piqué au visage par une guêpe et depuis ça a beaucoup gonflé",
                                   "piqûre et gêne pour respirer"])
def test_allergie_grave_rouge(texte):
    assert p(texte) == "rouge"


def test_pas_mal_de_veut_dire_beaucoup():
    assert p("je suis enceinte, j'ai pas mal de sang qui coule") == "rouge"
    assert detecter_dangers("il a perdu pas mal de sang")
    assert p("je n'ai pas mal de tête") == "verte"


@pytest.mark.parametrize("texte", ["je saigne", "il y a du sang dans ses selles", "mon doigt saigne un peu"])
def test_tout_saignement_hors_grossesse_orange(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["je ne saigne pas", "pas de sang", "je viens pour une prise de sang"])
def test_sans_saignement_reste_verte(texte):
    assert p(texte) == "verte"


def test_saignement_abondant_reste_rouge():
    assert p("je saigne beaucoup") == "rouge"


def test_saigne_pas_beaucoup_veut_dire_un_peu():
    assert p("je ne saigne pas beaucoup") == "orange"
