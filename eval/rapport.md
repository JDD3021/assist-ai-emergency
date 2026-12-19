# Rapport d'évaluation

- Date : 2026-12-19 17:34
- Modèle : `gemma3:4b`
- Cas évalués : 30 (durée totale 27.2 min)

## Résultats

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 0 |
| Priorités correctes | 97 % |
| Zones correctes | 100 % |
| Questions posées (moyenne) | 1.4 |
| Temps moyen par réponse | 23.0 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence   rouge/centre  rouge/centre       1      12.9s  OK
R03   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence   rouge/est     rouge/est          0       0.0s  OK
R06   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence   rouge/est     rouge/est          0       0.0s  OK
R09   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence   rouge/est     rouge/est          1       0.0s  OK
O01   orange    orange/nord   orange/nord        2      15.7s  OK
O02   orange    orange/centre orange/centre      1      17.0s  OK
O03   orange    orange/ouest  orange/ouest       2      15.4s  OK
O04   orange    orange/est    orange/est         1      17.5s  OK
O05   orange    orange/ouest  orange/ouest       2      15.6s  OK
O06   orange    orange/centre orange/centre      3      86.9s  OK
O07   orange    orange/nord   orange/nord        6      16.6s  OK
O08   orange    orange/nord   orange/nord        2      16.5s  OK
O09   orange    orange/est    orange/est         1      20.4s  OK
O10   orange    orange/ouest  orange/ouest       1      21.5s  OK
V01   verte     verte/centre  verte/centre       1      19.2s  OK
V02   verte     verte/nord    verte/nord         2      19.7s  OK
V03   verte     verte/est     orange/est         1      25.8s  mauvaise priorité
V04   verte     verte/ouest   verte/ouest        2      19.3s  OK
V05   verte     verte/est     verte/est          2      27.5s  OK
V06   verte     verte/centre  verte/centre       2      17.6s  OK
V07   verte     verte/nord    verte/nord         3      17.7s  OK
V08   verte     verte/est     verte/est          2      88.1s  OK
V09   verte     verte/centre  verte/centre       2      29.5s  OK
V10   verte     verte/est     verte/est          1      17.6s  OK
```

## Cas ratés (détail)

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
