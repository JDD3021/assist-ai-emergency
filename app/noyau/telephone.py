"""Du contact enregistré sur la fiche ("wa:22890000036") au numéro à appeler ("+22890000036").

Telegram est à part : "tg:123456" est un identifiant de conversation, PAS un numéro de téléphone.
L'appeler ferait sonner chez un inconnu.
"""
import re

INDICATIF = "228"          # Togo


def numero_appel(contact: str | None) -> str | None:
    """Le numéro au format international, ou None s'il n'y en a pas."""
    contact = (contact or "").strip()
    if contact.startswith("tg:"):
        return None
    contact = re.sub(r"^[a-z_-]+:", "", contact)
    if not re.fullmatch(r"\+?[\d\s.-]+", contact):
        return None                              # « terminal », numéro masqué...
    chiffres = re.sub(r"\D", "", contact)
    if chiffres.startswith("00"):
        chiffres = chiffres[2:]
    elif len(chiffres) == 8 and not contact.startswith("+"):
        chiffres = INDICATIF + chiffres          # numéro local (passerelle SMS)
    return "+" + chiffres if len(chiffres) >= 8 else None


def numero_lisible(numero: str | None) -> str | None:
    """'+22890000036' -> '+228 90 00 00 36'. Les autres pays restent tels quels."""
    if numero and re.fullmatch(rf"\+{INDICATIF}\d{{8}}", numero):
        return f"+{INDICATIF} " + " ".join(re.findall(r"\d\d", numero[4:]))
    return numero
