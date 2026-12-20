# Contribuer

Merci de votre aide. C'est un prototype, et la sécurité du patient passe avant tout.

## Démarrer

Suivez l'installation du [README](README.md), puis lancez `python -m pytest`.

## Règles

- **Le code décide, le modèle propose.** Il peut augmenter la gravité, jamais la baisser.
- **Règles médicales :** marquez-les « à valider par un soignant », citez votre source et testez ce qui doit être détecté comme ce qui ne doit pas l'être.
- **Ne changez pas un résultat attendu de `eval/cas.json`** seulement pour faire passer un cas.
- **Aucune donnée réelle ni aucun secret** dans le code, les tests, les captures ou les tickets. Ne commitez jamais `.env`.
- Les phrases envoyées aux patients sont courtes et simples, dans [messages.py](app/noyau/messages.py).

## Proposer un changement

Des changements petits, avec un test, et le résultat exact de `pytest`. Français ou anglais.

## Aides très utiles

Relecture des règles par des soignants, éwé, mina et kabyè, nouveaux cas d'évaluation, sécurité (connexion, signatures des webhooks).
