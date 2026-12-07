# ==== env client glue (appended to engine for final_src.py) ====
import os
import json as _json
import urllib.request as _u

ENV_URL = os.environ.get("MAKEFUN_ENV_URL", "http://localhost:1")

def _post(path, body):
    req = _u.Request(ENV_URL + path, data=_json.dumps(body).encode(),
                     headers={"Content-Type": "application/json"})
    with _u.urlopen(req, timeout=20) as r:
        return _json.loads(r.read())

def tuple_of(s):
    sq = [IDX[s[i:i+2]] for i in range(0, len(s), 2)]
    if len(sq) == 2:
        return (sq[0], sq[1], -1)
    m = [sq[0]]
    for i in range(1, len(sq)):
        a, b = sq[i-1], sq[i]
        ra, rb = RANK[a], RANK[b]
        ca, cb = SQ[a][0], SQ[b][0]
        mid = IDX[chr((ord(ca) + ord(cb)) // 2) + str((ra + rb) // 2)]
        m.append(b)
        m.append(mid)
    return tuple(m)

def run(node_budget=12000):
    eng = Engine(12345)
    while True:
        g = _post("/game", {})
        while g.get("status") == "your_move":
            bd, stm = parse(g["position"])
            legal = g.get("legal_moves") or []
            cands = [tuple_of(s) for s in legal]
            pick = eng.best_move(bd, stm, node_budget, cands)
            import sys as _s
            g = _post("/move", {"game": g["game"], "move": ms(pick)})
        if g.get("status") == "done":
            break

if __name__ == "__main__":
    run()
