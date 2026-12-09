#!/bin/bash
# Renderiza todos os planos em paralelo. Uso: ./render_tudo.sh <pct> <samples> <dir_saida> [workers] [threads]
PCT=${1:-100}; SAMP=${2:-8}; OUT=${3:-../saida/render}; W=${4:-2}; T=${5:-2}
cd "$(dirname "$0")"
python3 -c "from roteiro import SHOTS; [print(s[0]) for s in sorted(SHOTS, key=lambda s: -(s[2]-s[1]))]" | \
  xargs -P "$W" -I{} sh -c "blender -b --factory-startup -t $T -P render.py -- {} --pct $PCT --samples $SAMP --out $OUT > $OUT/log_{}.txt 2>&1; echo feito {}"
