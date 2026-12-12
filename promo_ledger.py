#!/usr/bin/env python3
"""Promo savings tracker helper. Atomic, validated reads/writes for ledger.json and gift-cards.json.
Usage:
  promo_ledger.py init                      # create missing files as [] (never overwrites)
  promo_ledger.py validate                  # check both files, exit 1 on problems
  promo_ledger.py add-saving '<json>'       # one entry; dedupes on order_number; computes saved
  promo_ledger.py summary                   # lifetime totals per currency, order count, top stores
  promo_ledger.py giftcards [store]         # list saved cards (store, last4, balance, checked, secret name)
  promo_ledger.py set-balance <store> <last4> <balance> [YYYY-MM-DD]
Set PROMO_DIR to use another folder (for tests). No card numbers or PINs ever live here.
"""
import json, os, sys, tempfile, datetime
D = os.environ.get("PROMO_DIR", "/workspace/promo-savings")
LEDGER = os.path.join(D, "ledger.json")
CARDS = os.path.join(D, "gift-cards.json")
L_REQ = ["date", "store", "items", "code", "baseline_total", "final_total", "saved", "currency", "source"]
L_OPT = ["order_number"]
C_REQ = ["store", "last4", "balance", "balance_checked", "secret_name"]

def load(p):
    if not os.path.exists(p):
        return []
    with open(p) as f:
        d = json.load(f)
    if not isinstance(d, list):
        raise SystemExit(p + ": expected a JSON array")
    return d

def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=2); f.write("\n"); f.flush(); os.fsync(f.fileno())
    json.loads(open(tmp).read())          # re-read to prove it parses
    os.replace(tmp, p)                    # atomic swap

def problems():
    out = []
    for p, req in ((LEDGER, L_REQ), (CARDS, C_REQ)):
        for i, e in enumerate(load(p)):
            miss = [k for k in req if k not in e]
            if miss: out.append("%s[%d] missing %s" % (os.path.basename(p), i, miss))
            if p == CARDS and len(str(e.get("last4", ""))) != 4: out.append("%s[%d] last4 must be 4 digits" % (os.path.basename(p), i))
            if p == CARDS and any(k in e for k in ("number", "pin", "card_number")): out.append("%s[%d] has a secret field; remove it" % (os.path.basename(p), i))
    seen = set()
    for e in load(LEDGER):
        o = e.get("order_number")
        if o:
            k = (e.get("store"), o)
            if k in seen: out.append("duplicate order " + str(k))
            seen.add(k)
    return out

def main(a):
    if not a: print(__doc__); return 0
    c = a[0]
    if c == "init":
        for p in (LEDGER, CARDS):
            if not os.path.exists(p): save(p, [])
        print("ok"); return 0
    if c == "validate":
        pr = problems(); print("\n".join(pr) if pr else "ok"); return 1 if pr else 0
    if c == "add-saving":
        e = json.loads(a[1])
        for k in ("date", "store", "items", "code", "baseline_total", "final_total", "currency", "source"):
            if k not in e: raise SystemExit("missing " + k)
        e["saved"] = round(float(e["baseline_total"]) - float(e["final_total"]), 2)
        if e["saved"] <= 0: raise SystemExit("saved must be > 0; test hits are not savings")
        if not e.get("order_number"): print("warning: no order_number; confirm from receipt before relying on dedupe", file=sys.stderr)
        d = load(LEDGER)
        if e.get("order_number") and any(x.get("order_number") == e["order_number"] and x.get("store") == e["store"] for x in d):
            print("duplicate order, not added"); return 0
        d.append(e); save(LEDGER, d); print("added saved=%.2f %s" % (e["saved"], e["currency"])); return 0
    if c == "summary":
        d = load(LEDGER); tot = {}; stores = {}
        for e in d:
            tot[e["currency"]] = round(tot.get(e["currency"], 0) + float(e["saved"]), 2)
            stores[e["store"]] = round(stores.get(e["store"], 0) + float(e["saved"]), 2)
        print(json.dumps({"orders": len(d), "lifetime_saved": tot, "top_stores": sorted(stores.items(), key=lambda x: -x[1])[:5]}))
        return 0
    if c == "giftcards":
        for e in load(CARDS):
            if len(a) < 2 or a[1].lower() in e["store"].lower(): print(json.dumps(e))
        return 0
    if c == "set-balance":
        d = load(CARDS); n = 0
        for e in d:
            if e["store"].lower() == a[1].lower() and str(e["last4"]) == a[2]:
                e["balance"] = float(a[3]); e["balance_checked"] = a[4] if len(a) > 4 else datetime.date.today().isoformat(); n += 1
        if not n: raise SystemExit("no matching card")
        save(CARDS, d); print("updated", n); return 0
    print(__doc__); return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
