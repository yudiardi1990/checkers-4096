# English draughts engine v2 - fast make/unmake core (self-drafted).
SQ = []
for r in range(1, 9):
    for c in "abcdefgh":
        if (ord(c) - 97 + r) % 2 == 1:
            SQ.append(c + str(r))
IDX = {s: i for i, s in enumerate(SQ)}
DIRS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]

def step(i, dr, dc):
    r = int(SQ[i][1]) + dr
    c = ord(SQ[i][0]) - 97 + dc
    if r < 1 or r > 8 or c < 0 or c > 7:
        return -1
    return IDX.get(chr(97 + c) + str(r), -1)

N1 = tuple(tuple(step(i, dr, dc) for dr, dc in DIRS) for i in range(32))
J2 = tuple(tuple(step(N1[i][d], dr, dc) if N1[i][d] >= 0 else -1 for d, (dr, dc) in enumerate(DIRS)) for i in range(32))

E, BM, BK, WM, WK = 0, 1, 2, 3, 4
RANK = tuple(int(s[1]) for s in SQ)

class Engine:
    def __init__(self, seed=12345):
        self.rng = seed
        self.nodes = 0
        self.node_cap = 10 ** 9

    # capture chains from sq for piece v; board modified temporarily
    def _caps(self, bd, sq, v, seen=()):
        out = []
        dirs = (2, 3) if v == BM else (0, 1) if v == WM else (0, 1, 2, 3)
        for d in dirs:
            mid = N1[sq][d]
            dst = J2[sq][d]
            if mid >= 0 and dst >= 0 and dst not in seen:
                mv = bd[mid]
                enemy = bd[dst] == E and mv != E and (
                    (v <= BK and mv >= WM) or (v >= WM and mv <= BK))
                if enemy:
                    r = RANK[dst]
                    if (v == BM and r == 8) or (v == WM and r == 1):
                        out.append((dst, mid))
                    else:
                        cont = self._caps(bd, dst, v, seen + (dst,))
                        if cont:
                            for tail in cont:
                                out.append((dst, mid) + tail)
                        else:
                            out.append((dst, mid))
        return out

    def legal_moves(self, bd, stm):
        black = stm == 'b'
        own = (BM, BK) if black else (WM, WK)
        caps = []
        for i in range(32):
            v = bd[i]
            if v in own:
                for m in self._caps(bd, i, v):
                    caps.append((i,) + m)
        if caps:
            return caps
        moves = []
        for i in range(32):
            v = bd[i]
            if v in own:
                if v == BM:
                    ds = (2, 3)
                elif v == WM:
                    ds = (0, 1)
                else:
                    ds = (0, 1, 2, 3)
                for d in ds:
                    j = N1[i][d]
                    if j >= 0 and bd[j] == E:
                        moves.append((i, j, -1))
        return moves

    def make(self, bd, move):
        i = move[0]
        orig = bd[i]
        v = orig
        bd[i] = E
        captured = []
        for k in range(2, len(move), 2):
            mid = move[k]
            captured.append((mid, bd[mid]))
            bd[mid] = E
        dst = move[1]
        r = RANK[dst]
        if (v == BM and r == 8) or (v == WM and r == 1):
            v = BK if v == BM else WK
        prev = bd[dst]
        bd[dst] = v
        return (dst, prev, captured, v, orig)

    def unmake(self, bd, move, undo):
        dst, prev, captured, _, orig = undo
        bd[dst] = prev
        for mid, val in captured:
            bd[mid] = val
        bd[move[0]] = orig

    def evaluate(self, bd, stm):
        sc = 0
        for i in range(32):
            v = bd[i]
            if v == E:
                continue
            r = RANK[i]
            if v == BM:
                sc += 100 + 4 * (r - 1)
            elif v == BK:
                sc += 260 + 2 * min(r - 1, 8 - r)
            elif v == WM:
                sc -= 100 + 4 * (8 - r)
            else:
                sc -= 260 + 2 * min(r - 1, 8 - r)
        if bd[0] in (BM, BK): sc += 6
        if bd[6] in (BM, BK): sc += 6   # g1 index
        if bd[31] in (WM, WK): sc += 6  # h8
        if bd[28] in (WM, WK): sc += 6  # b8
        return sc if stm == 'b' else -sc

    WIN = 100000

    def search(self, bd, stm, depth, alpha, beta):
        self.nodes += 1
        if self.nodes > self.node_cap:
            return self.evaluate(bd, stm)
        moves = self.legal_moves(bd, stm)
        if not moves:
            return -self.WIN - depth
        cap = len(moves[0]) > 3
        if depth <= 0 and not cap:
            return self.evaluate(bd, stm)
        if depth <= 0:
            depth = 1
        best = -self.WIN * 2
        moves.sort(key=len, reverse=True)
        for m in moves:
            u = self.make(bd, m)
            nxt = 'w' if stm == 'b' else 'b'
            sc = -self.search(bd, nxt, depth - 1, -beta, -alpha)
            self.unmake(bd, m, u)
            if sc > best:
                best = sc
            if sc > alpha:
                alpha = sc
                if alpha >= beta:
                    break
        return best

    def best_move(self, bd, stm, node_budget=60000, cands=None):
        self.nodes = 0
        self.node_cap = node_budget * 4
        if cands is None:
            cands = self.legal_moves(bd, stm)
            if len(cands) == 1:
                return cands[0]
        else:
            if len(cands) == 1:
                return cands[0]
        moves = list(cands)
        best = moves[0]
        for depth in range(2, 40):
            alpha = -self.WIN * 2
            cur_best, cur_sc = None, -self.WIN * 2
            moves.sort(key=len, reverse=True)
            for m in moves:
                u = self.make(bd, m)
                nxt = 'w' if stm == 'b' else 'b'
                sc = -self.search(bd, nxt, depth - 1, -self.WIN * 2, -alpha)
                self.unmake(bd, m, u)
                if sc > cur_sc:
                    cur_sc, cur_best = sc, m
                alpha = max(alpha, sc)
                if self.nodes > node_budget:
                    break
            if cur_best:
                best = cur_best
                if moves[0] != cur_best:
                    moves.remove(cur_best)
                    moves.insert(0, cur_best)
            if self.nodes > node_budget or cur_sc >= self.WIN - 100:
                break
        return best

def parse(pos_str):
    bd = bytearray(32)
    m = {'.': E, 'b': BM, 'B': BK, 'w': WM, 'W': WK}
    for i in range(32):
        bd[i] = m[pos_str[i]]
    return bd, pos_str[33]

def move_str(move):
    return ''.join(SQ[i] for i in move if i >= 0).replace('-', '')

def move_squares(move):
    return [move[0]] + list(move[1::2])

def ms(move):
    return ''.join(SQ[i] for i in move_squares(move))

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
