"""Le « contrat » commun à tous les moteurs de transcription."""
from dataclasses import dataclass


@dataclass
class Transcription:
    texte: str            # en français : c'est ce que reçoit le cerveau
    texte_original: str   # ce que le moteur a vraiment entendu (peut être en éwé, en mina...)
    langue: str = "fr"    # langue détectée : "fr", "ee" (éwé), "mina"...
