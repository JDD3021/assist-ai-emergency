"""Le cerveau : appel au modèle + règles de sécurité (repris des étapes 1 et 2).

Lancement :
    ollama pull gemma3:4b
    pip install -r requirements.txt
    python agent.py

Principe : le modèle propose, le code décide.
- Le LLM comprend ce que dit le patient et remplit la fiche.
- Le code Python vérifie, détecte les dangers par mots-clés,
  et écrit lui-même les messages importants (alerte, fin).
"""
import json
import os
import re

import ollama

from app.noyau.fiche import FicheUrgence, ReponseAgent
from app.noyau.messages import NUMERO_URGENCE, QUESTION_DANGER  # noqa: F401 (phrases fixes : messages.py)
from app.noyau.orientation import message_orientation

MODELE = os.getenv("MODELE", "gemma3:4b")

CONSIGNES = """Tu es un assistant d'accueil pour un service de santé au Togo.
Ton rôle : poser des questions courtes, une seule à la fois, en français simple,
pour remplir la fiche du patient : nom, âge, symptômes, depuis quand, quartier.
Tu ne poses JAMAIS de diagnostic et tu ne prescris aucun médicament.
Ne donne jamais de numéro de téléphone.
Si tu ne connais pas une information, laisse le champ à null (pas "" ni 0).
Garde dans la fiche tout ce que tu as déjà appris : ne l'efface pas.
Ne repose jamais une question à laquelle le patient a déjà répondu.
Réponds uniquement avec le JSON demandé."""

# ---------------------------------------------------------------------------
# 1. Détection des signes de danger par mots-clés (règle fiable, sans IA)
# ---------------------------------------------------------------------------
SIGNES_DANGER = {
    "douleur à la poitrine": ["poitrine", "thoracique", "mal au coeur", "mal au cœur", "douleur au coeur",
                              "douleur au cœur"],
    "difficulté à respirer": ["mal à respirer", "respire mal", "respire difficilement", "difficulté à respirer",
                              "difficultés à respirer", "peine à respirer",
                              "essouffl", "étouff"],
    "perte de connaissance": ["perdu connaissance", "évanoui", "inconscient"],
    "convulsions": ["convuls", "crise d'épilepsie"],
    "saignement abondant": ["saigne beaucoup", "saignement abondant", "beaucoup de sang", "hémorragie"],
}
# Expressions de danger qui CONTIENNENT une négation ("il arrive pas à respirer") : on les cherche
# AVANT le filtre des négations, sinon le filtre les ignorerait.
SIGNES_DANGER_AVEC_NEGATION = {
    "difficulté à respirer": ["arrive pas à respirer", "arrive pas a respirer", "n'arrive pas à respirer",
                              "n'arrive pas a respirer", "ne respire plus", "respire presque plus"],
    "perte de connaissance": ["ne répond plus", "ne repond plus"],
}
NEGATIONS = re.compile(r"\b(pas|aucun|aucune|jamais|sans|ni)\b")


def detecter_dangers(texte: str) -> list[str]:
    """Cherche les signes de danger dans le texte du patient.

    1. On découpe la phrase en morceaux : virgules, "et", "mais", "juste", "sauf", "seulement"...
       "Non juste des douleurs à la poitrine" -> ["non", "des douleurs à la poitrine"]
    2. On ignore les morceaux NIÉS : "pas de douleur à la poitrine" ne déclenche rien.
       Attention : "non" seul n'est PAS une négation du morceau (il répond souvent à une
       autre question) : c'est ce bug qui a laissé passer "Non juste des douleurs à la poitrine".
    En cas de doute, on préfère une fausse alerte à une urgence ratée.
    """
    trouves = []
    texte = texte.lower().replace("’", "'")
    for signe, expressions in SIGNES_DANGER_AVEC_NEGATION.items():
        if any(e in texte for e in expressions) and signe not in trouves:
            trouves.append(signe)
    morceaux = re.split(r"[,.;!?\n]| et | mais | juste | sauf | seulement | par contre | quand même ", texte)
    for morceau in morceaux:
        if NEGATIONS.search(morceau):
            continue
        for signe, expressions in SIGNES_DANGER.items():
            if any(e in morceau for e in expressions) and signe not in trouves:
                trouves.append(signe)
    return trouves


# ---------------------------------------------------------------------------
# 2. Appel au modèle
# ---------------------------------------------------------------------------
def tour_de_parole(historique: list[dict]) -> ReponseAgent:
    """Envoie toute la conversation au modèle et récupère une réponse structurée."""
    reponse = ollama.chat(
        model=MODELE,
        messages=historique,
        format=ReponseAgent.model_json_schema(),  # <- la sortie structurée
        options={"temperature": 0},               # réponses plus stables
        keep_alive="30m",                         # garde le modèle en mémoire (pas de rechargement)
    )
    return ReponseAgent.model_validate_json(reponse.message.content)


def nettoyer(fiche: FicheUrgence) -> FicheUrgence:
    """Les petits modèles mettent parfois "" ou 0 au lieu de null."""
    if not fiche.nom:
        fiche.nom = None
    if not fiche.age:
        fiche.age = None
    if not fiche.debut_symptomes:
        fiche.debut_symptomes = None
    if not fiche.quartier:
        fiche.quartier = None
    return fiche


def infos_manquantes(fiche: FicheUrgence, danger_verifie: bool) -> list[str]:
    manquants = []
    if not fiche.symptomes:
        manquants.append("les symptômes")
    if fiche.age is None:
        manquants.append("l'âge")
    if fiche.debut_symptomes is None:
        manquants.append("depuis quand durent les symptômes")
    if fiche.quartier is None:
        manquants.append("le quartier")
    if not danger_verifie:
        manquants.append("les signes de danger")
    return manquants


