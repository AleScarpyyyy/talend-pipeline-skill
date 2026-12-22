#!/bin/sh
# Verifica la logica di JobValidation su campione e casi limite. Esegui dalla radice del repo.
set -e
mkdir -p out/routines
cp tests/java/JobValidation.java out/routines/
javac -d out out/routines/JobValidation.java tests/java/RefRunner.java
for s in "input_sample expected_valid expected_reject" "input_edge expected_valid_edge expected_reject_edge"; do
  set -- $s
  java -cp out RefRunner examples/$1.csv out/v.csv out/r.csv; tr -d "\r" < out/v.csv > out/v2 && mv out/v2 out/v.csv; tr -d "\r" < out/r.csv > out/r2 && mv out/r2 out/r.csv
  diff -u examples/$2.csv out/v.csv && diff -u examples/$3.csv out/r.csv && echo "$1 OK"
done
