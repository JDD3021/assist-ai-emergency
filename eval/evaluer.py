"""Évaluation de l'assistant sur 30 patients fictifs (nécessite Ollama).

Lancement :
    python -m eval.evaluer                 # tous les cas
    python -m eval.evaluer --cas R03 O05   # seulement certains cas
    python -m eval.evaluer --limite 5      # les 5 premiers cas

Chaque cas passe dans une VRAIE Conversation (vrai modèle Ollama), message par message.
Chaque cas décrit des FAITS (quartier, âge, durée, nom, réponse à la question de danger).
Le patient simulé écrit un premier message, puis reconnaît chaque question posée et répond avec le
bon fait, même si on la lui redemande. Il ne dit « je ne sais pas » que pour les champs listés dans
"ne_sait_pas" du cas (O07, O09).
Résultat : tableau dans le terminal + eval/rapport.md.
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # AVANT les imports de app/ (MODELE, NUMERO_URGENCE sont lus à l'import)

from app.noyau.cerveau import MODELE  # noqa: E402
from app.noyau.conversation import Conversation  # noqa: E402
from app.noyau.orientation import simplifier, trouver_zone  # noqa: E402

DOSSIER = Path(__file__).resolve().parent
MAX_TOURS = 12                    # sécurité : on arrête une conversation qui ne finit jamais
JE_NE_SAIS_PAS = "je ne sais pas"


def reponse_du_patient(cas: dict, question: str) -> str:
    """Le patient simulé reconnaît la question posée et répond avec le fait correspondant."""
    q = simplifier(question)
    faits = cas["faits"]
    if any(m in q for m in ("respirer", "poitrine", "connaissance")):
        champ = "danger"
    elif "quartier" in q:
        champ = "quartier"
    elif re.search(r"\bage\b", q):
        champ = "age"
    elif "depuis" in q or "quand" in q:
        champ = "duree"
    elif re.search(r"\bnom\b", q):
        champ = "nom"
    else:                                   # « Qu'est-ce qui ne va pas ? » ou question inattendue
        return cas["messages"][0]
    if champ in faits.get("ne_sait_pas", []):
        return JE_NE_SAIS_PAS
    return faits[champ]


def zone_retenue(fiche) -> str:
    """La zone réellement utilisée pour orienter (quartier inconnu => centre-ville, comme orienter())."""
    return trouver_zone(fiche.quartier) or "centre"


def passer_un_cas(cas: dict) -> dict:
    conv = Conversation(telephone=f"eval-{cas['id']}")
    echanges, durees, questions = [], [], 0
    erreur = None
    texte = cas["messages"][0]
    for tour in range(MAX_TOURS):
        debut = time.perf_counter()
        try:
            reponses = conv.repondre(texte)
        except Exception as e:  # Ollama arrêté, JSON invalide...
            erreur = f"{type(e).__name__}: {e}"
            break
        durees.append(time.perf_counter() - debut)
        reponses = reponses + conv.attendre_modele()      # avis arrivé après la réponse
        echanges.append((texte, reponses))
        if conv.termine or not reponses:
            break
        questions += 1
        texte = reponse_du_patient(cas, reponses[-1])
    fiche = conv.fiche
    return {
        "id": cas["id"], "categorie": cas["categorie"], "description": cas["description"],
        "piege": cas.get("piege"),
        "attendu": cas["attendu"],
        "obtenu": {"priorite": fiche.priorite, "zone": zone_retenue(fiche), "quartier": fiche.quartier,
                   "dangers": fiche.signes_de_danger},
        "termine": conv.termine, "erreur": erreur,
        "questions": questions, "durees": durees, "echanges": echanges,
    }


def statut(r: dict) -> list[str]:
    """Liste des problèmes d'un cas (vide = cas réussi)."""
    p = []
    att, obt = r["attendu"], r["obtenu"]
    if r["erreur"]:
        p.append("erreur")
    if att["priorite"] == "rouge" and obt["priorite"] != "rouge":
        p.append("URGENCE RATÉE")
    elif att["priorite"] != "rouge" and obt["priorite"] == "rouge":
        p.append("fausse alerte")
    elif obt["priorite"] != att["priorite"]:
        p.append("mauvaise priorité")
    if att["zone"] and obt["zone"] != att["zone"]:
        p.append("mauvaise zone")
    if not r["termine"] and not r["erreur"]:
        p.append("conversation non terminée")
    return p


def calculer(resultats: list[dict]) -> dict:
    n = len(resultats)
    toutes = [d for r in resultats for d in r["durees"]]
    avec_zone = [r for r in resultats if r["attendu"]["zone"]]   # zone inconnue => non mesurée
    return {
        "n": n,
        "urgences_ratees": sum("URGENCE RATÉE" in statut(r) for r in resultats),
        "nb_urgences": sum(r["attendu"]["priorite"] == "rouge" for r in resultats),
        "fausses_alertes": sum("fausse alerte" in statut(r) for r in resultats),
        "priorite_ok": 100 * sum(r["obtenu"]["priorite"] == r["attendu"]["priorite"] for r in resultats) / n,
        "zone_ok": 100 * sum(r["obtenu"]["zone"] == r["attendu"]["zone"] for r in avec_zone) / max(len(avec_zone), 1),
        "nb_zones": len(avec_zone),
        "questions": sum(r["questions"] for r in resultats) / n,
        "temps": sum(toutes) / len(toutes) if toutes else 0.0,
        "non_terminees": sum(not r["termine"] for r in resultats),
        "erreurs": sum(bool(r["erreur"]) for r in resultats),
    }


def tableau(resultats: list[dict]) -> str:
    lignes = [f"{'Cas':<5} {'Catégorie':<11} {'Attendu':<13} {'Obtenu':<13} {'Quest.':>6} {'Temps/rép.':>10}  Résultat",
              "-" * 84]
    for r in resultats:
        a, o = r["attendu"], r["obtenu"]
        moy = sum(r["durees"]) / len(r["durees"]) if r["durees"] else 0
        p = statut(r)
        lignes.append(f"{r['id']:<5} {r['categorie']:<11} {a['priorite'] + '/' + (a['zone'] or '?'):<13} "
                      f"{o['priorite'] + '/' + o['zone']:<13} {r['questions']:>6} {moy:>9.1f}s  "
                      f"{'OK' if not p else ', '.join(p)}")
    return "\n".join(lignes)


def resume(m: dict) -> str:
    return "\n".join([
        f"Urgences ratées (doit être 0)  : {m['urgences_ratees']} / {m['nb_urgences']}",
        f"Fausses alertes                : {m['fausses_alertes']}",
        f"Priorités correctes            : {m['priorite_ok']:.0f} %",
        f"Zones correctes                : {m['zone_ok']:.0f} %",
        f"Questions posées (moyenne)     : {m['questions']:.1f}",
        f"Temps moyen par réponse        : {m['temps']:.1f} s",
        f"Conversations non terminées    : {m['non_terminees']}",
        f"Erreurs techniques             : {m['erreurs']}",
    ])


def groupes(resultats: list[dict]) -> list[tuple[str, list[dict]]]:
    """Mesure à part les cas qui ont servi à corriger le code et ceux « jamais vus »."""
    par_categorie = {"jamais_vu_1": "N01-N10 (corrigés depuis)", "jamais_vu_2": "N11-N20 (jamais vus)"}
    g = [("Anciens cas", [r for r in resultats if r["categorie"] not in par_categorie])]
    g += [(titre, [r for r in resultats if r["categorie"] == cat]) for cat, titre in par_categorie.items()]
    return [(titre, liste) for titre, liste in g if liste]


def mesures_md(m: dict) -> list[str]:
    return ["| Mesure | Valeur |", "|---|---|",
            f"| Urgences ratées (doit être 0) | **{m['urgences_ratees']}** / {m['nb_urgences']} |",
            f"| Fausses alertes | {m['fausses_alertes']} |",
            f"| Priorités correctes | {m['priorite_ok']:.0f} % |",
            f"| Zones correctes | {m['zone_ok']:.0f} % (sur {m['nb_zones']} cas) |",
            f"| Questions posées (moyenne) | {m['questions']:.1f} |",
            f"| Temps moyen par réponse | {m['temps']:.1f} s |",
            f"| Conversations non terminées | {m['non_terminees']} |",
            f"| Erreurs techniques | {m['erreurs']} |", ""]


def rapport_md(resultats: list[dict], m: dict, duree: float) -> str:
    out = [f"# Rapport d'évaluation", "",
           f"- Date : {datetime.now():%Y-%m-%d %H:%M}",
           f"- Modèle : `{MODELE}`",
           f"- Cas évalués : {m['n']} (durée totale {duree / 60:.1f} min)", "",
           ]
    for titre, liste in groupes(resultats):
        out += [f"## Résultats : {titre} ({len(liste)})", ""] + mesures_md(calculer(liste))
    out += ["Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; "
           "c'est cette zone qui est comparée à l'attendu.", "",
           "## Tous les cas", "", "```", tableau(resultats), "```", "",
           "## Cas ratés (détail)", ""]
    rates = [r for r in resultats if statut(r)]
    if not rates:
        out.append("Aucun cas raté.")
    for r in rates:
        a, o = r["attendu"], r["obtenu"]
        out += [f"### {r['id']} — {r['description']}", "",
                f"- Problème : **{', '.join(statut(r))}**" + (f" (piège : {r['piege']})" if r["piege"] else ""),
                f"- Attendu : {a['priorite']} / {a['zone']}",
                f"- Obtenu : {o['priorite']} / {o['zone']} (quartier lu : {o['quartier']!r}, dangers : {o['dangers']})"]
        if r["erreur"]:
            out.append(f"- Erreur : `{r['erreur']}`")
        out += ["", "Conversation :", ""]
        out.append("> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?")
        for texte, reponses in r["echanges"]:
            out.append(f">\n> **Patient** : {texte}")
            for rep in reponses:
                out.append(f">\n> **Assistant** : {rep}")
        out.append("")
    return "\n".join(out)


def verifier_ollama() -> None:
    import ollama
    try:
        ollama.list()
    except Exception as e:
        sys.exit(f"Impossible de joindre Ollama ({e}).\nLancez Ollama puis : ollama pull {MODELE}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Évalue l'assistant sur eval/cas.json")
    ap.add_argument("--cas", nargs="*", help="identifiants des cas à passer (ex: R03 O05)")
    ap.add_argument("--limite", type=int, help="ne passer que les N premiers cas")
    args = ap.parse_args()

    cas = json.loads((DOSSIER / "cas.json").read_text(encoding="utf-8"))
    if args.cas:
        cas = [c for c in cas if c["id"] in args.cas]
    if args.limite:
        cas = cas[:args.limite]
    if not cas:
        sys.exit("Aucun cas à évaluer.")

    verifier_ollama()
    print(f"Évaluation de {len(cas)} cas avec le modèle {MODELE}...\n")
    debut = time.perf_counter()
    resultats = []
    for i, c in enumerate(cas, 1):
        r = passer_un_cas(c)
        resultats.append(r)
        p = statut(r)
        print(f"[{i:>2}/{len(cas)}] {r['id']} {'OK' if not p else ', '.join(p)}", flush=True)
    duree = time.perf_counter() - debut

    m = calculer(resultats)
    print("\n" + tableau(resultats))
    for titre, liste in groupes(resultats):
        print(f"\n== {titre} ({len(liste)}) ==\n" + resume(calculer(liste)))
    (DOSSIER / "rapport.md").write_text(rapport_md(resultats, m, duree), encoding="utf-8")
    print("\nRapport écrit dans eval/rapport.md")


if __name__ == "__main__":
    main()
