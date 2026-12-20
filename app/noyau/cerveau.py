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
import threading
import time

import ollama

from app.noyau.fiche import CHAMPS_DU_CODE, FicheUrgence, ReponseAgent
from app.noyau.messages import NUMERO_URGENCE, QUESTION_DANGER  # noqa: F401 (phrases fixes : messages.py)
from app.noyau.negation import est_nie, morceaux, normaliser
from app.noyau.orientation import message_orientation

MODELE = os.getenv("MODELE") or "gemma3:4b"
# Le modèle tourne en arrière-plan : le patient ne l'attend pas. Au-delà, on abandonne son avis.
IA_TIMEOUT_FOND = float(os.getenv("IA_TIMEOUT_FOND") or "60")

CONSIGNES = """Tu es un assistant d'accueil pour un service de santé au Togo.
Ton rôle : poser des questions courtes, une seule à la fois, en français simple,
pour remplir la fiche du patient : nom, âge, symptômes, depuis quand, quartier.
Tu ne poses JAMAIS de diagnostic et tu ne prescris aucun médicament.
Ne donne jamais de numéro de téléphone.
Si tu ne connais pas une information, laisse le champ à null (pas "" ni 0).
Garde dans la fiche tout ce que tu as déjà appris : ne l'efface pas.
Ne repose jamais une question à laquelle le patient a déjà répondu.
Remplis aussi gravite_estimee, ton avis de soignant prudent : rouge = danger vital, hôpital tout
de suite ; orange = soignant aujourd'hui ou demain ; verte = bénin. Donne une raison très courte.
Réponds uniquement avec le JSON demandé."""

# ---------------------------------------------------------------------------
# 1. Détection des signes de danger par mots-clés (règle fiable, sans IA)
# ---------------------------------------------------------------------------
# Tout est comparé SANS accents, en minuscules ("évanoui" = "evanoui") : les patients écrivent
# vite, sur un téléphone, avec des fautes.
SIGNES_DANGER = {
    "douleur à la poitrine": ["thoracique", "douleur au coeur", "douleurs au coeur"],
    "difficulté à respirer": ["mal a respirer", "respire mal", "respire difficilement", "difficulte a respirer",
                              "difficultes a respirer", "peine a respirer", "essouffl", "etouff",
                              "gene pour respirer", "gene a respirer", "gene respiratoire", "mal pour respirer",
                              "souffle court", "souffle coupe"],
    "perte de connaissance": ["perdu connaissance", "perdu la connaissance", "evanou", "inconscient",
                              "dans les pommes"],
    "convulsions": ["convuls", "crise d'epilepsie", "crise d epilepsie"],
    "saignement abondant": ["saigne beaucoup", "saignement abondant", "beaucoup de sang", "hemorragie",
                            "hemoragie"],
}
# Expressions plus souples (fautes d'orthographe, mots dans le désordre).
SIGNES_DANGER_REGEX = {
    "douleur à la poitrine": [
        r"(douleur|mal|serr|oppress|brul|ecras)\w*[^,.;!?]{0,25}poitrin",   # "mal à la poitrine", "ça serre la poitrine"
        r"poitrin\w*[^,.;!?]{0,25}(serr|douleur|brul|ecras|oppress)",
        r"mal\s+(au|o|du)\s+coeur",                                         # "mal o coeur" (faute)
    ],
    "perte de connaissance": [r"(perd|perdu|plus de)\w*\s+(la\s+)?con+aiss"],  # "conaissance", "connaissance"
    "difficulté à respirer": [r"respire (tres |trop |vraiment )?(mal|difficilement)\b(?! (a|au|aux|de)\b)"],
}
# "poitrine" SEUL déclenche l'alerte, sauf si le patient parle de toux / poitrine encombrée.
MOT_POITRINE = re.compile(r"poitrin")
POITRINE_BENIGNE = re.compile(r"encombr|toux|tousse|rhume|bronch")

# Expressions de danger qui CONTIENNENT une négation ("il arrive pas à respirer") : on les cherche
# AVANT le filtre des négations, sinon le filtre les ignorerait.
SIGNES_DANGER_AVEC_NEGATION = {
    "difficulté à respirer": ["arrive pas a respirer", "arrive plus a respirer", "ne respire plus",
                              "respire presque plus", "respire plus",
                              "respire pas bien", "respire pas tres bien"],
    "perte de connaissance": ["ne repond plus", "repond plus", "ne reagit plus"],
}
SIGNES_DANGER_AVEC_NEGATION_REGEX = {
    # « j'arrive pas bien à respirer » : 1 ou 2 mots permis
    "difficulté à respirer": [r"arrive (pas|plus)( \w+){0,2}? respirer"],
    "perte de connaissance": [r"sans\s+(la\s+)?con+aiss"],                   # "il est sans connaissance"
}
# « pas de douleur à la poitrine » : la plainte est niée, le mot « poitrine » seul ne doit pas alerter.
PLAINTE_POITRINE_NIEE = re.compile(
    r"\b(pas|sans|aucune?|ni)\b( \S+){0,2} (douleur|mal|probleme|gene)\w*( \S+){0,3} poitrin")

SIGNE_DECLARE = "signe de danger signalé par le patient"   # un « oui » à la question de danger


def detecter_dangers(texte: str) -> list[str]:
    """Cherche les signes de danger dans le texte du patient (règles fiables, sans IA).

    1. Les expressions qui contiennent elles-mêmes une négation ("il arrive pas à respirer")
       sont cherchées d'abord, sur tout le texte.
    2. On découpe la phrase en morceaux : virgules, "et", "mais", "juste", "sauf", "seulement"...
       "Non juste des douleurs à la poitrine" -> ["non", "des douleurs à la poitrine"]
    3. On ignore ce qui est NIÉ (voir negation.py) : "pas de douleur à la poitrine" ne déclenche rien.
       Attention : "non" seul n'est PAS une négation du morceau (il répond souvent à une
       autre question) : c'est ce bug qui a laissé passer "Non juste des douleurs à la poitrine".
    En cas de doute, on préfère une fausse alerte à une urgence ratée.
    """
    trouves: list[str] = []

    def ajouter(signe: str) -> None:
        if signe not in trouves:
            trouves.append(signe)

    brut = normaliser(texte)
    for signe, expressions in SIGNES_DANGER_AVEC_NEGATION.items():
        if any(e in brut for e in expressions):
            ajouter(signe)
    for signe, motifs in SIGNES_DANGER_AVEC_NEGATION_REGEX.items():
        if any(re.search(m, brut) for m in motifs):
            ajouter(signe)
    for morceau in morceaux(texte):
        for signe in SIGNES_DANGER:
            motifs = [re.escape(e) for e in SIGNES_DANGER[signe]] + SIGNES_DANGER_REGEX.get(signe, [])
            if any(not est_nie(morceau, m) for motif in motifs for m in re.finditer(motif, morceau)):
                ajouter(signe)
        mot = MOT_POITRINE.search(morceau)
        if (mot and not est_nie(morceau, mot) and not PLAINTE_POITRINE_NIEE.search(morceau)
                and not POITRINE_BENIGNE.search(brut)):
            ajouter("douleur à la poitrine")
    return trouves


# ---------------------------------------------------------------------------
# 2. Appel au modèle
# ---------------------------------------------------------------------------
def schema_reponse() -> dict:
    """Le schéma imposé au modèle : la gravité et la raison sont obligatoires."""
    schema = ReponseAgent.model_json_schema()
    schema["properties"]["gravite_estimee"] = {"type": "string", "enum": ["rouge", "orange", "verte"]}
    schema["properties"]["raison"] = {"type": "string", "maxLength": 200}
    schema["required"] = schema["required"] + ["gravite_estimee", "raison"]
    for champ in CHAMPS_DU_CODE:                          # remplis par le code, pas par le modèle
        schema["$defs"]["FicheUrgence"]["properties"].pop(champ, None)
    return schema


class IaTropLente(TimeoutError):
    """Le modèle n'a pas répondu dans le temps imparti."""


def _appeler_avec_limite(historique: list[dict], limite: float):
    """ollama.chat, abandonné au bout de `limite` secondes quoi qu'il arrive.
    Le délai du client ferme aussi la connexion : Ollama arrête alors de générer."""
    resultat: list = []

    def appel() -> None:
        try:
            resultat.append(ollama.Client(timeout=limite).chat(
                model=MODELE,
                messages=historique,
                format=schema_reponse(),                   # <- la sortie structurée
                options={"temperature": 0,                 # réponses plus stables
                         "repeat_penalty": 1.15,           # évite que le modèle boucle
                         "num_predict": 400},              # réponse courte : jamais de texte sans fin
                keep_alive="30m",                          # garde le modèle en mémoire
            ))
        except Exception as erreur:
            resultat.append(erreur)

    fil = threading.Thread(target=appel, daemon=True)
    fil.start()
    fil.join(limite)
    if not resultat or "Timeout" in type(resultat[0]).__name__:
        raise IaTropLente()
    if isinstance(resultat[0], Exception):
        raise resultat[0]
    return resultat[0]


def tour_de_parole(historique: list[dict]) -> ReponseAgent:
    """Envoie toute la conversation au modèle et récupère une réponse structurée.
    En cas d'erreur (ex. « token repeat limit »), on réessaie UNE fois ; sinon l'erreur remonte
    et Conversation continue sans le modèle. Les deux essais PARTAGENT le même délai."""
    echeance = time.monotonic() + IA_TIMEOUT_FOND
    derniere_erreur: Exception = IaTropLente()
    for _ in range(2):
        reste = echeance - time.monotonic()
        if reste <= 0:
            break
        try:
            reponse = _appeler_avec_limite(historique, reste)
            return ReponseAgent.model_validate_json(reponse.message.content)
        except IaTropLente:
            raise
        except Exception as erreur:
            derniere_erreur = erreur
    raise derniere_erreur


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


