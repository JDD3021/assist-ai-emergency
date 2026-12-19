# Assistant de triage santé — Lomé (Togo)

Assistant d'urgence en français : il discute avec un patient (SMS, Telegram, WhatsApp, appel vocal),
remplit une fiche, détecte les signes de danger, l'oriente vers le centre de santé adapté
et alerte les soignants via un tableau de bord. Le modèle propose, le code décide.

## Arborescence

```
app/
  main.py          application FastAPI (routes, logique commune des messages)
  noyau/           cœur : fiche, cerveau (LLM + dangers), conversation, orientation, stockage (SQLite)
  canaux/          un fichier par canal : sms_africastalking, sms_android, telegram_bot, whatsapp_bot, voix
  audio/           transcription.py (Whisper)
  web/             pages : simulateur.html, appel.html, tableau.html
donnees/           centres.json (centres de santé)
tests/             test_dangers.py, test_orientation.py
outils/            agent_terminal.py (version terminal)
.env.example       modèle de configuration
```

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull gemma3:4b
copy .env.example .env      # puis remplir .env
```

## Lancer

```
python -m uvicorn app.main:app --reload
```

Version terminal : `python -m outils.agent_terminal`

## Tester

```
python -m pytest
```

## Page de présentation

Page statique (sans serveur ni framework) dans `site/` : ouvrez simplement `site/index.html` dans un navigateur
(double-clic), ou lancez `python -m http.server 8080 --directory site` puis allez sur http://localhost:8080.
Les emplacements `[À COMPLÉTER]` (équipe, contact, chiffres d'évaluation) et les badges `À VÉRIFIER` (chiffres
à relire à la source) sont à remplir dans `site/index.html`.

## Pages

| URL | Rôle |
|---|---|
| http://127.0.0.1:8000/ | simulateur de SMS |
| http://127.0.0.1:8000/appel | simulateur d'appel (micro) |
| http://127.0.0.1:8000/tableau | tableau de bord des soignants |

Les données locales (`fiches.db`, `enregistrements/`) sont créées à la racine et ignorées par git.
