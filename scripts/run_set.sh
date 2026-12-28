#!/bin/bash
# run_set.sh <video_dir> <set> <takes> <out.mp4>   all generation stages for one set of lines, one model at a time; finished work is skipped
set -e; cd "$(dirname "$0")/.."; export PYTHONIOENCODING=utf-8; P=./.venv/Scripts/python; O=./.venv-omni/Scripts/python
f() { grep -v -i -E "warn|it/s|sampling_rate|attention" || true; }
$P scripts/dub.py refs $1 2>&1 | f; $P scripts/dub.py bank $1 2>&1 | f
$O -u scripts/omni_gen.py $1/bank/omni.json 2>&1 | grep -E "^generated|Error" || true
$P -u scripts/vc44.py $1/bank/vc.json 2>&1 | grep -E "^converted|Error" || true
$P -u scripts/score.py $1/bank/items.json 2>&1 | grep -E " cer |^scored|Error" || true
$P scripts/dub.py bankpick $1 2>&1 | f; $P scripts/dub.py lines $1 $2 $3 2>&1 | f
$O -u scripts/omni_gen.py $1/$2/omni.json 2>&1 | grep -E "^generated|Error" || true
$P -u scripts/score.py $1/$2/items.json 2>&1 | grep -E "^scored|Error" || true
$P scripts/fit_mix.py pick $1 $2 2>&1 | f; $P scripts/fit_mix.py mix $1 $2 $4 2>&1 | f; $P scripts/check_final.py $4 $1 $2 2>&1 | f
