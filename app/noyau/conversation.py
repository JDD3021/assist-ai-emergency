"""Une conversation avec UN patient, indépendante du canal (terminal, SMS, appel).

Le principe : LE CODE DÉCIDE, le modèle propose.
- Le code cherche lui-même, dans CHAQUE message : les signes de danger (mots-clés), le quartier,
  l'âge et la durée. Une information trouvée n'est plus jamais redemandée.
- Le code choisit la prochaine question (phrases fixes de messages.py) et la priorité
  (rouge / orange / verte : voir priorite.py).
- Le modèle résume les symptômes et repère un nom. Ce qu'il met dans `signes_de_danger`,
  `age`, `quartier`, `priorite`... est IGNORÉ.
- Le patient n'attend JAMAIS le modèle : les règles répondent tout de suite, le modèle travaille
  en arrière-plan.
- Filet de sécurité : son `gravite_estimee` peut AGGRAVER la priorité des règles, jamais la
  baisser. S'il monte à « rouge » après coup, l'alerte est envoyée au patient (`sur_avis`).
  S'il tombe en panne, on garde les règles seules.
"""
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime

from app.noyau.cerveau import (CONSIGNES, SIGNE_DECLARE, IaTropLente, detecter_dangers, nettoyer,
                                tour_de_parole)
from app.noyau.extraction import est_refus, extraire_age, extraire_duree
from app.noyau.fiche import CHAMPS_DU_CODE, FicheUrgence, ReponseAgent
from app.noyau.messages import (ACCUEIL, ALERTE_ROUGE, BOUTONS_REPONSE, DOUTE_DANGER, LOCALISATION_RECUE, FICHE_COMPLETE, QUARTIER_NON_RECONNU,
                                QUESTION_AGE, QUESTION_DANGER, QUESTION_DUREE, QUESTION_NOM, QUESTION_QUARTIER,
                                QUESTION_SYMPTOMES)
from app.noyau.transport import demande_transport, reponses_transport
from app.noyau.priorite import decider_priorite, la_plus_grave, signes_rouges
from app.noyau.nom import extraire_nom
from app.noyau.orientation import (chercher_quartier, message_orientation, orienter, position_utile,
                                   sans_rendez_vous, simplifier)

MAX_TENTATIVES = 2     # après 2 questions sans réponse utilisable sur un champ, on passe au suivant
MOTS_REPONSE_COURTE = 6   # au-delà, la réponse ajoute une description : le modèle la lit
# Un seul appel au modèle à la fois (Ollama les traiterait l'un après l'autre de toute façon).
_file_ia = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ia")
_SALUTATION = re.compile(r"^\W*(bonjour|bonsoir|salut|bjr|bsr|slt)(\W+(svp|docteur))?\W*$")
_OUI = re.compile(r"^\s*(oui|ouais|yes|si)\b")
# « 1 », « 2 », « 3 » (SMS) ou « un », « deux », « trois » (appel), après une question fermée.
_CHIFFRE = re.compile(r"^\W*(?:le |numero )?(1|2|3|un|deux|trois)\W*$")
_RANG = {"1": 0, "un": 0, "2": 1, "deux": 1, "3": 2, "trois": 2}
_PAS_DE_NOM = re.compile(r"^\s*(non|nan|aucun|rien|je prefere pas|pas de nom)\b")


def _secondes(duree: float) -> str:
    return f"{duree:.1f} s".replace(".", ",")


class Conversation:
    def __init__(self, telephone: str = "terminal"):
        self.telephone = telephone
        self.debut = datetime.now().isoformat(timespec="seconds")
        self.historique = [{"role": "system", "content": CONSIGNES},
                           {"role": "assistant", "content": ACCUEIL}]
        self.fiche = FicheUrgence()
        self.etat = "en_cours"            # "en_cours" | "attente_quartier" | "termine"
        self.dangers: set[str] = set()    # signes de danger trouvés PAR LE CODE
        self.champ_demande: str | None = None   # la dernière question posée
        self.tentatives: dict[str, int] = {}    # champ -> nombre de fois où on l'a demandé en vain
        self.danger_verifie = False
        self.doute_danger = False
        self.nom_demande = False
        self.messages_patient: list[str] = []
        self.modele_disponible = True
        self.gravite_modele: str | None = None   # la plus grave vue ; elle ne redescend jamais
        self.verrou = threading.RLock()           # le patient et le modèle modifient la fiche
        self.alerte_envoyee = False
        self.probleme_en_attente: str | None = None   # message reçu après la fin (voir suivi.py)
        self.derniere_question: str | None = None
        self.numero_fiche: int | None = None      # ligne de la base, une fois enregistrée
        self.sur_avis: Callable[[list[str]], None] | None = None   # prévenu après un avis du modèle
        self.messages_tardifs: list[str] = []
        self._taches: list[Future] = []

    @property
    def termine(self) -> bool:
        return self.etat == "termine"

    # --- ce que le code sait déjà ---------------------------------------------------------
    def _connu(self, champ: str) -> bool:
        f = self.fiche
        return {"symptomes": bool(f.symptomes), "age": f.age is not None,
                "duree": f.debut_symptomes is not None, "quartier": f.quartier is not None}[champ]

    def _clos(self, champ: str) -> bool:
        """Connu, ou abandonné après MAX_TENTATIVES questions sans réponse utilisable."""
        return self._connu(champ) or self.tentatives.get(champ, 0) >= MAX_TENTATIVES

    def _extraire(self, texte: str, demande: str | None) -> list[str]:
        """Lit le message du patient avec des règles Python. Renvoie les dangers trouvés."""
        f = self.fiche
        dangers = detecter_dangers(texte)
        if demande == "danger":
            self.danger_verifie = True
            if est_refus(texte):
                self.doute_danger = True
            elif _OUI.match(simplifier(texte)) and not dangers:
                dangers = [SIGNE_DECLARE]          # « oui » sans précision : on prend au sérieux
        nom, sans_nom = extraire_nom(texte)
        if nom and f.nom is None:
            f.nom = nom
        # la réponse à « quel est le nom ? » est un nom : on n'y cherche pas de quartier
        if f.quartier is None and not (demande == "nom" and nom is None):
            trouve = chercher_quartier(sans_nom)
            if trouve:
                f.quartier = trouve[1]
        if f.age is None:
            f.age = extraire_age(texte, demande == "age")
        if f.debut_symptomes is None:
            f.debut_symptomes = extraire_duree(texte, demande == "duree")
        if demande == "nom" and nom is None and not est_refus(texte) and not _PAS_DE_NOM.match(simplifier(texte)):
            f.nom = re.sub(r"^(je m'appelle|c'est|il s'appelle|elle s'appelle)\s+", "", texte.strip(),
                           flags=re.IGNORECASE)[:60]
        return dangers

    def _demander_au_modele(self, texte: str) -> None:
        """Note tout de suite les symptômes (les mots du patient), puis demande l'avis du modèle
        en arrière-plan."""
        if not self.fiche.symptomes and not _SALUTATION.match(simplifier(texte)):
            self.fiche.symptomes = [texte[:200]]
        self._taches.append(_file_ia.submit(self._avis_du_modele, list(self.historique)))

    def attendre_modele(self) -> list[str]:
        """Attend les avis en cours (évaluation et tests) et rend les messages arrivés après coup."""
        while self._taches:
            self._taches.pop(0).result()
        messages, self.messages_tardifs = self.messages_tardifs, []
        return messages

    def _avis_du_modele(self, historique: list[dict]) -> None:
        """Le modèle propose : symptômes, nom et gravité. Il ne décide ni du quartier ni de l'âge.
        S'il échoue (même après un nouvel essai), on garde les règles seules."""
        debut = time.monotonic()
        try:
            reponse = tour_de_parole(historique)
            proposition = nettoyer(reponse.fiche)
        except Exception as erreur:
            self.modele_disponible = False
            duree = time.monotonic() - debut
            if isinstance(erreur, IaTropLente):
                print(f"IA : abandon après {duree:.0f} s (plan B)", flush=True)
            else:
                print(f"IA : erreur {type(erreur).__name__} après {_secondes(duree)} (plan B)", flush=True)
            return
        print(f"IA : {_secondes(time.monotonic() - debut)}", flush=True)
        with self.verrou:
            messages = self._appliquer(reponse, proposition)
        if self.sur_avis:
            try:
                self.sur_avis(messages)
            except Exception as erreur:        # ne jamais perdre une alerte en silence
                print(f"IA : ALERTE ou fiche non transmise ({type(erreur).__name__}: {erreur})", flush=True)

    def _appliquer(self, reponse: ReponseAgent, proposition: FicheUrgence) -> list[str]:
        """Met la fiche à jour. Renvoie les messages à envoyer si la priorité devient rouge."""
        gravite = reponse.gravite_estimee
        if gravite and (self.gravite_modele is None
                        or la_plus_grave(self.gravite_modele, gravite) != self.gravite_modele):
            self.gravite_modele = self.fiche.gravite_modele = gravite
            self.fiche.raison_modele = (reponse.raison or "")[:200] or None
        if proposition.symptomes:
            self.fiche.symptomes = proposition.symptomes
        if proposition.nom and not self.fiche.nom:
            self.fiche.nom = proposition.nom
        f = self.fiche
        f.priorite = self._calculer_priorite()
        if f.priorite != "rouge" or self.alerte_envoyee:
            return []                              # orange ou verte : la fiche suffit
        self.alerte_envoyee = True
        messages = [ALERTE_ROUGE, message_orientation(f)]
        if f.quartier is None and not position_utile(f) and not self.termine:
            self.etat = "attente_quartier"
            messages += self._poser("quartier", QUESTION_QUARTIER)
        else:
            self.etat = "termine"
        self.messages_tardifs += messages
        return messages

    def _calculer_priorite(self) -> str:
        f = self.fiche
        regles = decider_priorite(self.messages_patient, f.age, f.debut_symptomes, self.dangers,
                                  self.doute_danger)
        return la_plus_grave(regles, self.gravite_modele)

    def _alerter(self, texte: str) -> list[str]:
        f = self.fiche
        f.priorite = "rouge"
        self.alerte_envoyee = True
        if not f.symptomes:
            f.symptomes = [texte[:200]]
        if f.quartier is None and not position_utile(f):     # position connue : on oriente tout de suite
            self.etat = "attente_quartier"
            return [ALERTE_ROUGE] + self._poser("quartier", QUESTION_QUARTIER)
        self.etat = "termine"
        return [ALERTE_ROUGE, message_orientation(f)]

    def _poser(self, champ: str, question: str) -> list[str]:
        self.champ_demande = champ
        self.derniere_question = question
        reponse = ReponseAgent(message_au_patient=question, fiche=self.fiche, termine=False)
        contenu = reponse.model_dump_json(exclude={"gravite_estimee": True, "raison": True,
                                                   "fiche": set(CHAMPS_DU_CODE)})
        self.historique.append({"role": "assistant", "content": contenu})
        return [question]

    # --- un tour de conversation ------------------------------------------------------------
    def repondre(self, texte: str) -> list[str]:
        """Reçoit un message du patient, renvoie la liste des messages à lui envoyer."""
        with self.verrou:
            reponses = self._repondre(texte)
            if reponses and demande_transport(texte):
                self.fiche.besoin_transport = True
                # avant le reste : la dernière phrase reste la question (boutons, chiffres)
                reponses = reponses_transport(self.fiche) + reponses
            return reponses

    def noter_position(self, position: dict) -> None:
        """Enregistre la position ; le nom du lieu peut donner le quartier."""
        with self.verrou:
            f = self.fiche
            f.latitude, f.longitude = position["latitude"], position["longitude"]
            f.lieu, f.lien_carte = position["lieu"], position["lien_carte"]
            trouve = chercher_quartier(f.lieu) if f.quartier is None else None
            if trouve:
                f.quartier = trouve[1]
            # on sait où est le patient : inutile de redemander le quartier
            self.tentatives["quartier"] = MAX_TENTATIVES

    def centre_selon_position(self) -> list[str]:
        """Position reçue APRÈS l'orientation : on redit où aller, sauf si un rendez-vous est pris."""
        f = self.fiche
        if not position_utile(f) or f.priorite is None:
            return []
        centre = orienter(f)
        if centre and (f.priorite == "rouge" or sans_rendez_vous(f, centre)):
            return [message_orientation(f)]
        return []

    def apres_position(self) -> list[str]:
        """Réponse à un message qui ne contient QUE la position."""
        with self.verrou:
            if self.termine:
                return [LOCALISATION_RECUE] + self.centre_selon_position()
            if self.etat == "attente_quartier":
                self.etat = "termine"
                return [LOCALISATION_RECUE, message_orientation(self.fiche)]
            if not self.messages_patient:
                return [LOCALISATION_RECUE] + self._poser("symptomes", QUESTION_SYMPTOMES)
            if self.champ_demande == "quartier":
                return [LOCALISATION_RECUE] + self._question_suivante()
            return [LOCALISATION_RECUE] + ([self.derniere_question] if self.derniere_question else [])

    def _repondre(self, texte: str) -> list[str]:
        texte = texte.strip()
        if not texte or self.termine:
            return []
        chiffre = _CHIFFRE.match(simplifier(texte))
        if chiffre and self.champ_demande == "danger":
            texte = BOUTONS_REPONSE[_RANG[chiffre.group(1)]]
        self.historique.append({"role": "user", "content": texte})
        self.messages_patient.append(texte)
        demande, self.champ_demande = self.champ_demande, None
        f = self.fiche

        self.dangers |= set(self._extraire(texte, demande))
        self.dangers |= set(signes_rouges(self.messages_patient, f.age))
        f.signes_de_danger = sorted(self.dangers)

        # Alerte déjà donnée : on attendait seulement le quartier.
        if self.etat == "attente_quartier":
            if f.quartier is None:
                f.notes.append(texte[:300])         # visible au tableau même sans quartier
                self.tentatives["quartier"] = self.tentatives.get("quartier", 0) + 1
                if self.tentatives["quartier"] < MAX_TENTATIVES:
                    print("IA : non appelée (urgence)", flush=True)
                    return self._poser("quartier", QUARTIER_NON_RECONNU)
            self.etat = "termine"
            print("IA : non appelée (urgence)", flush=True)
            return [message_orientation(f)]

        # Urgence : le modèle n'est PAS consulté (on ne fait pas attendre un patient en danger).
        if self.dangers:
            print("IA : non appelée (urgence)", flush=True)
            return self._alerter(texte)

        # Le modèle ne lit que les descriptions libres. Une réponse courte à une question précise
        # (âge, durée, quartier, danger, nom) est entièrement traitée par le code.
        if demande in (None, "symptomes") or len(texte.split()) > MOTS_REPONSE_COURTE:
            self._demander_au_modele(texte)
        else:
            print("IA : non appelée (les règles suffisent)", flush=True)
        f.priorite = self._calculer_priorite()

        # Une question sans réponse utilisable compte comme une tentative.
        if demande in ("symptomes", "age", "duree", "quartier") and not self._connu(demande):
            self.tentatives[demande] = self.tentatives.get(demande, 0) + 1

        return self._question_suivante()

    def _question_suivante(self) -> list[str]:
        f = self.fiche
        # Prochaine question, choisie par le code : symptômes, âge, durée, quartier, danger, nom.
        if not self._clos("symptomes"):
            return self._poser("symptomes", QUESTION_SYMPTOMES)
        if not self._clos("age"):
            return self._poser("age", QUESTION_AGE)
        if not self._clos("duree"):
            return self._poser("duree", QUESTION_DUREE)
        if not self._clos("quartier"):
            deja_demande = self.tentatives.get("quartier", 0) > 0
            return self._poser("quartier", QUARTIER_NON_RECONNU if deja_demande else QUESTION_QUARTIER)
        if not self.danger_verifie:
            return self._poser("danger", QUESTION_DANGER)
        if f.nom is None and not self.nom_demande:
            self.nom_demande = True
            return self._poser("nom", QUESTION_NOM)

        self.etat = "termine"
        messages = []
        f.priorite = self._calculer_priorite()
        if self.doute_danger:
            messages.append(DOUTE_DANGER)
        messages += [FICHE_COMPLETE, message_orientation(f)]
        return messages
