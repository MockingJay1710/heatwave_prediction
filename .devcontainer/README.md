# Conteneur de développement (facultatif)

Lancé directement sur votre machine, un agent comme Codex ou Claude Code peut
lire tout ce que votre compte peut lire : clés SSH, mots de passe enregistrés,
autres cours. Dans ce conteneur, il ne voit que le dossier du projet.

L'environnement Python est celui de votre `flake.nix`, inchangé. Vous pouvez
continuer à utiliser `nix develop` sans conteneur.

## Démarrer

Il faut Docker, VS Code avec l'extension **Dev Containers**, et un processeur
x86_64 (comme votre flake).

1. Ouvrir le dossier du projet dans VS Code.
2. `Ctrl+Shift+P` → **Dev Containers: Reopen in Container**. La première
   construction est longue : elle télécharge tout l'environnement Nix.
3. Se connecter à Codex ou à Claude Code depuis son panneau dans VS Code.

Notebooks : choisir le noyau **Python (STASC Nix)**. Dans le terminal, `python`
et `jupyter lab` marchent directement.

Après un changement de `flake.nix` : **Dev Containers: Rebuild Container**.

## Ce que le conteneur ne protège pas

- **Le dossier du projet** : l'agent peut tout y lire, modifier et supprimer, y
  compris un `.env`. Faites des commits et des push réguliers.
- **Ce qui s'exécute ensuite sur votre machine** : relisez les changements
  (`git diff`), surtout dans `flake.nix` et `.envrc`, que direnv exécute hors
  du conteneur.
- **Votre accès GitHub** : ne copiez jamais de clé SSH dans le conteneur, et
  faites vos `git push` à la main, depuis un terminal hors du conteneur, après
  relecture. Attention, VS Code partage quand même avec le conteneur vos
  identifiants git et votre agent SSH, s'il tourne : `ssh-add -l` dans le
  conteneur montre les clés utilisables. L'agent peut lancer des commandes
  ici, mais `AGENTS.md`, à la racine du projet, lui demande de ne jamais faire de
  `git push`. C'est une consigne, pas un blocage.
- **Internet** : il reste accessible, et ce que l'agent lit part chez son
  fournisseur (OpenAI ou Anthropic).
