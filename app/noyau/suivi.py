"""Ce qu'on fait quand le patient réécrit APRÈS la fin de sa conversation.

- Un signe d'urgence (règles) : alerte immédiate, avec une nouvelle fiche.
- « merci », « ok » : une courte politesse.
- Tout autre message : « Est-ce un nouveau problème ? » (Oui => nouvelle fiche).
"""
import re

from app.noyau.cerveau import detecter_dangers
from app.noyau.conversation import Conversation
from app.noyau.extraction import extraire_age
from app.noyau.messages import (AVEC_PLAISIR, FICHE_DEJA_ENREGISTREE, QUESTION_NOUVEAU_PROBLEME, SI_AGGRAVATION)
from app.noyau.orientation import message_orientation, simplifier
from app.noyau.priorite import signes_rouges

_MOT_POLI = (r"(ok(ay)?|d'accord|merci|mrc|bien recu|c'est (bon|note|gentil)|super|parfait|non merci|"
             r"beaucoup|bcp|bien|docteur|a vous|bonne (journee|soiree|nuit))")
_POLITESSE = re.compile(rf"^\W*({_MOT_POLI}\W*)*$")          # aussi un pouce « 👍 » seul
_OUI = re.compile(r"^\W*(oui|ouais|yes|1)\b")
_OUI_SEUL = re.compile(r"^\W*(oui|ouais|yes|1)\W*(svp|merci)?\W*$")
_NON = re.compile(r"^\W*(non|nan|no|2)\b")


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
    if urgences:
        conv.probleme_en_attente = None
        return None, texte, urgences
    simple = simplifier(texte.replace("’", "'"))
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
    conv.probleme_en_attente = texte
    return [QUESTION_NOUVEAU_PROBLEME], "", []
