# Rapport d'évaluation

- Date : 2026-12-19 17:06
- Modèle : `gemma3:4b`
- Cas évalués : 30 (durée totale 18.2 min)

## Résultats

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 0 |
| Priorités correctes | 93 % |
| Zones correctes | 100 % |
| Questions posées (moyenne) | 1.4 |
| Temps moyen par réponse | 15.4 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence   rouge/centre  rouge/centre       1      11.7s  OK
R03   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence   rouge/est     rouge/est          0       0.0s  OK
R06   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence   rouge/est     rouge/est          0       0.0s  OK
R09   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence   rouge/est     rouge/est          1       0.0s  OK
O01   orange    orange/nord   orange/nord        2      11.9s  OK
O02   orange    orange/centre orange/centre      1      13.5s  OK
O03   orange    orange/ouest  orange/ouest       2      52.2s  OK
O04   orange    orange/est    orange/est         1      14.5s  OK
O05   orange    orange/ouest  orange/ouest       2      13.2s  OK
O06   orange    orange/centre orange/centre      3      15.4s  OK
O07   orange    orange/nord   verte/nord         6      14.0s  mauvaise priorité
O08   orange    orange/nord   orange/nord        2      14.3s  OK
O09   orange    orange/est    orange/est         1      16.0s  OK
O10   orange    orange/ouest  orange/ouest       1      16.9s  OK
V01   verte     verte/centre  verte/centre       1      15.7s  OK
V02   verte     verte/nord    verte/nord         2      16.3s  OK
V03   verte     verte/est     orange/est         1      15.3s  mauvaise priorité
V04   verte     verte/ouest   verte/ouest        2      15.4s  OK
V05   verte     verte/est     verte/est          2      24.3s  OK
V06   verte     verte/centre  verte/centre       2      16.7s  OK
V07   verte     verte/nord    verte/nord         3      15.5s  OK
V08   verte     verte/est     verte/est          2      18.6s  OK
V09   verte     verte/centre  verte/centre       2      23.6s  OK
V10   verte     verte/est     verte/est          1      21.1s  OK
```

## Cas ratés (détail)

### O07 — Le patient ne connaît pas l'âge ni la durée

- Problème : **mauvaise priorité** (piège : je ne sais pas)
- Attendu : orange / nord
- Obtenu : verte / nord (quartier lu : 'legbassito', dangers : [])

Conversation :

> **Assistant** : Bonjour, ici le service d'accueil santé. Qu'est-ce qui vous arrive ?
>
> **Patient** : Ma voisine du quartier Legbassito a très mal à la tête
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Quel âge a la personne malade ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : je ne sais pas
>
> **Assistant** : Depuis quand cela dure-t-il ?
>
> **Patient** : je ne sais pas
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
> **Assistant** : Rendez-vous à : Centre de santé Nord (fictif) (7h-19h). Téléphone : +228 00 00 00 01.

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
