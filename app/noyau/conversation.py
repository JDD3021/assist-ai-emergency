"""Une conversation avec UN patient, indépendante du canal (terminal, SMS, appel).

C'est la grande idée de l'étape 3 : on sort la logique de la boucle `input()`
pour la mettre dans une classe. Le terminal, le serveur SMS et plus tard
l'appel vocal utiliseront tous la MÊME classe. Seul le "tuyau" change.
"""
from datetime import datetime

from app.noyau.cerveau import (CONSIGNES, NUMERO_URGENCE, QUESTION_DANGER, detecter_dangers,
                     infos_manquantes, nettoyer, tour_de_parole)
from app.noyau.fiche import FicheUrgence
from app.noyau.orientation import message_orientation, trouver_zone

ACCUEIL = "Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?"


class Conversation:
    def __init__(self, telephone: str = "terminal"):
        self.telephone = telephone
        self.debut = datetime.now().isoformat(timespec="seconds")
        self.historique = [{"role": "system", "content": CONSIGNES},
                           {"role": "assistant", "content": ACCUEIL}]
        self.fiche = FicheUrgence()
        self.etat = "en_cours"            # "en_cours" | "attente_quartier" | "termine"
        self.question_danger_posee = False
        self.danger_verifie = False
        self.doute_danger = False
        self.quartier_redemande = False

    @property
    def termine(self) -> bool:
        return self.etat == "termine"

    def repondre(self, texte: str) -> list[str]:
        """Reçoit un message du patient, renvoie la liste des messages à lui envoyer."""
        texte = texte.strip()
        if not texte or self.termine:
            return []
        self.historique.append({"role": "user", "content": texte})

        # Cas spécial : alerte déjà donnée, on attendait seulement le quartier.
        if self.etat == "attente_quartier":
            self.fiche.quartier = texte
            self.etat = "termine"
            return [message_orientation(self.fiche)]

        dangers = detecter_dangers(texte)
        if self.question_danger_posee:
            self.danger_verifie = True
            if any(m in texte.lower() for m in ("sais pas", "sait pas", "pas sûr", "pas sur")):
                self.doute_danger = True

        resultat = tour_de_parole(self.historique)
        fiche = nettoyer(resultat.fiche)
        if dangers:
            fiche.signes_de_danger = sorted(set(fiche.signes_de_danger) | set(dangers))
        self.fiche = fiche

        # Règle : danger => rouge, alerte immédiate.
        if fiche.signes_de_danger:
            fiche.priorite = "rouge"
            alerte = (f"C'est une urgence. Appelez immédiatement {NUMERO_URGENCE}. "
                      "Restez auprès de la personne.")
            if fiche.quartier is None:
                self.etat = "attente_quartier"
                return [alerte, "Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)"]
            self.etat = "termine"
            return [alerte, message_orientation(fiche)]
        if fiche.priorite in ("rouge", "inconnue"):
            fiche.priorite = "orange"

        # Règle : on termine seulement si la fiche est complète.
        manquants = infos_manquantes(fiche, self.danger_verifie)
        if fiche.quartier and trouver_zone(fiche.quartier) is None and not self.quartier_redemande:
            manquants.append("le quartier (non reconnu)")
        if not manquants:
            self.etat = "termine"
            messages = []
            if self.doute_danger:
                fiche.priorite = "orange"
                messages.append("Dans le doute, faites-vous examiner aujourd'hui. "
                                f"Si l'état s'aggrave, appelez {NUMERO_URGENCE}.")
            messages += ["Merci, votre fiche est complète.", message_orientation(fiche)]
            return messages

        # Quartier donné mais inconnu (souvent une erreur de transcription) : on redemande UNE fois.
        if fiche.quartier and trouver_zone(fiche.quartier) is None and not self.quartier_redemande:
            self.quartier_redemande = True
            fiche.quartier = None
            message = ("Je n'ai pas bien reconnu votre quartier. Pouvez-vous redire le nom du quartier, "
                       "ou d'un lieu connu juste à côté ?")
        elif manquants == ["les signes de danger"]:
            message = QUESTION_DANGER
            self.question_danger_posee = True
        else:
            # Les petits modèles ajoutent parfois " :" à la fin : on nettoie.
            message = resultat.message_au_patient.strip().rstrip(":").strip()
        resultat.fiche = fiche
        resultat.message_au_patient = message
        self.historique.append({"role": "assistant", "content": resultat.model_dump_json()})
        self.historique.append({"role": "system", "content": "Il manque encore : " + ", ".join(manquants)
                                + ". Pose UNE question pour l'une de ces informations."})
        return [message]
