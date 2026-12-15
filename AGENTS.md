# Consignes pour les agents (Codex, Claude Code)

Ce fichier est lu automatiquement par l'agent au début de chaque session.
Complétez-le avec vos propres règles.

## Règles
- Ne fais jamais de `git push` : nous relisons et poussons à la main, depuis un
  terminal hors du conteneur.
- N'ouvre pas et n'affiche pas le contenu de `.env` : il contient nos clés
  d'API. Le code peut l'utiliser, sans jamais afficher les clés.

## Environnement
- Python et ses paquets viennent de `flake.nix`. Pas de `pip install` : pour
  ajouter un paquet, propose une modification de `flake.nix`.
- Les données (`data/`, `*.csv`) ne sont pas dans git. Voir `scripts/README.md`
  pour les télécharger.
