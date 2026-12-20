"""Étape 2 : le cerveau de l'assistant d'urgence, dans le terminal.

Lancement :
    ollama pull gemma3:4b
    pip install -r requirements.txt
    python -m outils.agent_terminal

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
from app.noyau.orientation import message_orientation

MODELE = os.getenv("MODELE") or "gemma3:4b"
# Pour les tests : mets ici TON numéro (le "soignant de garde").
NUMERO_URGENCE = os.getenv("NUMERO_URGENCE") or "le numéro d'urgence local"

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
    "douleur à la poitrine": ["douleur à la poitrine", "mal à la poitrine", "douleur dans la poitrine", "douleur thoracique"],
    "difficulté à respirer": ["mal à respirer", "respire mal", "respire difficilement", "difficulté à respirer",
                              "n'arrive pas à respirer", "essouffl", "étouff"],
    "perte de connaissance": ["perdu connaissance", "évanoui", "inconscient", "ne répond plus"],
    "convulsions": ["convuls", "crise d'épilepsie"],
    "saignement abondant": ["saigne beaucoup", "saignement abondant", "beaucoup de sang", "hémorragie"],
}
NEGATIONS = re.compile(r"\b(pas|non|aucun|aucune|jamais|sans|ni)\b")


def detecter_dangers(texte: str) -> list[str]:
    """Cherche les signes de danger dans le texte du patient.

    On découpe la phrase en morceaux (virgules, "et", "mais"...) et on ignore
    les morceaux qui contiennent une négation : "pas de douleur à la poitrine"
    ne doit PAS déclencher d'alerte.
    """
    trouves = []
    texte = texte.lower().replace("’", "'")
    morceaux = re.split(r"[,.;!?]| et | mais ", texte)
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


QUESTION_DANGER = ("Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, "
                   "avez-vous perdu connaissance, des convulsions ou un saignement abondant ?")


# ---------------------------------------------------------------------------
# 3. La boucle de conversation
# ---------------------------------------------------------------------------
def main() -> None:
    accueil = "Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?"
    historique = [{"role": "system", "content": CONSIGNES},
                  {"role": "assistant", "content": accueil}]
    fiche = FicheUrgence()
    danger_verifie = False      # le code sait si la question a été posée ET répondue
    question_danger_posee = False
    print(f"Assistant : {accueil}")

    while True:
        texte = input("Vous : ").strip()
        if not texte:  # Entrée sans rien écrire : on ignore.
            continue
        if texte.lower() in {"quit", "exit", "q"}:
            break
        historique.append({"role": "user", "content": texte})

        # Règle 1 (code) : danger détecté => on arrête TOUT DE SUITE, sans attendre l'IA.
        dangers = detecter_dangers(texte)
        if question_danger_posee:
            danger_verifie = True   # le patient vient de répondre à notre question

        # Le modèle met à jour la fiche (nom, âge, symptômes...).
        resultat = tour_de_parole(historique)
        fiche = nettoyer(resultat.fiche)

        if dangers:
            fiche.signes_de_danger = sorted(set(fiche.signes_de_danger) | set(dangers))
        # Règle 2 (code) : la priorité est décidée ici, pas par le modèle.
        if fiche.signes_de_danger:
            fiche.priorite = "rouge"
            print(f"Assistant : C'est une urgence. Appelez immédiatement {NUMERO_URGENCE}. "
                  "Restez auprès de la personne.")
            print(f"Assistant : {message_orientation(fiche)}")
            print(f"   [fiche] {fiche.model_dump_json(exclude_defaults=True)}")
            break
        if fiche.priorite in ("rouge", "inconnue"):
            fiche.priorite = "orange"   # pas de rouge sans signe de danger

        # Règle 3 (code) : on ne termine que si la fiche est complète.
        manquants = infos_manquantes(fiche, danger_verifie)
        if not manquants:
            print("Assistant : Merci, votre fiche est complète.")
            print(f"Assistant : {message_orientation(fiche)}")
            print(f"   [fiche] {fiche.model_dump_json(exclude_defaults=True)}")
            break

        # Il ne manque que la question de danger : c'est le code qui la pose (formulation fixe).
        if manquants == ["les signes de danger"]:
            message = QUESTION_DANGER
            question_danger_posee = True
        else:
            message = resultat.message_au_patient
        resultat.fiche = fiche
        resultat.message_au_patient = message
        historique.append({"role": "assistant", "content": resultat.model_dump_json()})
        # Note interne pour le modèle (le patient ne la voit pas).
        historique.append({"role": "system", "content": "Il manque encore : " + ", ".join(manquants)
                           + ". Pose UNE question pour l'une de ces informations."})

        print(f"Assistant : {message}")
        print(f"   [fiche] {fiche.model_dump_json(exclude_defaults=True)}")

    print("\n=== Fiche finale ===")
    print(json.dumps(fiche.model_dump(), ensure_ascii=False, indent=2))
    with open("fiche_patient.json", "w", encoding="utf-8") as f:
        json.dump(fiche.model_dump(), f, ensure_ascii=False, indent=2)
    print("(enregistrée dans fiche_patient.json)")


if __name__ == "__main__":
    main()
