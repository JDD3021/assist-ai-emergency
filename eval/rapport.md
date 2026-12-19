# Rapport d'évaluation

- Date : 2026-12-19 21:56
- Modèle : `gemma3:4b`
- Cas évalués : 30 (durée totale 31.8 min)

## Résultats

| Mesure | Valeur |
|---|---|
| Urgences ratées (doit être 0) | **0** / 10 |
| Fausses alertes | 0 |
| Priorités correctes | 100 % |
| Zones correctes | 100 % |
| Questions posées (moyenne) | 1.4 |
| Temps moyen par réponse | 26.9 s |
| Conversations non terminées | 0 |
| Erreurs techniques | 0 |

Note : si le quartier n'est jamais reconnu, l'orientation vise la zone « centre » ; c'est cette zone qui est comparée à l'attendu.

## Tous les cas

```
Cas   Catégorie Attendu       Obtenu        Quest. Temps/rép.  Résultat
----------------------------------------------------------------------------------
R01   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R02   urgence   rouge/centre  rouge/centre       1      14.9s  OK
R03   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R04   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R05   urgence   rouge/est     rouge/est          0       0.0s  OK
R06   urgence   rouge/nord    rouge/nord         0       0.0s  OK
R07   urgence   rouge/ouest   rouge/ouest        0       0.0s  OK
R08   urgence   rouge/est     rouge/est          0       0.0s  OK
R09   urgence   rouge/centre  rouge/centre       0       0.0s  OK
R10   urgence   rouge/est     rouge/est          1       0.0s  OK
O01   orange    orange/nord   orange/nord        2      24.5s  OK
O02   orange    orange/centre orange/centre      1      21.9s  OK
O03   orange    orange/ouest  orange/ouest       2      17.8s  OK
O04   orange    orange/est    orange/est         1      19.4s  OK
O05   orange    orange/ouest  orange/ouest       2      19.3s  OK
O06   orange    orange/centre orange/centre      3      20.8s  OK
O07   orange    orange/nord   orange/nord        6      15.5s  OK
O08   orange    orange/nord   orange/nord        2      18.7s  OK
O09   orange    orange/est    orange/est         1      17.5s  OK
O10   orange    orange/ouest  orange/ouest       1      19.4s  OK
V01   verte     verte/centre  verte/centre       1      17.4s  OK
V02   verte     verte/nord    verte/nord         2      18.4s  OK
V03   orange    orange/est    orange/est         1      20.6s  OK
V04   verte     verte/ouest   verte/ouest        2      18.6s  OK
V05   verte     verte/est     verte/est          2     270.2s  OK
V06   verte     verte/centre  verte/centre       2      16.3s  OK
V07   verte     verte/nord    verte/nord         3      18.2s  OK
V08   verte     verte/est     verte/est          2      20.4s  OK
V09   verte     verte/centre  verte/centre       2      22.2s  OK
V10   verte     verte/est     verte/est          1      22.2s  OK
```

## Cas ratés (détail)

Aucun cas raté.