# Heatwave Lab — Rapport d’avancement du projet

**État au 13 décembre 2026**  
**Objet :** présenter les étapes suivies, les décisions prises et leurs motivations.

## 1. Définir un premier objectif mesurable

Le projet est né de la volonté d’anticiper les vagues de chaleur. Nous avons
d’abord choisi un objectif plus précis : prévoir la température maximale du
lendemain à Nantes. Cela permet de commencer par une question claire avant de
définir une vague de chaleur, qui dépend aussi de la durée de l’épisode, des
températures nocturnes et de seuils locaux. La prévision du maximum quotidien
constitue donc une première étape vers cet objectif plus large.

Nous nous sommes initialement limités à Nantes afin de comprendre ce que les
seules informations météorologiques locales pouvaient apporter. L’ajout des
régions voisines devait ensuite répondre à une question précise, selon notre
principe de progression : augmenter la complexité lorsque sa motivation est claire.

## 2. Constituer un historique météorologique

Nous avons choisi les données historiques accessibles par Open-Meteo, issues de
la réanalyse ERA5. Elles fournissent une base cohérente pour étudier les conditions
météorologiques passées. Elles décrivent la météo sur un maillage géographique et
ne correspondent pas aux mesures d’un thermomètre unique installé à Nantes.

Nous avons collecté des données horaires pour construire nos propres résumés
quotidiens. En plus de la température, nous avons retenu l’humidité, la pression,
les nuages, le rayonnement solaire, le vent, les précipitations et l’humidité du
sol. Ce choix visait à décrire les conditions influençant la température avec des
informations physiquement pertinentes. Conserver les données horaires permettait
également de revoir les résumés quotidiens sans tout télécharger à nouveau.

## 3. Établir une référence et une comparaison équitable

Notre première référence consistait à supposer que la température maximale du
lendemain serait identique à celle du jour. Cette prévision par persistance
permet de vérifier qu’un modèle plus élaboré apporte un gain utile.

Nous avons ensuite commencé par une régression linéaire, simple à interpréter.
L’apprentissage utilise les observations anciennes et l’évaluation porte sur les
plus récentes afin de respecter la chronologie. Nous avons aussi vérifié que
chaque journée était associée au véritable lendemain et que la préparation des
données ne tirait pas parti de la période d’évaluation. Ces décisions visaient
à rendre les comparaisons fiables.

<div style="page-break-after: always;"></div>

## 4. Partir des limites du premier modèle

La première analyse portait sur les erreurs moyennes et sur les courbes de
température. Le modèle suivait globalement leur évolution, mais réagissait
souvent en retard et atténuait les pics et les creux. Son amélioration par rapport
à la persistance restait limitée. Cela suggérait qu’il suivait plus facilement le
niveau général des températures qu’il n’anticipait leurs changements brusques.

Nous avons donc ajouté l’historique récent et les variations d’un jour à l’autre.
L’objectif était de mieux représenter la dynamique : réchauffement,
refroidissement ou changement de conditions. Nous avons également comparé des
modèles plus souples pour examiner si la simplicité du premier modèle expliquait
une partie de ses limites. Certains ont obtenu de meilleurs résultats, ce qui
justifiait de poursuivre cette exploration.

Nous avons ensuite revu la préparation des données et la présentation des
températures pour conserver des prévisions et des erreurs comparables en degrés
Celsius. Le notebook initial a été conservé comme trace de cette première phase.

## 5. Organiser la suite autour de deux questions

Nous avons concentré les expériences suivantes sur deux questions, avec XGBoost
comme modèle commun. Dans chaque comparaison, nous avons cherché à modifier les
informations fournies tout en gardant les mêmes conditions d’évaluation.

**Le calendrier apporte-t-il une aide ?** La première expérience compare la météo
locale seule à la même météo enrichie de la période de l’année et de la saison.
Des conditions proches peuvent avoir des implications différentes en hiver et en
été. La date du lendemain étant déjà connue, cet ajout ne nécessite aucune
information sur la météo future.

**Le voisinage apporte-t-il une aide ?** La seconde expérience ajoute quatre
points situés au nord, au sud, à l’est et à l’ouest de Nantes, à environ 75 à
85 kilomètres. Leur météo, leurs écarts de température avec Nantes et les
conditions de vent et de pression peuvent renseigner sur ce qui approche de la ville.

Sur le jeu de données court, le voisinage améliorait les résultats du modèle
local correspondant, sans dépasser la persistance. Nous avons considéré cela
comme une observation exploratoire. Les résultats issus de périodes ou de jeux
de données différents ne peuvent pas non plus être comparés directement.

<div style="page-break-after: always;"></div>

## 6. Étendre l’historique et adapter la collecte

Nous avons élargi l’historique pour disposer de davantage de changements
météorologiques et de cycles saisonniers. L’objectif était d’évaluer nos idées sur
une base plus large, sans conclure à partir de quelques années seulement.

Le téléchargement de tous les points en une seule exécution posait des problèmes
de quota de l’API. Nous avons donc modifié la collecte pour télécharger un seul
point choisi à chaque lancement, dans un fichier distinct. Les téléchargements
terminés sont conservés : la collecte peut reprendre plus tard sans répéter le
travail déjà effectué. Une étape séparée rassemble ensuite les fichiers.

## 7. Réutiliser Nantes et conserver la période commune

Après la collecte des quatre voisins, nous avons vérifié les données de Nantes
déjà disponibles. L’archive horaire contenait les informations nécessaires, mais
sa convention horaire et ses résumés quotidiens différaient des nouveaux fichiers.

Nous avons choisi de réutiliser cette archive. Nous avons aligné ses heures sur
UTC, recalculé les résumés quotidiens et les informations sur le vent, puis vérifié
l’alignement avec le jeu de données précédent. Les températures originales de
Nantes ont été conservées, sans estimer de correction pour le léger écart lié aux
réglages des collectes anciennes et nouvelles.

Pour la fusion finale, nous avons retenu l’intersection des journées complètes
disponibles. Nantes et ses quatre voisins disposent ainsi d’observations pour les
mêmes dates, sans combler les manques avec des valeurs inventées. Les fichiers
sources ont été préservés.

## 8. Situation actuelle et prochaine étape

Le jeu de données commun rassemble **Nantes et ses quatre voisins**, du
**1er janvier 1941 au 29 novembre 2026**. Chaque point compte **31 379 journées
complètes**, soit **156 895 observations quotidiennes** au total. Nous avons vérifié
la concordance des dates ainsi que l’absence de valeurs manquantes et de doublons.
Le fichier est prêt à être utilisé par les expériences existantes.

La prochaine étape consiste à relancer les comparaisons sur le calendrier et le
voisinage avec cet historique élargi. Leurs résultats enregistrés correspondent
encore à l’ancien historique court et ne doivent pas être attribués à la nouvelle
fusion. Le projet reste une étude exploratoire de la température maximale du
lendemain à partir de données historiques. La définition et l’évaluation des
épisodes de vague de chaleur constituent des étapes ultérieures.
