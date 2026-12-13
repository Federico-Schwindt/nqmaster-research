#!/bin/bash
R=/tmp/claude-0/s/213661026531/scratchpad/review_exp20
export NQ_SCRATCH=/home/user/nqmaster-research/research/tmp/scratch
for m in "$@"; do
  cd $R/$m/research/mine
  ( time python3 exp20_50k.py --selftest --jobs 1 ) > $R/selftest_$m.out 2> $R/selftest_$m.err
  echo "$m exit=$?" >> $R/selftest_status.txt
done
