#!/bin/bash
# Run from paired-search with the absolute path to the disposable workspace.
set -eu
WORK="$1"
install_group() {
  dir="$1"
  shift
  npm install --prefix "$WORK/$dir" --cache "$WORK/cache" --save-exact --no-audit --no-fund --ignore-scripts "$@"
}
install_group d1 esbuild@0.25.12 entities@1.1.2 mdurl@1.0.1 uc.micro@1.0.6 linkify-it@1.2.4 string.prototype.repeat@0.2.0
install_group d11 entities@1.1.2 mdurl@1.0.1 uc.micro@1.0.6 linkify-it@1.1.1
install_group d12 entities@1.1.2 mdurl@1.0.1 uc.micro@1.0.6 linkify-it@2.2.0
install_group d2 entities@2.1.0 mdurl@1.0.1 uc.micro@1.0.6 linkify-it@3.0.3 string.prototype.repeat@0.2.0
install_group d20 entities@2.0.3 mdurl@1.0.1 uc.micro@1.0.6 linkify-it@3.0.3 string.prototype.repeat@0.2.0
install_group d3 entities@3.0.1 mdurl@1.0.1 string.prototype.repeat@1.0.0
