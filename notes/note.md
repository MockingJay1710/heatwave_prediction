# Prévision de la température de demain à Nantes

## Objectif du projet

À terme, nous voulons prévoir les canicules. Mais avant d'en arriver là, il fallait régler une question plus simple : est-ce qu'un modèle sait déjà prévoir la température de demain ? Notre raisonnement est le suivant : une canicule, c'est plusieurs jours de très fortes chaleurs d'affilée. Si un modèle n'arrive pas à prévoir correctement la température maximale du lendemain, il n'a aucune chance de voir arriver une canicule.

Nous nous sommes donc fixé un premier objectif : prédire la température maximale du jour suivant (Tmax J+1) à Nantes, à partir de ce qu'on sait du jour J.

## Données et façon d'évaluer

Nous avons récupéré les données via une API météo : environ 1 000 jours, de janvier 2024 à octobre 2026, avec une ligne par jour pour Nantes.

Pour chaque jour, la cible est la Tmax du lendemain. Nous avons associé chaque jour à la date du lendemain plutôt qu'à « la ligne suivante » du tableau. Comme ça, si un jour manque dans les données, le modèle n'apprend pas sur un mauvais couple.

Les données sont découpées dans l'ordre du temps : les 80 % premiers jours servent à l'entraînement, les 20 % derniers (environ 200 jours, de mars à septembre 2026) au test. Nous n'avons pas mélangé les jours au hasard. Sinon, le modèle aurait appris sur des jours postérieurs à ceux qu'il doit prévoir, ce qui fausse les résultats.

Pour mesurer l'erreur, nous utilisons la MAE : l'écart moyen, en °C, entre la prévision et la vraie température.

Dans toutes les expériences avec XGBoost, nous avons gardé exactement les mêmes réglages. Seuls les attributs changent d'une étape à l'autre. Ainsi, si le score bouge, c'est bien à cause des attributs ajoutés.

---

## Étape 0 : la baseline

Avant d'entraîner quoi que ce soit, il nous fallait un point de comparaison. Nous avons pris la règle la plus simple possible : **demain, il fera la même température qu'aujourd'hui**. C'est ce qu'on appelle la persistance.

| Modèle | MAE (°C) |
|---|---|
| Baseline (persistance) | 2,18 |

Cette règle se trompe en moyenne de 2,18 °C. C'est mieux qu'on ne pourrait le croire, parce que la température change rarement beaucoup d'un jour à l'autre. C'est ce score qu'un modèle doit battre pour être utile.

---

## Étape 1 : les variables météo du jour

### Ce que nous avons fait et pourquoi

Le point de départ le plus naturel : donner au modèle tout ce qu'on sait sur la journée d'aujourd'hui, et voir s'il en déduit la température de demain. Nous avons testé quatre modèles : une régression linéaire, Random Forest, HistGradientBoosting et XGBoost.

### Attributs utilisés (12)

- les températures du jour : maximale, minimale, moyenne
- l'humidité de l'air et le point de rosée
- la pression
- la couverture nuageuse
- le vent : vitesse moyenne et vitesse maximale
- la pluie
- l'humidité du sol
- l'ensoleillement

### Résultats

| Modèle | MAE (°C) | Écart avec la baseline |
|---|---|---|
| Baseline | 2,18 | |
| XGBoost, météo du jour | 2,55 | +0,37 |

XGBoost fait moins bien que la baseline : il se trompe en moyenne de 0,37 °C de plus qu'une simple copie de la température du jour.

### Ce que montrent les graphiques

![Régression linéaire, juillet 2026](figures/fig1_regression_juillet_2026.png)

*Figure 1 : température réelle (bleu) et prédite par la régression linéaire (orange), en juillet 2026.*

La figure 1 montre bien le problème. Pendant la vague de chaleur du 6 au 12 juillet, la vraie température monte entre 37 et 39 °C, alors que le modèle reste vers 34 à 36 °C. Il sous-estime systématiquement les journées les plus chaudes. On voit aussi que la courbe orange suit la bleue avec un jour de retard : le 26 juillet, la température chute à 24 °C, et le modèle ne « voit » cette chute que le 27. En pratique, le modèle fait presque la même chose que la baseline, en moins précis.

### Pourquoi ce n'est pas bon

D'abord, la baseline est difficile à battre, pour la raison qu'on a vue plus haut. Ensuite, 800 jours d'entraînement, c'est peu pour un modèle comme XGBoost. Enfin, le modèle a tendance à prédire des valeurs « moyennes » : il suit la tendance générale mais rate les hausses brusques. Or ce sont justement elles qui annoncent une canicule.

### Vers l'étape suivante

En traçant les données au fil du temps, nous avons remarqué que l'allure se répète chaque année : la température monte au printemps, culmine en été et redescend en automne. Nous nous sommes demandé si le modèle savait seulement à quel moment de l'année il se trouvait.

---

## Étape 2 : ajout de la date et de la saison

### Ce que nous avons fait et pourquoi

Si la température suit un cycle annuel, alors connaître la date devrait aider le modèle à savoir à quelle température s'attendre. Nous avons donc ajouté des informations sur la date du jour à prédire. Cette date est connue à l'avance, donc le modèle ne triche pas en l'utilisant.

### Attributs utilisés (12 + 6 = 18)

- les 12 attributs de l'étape 1
- le jour de l'année, transformé en sinus et cosinus (2 attributs). Avec un simple numéro de 1 à 365, le 31 décembre semblerait très loin du 1er janvier, alors qu'ils sont voisins. Placer les jours sur un cercle règle ce problème.
- la saison : hiver, printemps, été ou automne, en 4 colonnes valant 0 ou 1 (4 attributs)

### Résultats

| Modèle | MAE (°C) | Écart avec l'étape 1 | Écart avec la baseline |
|---|---|---|---|
| Baseline | 2,18 | | |
| Étape 1 : météo du jour | 2,55 | | +0,37 |
| Étape 2 : + date et saison | 2,54 | −0,01 | +0,36 |

Le gain est quasi nul : un centième de degré.

### Ce que montrent les graphiques

![XGBoost météo seule et avec calendrier](figures/fig2_xgboost_meteo_vs_calendrier.png)

*Figure 2 : sur la période de test, la vraie Tmax (noir), la baseline (bleu clair), XGBoost avec la météo seule (orange) et avec la date et la saison (vert).*

Sur la figure 2, les courbes orange et verte sont presque superposées : ajouter la date n'a pratiquement rien changé aux prévisions. Le graphique confirme aussi ce qu'on avait vu à l'étape 1. Fin juin, la vraie température monte à 42 °C, et les deux modèles plafonnent autour de 35 °C. Mi-août, même chose : 39 °C en réalité, environ 34 °C prédits. Les modèles ratent précisément les pics de chaleur, c'est-à-dire ce qui nous intéresse le plus pour les canicules.

### Pourquoi ce n'est pas bon

L'information était déjà là. La température du jour dit déjà dans quelle saison on se trouve : s'il fait 30 °C, on est en été. Le modèle n'apprend donc presque rien de nouveau avec la date. De plus, avec moins de trois ans de données, chaque saison n'apparaît que deux ou trois fois dans l'entraînement. C'est trop peu pour que le modèle comprenne le cycle annuel.

### Vers l'étape suivante

La date ne suffit pas. Ce qui fait changer la température à Nantes d'un jour à l'autre, c'est souvent l'air qui arrive d'ailleurs. Nous avons donc regardé ce qui se passe autour de Nantes.

---

## Étape 3 : ajout des voisins

### Ce que nous avons fait et pourquoi

Si l'air est plus chaud au sud aujourd'hui et que le vent souffle du sud, il y a de bonnes chances que Nantes soit plus chaude demain. Nous avons donc récupéré les mêmes données pour quatre points autour de Nantes (nord, sud, est, ouest). Nous espérions que le modèle anticipe mieux les changements de température.

Les données des voisins sont celles du jour J. Nous avons vérifié qu'aucune information du lendemain ne s'y glisse, sinon le résultat serait faussement bon.

### Attributs utilisés (18 + 24 = 42)

- les 18 attributs de l'étape 2
- pour chaque voisin : la température, la pression, le vent (2 composantes) et l'écart de température avec Nantes (5 × 4 = 20 attributs)
- le vent à Nantes, en 2 composantes (2 attributs)
- l'écart de pression entre l'est et l'ouest, et entre le nord et le sud (2 attributs)

### Résultats

| Modèle | MAE (°C) | Écart avec l'étape 2 | Écart avec la baseline |
|---|---|---|---|
| Baseline | 2,18 | | |
| Étape 1 : météo du jour | 2,55 | | +0,37 |
| Étape 2 : + date et saison | 2,54 | | +0,36 |
| Étape 3 : + voisins | 2,44 | −0,10 | +0,26 |

C'est la meilleure amélioration jusqu'ici, un dixième de degré, mais le modèle reste en dessous de la baseline. Ce résultat reste à confirmer en relançant le notebook du début à la fin.

### Ce que montrent les graphiques

![XGBoost avec les voisins](figures/fig3_xgboost_voisins.png)

*Figure 3 : la vraie Tmax (noir), la baseline (bleu clair), XGBoost avec date et saison (orange) et avec les quatre voisins (vert).*

La courbe verte colle un peu mieux à la réalité en juillet et en août. Mais elle continue de rater le pic de fin juin (42 °C réels contre environ 35 °C prédits) et celui de mi-août.

![MAE par étape](figures/fig4_mae_par_etape.png)

*Figure 4 : erreur de XGBoost à chaque étape. La ligne pointillée est la baseline : tant qu'une barre la dépasse, le modèle fait moins bien qu'elle.*

La figure 4 résume les trois premières étapes. Chaque ajout fait un peu baisser l'erreur, mais aucune barre ne descend sous la ligne de la baseline.

### Pourquoi ce n'est pas assez bon

Nous avons fait passer le modèle de 18 à 42 attributs, alors qu'il n'a toujours que 800 jours pour apprendre. Avec autant d'attributs pour si peu d'exemples, il risque d'apprendre par cœur les jours d'entraînement au lieu de trouver des règles générales (surapprentissage).

Surtout, le modèle ne voit toujours qu'une seule journée à la fois. Il a une « photo » d'aujourd'hui, mais il ne sait pas si la température monte depuis trois jours ou si la pression baisse depuis une semaine. C'est pour ça que ses prévisions suivent la réalité avec un jour de retard.

### Vers l'étape suivante

Les trois étapes mènent au même constat : le modèle n'apprend pas les motifs qui se répètent. Il lui manque deux choses : l'évolution sur les jours précédents, et plus d'années d'exemples.

---

## Étape 4 : ajout d'historique (en cours)

### Ce que nous voulons faire et pourquoi

Une canicule ne tombe pas du ciel en une journée : elle s'installe sur plusieurs jours. Pour la voir venir, le modèle doit pouvoir regarder en arrière et repérer une tendance. Il lui faut aussi plus d'années de données, pour voir chaque été plusieurs fois.

### Attributs prévus

- les valeurs des jours précédents (de J-1 à J-7) pour la température, la pression et l'humidité
- des moyennes sur les 3, 7 et 14 derniers jours
- plus d'années de données (ce n'est pas un nouvel attribut, mais plus de lignes)

### Premier essai

Nous avons commencé avec la régression linéaire, en ajoutant la Tmax d'hier et d'avant-hier, ainsi que la variation sur un jour de la température, de la pression et de l'humidité. L'erreur baisse un peu : de 1,98 °C à 1,93 °C. Ces chiffres ne sont pas comparables à ceux de XGBoost, car ce notebook utilise un autre découpage des données.

![Importance des attributs](figures/fig5_importance_attributs.png)

*Figure 5 : pour chaque attribut, la hausse de l'erreur quand on le retire et qu'on réentraîne le modèle.*

Pour voir quels attributs comptent vraiment, nous les avons retirés un par un en mesurant à chaque fois l'effet sur l'erreur (figure 5). Les deux attributs les plus utiles sont la température moyenne du jour et **la variation de pression depuis la veille**. Cette dernière est justement un attribut « historique » : un indice que regarder les jours précédents est la bonne piste.

Le graphique montre aussi que retirer la Tmax d'hier ne change rien. Elle fait doublon avec la Tmax du jour et sa variation, qui contiennent déjà cette information. Les attributs dont la barre part vers la gauche font même légèrement mieux quand on les enlève : ils ajoutent plus de bruit que d'information.

### Résultats

| Modèle | MAE (°C) | Écart avec l'étape 3 | Écart avec la baseline |
|---|---|---|---|
| Baseline | 2,18 | | |
| Étape 3 : + voisins | 2,44 | | +0,26 |
| Étape 4 : + historique | à venir | à venir | à venir |

---

## Bilan

| Étape | Ajout | Nombre d'attributs | MAE (°C) | Meilleur que la baseline ? |
|---|---|---|---|---|
| 0 | Baseline | 1 | 2,18 | |
| 1 | Météo du jour | 12 | 2,55 | Non |
| 2 | + date et saison | 18 | 2,54 | Non |
| 3 | + voisins | 42 | 2,44 | Non |
| 4 | + historique | à venir | à venir | |

Chaque étape fait un peu progresser le modèle, mais aucune ne lui permet encore de battre la baseline. Les graphiques montrent le même défaut à chaque fois : le modèle réagit avec un jour de retard et sous-estime les pics de chaleur. Pour notre objectif final, c'est le plus gênant, puisque ces pics sont justement les canicules. Selon nous, le principal manque est l'historique : le modèle ne connaît pas les jours précédents et dispose de trop peu d'années pour apprendre le cycle des saisons.

## Limites

- La période de test est courte (environ 200 jours) et couvre surtout le printemps et l'été 2026.
- Moins de trois ans de données au total.
- Les dates de test ont déjà été regardées pendant nos essais : les résultats restent exploratoires.
- Le notebook de régression linéaire utilise un découpage différent (60/40). Sa baseline est aussi mal calculée : elle compare une température standardisée à une température en °C. Elle est à corriger.

## Prochaines étapes

1. Finir l'étape 4 : jours précédents, moyennes glissantes et plus d'années de données.
2. Évaluer tous les modèles sur la même période de test pour pouvoir les comparer.
3. Une fois la baseline battue, passer à la détection des canicules.