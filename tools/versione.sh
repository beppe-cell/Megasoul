#!/bin/bash
# versione.sh 1.3.0 : aggiorna la versione in index.html, cosi' i telefoni scaricano i file nuovi invece di quelli in memoria.
cd "$(dirname "$0")/.." && [ -n "$1" ] && sed -i -E "s/\?v=[A-Za-z0-9.]+/?v=$1/g; s/window\.VER = '[^']*'/window.VER = '$1'/" index.html && grep -c "v=$1" index.html
