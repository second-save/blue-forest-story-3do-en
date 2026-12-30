#!/bin/zsh
# s.sh START END : compact slice of the annotated disassembly
awk -v a=$1 -v b=$2 '/^[0-9a-f]+: /{k=substr($1,1,6); p=(k>=a && k<b); if(p){$2=""; $1=substr($1,2,5); gsub(/  +/," "); sub(/ +$/,""); print}; next} p&&/^; ----/{print}' ${3:-${0:h}/../work/launchme.s}
