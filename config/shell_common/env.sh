#!/usr/bin/env bash

# The local rc files set this. The default is for a machine that still links to the repo's files.
DOTFILES_DIR="${DOTFILES_DIR:-$HOME/workspace/dotfiles}"

# Do shell_work first to not allow any overrides
workScriptDir="$DOTFILES_DIR/config/shell_work"
if [ -d "$workScriptDir" ]; then
  # Not a pipe: in bash, a piped loop runs in a subshell and its exports are lost.
  while read -r e; do
    [ -e "$e" ] || continue
    echo "====> Sourcing work export $e"
    # intentionally non-constant
    # shellcheck disable=SC1090
    source "$e"
  done < <(find "$workScriptDir" -name '*.sh')
fi

# exports.sh sets MACHINE, so it comes before the platform aliases.
source "$DOTFILES_DIR/config/shell_common/exports.sh"

if [ "$MACHINE" = "Darwin" ]; then
  source "$DOTFILES_DIR/config/shell_common/darwin.aliases.sh"
else
  source "$DOTFILES_DIR/config/shell_common/linux.aliases.sh"
fi

source "$DOTFILES_DIR/config/shell_common/aliases.sh"
source "$DOTFILES_DIR/config/shell_common/functions.bash"

# NVM
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"  # This loads nvm

# For Tilix
if [ "$TILIX_ID" ] || [ "$VTE_VERSION" ]; then
    source /etc/profile.d/vte.sh
fi

# Mac only path_helper
if [[ -x /usr/libexec/path_helper ]]; then
  eval "$(/usr/libexec/path_helper -s)"
fi

# Linux HomeBrew helper
if [[ -x /home/linuxbrew/.linuxbrew/bin/brew ]]; then
  eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
fi

# Start the gpg-agent. GPG is optional, and gpgconf fails before GPG has a home folder.
if command -v gpgconf 1>/dev/null 2>&1 && [ -d "${GNUPGHOME:-$HOME/.gnupg}" ]; then
  gpgconf --launch gpg-agent
fi

# Python
if command -v pyenv 1>/dev/null 2>&1; then
  eval "$(pyenv init - zsh)"
fi
