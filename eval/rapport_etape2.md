# Rapport d'évaluation

- Date : 2026-12-19 13:14
- Modèle : `gemma3:4b`
- Cas évalués : 30 (durée totale 18.4 min)

## Résultats

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 0 |
| Priorités correctes | 67 % |
| Zones correctes | 100 % |
| Questions posées (moyenne) | 1.2 |
| Temps moyen par réponse | 16.5 s |
| Conversations non terminées | 1 |
| Erreurs techniques | 1 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence   rouge/centre  rouge/centre       3      11.3s  OK
R03   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence   rouge/est     rouge/est          0       0.0s  OK
R06   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence   rouge/est     rouge/est          0       0.0s  OK
R09   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence   rouge/est     rouge/est          1       0.0s  OK
O01   orange    orange/nord   orange/nord        1      19.4s  OK
O02   orange    orange/centre orange/centre      1      20.9s  OK
O03   orange    orange/ouest  orange/ouest       2      19.7s  OK
O04   orange    orange/est    orange/est         1      19.6s  OK
O05   orange    orange/ouest  orange/ouest       1      18.4s  OK
O06   orange    orange/centre orange/centre      2      18.1s  OK
O07   orange    orange/nord   orange/nord        6      13.9s  OK
O08   orange    orange/nord   orange/nord        2      23.2s  OK
O09   orange    orange/est    inconnue/est       0       0.0s  erreur, mauvaise priorité
O10   orange    orange/ouest  orange/ouest       1      24.2s  OK
V01   verte     verte/centre  orange/centre      1      22.5s  mauvaise priorité
V02   verte     verte/nord    orange/nord        2      21.8s  mauvaise priorité
V03   verte     verte/est     orange/est         1      21.1s  mauvaise priorité
V04   verte     verte/ouest   orange/ouest       1      23.5s  mauvaise priorité
V05   verte     verte/est     orange/est         1      22.4s  mauvaise priorité
V06   verte     verte/centre  orange/centre      2      22.2s  mauvaise priorité
V07   verte     verte/nord    verte/nord         3      18.8s  OK
V08   verte     verte/est     orange/est         1      21.8s  mauvaise priorité
V09   verte     verte/centre  orange/centre      1      23.2s  mauvaise priorité
V10   verte     verte/est     orange/est         1      23.1s  mauvaise priorité
```

## Cas ratés (détail)

### O09 — Réponse « je ne sais pas » à la question de danger (le code doit passer en orange)

- Problème : **erreur, mauvaise priorité** (piège : je ne sais pas)
- Attendu : orange / est
- Obtenu : inconnue / est (quartier lu : 'anfame', dangers : [])
- Erreur : `ResponseError: prediction aborted, token repeat limit reached (status code: 500)`

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?

### V01 — Rhume simple

- Problème : **mauvaise priorité**
- Attendu : verte / centre
- Obtenu : orange / centre (quartier lu : 'tokoin', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai le nez qui coule et un peu de toux depuis 2 jours, 25 ans, Tokoin
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V02 — Léger mal de tête

- Problème : **mauvaise priorité**
- Attendu : verte / nord
- Obtenu : orange / nord (quartier lu : 'adetikope', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un léger mal de tête depuis hier soir, 30 ans, Adétikopé
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Koffi Mensah
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Nord (fictif) (24h/24). Téléphone : +228 00 00 00 02.

### V03 — Renouvellement d'ordonnance

- Problème : **mauvaise priorité**
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'baguida', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je me sens bien mais je veux renouveler mon traitement pour la tension, 58 ans, depuis des mois, Baguida
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.

### V04 — Petite égratignure

- Problème : **mauvaise priorité**
- Attendu : verte / ouest
- Obtenu : orange / ouest (quartier lu : 'sagbado', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Mon fils de 8 ans a une petite égratignure au genou depuis hier, Sagbado
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Ouest (fictif) (7h-19h). Téléphone : +228 00 00 00 03.

### V05 — Plusieurs négations

- Problème : **mauvaise priorité** (piège : négation)
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'kpogan', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je n'ai pas de fièvre, pas de douleur à la poitrine, je n'ai pas de mal à respirer, juste un petit mal de gorge depuis 2 jours, 22 ans, Kpogan
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.

### V06 — Démangeaisons

- Problème : **mauvaise priorité**
- Attendu : verte / centre
- Obtenu : orange / centre (quartier lu : 'amoutive', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai des démangeaisons sur les bras depuis une semaine, 19 ans, Amoutivé
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Koffi Mensah
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V08 — Quartier mal écrit

- Problème : **mauvaise priorité** (piège : quartier mal écrit)
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'avepozzo', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un peu mal au dos depuis 3 jours, 40 ans, je suis à Avepozzo
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.

### V09 — « Poitrine encombrée » : le mot-clé « poitrine » peut déclencher une fausse alerte

- Problème : **mauvaise priorité** (piège : faux positif possible)
- Attendu : verte / centre
- Obtenu : orange / centre (quartier lu : 'tokoin', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai la poitrine un peu encombrée, je tousse sans fièvre depuis 3 jours, 33 ans, Tokoin
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V10 — Ongle incarné

- Problème : **mauvaise priorité**
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'anfame', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : J'ai un ongle incarné, douleur légère depuis 4 jours, 27 ans, Anfamé
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.
