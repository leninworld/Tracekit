"""Serve the real viewer page and /api/fleet (tracekit.view.server, tracekit.fleet.Page) over demo runs, for screenshots.

usage: demo_fleet.py ROOT PORT MODE [--prices FILE]
  ROOT: the Tracekit checkout to import (the branch, or untouched main for "before")
  MODE: full (40 days, ~460 runs, three agents) | empty (no runs at all) | old (runs only 9-12 days ago)

The run summaries come from fleet.summarize over hand-built v2-shaped records (tests/factories.v2rec), because a real
signer stamps every record with the time it signs it, so a month of history can't be made in one sitting. Everything
after that (fleet.build, the HTTP API, the page) is the real code of ROOT.
"""
import os
import random
import sys
import threading
import time

root, port, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
prices_file = sys.argv[sys.argv.index("--prices") + 1] if "--prices" in sys.argv else None
sys.path[:0] = [root, os.path.join(root, "tests")]
from factories import iso, v2rec  # noqa: E402
from tracekit import fleet, view  # noqa: E402
from tracekit.usage import Prices  # noqa: E402

DAY = 86400
NOW = time.time()
AGENTS = {"claude-code": ("claude-opus-5", 6, 1.0), "codex": ("gpt-5.1-codex", 4, 0.7), "researcher": ("local-llama-3", 2, 0.5)}


def rules(d):
    return [{"id": i, "reason": "demo rule " + i, "section": "deny" if i.startswith("D") else "ask"}
            for i in d.get("rule_ids") or []]


def run(rid, agent, at, rnd, model, scale):
    recs, t = [], at

    def add(typ, data):
        nonlocal t
        t += rnd.uniform(1, 20)
        recs.append(v2rec(len(recs), typ, data, rid, ts=iso(t)))
    add("run.registered", {"agent": {"name": agent}})
    for i in range(rnd.randint(3, 12)):
        tid = f"{rid}-c{i}"
        decision = rnd.choices(["allow", "ask", "deny"], [90, 6, 4])[0]
        rule = ["A-PAY"] if decision == "ask" else ["D-RM"] if decision == "deny" else []
        add("policy.decision", {"tool_use_id": tid, "tool": rnd.choice(["Read", "Bash", "Edit", "Grep"]),
                                "decision": decision, "decision_id": "d-" + tid, "rule_ids": rule, "policy_hash": "sha256:x"})
        if decision == "allow":
            add("tool.result", {"tool_use_id": tid, "ok": rnd.random() > .05, "output": {}, "decision_id": "d-" + tid})
        add("model.exchange", {"exchange_id": f"{rid}-x{i}", "phase": "response", "model": model,
                               "usage": {"input_tokens": int(rnd.randint(4000, 30000) * scale),
                                         "output_tokens": int(rnd.randint(300, 3000) * scale),
                                         "cache_read_tokens": int(rnd.randint(0, 80000) * scale), "cache_write_tokens": 0}})
    add("run.final", {})
    return fleet.summarize(recs, rules)


def runs():
    rnd, out = random.Random(1253), {}
    if mode == "empty":
        return out
    days = range(9, 13) if mode == "old" else range(0, 40)
    for d in days:
        for agent, (model, per_day, scale) in AGENTS.items():
            grow = 1 + (40 - d) / 40   # traffic grows toward today
            for n in range(rnd.randint(1, int(per_day * grow))):
                at = NOW - d * DAY - rnd.uniform(60, DAY - 600) if d else NOW - rnd.uniform(600, 6 * 3600)
                rid = f"{agent[:2]}{d:02d}{n:02d}{rnd.randrange(16**6):06x}"
                out["default", rid] = run(rid, agent, at, rnd, model, scale * grow)
    return out


class Stub:
    def __init__(self):
        self.state = runs()

    def fleet_state(self):
        return self.state, {"failed": [], "pending": [], "unread": [], "unchecked": 0, "chain": True}


class Feed:
    records, base, lock, source = [], 0, threading.Condition(), "demo store"

    def verify(self, *a):
        return 0, [], None


feed = Feed()
stub = Stub()
feed.fleet = fleet.Page(stub, Prices.load(prices_file) if prices_file else None,
                        os.path.basename(prices_file) if prices_file else None)
print(f"{len(stub.state)} demo runs", flush=True)
view.server(feed, "127.0.0.1", port, "demo-token").serve_forever()
