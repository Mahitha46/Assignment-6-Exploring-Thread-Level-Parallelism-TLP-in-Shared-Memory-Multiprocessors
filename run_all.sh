#!/usr/bin/env bash
set -u  # (no -e so one failure doesn't abort the sweep)
set -o pipefail

# Adjust if your gem5 is somewhere else:
GEM5="${GEM5:-$HOME/gem5/build/X86/gem5.opt}"
CONF=run_daxpy_minor.py
BIN=./daxpy_mt

N=1000000
A=2.0
THREADS=(1 2 4 8)
OPLATS=(1 2 3 4 5 6)   # issueLat = 7 - opLat

echo "Using GEM5=$GEM5"
if [[ ! -x "$GEM5" ]]; then
  echo "Error: gem5 binary not found at $GEM5"
  exit 2
fi

for opl in "${OPLATS[@]}"; do
  isl=$((7 - opl))
  for t in "${THREADS[@]}"; do
    OUTDIR="m5out_op${opl}_is${isl}_T${t}"
    echo ">>> ${OUTDIR}"
    mkdir -p "${OUTDIR}"
    "$GEM5" --outdir="${OUTDIR}" "${CONF}" \
      --binary "${BIN}" --size "${N}" --threads "${t}" --a "${A}" \
      --opLat "${opl}" --issueLat "${isl}" \
      > "${OUTDIR}/console.log" 2>&1 || {
         echo "Run failed: ${OUTDIR} (continuing)"; continue;
      }
    # quick completeness flag
    [[ -f "${OUTDIR}/stats.txt" ]] || echo "WARNING: no stats.txt in ${OUTDIR}"
  done
done

echo "All runs attempted."
