# Debian + Nix. L'environnement Python vient du flake.nix du projet : il n'y a
# pas de deuxième liste de paquets à tenir à jour ici.
FROM mcr.microsoft.com/devcontainers/base:bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends xz-utils \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -m 0755 /nix && chown vscode:vscode /nix

USER vscode
# L'installeur de Nix a besoin de $USER, que Docker ne définit pas.
ENV USER=vscode

# Nix pour un seul utilisateur, sans démon. Son bac à sable de compilation
# demande des droits que Docker ne donne pas : on le désactive.
ARG NIX_VERSION=2.36.1
RUN curl -fsSL "https://releases.nixos.org/nix/nix-${NIX_VERSION}/install" -o /tmp/install-nix \
    && sh /tmp/install-nix --no-daemon --no-channel-add --no-modify-profile \
    && rm /tmp/install-nix \
    && mkdir -p ~/.config/nix \
    && printf 'experimental-features = nix-command flakes\nsandbox = false\n' > ~/.config/nix/nix.conf

ENV PATH=/home/vscode/pyenv/bin:/home/vscode/.nix-profile/bin:$PATH

# L'environnement du flake est construit dans l'image : Docker le garde en
# cache tant que flake.nix et flake.lock ne changent pas.
#  - ~/pyenv/bin : python et jupyter, utilisables sans `nix develop` (par
#    VS Code et par les agents) ;
#  - ~/.local/share/jupyter : le noyau "Python (STASC Nix)", pour VS Code.
COPY --chown=vscode:vscode flake.nix flake.lock /home/vscode/env/
RUN cd ~/env && nix develop --profile ~/.heatwave-env -c bash -euc '\
    ln -sfn "$(dirname "$(dirname "$(command -v jupyter-lab)")")" ~/pyenv; \
    mkdir -p ~/.local/share/jupyter/kernels; \
    cp -rL --no-preserve=mode "${JUPYTER_PATH%%:*}/kernels/stasc" ~/.local/share/jupyter/kernels/' \
    && python -c 'import pandas, sklearn, xgboost, nbclient; print("ok: environnement du flake")'

# Dossiers des volumes, créés ici pour appartenir à vscode et non à root.
RUN mkdir -p ~/.claude ~/.codex
