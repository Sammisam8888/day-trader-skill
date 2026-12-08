"""
Replay the recorded tape days through chosen bench models, read-only.

    python3 indstocks/research/bench_days.py fcr,fcr_inv,orb5 [max_days]

The box records every tick of the tape's stocks (STATE_DIR/tape/DAY/*.jsonl).
This runs the real Bench on each recorded day with write=False (no ledger, no
journals, no summary), only the named models, real charges and exits, and
prints per day and per model: net after charges, trades, wins, and each trade.
"""

from __future__ import annotations

import os
import sys
from decimal import Decimal as D

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("TRADER_AGENT", "false")

import common  # noqa: E402
import paper  # noqa: E402


def run(models, max_days: int = 30) -> None:
    keep = {m: fn for m, fn in paper.MODELS.items() if m in models}
    missing = [m for m in models if m not in keep]
    if missing:
        print("unknown models:", ", ".join(missing))
    paper.MODELS.clear()
    paper.MODELS.update(keep)
    paper.agent_on = lambda: False
    days = sorted(d.name for d in (common.STATE_DIR / "tape").iterdir() if d.is_dir() and d.name[:2] == "20")
    days = days[-max_days:]
    tot = {m: [D(0), 0, 0, 0] for m in keep}                     # net, trades, wins, green days
    for day in days:
        b = paper.Bench(day, write=False)
        trades = []
        close = b.close

        def rec(key, px, why, at, _c=close, _b=b, _t=trades):
            t = _b.open.get(key)
            before = _b.realised.get(key[0], D(0))
            _c(key, px, why, at)
            if t is not None:
                _t.append((key[0], t.symbol, t.side, paper.datetime.fromtimestamp(t.opened, paper.sess.IST).strftime("%H:%M"),
                           why, float(_b.realised.get(key[0], D(0)) - before)))
        b.close = rec
        last = paper.replay_day(b, day)
        for key in list(b.open):
            rec(key, last.get(key[1], b.open[key].entry), "end of tape", 0)
        line = []
        for m in keep:
            net = b.realised.get(m, D(0))
            n, w = b.trades.get(m, 0), b.wins.get(m, 0)
            tot[m][0] += net
            tot[m][1] += n
            tot[m][2] += w
            tot[m][3] += 1 if net > 0 else 0
            line.append(f"{m} {net:+.0f} ({n}t {w}w)")
        print(day, " | ".join(line), flush=True)
        for t in trades:
            print(f"    {t[0]:10} {t[1]:11} {t[2]} {t[3]} -> {t[4]:12} {t[5]:+8.0f}")
    print(f"TOTAL over {len(days)} days:")
    for m, (net, n, w, g) in tot.items():
        print(f"  {m:10} net {net:+9.0f}  trades {n:3}  wins {w:3}  green days {g}/{len(days)}"
              f"  avg/trade {(net / n if n else 0):+.0f}")


if __name__ == "__main__":
    ms = [m.strip() for m in (sys.argv[1] if len(sys.argv) > 1 else "fcr,fcr_inv").split(",") if m.strip()]
    run(ms, int(sys.argv[2]) if len(sys.argv) > 2 else 30)
