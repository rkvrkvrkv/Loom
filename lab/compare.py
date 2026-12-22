"""Portable CPU-side state replay. No rendering, OS input, snapshots or Arena score."""
import os
import statistics
import subprocess
import sys

binary = dict(zip(("A", "B"), sys.argv[1:]))
cases = ["voice-playback", "chat-albums-loading", "chatlist-live", "gift-grid-live",
         "chatlist-folders", "chat-emoji-wall"]
if hasattr(os, "sched_getaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
seen = {}
for order in ("ABBA", "BAAB"):
    rows = {name: {"A": [], "B": []} for name in cases}
    for side in order:
        output = subprocess.check_output([binary[side], *cases], text=True)
        for line in output.splitlines():
            if not line or line.split()[0] not in rows:
                continue
            print(side, line, flush=True)
            name, _, updates, evaluations, digest, distinct, times, tails = line.split()
            check = (updates, evaluations, digest)
            if distinct != "1" or seen.setdefault(name, check) != check:
                raise RuntimeError(f"Different text tree, updates or evaluations in {name}")
            rows[name][side].extend(zip(map(int, times.split(",")), map(int, tails.split(","))))
    print(f"\n{order}  Median milliseconds per 240 updates and median p95 milliseconds per update")
    print("Scene | A | B | Median gain | A p95 | B p95")
    print("---|---:|---:|---:|---:|---:")
    for name in cases:
        def median(side, column):
            values = [pair[column] for pair in rows[name][side]]
            if len(values) != 12:
                raise RuntimeError(f"Missing trials in {name} on {side}")
            return statistics.median(values) / 1e6
        a, b = median("A", 0), median("B", 0)
        print(f"{name} | {a:.3f} | {b:.3f} | {1 - b/a:+.2%} | {median('A',1):.4f} | {median('B',1):.4f}")
    print("", flush=True)
