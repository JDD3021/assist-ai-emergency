"""La fiche patient : c'est le "formulaire" que l'IA doit remplir.

On la décrit avec Pydantic. Pourquoi ? Parce que Pydantic sait produire
un "schéma JSON" que l'on donne au modèle : le modèle est alors obligé de
répondre avec exactement ces champs (c'est la "sortie structurée").
"""
from typing import Literal, Optional
from pydantic import BaseModel, Field


class FicheUrgence(BaseModel):
    nom: Optional[str] = Field(None, description="Prénom ou nom du patient")
    age: Optional[int] = Field(None, description="Âge en années")
    symptomes: list[str] = Field(default_factory=list, description="Symptômes décrits")
    debut_symptomes: Optional[str] = Field(None, description="Depuis quand (ex: 'depuis 2 jours')")
    signes_de_danger: list[str] = Field(
        default_factory=list,
        description="Signes graves: douleur thoracique, difficulté à respirer, "
        "perte de connaissance, saignement abondant, convulsions...",
    )
    quartier: Optional[str] = Field(None, description="Quartier ou ville où se trouve le patient")
    # Triage simplifié en 3 couleurs, comme aux urgences.
    priorite: Literal["inconnue", "rouge", "orange", "verte"] = Field(
        "inconnue",
        description="rouge = danger vital immédiat, orange = à voir aujourd'hui, verte = peut attendre",
    )
    # Avis du modèle (filet de sécurité), pour le tableau de bord. Remplis par le code.
    gravite_modele: Optional[str] = None
    raison_modele: Optional[str] = None
    # Position, notes et transport : remplis par le code.
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    lieu: Optional[str] = None
    lien_carte: Optional[str] = None
    notes: list[str] = Field(default_factory=list)
    besoin_transport: bool = False


# Champs que le modèle ne voit pas et ne remplit pas.
CHAMPS_DU_CODE = ("gravite_modele", "raison_modele", "latitude", "longitude", "lieu", "lien_carte",
                  "notes", "besoin_transport")


class ReponseAgent(BaseModel):
    """Ce que le modèle renvoie à CHAQUE tour de conversation."""
    message_au_patient: str = Field(description="La phrase à dire au patient (une seule question à la fois)")
    fiche: FicheUrgence
    termine: bool = Field(description="True quand la fiche est assez complète pour orienter le patient")
    gravite_estimee: Optional[Literal["rouge", "orange", "verte"]] = None
    raison: Optional[str] = None
