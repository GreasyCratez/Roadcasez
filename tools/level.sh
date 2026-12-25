#!/bin/sh
# Renders every program in six shares side by side and stores a Volume for each. sh tools/level.sh
cd "$(dirname "$0")/.." || exit 1
python tools/build_probe.py 2>&1 | grep -E "error|warning"
for k in 0 1 2 3 4 5; do ./build/probe bank@$k/6 > build/b_$k.txt 2>&1 & done; wait
grep -h FAIL build/b_?.txt
cat build/levels_?.txt > build/levels.txt
python tools/bank.py --level
