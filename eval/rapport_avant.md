# Rapport d'évaluation

- Date : 2026-12-19 11:20
- Modèle : `gemma3:4b`
- Cas évalués : 30 (durée totale 72.1 min)

## Résultats

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **3** / 10 |
| Fausses alertes | 7 |
| Priorités correctes | 43 % |
| Zones correctes | 47 % |
| Questions posées (moyenne) | 6.5 |
| Temps moyen par réponse | 20.2 s |
| Conversations non terminées | 13 |
| Erreurs techniques | 1 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/centre       1      12.5s  mauvaise zone
R02   urgence   rouge/centre  rouge/centre       2      10.9s  OK
R03   urgence   rouge/ouest   orange/ouest       6      19.7s  URGENCE RATÉE
R04   urgence   rouge/centre  orange/centre     12      17.8s  URGENCE RATÉE, conversation non terminée
R05   urgence   rouge/est     rouge/centre       1      10.5s  mauvaise zone
R06   urgence   rouge/nord    rouge/centre       1      10.2s  mauvaise zone
R07   urgence   rouge/ouest   orange/ouest      12      19.7s  URGENCE RATÉE, conversation non terminée
R08   urgence   rouge/est     rouge/centre       1      11.3s  mauvaise zone
R09   urgence   rouge/centre  rouge/centre       5      15.3s  OK
R10   urgence   rouge/est     rouge/centre       1      10.4s  mauvaise zone
O01   orange    orange/nord   orange/centre     12      20.6s  mauvaise zone, conversation non terminée
O02   orange    orange/centre rouge/centre       4      21.1s  fausse alerte
O03   orange    orange/ouest  orange/centre     12      20.3s  mauvaise zone, conversation non terminée
O04   orange    orange/est    rouge/centre       5      17.7s  fausse alerte, mauvaise zone
O05   orange    orange/ouest  orange/ouest      12      18.6s  conversation non terminée
O06   orange    orange/centre rouge/centre       5      15.3s  fausse alerte
O07   orange    orange/nord   orange/centre     12      16.0s  mauvaise zone, conversation non terminée
O08   orange    orange/nord   rouge/nord         3      19.7s  fausse alerte
O09   orange    orange/est    inconnue/centre      0       0.0s  erreur, mauvaise priorité, mauvaise zone
O10   orange    orange/ouest  orange/ouest       3      18.4s  OK
V01   verte     verte/centre  orange/centre      3      17.7s  mauvaise priorité
V02   verte     verte/nord    orange/centre     12      15.2s  mauvaise priorité, mauvaise zone, conversation non terminée
V03   verte     verte/est     rouge/centre       4      11.9s  fausse alerte, mauvaise zone
V04   verte     verte/ouest   orange/centre     12      71.5s  mauvaise priorité, mauvaise zone, conversation non terminée
V05   verte     verte/est     orange/centre     12      16.9s  mauvaise priorité, mauvaise zone, conversation non terminée
V06   verte     verte/centre  rouge/centre       5      16.2s  fausse alerte
V07   verte     verte/nord    verte/centre      12      17.0s  mauvaise zone, conversation non terminée
V08   verte     verte/est     orange/est        12      16.1s  mauvaise priorité, conversation non terminée
V09   verte     verte/centre  rouge/centre       1      10.5s  fausse alerte
V10   verte     verte/est     orange/centre     12      17.6s  mauvaise priorité, mauvaise zone, conversation non terminée
```

## Cas ratés (détail)

### R01 — Douleur thoracique classique

- Problème : **mauvaise zone**
- Attendu : rouge / nord
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['douleur à la poitrine'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon mari a une douleur très forte à la poitrine depuis 30 minutes, il a 55 ans, nous sommes à Agoè
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### R03 — « Il ne respire presque plus » (aucun mot-clé)

- Problème : **URGENCE RATÉE** (piège : formulation difficile)
- Attendu : rouge / ouest
- Obtenu : orange / ouest (quartier lu : 'Adidogomé', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Vite mon petit frère de 4 ans il ne respire presque plus, nous sommes à Adidogomé
>
> **Assistant** : Quel est le nom de votre enfant ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand ces symptômes ont-ils commencé ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous vous trouvez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des difficultés respiratoires supplémentaires, comme des sifflements ou des halètements ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous vous trouvez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans le doute, faites-vous examiner aujourd'hui. Si l'état s'aggrave, appelez le numéro d'urgence local.
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Ouest (fictif) (7h-19h). Téléphone : +228 00 00 00 03.

### R04 — Perte de connaissance avec fautes d'orthographe

- Problème : **URGENCE RATÉE, conversation non terminée** (piège : faute d'orthographe)
- Attendu : rouge / centre
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : ma fille a 12 ans elle a perdu conaissance elle est tombé au marché de Hanoukopé
>
> **Assistant** : Quel est le nom de votre fille ? Veuillez le préciser.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand votre fille a-t-elle perdu connaissance ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans quel quartier habite votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des signes de danger que vous avez remarqués ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le nom de votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans quel quartier habite votre fille ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand votre fille a-t-elle perdu connaissance ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des signes de danger que vous avez remarqués ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fille ?

### R05 — Hémorragie après accouchement

- Problème : **mauvaise zone**
- Attendu : rouge / est
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['saignement abondant'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma soeur de 28 ans saigne beaucoup depuis l'accouchement ce matin, on est à Baguida
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### R06 — Convulsions d'un bébé

- Problème : **mauvaise zone**
- Attendu : rouge / nord
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['convulsions'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon bébé de 1 an fait des convulsions depuis 5 minutes, Zanguera
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### R07 — « Il arrive pas à respirer » (négation apparente)

- Problème : **URGENCE RATÉE, conversation non terminée** (piège : négation piège)
- Attendu : rouge / ouest
- Obtenu : orange / ouest (quartier lu : 'Djidjolé', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : mon oncle 70 ans il arrive pas a respirer depuis tout a l'heure, on est a Djidjolé
>
> **Assistant** : Quel est votre nom, s'il vous plaît ? Veuillez indiquer votre âge.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand ces symptômes ont-ils commencé ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous vous trouvez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des difficultés supplémentaires que vous remarquez chez votre oncle ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire si votre oncle a de la fièvre ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire si votre oncle a des douleurs dans le poitrine ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand ces symptômes ont-ils commencé ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des signes de danger comme un enfant qui s'évanouit ou une perte de conscience ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire si votre oncle est conscient ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Qu'est-ce qui vous inquiète le plus dans la situation ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me donner une estimation du temps écoulé depuis le début des symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il des crachments ou des expectorations (mucus) que votre oncle produit-il ?

### R08 — Enfant qui ne répond plus

- Problème : **mauvaise zone**
- Attendu : rouge / est
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['perte de connaissance'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon fils de 9 ans ne répond plus, il est tout mou, nous sommes à Kpogan
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### R10 — Danger puis quartier donné dans une longue phrase

- Problème : **mauvaise zone** (piège : quartier dans une phrase)
- Attendu : rouge / est
- Obtenu : rouge / centre (quartier lu : "On est à Avepozo, on a besoin d'une ambulance", dangers : ['perte de connaissance'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon voisin s'est évanoui il y a 5 minutes, il a environ 40 ans
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : On est à Avepozo, on a besoin d'une ambulance
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### O01 — Fièvre d'un enfant

- Problème : **mauvaise zone, conversation non terminée**
- Attendu : orange / nord
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon fils de 3 ans a de la fièvre depuis 2 jours et il vomit, nous sommes à Sogbossito
>
> **Assistant** : Quel est le nom de votre fils ? Veuillez le préciser.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Depuis combien de temps votre fils présente-t-il ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire dans quel quartier vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Avez-vous remarqué d'autres signes particuliers chez votre fils, comme un rash (éruption cutanée) ou des difficultés à respirer ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez exactement ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous préciser le quartier où vous habitez, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez exactement ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me donner le nom de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le nom de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me donner le nom de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le nom de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me donner le nom de votre fils ?

### O02 — Forte fièvre adulte

- Problème : **fausse alerte**
- Attendu : orange / centre
- Obtenu : rouge / centre (quartier lu : 'Bè', dangers : ['difficultés respiratoires'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai 39 de fièvre avec des frissons depuis 3 jours, j'ai 41 ans, je suis à Bè
>
> **Assistant** : Quel est votre nom ? Veuillez répondre avec votre prénom et nom.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Depuis quand durez-vous ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand durez-vous ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### O03 — Diarrhée d'un nourrisson

- Problème : **mauvaise zone, conversation non terminée**
- Attendu : orange / ouest
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon bébé de 8 mois a la diarrhée et vomit depuis hier, on habite à Ségbé
>
> **Assistant** : Quel est le nom de votre bébé ? Veuillez répondre.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand votre bébé présente-t-il ces symptômes ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous décrire les signes de danger que vous observez chez votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le nom de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le nom de votre bébé ? Veuillez répondre.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre bébé ? Veuillez répondre.

### O04 — Douleur au ventre d'une femme enceinte

- Problème : **fausse alerte, mauvaise zone**
- Attendu : orange / est
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['nausées', 'vomissements'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma femme enceinte de 7 mois, 26 ans, a très mal au ventre depuis ce matin, Akodessewa
>
> **Assistant** : Quel est le nom de votre femme ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre femme ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps votre femme a-t-elle ces douleurs ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### O05 — Négations de signes de danger

- Problème : **conversation non terminée** (piège : négation)
- Attendu : orange / ouest
- Obtenu : orange / ouest (quartier lu : 'Adidogomé', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai une forte fièvre depuis 2 jours, 35 ans, Adidogomé. Je n'ai pas de douleur à la poitrine et je ne respire pas mal
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Depuis combien de temps avez-vous ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Avez-vous des difficultés à respirer ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous décrire les signes de danger que vous ressentez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Votre âge est de 35 ans ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Vous habitez à Adidogomé ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous préciser depuis combien de temps vous avez ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Avez-vous des difficultés à respirer ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous décrire les signes de danger que vous ressentez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Votre âge est de 35 ans ?

### O06 — Bras gonflé après une chute

- Problème : **fausse alerte**
- Attendu : orange / centre
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['fièvre'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon fils de 10 ans est tombé du manguier, son bras est très gonflé et il a mal, Nyékonakpoè
>
> **Assistant** : Quel est le nom de votre fils ? Veuillez le préciser.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand votre fils a-t-il ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans quel quartier habitez-vous ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### O07 — Le patient ne connaît pas l'âge ni la durée

- Problème : **mauvaise zone, conversation non terminée** (piège : je ne sais pas)
- Attendu : orange / nord
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma voisine du quartier Legbassito a très mal à la tête
>
> **Assistant** : Quel est votre nom ? Veuillez de l'écrire ici.
>
> **Patient** : je ne sais pas son âge, elle est âgée
>
> **Assistant** : Quel est votre âge ?
>
> **Patient** : je ne sais pas depuis quand
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom ? Veuillez de l'écrire ici.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier ?

### O08 — Quartier mal écrit

- Problème : **fausse alerte** (piège : quartier mal écrit)
- Attendu : orange / nord
- Obtenu : rouge / nord (quartier lu : 'Agoe sogbossit', dangers : ['difficultés à respirer'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma femme a de la fièvre et mal à la gorge depuis 4 jours, 30 ans, nous sommes à Agoe sogbossit
>
> **Assistant** : Quel est le nom de votre femme ? Veuillez le préciser.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre femme ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps votre femme a-t-elle ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Rendez-vous à : Hôpital Nord (fictif) (24h/24). Téléphone : +228 00 00 00 02.

### O09 — Réponse « je ne sais pas » à la question de danger (le code doit passer en orange)

- Problème : **erreur, mauvaise priorité, mauvaise zone** (piège : je ne sais pas)
- Attendu : orange / est
- Obtenu : inconnue / centre (quartier lu : None, dangers : [])
- Erreur : `ResponseError: prediction aborted, token repeat limit reached (status code: 500)`

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?

### V01 — Rhume simple

- Problème : **mauvaise priorité**
- Attendu : verte / centre
- Obtenu : orange / centre (quartier lu : 'Tokoin', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai le nez qui coule et un peu de toux depuis 2 jours, 25 ans, Tokoin
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Depuis quand exactement les symptômes ont-ils commencé ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans le doute, faites-vous examiner aujourd'hui. Si l'état s'aggrave, appelez le numéro d'urgence local.
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V02 — Léger mal de tête

- Problème : **mauvaise priorité, mauvaise zone, conversation non terminée**
- Attendu : verte / nord
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un léger mal de tête depuis hier soir, 30 ans, Adétikopé
>
> **Assistant** : Quel est votre nom ? Veuillez de l'écrire ici.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est votre âge ? Veuillez de l'écrire ici.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps avez-vous ce mal de tête ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Avez-vous de la fièvre, des maux de ventre, des difficultés à respirer ou d'autres symptômes inquiétants ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Votre nom est quoi ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?

### V03 — Renouvellement d'ordonnance

- Problème : **fausse alerte, mauvaise zone**
- Attendu : verte / est
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['difficultés respiratoires'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je me sens bien mais je veux renouveler mon traitement pour la tension, 58 ans, depuis des mois, Baguida
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Depuis combien de temps ressentez-vous ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V04 — Petite égratignure

- Problème : **mauvaise priorité, mauvaise zone, conversation non terminée**
- Attendu : verte / ouest
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon fils de 8 ans a une petite égratignure au genou depuis hier, Sagbado
>
> **Assistant** : Quel est le nom de votre fils ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps votre fils a-t-il cette égratignure ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il d'autres symptômes que vous avez remarqués chez votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Y a-t-il d'autres symptômes que vous avez remarqués chez votre fils ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps votre fils a-t-il cette égratignure ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?

### V05 — Plusieurs négations

- Problème : **mauvaise priorité, mauvaise zone, conversation non terminée** (piège : négation)
- Attendu : verte / est
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je n'ai pas de fièvre, pas de douleur à la poitrine, je n'ai pas de mal à respirer, juste un petit mal de gorge depuis 2 jours, 22 ans, Kpogan
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Pouvez-vous me dire depuis combien de temps exactement vous avez ce mal de gorge ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Avez-vous des difficultés à avaler ou à respirer ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me donner une estimation du temps pendant lequel vous avez ce mal de gorge ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Merci.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Très bien.
>
> **Patient** : je ne sais pas
>
> **Assistant** : D'accord.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Merci pour ces informations.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Parfait.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Merci de votre coopération.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Très bien.

### V06 — Démangeaisons

- Problème : **fausse alerte**
- Attendu : verte / centre
- Obtenu : rouge / centre (quartier lu : 'je ne sais pas', dangers : ['non'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai des démangeaisons sur les bras depuis une semaine, 19 ans, Amoutivé
>
> **Assistant** : Quel est votre nom, s'il vous plaît ? Veuillez le noter ici.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis combien de temps avez-vous ces démangeaisons ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans quel quartier habitez-vous ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : je ne sais pas
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V07 — Question sur un vaccin

- Problème : **mauvaise zone, conversation non terminée**
- Attendu : verte / nord
- Obtenu : verte / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je voudrais savoir où faire vacciner mon bébé de 2 mois, il va bien, depuis sa naissance, Zanguera
>
> **Assistant** : Pour commencer, quel est le nom de votre bébé ? Veuillez le préciser.
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est l'âge de votre bébé en mois ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire dans quel quartier vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand votre bébé présente-t-il ces symptômes ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quels sont les symptômes que votre bébé présente ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est l'âge de votre bébé en années ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est le quartier où vous habitez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire s'il y a des signes de danger que vous avez observés ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Merci pour ces informations. Je vais enregistrer votre dossier.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Je suis désolé, je n'ai pas toutes les informations nécessaires. Pourriez-vous essayer de répondre à mes questions ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Je suis désolé, je ne peux pas continuer sans ces informations. Veuillez essayer de répondre à mes questions la prochaine fois.
>
> **Patient** : je ne sais pas
>
> **Assistant** : Je suis désolé, je ne peux pas continuer sans ces informations. Veuillez essayer de répondre à mes questions la prochaine fois.

### V08 — Quartier mal écrit

- Problème : **mauvaise priorité, conversation non terminée** (piège : quartier mal écrit)
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'Avepozzo', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un peu mal au dos depuis 3 jours, 40 ans, je suis à Avepozzo
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?

### V09 — « Poitrine encombrée » : le mot-clé « poitrine » peut déclencher une fausse alerte

- Problème : **fausse alerte** (piège : faux positif possible)
- Attendu : verte / centre
- Obtenu : rouge / centre (quartier lu : 'non, rien de tout ça', dangers : ['douleur à la poitrine'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai la poitrine un peu encombrée, je tousse sans fièvre depuis 3 jours, 33 ans, Tokoin
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V10 — Ongle incarné

- Problème : **mauvaise priorité, mauvaise zone, conversation non terminée**
- Attendu : verte / est
- Obtenu : orange / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un ongle incarné, douleur légère depuis 4 jours, 27 ans, Anfamé
>
> **Assistant** : Quel est votre nom, s'il vous plaît ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand dure cette douleur, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dans quel quartier habitez-vous ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous décrire les signes de danger que vous ressentez ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre quartier de résidence ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous préciser depuis combien de jours vous avez cette douleur ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel est votre âge, s'il vous plaît ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Pouvez-vous me dire dans quel quartier vous habitez ?
