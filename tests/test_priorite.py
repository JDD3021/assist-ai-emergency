"""Un test par critère de decider_priorite() (règles indicatives, à valider par un soignant)."""
import pytest

from app.noyau.priorite import decider_priorite


def p(texte, age=30, duree="depuis 2 jours", dangers=(), doute=False):
    return decider_priorite([texte], age, duree, list(dangers), doute)


def test_rouge_si_signe_de_danger():
    assert p("rhume", dangers=["convulsions"]) == "rouge"


def test_verte_par_defaut():
    assert p("j'ai le nez qui coule et un peu de toux") == "verte"
    assert p("petit mal de tête") == "verte"


@pytest.mark.parametrize("texte", ["j'ai de la fièvre", "il a 39 de fièvre", "forte fièvre depuis hier"])
def test_orange_fievre(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["je n'ai pas de fièvre, juste un mal de gorge", "mal de gorge sans fièvre",
                                   "pas de fièvre, pas de vomissements"])
def test_fievre_niee_reste_verte(texte):
    assert p(texte) == "verte"


@pytest.mark.parametrize("texte", ["il vomit depuis hier", "elle a des vomissements", "j'ai la diarrhée"])
def test_orange_vomissements_ou_diarrhee(texte):
    assert p(texte) == "orange"


def test_orange_femme_enceinte():
    assert p("ma femme est enceinte et a mal au dos") == "orange"
    assert p("ma femme enceinte de 7 mois", age=26) == "orange"


@pytest.mark.parametrize("texte", ["j'ai très mal à la tête", "une forte douleur au dos", "douleur intense au bras"])
def test_orange_douleur_forte(texte):
    assert p(texte) == "orange"


@pytest.mark.parametrize("texte", ["il est tombé du manguier", "après une chute", "son bras est gonflé",
                                   "je pense à une fracture"])
def test_orange_traumatisme(texte):
    assert p(texte) == "orange"


def test_orange_enfant_de_moins_de_5_ans():
    assert p("il tousse un peu", age=3) == "orange"
    assert p("elle tousse un peu", age=0) == "orange"        # bébé de moins d'un an
    assert p("il tousse un peu", age=5) == "verte"


def test_enfant_de_moins_de_5_ans_qui_va_bien_ou_vaccin():
    assert p("mon bébé va bien mais il tousse un peu", age=1) == "verte"
    assert p("je voudrais faire vacciner mon bébé", age=0) == "verte"


def test_orange_plus_de_65_ans():
    assert p("un peu de toux", age=66) == "orange"
    assert p("un peu de toux", age=65) == "verte"


@pytest.mark.parametrize("duree", ["depuis 2 semaines", "depuis 10 jours", "depuis 3 mois", "depuis des mois",
                                   "depuis plusieurs semaines", "depuis longtemps"])
def test_orange_duree_de_plus_de_7_jours(duree):
    assert p("un peu de toux", duree=duree) == "orange"


@pytest.mark.parametrize("duree", ["depuis 7 jours", "depuis une semaine", "depuis hier", "depuis 2 jours", None])
def test_duree_jusqua_7_jours_reste_verte(duree):
    assert p("un peu de toux", duree=duree) == "verte"


def test_orange_je_ne_sais_pas_a_la_question_de_danger():
    assert p("un peu de toux", doute=True) == "orange"


def test_une_negation_dun_message_ne_sapplique_pas_aux_autres_messages():
    """Bug trouvé par l'évaluation (O07) : le « pas » de « je ne sais pas » annulait « très mal »."""
    assert decider_priorite(["ma voisine a très mal à la tête", "je ne sais pas", "je ne sais pas"],
                            None, None, [], False) == "orange"


@pytest.mark.parametrize("texte", ["je me sens bien, c'est pour la tension", "je vais bien",
                                   "je veux renouveler mon traitement", "il me faut une ordonnance",
                                   "je vais bien, je n'ai pas mal"])
def test_duree_ignoree_sans_vrai_symptome(texte):
    assert p(texte, duree="depuis des mois") == "verte"


@pytest.mark.parametrize("texte", ["je veux une ordonnance, je tousse", "je vais bien mais la toux ne passe pas",
                                   "je ne vais pas bien, il me faut une ordonnance"])
def test_duree_comptee_avec_un_vrai_symptome(texte):
    assert p(texte, duree="depuis 3 semaines") == "orange"
