# Assistant de triage santé pour Lomé (Togo)

**Un patient écrit ou parle en français ; l'assistant recueille les faits, repère les signes de danger et l'oriente vers un centre de santé.**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-serveur-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-gemma3%3A4b-222222)
![Licence](https://img.shields.io/badge/licence-MIT-green)

> [!WARNING]
> Ceci est un prototype. Il ne pose pas de diagnostic, ne prescrit rien et ne remplace pas un soignant.
> Les **règles de tri sont indicatives, à valider par un soignant**. Les centres de santé et leurs numéros sont fictifs.
> Ne l'utilisez pas avec de vrais patients.

*English: a prototype health triage assistant for Lomé. French-speaking patients use WhatsApp, SMS or voice; fixed rules decide the urgency, and a local model only listens. Documentation is in French.*

<p>
  <a href="docs/demo-whatsapp.mp4"><img src="docs/demo-whatsapp.gif" width="300" alt="Démonstration : une note vocale sur WhatsApp, puis les réponses de l'assistant"></a><br>
  <em>Démonstration (aperçu accéléré, sans le son). Cliquez sur l'image pour la <a href="docs/demo-whatsapp.mp4">vidéo avec le son</a> (38 s).</em>
</p>

## Le problème

Un patient sait rarement si sa situation est grave, ni où aller.
Les urgences se remplissent de cas qu'un centre de santé pourrait traiter, pendant que de vraies urgences attendent.
Beaucoup préfèrent envoyer une note vocale sur WhatsApp plutôt que remplir un formulaire ou installer une application.

## En images

<p>
  <img src="docs/whatsapp-vocal-boutons.png" width="300" alt="WhatsApp : une note vocale, puis une question à boutons Oui / Non / Je ne sais pas">
  <img src="docs/whatsapp-urgence-localisation.png" width="300" alt="WhatsApp : alerte d'urgence, hôpital indiqué et localisation reçue">
</p>

**Tableau de bord des soignants** (données fictives)

![Tableau de bord avec trois fiches : rouge, orange et verte](docs/tableau-de-bord.png)

**Fiche urgente**

![Fiche rouge avec besoin de transport](docs/fiche-urgente.png)

**Simulateur SMS**, pour essayer sans aucun compte

![Deux téléphones simulés](docs/simulateur.png)

## Fonctionnalités

- **Canaux :** simulateurs web (SMS et appel vocal), WhatsApp, SMS (Africa's Talking ou téléphone Android), Telegram, appels vocaux.
- **Voix :** transcription locale (faster-whisper) et réponses parlées avec [Piper](https://github.com/OHF-Voice/piper1-gpl).
- **Questions fermées :** boutons sur WhatsApp, réponses 1/2/3 par SMS et par appel.
- **Localisation :** quartiers de Lomé reconnus dans le texte ; sinon, la position partagée désigne le centre adapté le plus proche.
- **Après la fiche :** les messages sont transmis à l'équipe ; un besoin de transport est signalé (aucune ambulance n'est jamais promise).
- **Tableau de bord :** urgences en tête, alerte sonore, lien vers la carte, bouton « Rappeler », suivi des statuts.

## Comment ça marche

```mermaid
flowchart TD
    A["Patient : texte, voix ou localisation"] --> B["Whisper transcrit la voix"]
    B --> C["Le code lit : dangers, quartier, âge, durée"]
    C --> D{"Signe de danger ?"}
    D -- oui --> E["Rouge : alerte immédiate, sans le modèle"]
    D -- non --> F["Le code ne demande que ce qui manque"]
    C -. messages libres .-> M["Modèle local, en arrière-plan :<br/>résumé et second avis"]
    M -. peut seulement aggraver .-> G
    F --> G["Le code fixe la priorité"]
    E --> H["Orientation vers un centre"]
    G --> H
    H --> I["Fiche, rendez-vous si adapté"]
    I --> J["Tableau de bord"]
```

**Le modèle écoute, les règles décident.** Les signes de danger, la priorité, l'orientation, les questions et les alertes viennent du code Python et de phrases fixes. Le modèle résume les symptômes et donne un avis de gravité qui peut augmenter la priorité, jamais la baisser. S'il est lent ou en panne, la conversation continue sans lui.

| Priorité | Signification | Exemples de règles ([priorite.py](app/noyau/priorite.py)) |
|---|---|---|
| Rouge | hôpital maintenant | gêne respiratoire, perte de connaissance, convulsions, saignement abondant, morsure de serpent, intoxication, brûlure grave |
| Orange | voir un soignant aujourd'hui | fièvre, vomissements, diarrhée, grossesse, forte douleur, traumatisme, moins d'un an ou plus de 65 ans, doute |
| Verte | pas urgent | le reste |

## Installation

Prévoyez environ 5 Go de libres et une connexion internet pour la première installation.
Il faut [Python](https://www.python.org/downloads/) 3.12 ou plus, [Git](https://git-scm.com/downloads) et [Ollama](https://ollama.com/download).

### 1. Le code, les bibliothèques, le modèle et la voix

**Windows (PowerShell)** (cochez « Add python.exe to PATH » en installant Python)

```powershell
git clone https://github.com/JDD3021/assist-ai-emergency.git
cd assist-ai-emergency
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
ollama pull gemma3:4b
python outils/installer_voix.py
copy .env.example .env
```

Si PowerShell refuse le script d'activation : `Set-ExecutionPolicy -Scope Process RemoteSigned`, puis recommencez.

**macOS / Linux** (pas encore testé : signalez les problèmes)

```bash
git clone https://github.com/JDD3021/assist-ai-emergency.git
cd assist-ai-emergency
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull gemma3:4b
python outils/installer_voix.py
cp .env.example .env
```

- macOS : installez Ollama depuis le site, ou avec `brew install ollama`.
- Linux : `curl -fsSL https://ollama.com/install.sh | sh` ; sur Debian ou Ubuntu, ajoutez `sudo apt install python3-venv`.

La voix Piper (environ 63 Mo) va dans `voix/`. Sans elle, les réponses restent en texte. `ffmpeg` n'est pas nécessaire.

### 2. Lancement

```bash
python -m uvicorn app.main:app
```

Le premier démarrage télécharge le modèle Whisper.

| Page | Adresse |
|---|---|
| Simulateur SMS | http://127.0.0.1:8000/ |
| Simulateur d'appel (utilise le micro) | http://127.0.0.1:8000/appel |
| Tableau de bord | http://127.0.0.1:8000/tableau |

Essai sans aucun compte : écrivez `je tousse depuis 2 jours, j'ai 30 ans, je suis à Tokoin` dans le simulateur, répondez aux questions, puis regardez la fiche arriver au tableau. Essayez ensuite `au secours, il ne respire plus`.

### 3. ngrok (seulement pour les vrais canaux)

> [!CAUTION]
> Un tunnel met tout le serveur sur internet, **y compris le tableau de bord et les fiches, qui n'ont aucun mot de passe**. Utilisez des données d'essai et coupez le tunnel après.

1. Créez un compte gratuit et installez [ngrok](https://ngrok.com/download).
2. `ngrok config add-authtoken VOTRE_JETON`
3. `ngrok http 8000`
4. Copiez l'adresse `https://...` dans `URL_PUBLIQUE` du fichier `.env`, puis redémarrez le serveur.

### 4. WhatsApp Cloud API (numéro de test de Meta)

1. Sur [developers.facebook.com](https://developers.facebook.com/), créez une application et ajoutez le produit **WhatsApp**.
2. Dans **WhatsApp > API Setup**, copiez le jeton temporaire (valable 24 h) dans `WHATSAPP_TOKEN` et le *Phone number ID* dans `WHATSAPP_PHONE_ID`. Ajoutez votre numéro aux destinataires de test.
3. Inventez un mot, mettez-le dans `WHATSAPP_VERIFY`, redémarrez le serveur.
4. Dans **WhatsApp > Configuration**, indiquez l'adresse `https://VOTRE-ADRESSE/whatsapp`, le même mot comme jeton de vérification, et abonnez-vous au champ **messages**.
5. Écrivez au numéro de test depuis votre téléphone.

### Autres canaux

- **SMS, Africa's Talking (sandbox) :** `AT_USERNAME=sandbox`, `AT_API_KEY`, `AT_SHORTCODE` ; adresse de réception `https://VOTRE-ADRESSE/sms`.
- **Appels vocaux :** numéro vocal Africa's Talking pointé vers `https://VOTRE-ADRESSE/voix`.
- **Telegram :** `TELEGRAM_TOKEN` (donné par @BotFather), puis une fois `python -m app.canaux.telegram_bot`.
- **SMS par un téléphone Android :** application [SMS Gateway for Android](https://sms-gate.app), valeurs `ANDROID_*`, puis `python -m app.canaux.sms_android`.

Toutes les variables sont expliquées dans [.env.example](.env.example). Les secrets vont dans `.env`, que git ignore.

## Tests

```bash
python -m pytest
```

Ni Ollama ni la voix ne sont nécessaires.

Refaire les captures d'écran (données fictives, Ollama lancé) :

```bash
pip install playwright
playwright install chromium
python outils/captures.py
```

## Évaluation

Des cas inventés sont joués comme de vraies conversations avec `gemma3:4b` et un patient simulé. Une « urgence ratée » est un cas rouge non classé rouge.

| Série | Premier essai | Après corrections |
|---|---|---|
| 30 cas de développement : urgences ratées | **3 / 10** | 0 / 10 |
| 30 cas de développement : priorités correctes | 43 % | 93 % |
| Cas jamais vus, série 1 : urgences ratées | **2 / 4** | 0 / 4 |
| Cas jamais vus, série 2 : urgences ratées | **2 / 4** | non remesuré |

Le chiffre honnête pour une situation nouvelle est celui du premier essai : **la moitié des urgences ont été ratées**. Les règles ont été corrigées ensuite (négations, appels à l'aide, grossesse, enfants, respiration, serpent, intoxication, confusion, brûlures), mais l'évaluation n'a pas été relancée après les dernières corrections. Certains résultats attendus ont aussi été révisés en cours de route (deux cas de grossesse sont passés en rouge, à valider).

Détails : [eval/rapport.md](eval/rapport.md) et [eval/rapport_avant.md](eval/rapport_avant.md). Pour relancer (long, écrase `eval/rapport.md`) : `python -m eval.evaluer`.

## Limites

- **Règles indicatives, à valider par un soignant.**
- **Mots-clés :** une formulation inhabituelle peut échapper aux règles ; le modèle est un second filet faible.
- **Données fictives :** centres, coordonnées, numéros et horaires sont inventés.
- **Français seulement :** pas encore d'éwé, de mina ni de kabyè.
- **Cas inventés uniquement :** aucun essai avec de vrais patients.
- **Lenteur :** sur un processeur seul, le modèle met 15 à 25 secondes.
- **Localisation :** distances à vol d'oiseau ; les liens Google Maps courts n'ont pas de coordonnées.
- **Conversations en cours** gardées en mémoire, perdues au redémarrage. Un seul processus serveur.
- **Pas sécurisé pour la production :** ni mot de passe sur le tableau, ni vérification de signature des webhooks, ni protection des enregistrements.
- **Vie privée :** les modèles tournent en local, mais les messages passent par le fournisseur du canal. Les pages web chargent des polices depuis Google Fonts.

## Prochaines étapes

- **Langues locales : éwé, mina et kabyè, via l'API Yodi.** Le script [outils/tester_yodi.py](outils/tester_yodi.py) est prêt pour un premier essai de traduction (mina vers français) ; il nécessite un plan payant. La prise en charge de chaque langue reste à vérifier.
- Validation des règles par des soignants.
- Vrais centres de santé, avec leur accord.
- Connexion au tableau de bord et vérification des webhooks.

## Organisation du code

```
app/
  main.py        serveur FastAPI, logique commune, API du tableau
  noyau/         conversation, extraction, règles, orientation, messages, fiches, SQLite
  canaux/        WhatsApp, Telegram, SMS, voix
  audio/         transcription (Whisper) et synthèse vocale (Piper)
  web/           simulateurs et tableau de bord
donnees/         quartiers et centres fictifs
docs/            captures d'écran
tests/           tests automatiques
eval/            cas d'évaluation et rapports
outils/          voix, captures, essai Yodi, version terminal
site/            page de présentation
```

## Inspiration

Ce projet est inspiré de [**Vitamin Bob**](https://github.com/rzrizaldy/vitamin-bob), présenté au Hack-Nation (volet santé, *Small AI for Development*), publié par [Rizaldy](https://github.com/rzrizaldy) avec Egshiglen, Meet et Yusril.

- **Ce que nous avons repris :** l'idée d'un premier tri sur le téléphone que les gens ont déjà, et le principe **« les règles décident, pas l'IA »**.
- **Ce qui est différent :** Vitamin Bob rappelle le patient après un appel manqué, en hindi et en gujarati, avec Gemma 4. Ici, tout part de WhatsApp (texte et notes vocales), pour Lomé, en français.

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Crédits et licence

[Ollama](https://ollama.com) et Gemma 3, [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Piper](https://github.com/OHF-Voice/piper1-gpl), [FastAPI](https://fastapi.tiangolo.com), [PyAV](https://github.com/PyAV-Org/PyAV), icônes [Lucide](https://lucide.dev) (licence ISC), polices M PLUS Rounded 1c et Nunito (Google Fonts). Les modèles, voix et bibliothèques gardent leurs propres licences.

Code sous licence [MIT](LICENSE).
