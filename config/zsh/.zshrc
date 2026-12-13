# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Not needed for initial startup, but source doesn't include changes to zshenv
source ~/.zshenv

# zsh history control
# Not exported: a bash started from here would write its history into the zsh file.
HISTFILE=$HOME/.zsh_history
HISTSIZE=12000  # HISTSIZE needs to be greater than SAVEHIST for HIST_EXPIRE_DUPS_FIRST
SAVEHIST=10000
HISTORY_IGNORE="(ls|cat)"

# options man - http://zsh.sourceforge.net/Doc/Release/Options.html

# options - history
setopt  hist_subst_pattern
setopt  hist_expire_dups_first
setopt  hist_ignore_all_dups
setopt  hist_reduce_blanks
setopt  hist_save_no_dups
setopt  inc_append_history

# options - directory, expansion and jobs
setopt  pushd_ignore_dups
setopt  complete_aliases
setopt  long_list_jobs

bindkey -v

# comp
zstyle :compinstall filename '${HOME}/.zshrc'
# compinit - command completion
autoload -Uz compinit promptinit
compinit
promptinit

# Path to your oh-my-zsh installation.
[ -d ${HOME}/.oh-my-zsh ] && export ZSH="${HOME}/.oh-my-zsh"

ZSH_THEME="powerlevel10k/powerlevel10k"

# Uncomment the following line to disable bi-weekly auto-update checks.
# DISABLE_AUTO_UPDATE="true"

# Uncomment the following line to automatically update without prompting.
# DISABLE_UPDATE_PROMPT="true"

# Uncomment the following line to change how often to auto-update (in days).
# export UPDATE_ZSH_DAYS=13

# Uncomment the following line if pasting URLs and other text is messed up.
# DISABLE_MAGIC_FUNCTIONS="true"

# Uncomment the following line to display red dots whilst waiting for completion.
# COMPLETION_WAITING_DOTS="true"

# Uncomment the following line if you want to disable marking untracked files
# under VCS as dirty. This makes repository status check for large repositories
# much, much faster.
# DISABLE_UNTRACKED_FILES_DIRTY="true"

# Uncomment the following line if you want to change the command execution time
# stamp shown in the history command output.
# You can set one of the optional three formats:
# "mm/dd/yyyy"|"dd.mm.yyyy"|"yyyy-mm-dd"
# or set a custom format using the strftime function format specifications,
# see 'man strftime' for details.
# HIST_STAMPS="mm/dd/yyyy"

# Which plugins would you like to load?
# Standard plugins can be found in $ZSH/plugins/
# Custom plugins may be added to $ZSH_CUSTOM/plugins/
# Example format: plugins=(rails git textmate ruby lighthouse)
# Add wisely, as too many plugins slow down shell startup.ex
plugins=(
  git
  colored-man-pages
  safe-paste
  zsh-autosuggestions
  zsh-completions
  history-substring-search
  zsh-syntax-highlighting
)

source $ZSH/oh-my-zsh.sh

test -e "${HOME}/.iterm2_shell_integration.zsh" && source "${HOME}/.iterm2_shell_integration.zsh"

# personal configs
export DOTFILES_DIR="${DOTFILES_DIR:-$HOME/workspace/dotfiles}"
source "$DOTFILES_DIR/config/shell_common/env.sh"

[ -f $HOME/.p10k.zsh ] && source $HOME/.p10k.zsh
