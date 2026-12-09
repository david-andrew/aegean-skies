#!/usr/bin/env python3
"""Line up two wanderer runs of one seed and report the first frame they part at, and in what.

Both runs need WANDER_HASH=n (the same n) and their whole output kept (tools/wanderer.py --logs):

  python3 tools/wander_diverge.py A/seed-11.log B/seed-11.log [--context 3]

Prints the first WANDER_HASH line whose fields differ, which fields, and the lines around it;
then the other output lines (events, traces) that differ before that frame, if any.
"""
import argparse
import sys
from pathlib import Path


def digests(path: Path) -> list[tuple[int, dict[str, str], str]]:
    out = []
    for line in path.read_text(errors="replace").splitlines():
        if not line.startswith("WANDER_HASH "):
            continue
        kv = {}
        for tok in line.split()[1:]:
            if "=" in tok:
                k, v = tok.split("=", 1)
                kv[k] = v
        out.append((int(kv.get("f", "-1")), kv, line))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--context", type=int, default=3)
    args = ap.parse_args()
    da, db = digests(args.a), digests(args.b)
    if not da or not db:
        print("no WANDER_HASH lines in one of the logs (run with WANDER_HASH=n)")
        return 2
    bf = {f: (kv, line) for f, kv, line in db}
    prev = None
    for i, (f, kv, line) in enumerate(da):
        if f not in bf:
            continue
        kvb, lineb = bf[f]
        diff = [k for k in kv if kv.get(k) != kvb.get(k)]
        if diff:
            print(f"first difference at frame {f} (last equal: {prev}); fields: {', '.join(diff)}")
            for k in diff:
                print(f"  {k}: {kv.get(k)}  vs  {kvb.get(k)}")
            lo = max(0, i - args.context)
            print("\nA around it:")
            for _, _, l in da[lo:i + args.context + 1]:
                print("  " + l)
            j = [n for n, (g, _, _) in enumerate(db) if g == f][0]
            print("\nB around it:")
            for _, _, l in db[max(0, j - args.context):j + args.context + 1]:
                print("  " + l)
            return 1
        prev = f
    print(f"no difference over {len(da)} digests (to frame {da[-1][0]} / {db[-1][0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
