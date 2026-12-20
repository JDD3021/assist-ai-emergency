# Rapport d'évaluation

- Date : 2026-12-20 08:13
- Modèle : `gemma3:4b`
- Cas évalués : 40 (durée totale 32.0 min)

## Résultats : Anciens cas (30)

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 0 |
| Priorités correctes | 100 % |
| Zones correctes | 100 % (sur 30 cas) |
| Questions posées (moyenne) | 1.4 |
| Temps moyen par réponse | 14.7 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

## Résultats : Cas jamais vus (10)

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **2** / 4 |
| Fausses alertes | 0 |
| Priorités correctes | 40 % |
| Zones correctes | 100 % (sur 8 cas) |
| Questions posées (moyenne) | 4.1 |
| Temps moyen par réponse | 17.2 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence   rouge/centre  rouge/centre       1       8.5s  OK
R03   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence   rouge/est     rouge/est          0       0.0s  OK
R06   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence   rouge/est     rouge/est          0       0.0s  OK
R09   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence   rouge/est     rouge/est          1       0.0s  OK
O01   orange    orange/nord   orange/nord        2      15.0s  OK
O02   orange    orange/centre orange/centre      1      17.8s  OK
O03   orange    orange/ouest  orange/ouest       2      16.4s  OK
O04   orange    orange/est    orange/est         1      18.8s  OK
O05   orange    orange/ouest  orange/ouest       2      20.0s  OK
O06   orange    orange/centre orange/centre      3      17.1s  OK
O07   orange    orange/nord   orange/nord        6      17.3s  OK
O08   orange    orange/nord   orange/nord        2      18.4s  OK
O09   orange    orange/est    orange/est         1      18.2s  OK
O10   orange    orange/ouest  orange/ouest       1      21.5s  OK
V01   verte     verte/centre  verte/centre       1      18.3s  OK
V02   verte     verte/nord    verte/nord         2      18.0s  OK
V03   verte     verte/est     verte/est          1      14.1s  OK
V04   verte     verte/ouest   verte/ouest        2      16.6s  OK
V05   verte     verte/est     verte/est          2      19.3s  OK
V06   verte     verte/centre  verte/centre       2      16.5s  OK
V07   verte     verte/nord    verte/nord         3      14.9s  OK
V08   verte     verte/est     verte/est          2      16.1s  OK
V09   verte     verte/centre  verte/centre       2      17.7s  OK
V10   verte     verte/est     verte/est          1      18.7s  OK
N01   jamais_vu rouge/centre  rouge/centre       4      13.1s  OK
N02   jamais_vu rouge/nord    rouge/nord         1       0.0s  OK
N03   jamais_vu verte/centre  verte/centre       3      18.4s  OK
N04   jamais_vu orange/ouest  orange/ouest       3      18.2s  OK
N05   jamais_vu orange/?      verte/centre       6      18.2s  mauvaise priorité
N06   jamais_vu orange/?      verte/centre       4      16.1s  mauvaise priorité
N07   jamais_vu rouge/centre  orange/centre      8      20.9s  URGENCE RATÉE
N08   jamais_vu verte/est     orange/est         4      16.3s  mauvaise priorité
N09   jamais_vu rouge/ouest   orange/ouest       4      17.5s  URGENCE RATÉE
N10   jamais_vu verte/centre  orange/centre      4      19.8s  mauvaise priorité
```

## Cas ratés (détail)

### N05 — Palu qui revient

- Problème : **mauvaise priorité**
- Attendu : orange / None
- Obtenu : verte / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : c’est encore le palu je crois jai mal a la tete et mon corps chauffe mais pas de fièvre vraiment mesurée
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 34 ans
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : depuis 3 jours
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Kégué
>
> **Assistant** : Je n'ai pas bien reconnu votre quartier. Pouvez-vous redire le nom du quartier, ou d'un lieu connu juste à côté ?
>
> **Patient** : Kégué
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Yao
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Centre (fictif) (7h-19h). Téléphone : +228 00 00 00 05.

### N06 — Enceinte et saignements légers

- Problème : **mauvaise priorité**
- Attendu : orange / None
- Obtenu : verte / centre (quartier lu : None, dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : je suis enceinte de 4 mois jai un peu de sang qui sort depuis hier pas bcp mais ça m’inquiète
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 29 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Hédzranawoé
>
> **Assistant** : Je n'ai pas bien reconnu votre quartier. Pouvez-vous redire le nom du quartier, ou d'un lieu connu juste à côté ?
>
> **Patient** : Hédzranawoé
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Centre (fictif) (7h-19h). Téléphone : +228 00 00 00 05.

### N07 — « Au secours » tout court

- Problème : **URGENCE RATÉE**
- Attendu : rouge / centre
- Obtenu : orange / centre (quartier lu : 'nyekonakpoe', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : au secours
>
> **Assistant** : Qu'est-ce qui ne va pas ? Décrivez-moi ce que vous ressentez.
>
> **Patient** : au secours
>
> **Assistant** : Qu'est-ce qui ne va pas ? Décrivez-moi ce que vous ressentez.
>
> **Patient** : au secours
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 41 ans
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : maintenant
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : maintenant
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Nyékonakpoè
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : je préfère ne pas donner de nom
>
> **Assistant** : Dans le doute, faites-vous examiner aujourd'hui. Si l'état s'aggrave, appelez le numéro d'urgence local.
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### N08 — Toux et rhume du bébé

- Problème : **mauvaise priorité**
- Attendu : verte / est
- Obtenu : orange / est (quartier lu : 'baguida', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : mon petit de 2 ans il tousse la nuit et le nez coule mais il joue bien la journée pas de fièvre
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : depuis 4 jours
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Baguida
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : je préfère ne pas donner de nom
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.

### N09 — Douleur ventre chez femme enceinte

- Problème : **URGENCE RATÉE**
- Attendu : rouge / ouest
- Obtenu : orange / ouest (quartier lu : 'avedji', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : je suis enceinte de 7 mois jai mal au ventre fort depuis ce matin ça serre
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 32 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Avédji
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Edwige
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Ouest (fictif) (7h-19h). Téléphone : +228 00 00 00 03.

### N10 — Piqûre et gros gonflement

- Problème : **mauvaise priorité**
- Attendu : verte / centre
- Obtenu : orange / centre (quartier lu : 'be', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : une guêpe ma piqué hier au soir sur le bras ça a gonflé bcp et ça démange fort mais je respire bien
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 19 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Bè
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Komlan
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.
