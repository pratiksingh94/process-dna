#!/usr/bin/env bash

set -eu

echo "[*] test_mix.sh $$ starting. PID=$$"
trap 'echo "[*] cleanup: killing children of $$"; pkill -P $$ || true; exit' INT TERM

# temp dir
TMPDIR=$(mktemp -d /tmp/pdna-test.XXXX)
echo "[*] tmpdir: $TMPDIR"

# CPU worker (busy loop)
python3 - <<'PY' &
import time
x = 0
while True:
    x = (x + 1) % 1000000
PY
CPU_PID=$!
echo "[*] cpu worker pid: $CPU_PID"

# IO writer, append small chunks so write_bytes increments
(
  while true; do
    head -c 4096 /dev/urandom >> "$TMPDIR/io.bin"
    sleep 0.7
  done
) &
IO_PID=$!
echo "[*] io writer pid: $IO_PID"

# file churner, create & delete files to show file ops
(
  i=0
  while true; do
    fn="$TMPDIR/file_$i.txt"
    printf "line %s\n" "$i" > "$fn"
    sleep 0.2
    rm -f "$fn"
    i=$(( (i + 1) % 1000 ))
  done
) &
CHURN_PID=$!
echo "[*] churner pid: $CHURN_PID"

# network worker, fetch small page repeatedly
(
  while true; do
    curl -sS --max-time 5 https://example.com > /dev/null 2>&1 || true
    sleep 1
  done
) &
NET_PID=$!
echo "[*] network worker pid: $NET_PID"


# long lived 'yes' to generate heavy write_chars 
yes > /dev/null &
YES_PID=$!
echo "[*] yes pid: $YES_PID"

# keep parent alive
echo "[*] All children spawned. Collector can attach to PID $$ now."
sleep infinity
