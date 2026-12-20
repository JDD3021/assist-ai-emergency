"""TOUTES les phrases fixes que l'assistant dit au patient, à un seul endroit.

Les autres fichiers (conversation.py, cerveau.py, main.py, synthese.py...) les importent d'ici :
une phrase ne doit jamais être recopiée ailleurs. PHRASES_FIXES liste celles dont l'audio est
préparé à l'avance (cache de synthese.py).
"""
import os

# Pour les tests : mets ici TON numéro (le "soignant de garde").
NUMERO_URGENCE = os.getenv("NUMERO_URGENCE") or "le numéro d'urgence local"

ACCUEIL = "Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?"

QUESTION_DANGER = ("Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, "
                   "avez-vous perdu connaissance, des convulsions ou un saignement abondant ?")

QUESTION_NOUVEAU_PROBLEME = "Est-ce un nouveau problème ?"

AVEC_PLAISIR = "Avec plaisir. Prenez soin de vous."

LOCALISATION_RECUE = "Localisation reçue, merci."

TRANSMIS_EQUIPE = "Message transmis à l'équipe soignante. Restez joignable sur ce numéro."

NOTE_AJOUTEE = "Merci, c'est noté sur votre fiche."

# Ne JAMAIS promettre qu'une ambulance ou un véhicule arrive.
BESOIN_TRANSPORT = ("C'est noté : l'équipe soignante voit que vous avez besoin d'un transport. "
                    "Je ne peux pas vous promettre qu'un véhicule viendra. N'attendez pas : demandez à "
                    f"une personne près de vous de vous emmener ou d'appeler {NUMERO_URGENCE}.")

DEMANDE_LOCALISATION = ("Envoyez votre localisation (sur WhatsApp : trombone, puis Localisation) "
                        "ou un repère précis près de vous.")

# Questions à réponse fermée : boutons (WhatsApp, simulateur) ou chiffres (SMS, appel).
BOUTONS_REPONSE = ["Oui", "Non", "Je ne sais pas"]      # 20 caractères maximum par bouton (WhatsApp)
BOUTONS = {QUESTION_DANGER: BOUTONS_REPONSE, QUESTION_NOUVEAU_PROBLEME: ["Oui", "Non"]}
CHOIX_CHIFFRES = "Répondez 1 = Oui, 2 = Non, 3 = Je ne sais pas"

ALERTE_ROUGE = f"C'est une urgence. Appelez immédiatement {NUMERO_URGENCE}. Restez auprès de la personne."

QUESTION_SYMPTOMES = "Qu'est-ce qui ne va pas ? Décrivez-moi ce que vous ressentez."

QUESTION_AGE = "Quel âge a la personne malade ?"

QUESTION_DUREE = "Depuis quand cela dure-t-il ?"

QUESTION_NOM = "Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)"

QUESTION_QUARTIER = "Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)"

QUARTIER_NON_RECONNU = ("Je n'ai pas bien reconnu votre quartier. Pouvez-vous redire le nom du quartier, "
                        "ou d'un lieu connu juste à côté ?")

DOUTE_DANGER = ("Dans le doute, faites-vous examiner aujourd'hui. "
                f"Si l'état s'aggrave, appelez {NUMERO_URGENCE}.")

PRESENTEZ_VOUS = "Présentez-vous à l'accueil de l'hôpital dès que possible, aujourd'hui."

FICHE_COMPLETE = "Merci, votre fiche est complète."

FICHE_DEJA_ENREGISTREE = "Votre fiche est déjà enregistrée."

SI_AGGRAVATION = f"Si votre état s'aggrave, appelez {NUMERO_URGENCE}."

FIN_APPEL = "Au revoir et prenez soin de vous."


def avec_choix_chiffres(texte: str) -> str:
    """Pour les canaux sans boutons : ajoute « Répondez 1 = Oui... » aux questions fermées."""
    if texte not in BOUTONS:
        return texte
    choix = ", ".join(f"{i} = {titre}" for i, titre in enumerate(BOUTONS[texte], 1))
    return f"{texte} Répondez {choix}"


def signe_de_danger(dangers: list[str]) -> str:
    """Phrase variable (la liste des dangers change) : non mise en cache."""
    return (f"Signe de danger : {', '.join(dangers)}. C'est une urgence : appelez "
            f"immédiatement {NUMERO_URGENCE}.")


# Phrases dont l'audio est préparé à l'avance.
PHRASES_FIXES = [ACCUEIL, QUESTION_SYMPTOMES, QUESTION_AGE, QUESTION_DUREE, QUESTION_NOM, QUESTION_DANGER, ALERTE_ROUGE, QUESTION_QUARTIER, QUARTIER_NON_RECONNU,
                 PRESENTEZ_VOUS, QUESTION_NOUVEAU_PROBLEME, AVEC_PLAISIR,
                 LOCALISATION_RECUE, TRANSMIS_EQUIPE, NOTE_AJOUTEE, BESOIN_TRANSPORT, DEMANDE_LOCALISATION,
                 DOUTE_DANGER, FICHE_COMPLETE, FICHE_DEJA_ENREGISTREE, SI_AGGRAVATION, FIN_APPEL]
