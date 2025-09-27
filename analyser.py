import sys
import time
import json

from delta_engine import delta_engine

def analyse_snapshots(input_file, output_file, verbose=True):
    prev_snapshot = None
    line_no = 0
    written = 0
    t0 = time.time()

    with open(input_file, "r") as inf, open(output_file, "w") as outf:
        for raw in inf:
            line_no += 1
            raw = raw.strip()

            if not raw:
                continue
            
            try:
                curr_snapshot = json.loads(raw)
            except json.JSONDecodeError as e:
                if verbose:
                    print(f"[!] skipping bad JSON at line {line_no}: {e}", file=sys.stderr)
                continue

            if prev_snapshot is None:
                prev_snapshot = curr_snapshot
                continue

            try:
                augmented, curr_map = delta_engine(prev_snapshot, curr_snapshot)
            except Exception as e:
                print(f"[!] delta engine failed while analysing at line {line_no}: {e}", file=sys.stderr)
                prev_snapshot = curr_snapshot
                continue

            outf.write(json.dumps(augmented) + '\n')
            outf.flush()
            written += 1

            prev_snapshot = curr_snapshot

    if verbose:
        dt = time.time() - t0
        print(f"[+] done analysing, processed {line_no} lines, wrote {written} lines in {dt:.2f} seconds")
