"""Ce qu'on fait quand le patient réécrit APRÈS la fin de sa conversation.

Fiche ROUGE (pendant 30 minutes) : tout message est ajouté en « note du patient » ; on ne demande pas
si c'est un nouveau problème. Un signe d'urgence fait en plus répéter l'alerte.

Autre fiche :
- un signe d'urgence (règles) : alerte immédiate, avec une nouvelle fiche ;
- « merci », « ok » : une courte politesse ;
- un symptôme ou un mot de détresse : « Est-ce un nouveau problème ? » (Oui => nouvelle fiche) ;
- le reste (nom, âge, précision) : note sur la fiche.
"""
import re

from app.noyau.cerveau import detecter_dangers
from app.noyau.conversation import Conversation
from app.noyau.extraction import extraire_age
from app.noyau.messages import (ALERTE_ROUGE, AVEC_PLAISIR, FICHE_DEJA_ENREGISTREE, NOTE_AJOUTEE,
                                QUESTION_NOUVEAU_PROBLEME, SI_AGGRAVATION, TRANSMIS_EQUIPE)
from app.noyau.orientation import message_orientation, simplifier
from app.noyau.negation import present
from app.noyau.priorite import _FIEVRE, _SYMPTOME, signes_rouges
from app.noyau.transport import demande_transport, reponses_transport

_MOT_POLI = (r"(ok(ay)?|d'accord|merci|mrc|bien recu|c'est (bon|note|gentil)|super|parfait|non merci|"
             r"beaucoup|bcp|bien|docteur|a vous|pour (votre |l')aide|bonne (journee|soiree|nuit))")
_POLITESSE = re.compile(rf"^\W*({_MOT_POLI}\W*)*$")          # aussi un pouce « 👍 » seul
_OUI = re.compile(r"^\W*(oui|ouais|yes|1)\b")
_OUI_SEUL = re.compile(r"^\W*(oui|ouais|yes|1)\W*(svp|merci)?\W*$")
_NON = re.compile(r"^\W*(non|nan|no|2)\b")


# Symptôme ou détresse. Liste large : un mot oublié finit en note, sans nouveau triage.
_PROBLEME = (_SYMPTOME + "|" + _FIEVRE + r"|vomi|diarrh|sang|saign|gonfl|enfle|tomb|chute|brul|bless|"
             r"accident|mordu|piqu|avale|vertige|evanou|respir|\bdort\b|(mange|boit) (plus|pas)|"
             r"aide|urgence|\bvite\b|pas bien|va pas|empire|aggrav|\bpire\b|malade|probleme|"
             r"yeux|oeil|ventre|tete|gorge|\bdos\b|poitrine|jambe|\bbras\b|\bpied|\bmain\b|\bdent|"
             r"peau|oreille|\bnez\b|bouche|coeur")
_QUESTION_PRATIQUE = re.compile(r"\?|\bou\b|quand|quelle heure|adresse|rendez|numero")


def decrit_un_probleme(texte: str) -> bool:
    return present(_PROBLEME, texte)


def noter(conv: Conversation, texte: str) -> None:
    conv.fiche.notes.append(texte[:300])


def urgences_nouvelles(conv: Conversation, texte: str) -> list[str]:
    """Signes « rouge » apportés par ce message, en tenant compte de ce qu'on sait déjà
    (« je saigne » après « je suis enceinte »)."""
    avant = set(signes_rouges(conv.messages_patient, conv.fiche.age))
    avec = set(signes_rouges(conv.messages_patient + [texte], conv.fiche.age))
    seul = set(signes_rouges([texte], extraire_age(texte)))
    return sorted(set(detecter_dangers(texte)) | seul | (avec - avant))


def rappel(conv: Conversation) -> list[str]:
    return [FICHE_DEJA_ENREGISTREE + " " + message_orientation(conv.fiche), SI_AGGRAVATION]


def suite(conv: Conversation, texte: str, recente: bool) -> tuple[list[str] | None, str, list[str]]:
    """Renvoie (réponses, "", []) s'il suffit de répondre ; sinon (None, texte, urgences) :
    il faut ouvrir une nouvelle fiche avec ce texte."""
    urgences = urgences_nouvelles(conv, texte)
    simple = simplifier(texte.replace("’", "'"))
    if conv.fiche.priorite == "rouge" and recente:
        if _POLITESSE.match(simple):
            return [AVEC_PLAISIR], "", []
        noter(conv, texte)
        if demande_transport(texte):
            conv.fiche.besoin_transport = True
            return reponses_transport(conv.fiche) + [TRANSMIS_EQUIPE], "", []
        return ([ALERTE_ROUGE] if urgences else []) + [TRANSMIS_EQUIPE], "", []
    if urgences:
        conv.probleme_en_attente = None
        return None, texte, urgences
    attente = conv.probleme_en_attente
    if attente:
        if _NON.match(simple):
            conv.probleme_en_attente = None
            return rappel(conv), "", []
        if _POLITESSE.match(simple):               # « ok » ne répond pas à la question
            return [QUESTION_NOUVEAU_PROBLEME], "", []
        conv.probleme_en_attente = None
        if _OUI_SEUL.match(simple):
            return None, attente, []
        return None, f"{attente}. {texte}", []      # réponse détaillée ou floue : par prudence
    if _POLITESSE.match(simple):
        return [AVEC_PLAISIR], "", []
    if not recente:
        return None, texte, []
    if demande_transport(texte):
        noter(conv, texte)
        conv.fiche.besoin_transport = True
        return reponses_transport(conv.fiche), "", []
    if decrit_un_probleme(texte):
        conv.probleme_en_attente = texte
        return [QUESTION_NOUVEAU_PROBLEME], "", []
    noter(conv, texte)
    pratique = [message_orientation(conv.fiche)] if _QUESTION_PRATIQUE.search(simple) else []
    return [NOTE_AJOUTEE] + pratique, "", []
