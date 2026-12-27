# -*- mode: sh; sh-indentation: 4; indent-tabs-mode: nil; sh-basic-offset: 4; -*-

# Copyright (c) 2023-2026 Yishen Miao

# According to the Zsh Plugin Standard:
# https://zdharma-continuum.github.io/Zsh-100-Commits-Club/Zsh-Plugin-Standard.html

# Standard hash for plugins, to not pollute the namespace
typeset -gA Plugins

# Add the completion directory to fpath
fpath+="${0:A:h}/src"

# Ensure the completion function is available
autoload -Uz _tlmgr

# Cache tlmgr output, and configure how tlmgr completions are displayed. These
# styles apply to tlmgr only; set them again after loading to override them.
zstyle ':completion:*:tlmgr:*' use-cache on
zstyle ':completion:*:tlmgr:*' menu select
zstyle ':completion:*:tlmgr:*' list-colors ''
zstyle ':completion:*:tlmgr:*' group-name ''
zstyle ':completion:*:tlmgr:*' verbose yes
zstyle ':completion:*:tlmgr:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*' 'l:|=* r:|=*'

# Use alternate vim marks [[[ and ]]] as the original ones can
# confuse nested substitutions, e.g.: ${${${VAR}}}

# vim:ft=zsh:tw=80:sw=4:sts=4:et:foldmarker=[[[,]]]
