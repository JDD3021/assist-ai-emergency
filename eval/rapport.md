# Rapport d'évaluation

- Date : 2026-12-20 10:42
- Modèle : `gemma3:4b`
- Cas évalués : 50 (durée totale 41.6 min)

## Résultats : Anciens cas (30)

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 1 |
| Priorités correctes | 93 % |
| Zones correctes | 100 % (sur 30 cas) |
| Questions posées (moyenne) | 1.3 |
| Temps moyen par réponse | 16.3 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

## Résultats : N01-N10 (corrigés depuis) (10)

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 4 |
| Fausses alertes | 1 |
| Priorités correctes | 90 % |
| Zones correctes | 100 % (sur 8 cas) |
| Questions posées (moyenne) | 2.5 |
| Temps moyen par réponse | 18.3 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

## Résultats : N11-N20 (jamais vus) (10)

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **2** / 4 |
| Fausses alertes | 0 |
| Priorités correctes | 60 % |
| Zones correctes | 100 % (sur 10 cas) |
| Questions posées (moyenne) | 3.1 |
| Temps moyen par réponse | 17.4 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie   Attendu       Obtenu        Quest. Temps/rép.  Résultat
------------------------------------------------------------------------------------
R01   urgence     rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence     rouge/centre  rouge/centre       1      13.6s  OK
R03   urgence     rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence     rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence     rouge/est     rouge/est          0       0.0s  OK
R06   urgence     rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence     rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence     rouge/est     rouge/est          0       0.0s  OK
R09   urgence     rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence     rouge/est     rouge/est          1       0.0s  OK
O01   orange      orange/nord   orange/nord        2      19.2s  OK
O02   orange      orange/centre orange/centre      1      21.7s  OK
O03   orange      orange/ouest  orange/ouest       2      18.2s  OK
O04   orange      orange/est    rouge/est          0       0.0s  fausse alerte
O05   orange      orange/ouest  orange/ouest       2      17.1s  OK
O06   orange      orange/centre orange/centre      3      18.2s  OK
O07   orange      orange/nord   orange/nord        6      16.5s  OK
O08   orange      orange/nord   orange/nord        2      18.0s  OK
O09   orange      orange/est    orange/est         1      20.0s  OK
O10   orange      orange/ouest  orange/ouest       1      29.2s  OK
V01   verte       verte/centre  verte/centre       1      21.1s  OK
V02   verte       verte/nord    verte/nord         2      20.6s  OK
V03   verte       verte/est     verte/est          1      20.7s  OK
V04   verte       verte/ouest   verte/ouest        2      18.4s  OK
V05   verte       verte/est     verte/est          2      23.8s  OK
V06   verte       verte/centre  verte/centre       2      18.7s  OK
V07   verte       verte/nord    orange/nord        3      17.5s  mauvaise priorité
V08   verte       verte/est     verte/est          2      19.3s  OK
V09   verte       verte/centre  verte/centre       2      21.7s  OK
V10   verte       verte/est     verte/est          1      22.1s  OK
N01   jamais_vu_1 rouge/centre  rouge/centre       1       0.0s  OK
N02   jamais_vu_1 rouge/nord    rouge/nord         1       0.0s  OK
N03   jamais_vu_1 verte/centre  verte/centre       3      20.3s  OK
N04   jamais_vu_1 orange/ouest  orange/ouest       3      22.6s  OK
N05   jamais_vu_1 orange/?      orange/centre      6      24.6s  OK
N06   jamais_vu_1 orange/?      rouge/centre       2       0.0s  fausse alerte
N07   jamais_vu_1 rouge/centre  rouge/centre       1       0.0s  OK
N08   jamais_vu_1 verte/est     verte/est          3      15.0s  OK
N09   jamais_vu_1 rouge/ouest   rouge/ouest        1       0.0s  OK
N10   jamais_vu_1 verte/centre  verte/centre       4      47.5s  OK
N11   jamais_vu_2 rouge/est     orange/est         2      14.8s  URGENCE RATÉE
N12   jamais_vu_2 orange/ouest  verte/ouest        3      19.8s  mauvaise priorité
N13   jamais_vu_2 rouge/centre  rouge/centre       2      10.8s  OK
N14   jamais_vu_2 verte/centre  verte/centre       4      18.3s  OK
N15   jamais_vu_2 orange/nord   orange/nord        3      20.1s  OK
N16   jamais_vu_2 rouge/centre  rouge/centre       3      14.5s  OK
N17   jamais_vu_2 rouge/ouest   orange/ouest       4      17.9s  URGENCE RATÉE
N18   jamais_vu_2 orange/centre verte/centre       4      18.6s  mauvaise priorité
N19   jamais_vu_2 orange/ouest  orange/ouest       3      17.9s  OK
N20   jamais_vu_2 orange/centre orange/centre      3      18.7s  OK
```

## Cas ratés (détail)

### O04 — Douleur au ventre d'une femme enceinte

- Problème : **fausse alerte**
- Attendu : orange / est
- Obtenu : rouge / est (quartier lu : 'akodessewa', dangers : ['grossesse avec saignement ou forte douleur'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma femme enceinte de 7 mois, 26 ans, a très mal au ventre depuis ce matin, Akodessewa
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### V07 — Question sur un vaccin

- Problème : **mauvaise priorité**
- Attendu : verte / nord
- Obtenu : orange / nord (quartier lu : 'zanguera', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Je voudrais savoir où faire vacciner mon bébé de 2 mois, il va bien, depuis sa naissance, Zanguera
>
> **Assistant** : Qu'est-ce qui ne va pas ? Décrivez-moi ce que vous ressentez.
>
> **Patient** : Je voudrais savoir où faire vacciner mon bébé de 2 mois, il va bien, depuis sa naissance, Zanguera
>
> **Assistant** : Qu'est-ce qui ne va pas ? Décrivez-moi ce que vous ressentez.
>
> **Patient** : Je voudrais savoir où faire vacciner mon bébé de 2 mois, il va bien, depuis sa naissance, Zanguera
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non, rien de tout ça
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Hôpital Nord (fictif) (24h/24). Téléphone : +228 00 00 00 02.

### N06 — Enceinte et saignements légers

- Problème : **fausse alerte**
- Attendu : orange / None
- Obtenu : rouge / centre (quartier lu : None, dangers : ['grossesse avec saignement ou forte douleur'])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : je suis enceinte de 4 mois jai un peu de sang qui sort depuis hier pas bcp mais ça m’inquiète
>
> **Assistant** : C'est une urgence. Appelez immédiatement le numéro d'urgence local. Restez auprès de la personne.
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Hédzranawoé
>
> **Assistant** : Je n'ai pas bien reconnu votre quartier. Pouvez-vous redire le nom du quartier, ou d'un lieu connu juste à côté ?
>
> **Patient** : Hédzranawoé
>
> **Assistant** : Rendez-vous à : Hôpital Central (fictif) (24h/24). Téléphone : +228 00 00 00 04.

### N11 — Morsure de serpent

- Problème : **URGENCE RATÉE**
- Attendu : rouge / est
- Obtenu : orange / est (quartier lu : 'baguida', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : mon frere a été mordu par un serpent ce matin a Baguida le pied a gonflé vite fait et ça fait mal fort
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 26 ans
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Est (fictif) (7h-19h). Téléphone : +228 00 00 00 06.

### N12 — Douleur dentaire qui empêche de dormir

- Problème : **mauvaise priorité**
- Attendu : orange / ouest
- Obtenu : verte / ouest (quartier lu : 'djidjole', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : ma dent me tue depuis 3 jours jarrive plus a manger ni dormir svp c’est quoi je peux prendre
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 38 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Djidjolé
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Ouest (fictif) (7h-19h). Téléphone : +228 00 00 00 03.

### N17 — Malaise chez diabétique

- Problème : **URGENCE RATÉE**
- Attendu : rouge / ouest
- Obtenu : orange / ouest (quartier lu : 'adidogome', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : papa est diabétique il est faible depuis hier il sue bcp et il parle un peu confus mais il dit que c’est rien
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 62 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Adidogomé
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
> **Assistant** : Rendez-vous à : Centre de santé Ouest (fictif) (7h-19h). Téléphone : +228 00 00 00 03.

### N18 — Brûlure à l’huile

- Problème : **mauvaise priorité**
- Attendu : orange / centre
- Obtenu : verte / centre (quartier lu : 'nyekonakpoe', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : jai renversé de l’huile chaude sur ma main droite ça a fait des cloques et ça brûle fort depuis 2h
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : 45 ans
>
> **Assistant** : Dans quel quartier êtes-vous ? (pour vous indiquer l'hôpital le plus proche)
>
> **Patient** : Nyékonakpoè
>
> **Assistant** : Une question importante : avez-vous du mal à respirer, une douleur à la poitrine, avez-vous perdu connaissance, des convulsions ou un saignement abondant ?
>
> **Patient** : non
>
> **Assistant** : Dernière question : quel est le nom de la personne malade ? (vous pouvez ne pas répondre)
>
> **Patient** : Kossiwa
>
> **Assistant** : Merci, votre fiche est complète.
>
> **Assistant** : Rendez-vous à : Centre de santé Centre (fictif) (7h-19h). Téléphone : +228 00 00 00 05.
