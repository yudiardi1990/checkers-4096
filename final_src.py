"""English draughts (checkers) engine for the make.fun HTTP env protocol."""
import json
import os
import sys
import time
import urllib.request

EMPTY = 46
BM, BK, WM, WK = 98, 66, 119, 87
DIRS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
FORWARD = {BM: (0, 1), WM: (2, 3)}
INF = 100000
BUDGET = 14000
MAXDEPTH = 8


def rc(i):
    """Row (0 = rank 1) and file column (0 = a) of square index i."""
    r = i >> 2
    return r, (i & 3) * 2 + (r & 1)


def build_tables():
    sq = {}
    names = []
    for i in range(32):
        r, c = rc(i)
        names.append(chr(97 + c) + str(r + 1))
        sq[(r, c)] = i
    ray = [[[] for _ in range(4)] for _ in range(32)]
    for i in range(32):
        r, c = rc(i)
        for d, (dr, dc) in enumerate(DIRS):
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                ray[i][d].append(sq[(rr, cc)])
                rr += dr
                cc += dc
    n1 = [[ray[i][d][0] if ray[i][d] else -1 for d in range(4)] for i in range(32)]
    n2 = [[ray[i][d][1] if len(ray[i][d]) > 1 else -1 for d in range(4)] for i in range(32)]
    return names, sq, ray, n1, n2


NAMES, SQ, RAY, N1, N2 = build_tables()
IDX = {n: i for i, n in enumerate(NAMES)}


def is_black(p):
    return p == BM or p == BK


def is_king(p):
    return p == BK or p == WK


def king_jumps(b, cur, d, black):
    """(victim, landing) pairs of a king jump in diagonal direction d."""
    ray = RAY[cur][d]
    k = 0
    while k < len(ray) and b[ray[k]] == EMPTY:
        k += 1
    if k >= len(ray):
        return ()
    victim = ray[k]
    if is_black(b[victim]) == black:
        return ()
    res = []
    for s in ray[k + 1:]:
        if b[s] != EMPTY:
            break
        res.append((victim, s))
    return res


def man_jumps(b, cur, d, black):
    """(victim, landing) pair of a man jump in diagonal direction d."""
    over = N1[cur][d]
    dest = N2[cur][d]
    if over < 0 or dest < 0 or b[over] == EMPTY:
        return ()
    if is_black(b[over]) == black or b[dest] != EMPTY:
        return ()
    return ((over, dest),)


def gen_caps(board, start, piece, out):
    """Collect every maximal capture chain of the piece standing on start."""
    black = is_black(piece)
    king = is_king(piece)
    stack = [(bytearray(board), start, (start,))]
    while stack:
        b, cur, path = stack.pop()
        more = False
        for d in range(4):
            js = king_jumps(b, cur, d, black) if king else man_jumps(b, cur, d, black)
            for victim, dest in js:
                more = True
                nb = bytearray(b)
                nb[victim] = EMPTY
                nb[cur] = EMPTY
                nb[dest] = piece
                if not king and ((black and dest // 4 == 7) or (not black and dest // 4 == 0)):
                    nb[dest] = BK if black else WK
                    out.append(path + (dest,))
                else:
                    stack.append((nb, dest, path + (dest,)))
        if not more and len(path) > 1:
            out.append(path)


def gen_quiet(board, i, piece):
    """Simple (non capturing) moves of the piece on square i."""
    out = []
    if is_king(piece):
        for d in range(4):
            for s in RAY[i][d]:
                if board[s] != EMPTY:
                    break
                out.append((i, s))
    else:
        for d in FORWARD[piece]:
            s = N1[i][d]
            if s >= 0 and board[s] == EMPTY:
                out.append((i, s))
    return out


def gen_moves(board, stm, caps_only=False):
    """Legal moves of the side to move; captures are compulsory."""
    out = []
    black = stm == "b"
    for i in range(32):
        p = board[i]
        if p == EMPTY or is_black(p) != black:
            continue
        caps = []
        gen_caps(board, i, p, caps)
        if caps:
            out.extend(caps)
        elif not caps_only:
            out.extend(gen_quiet(board, i, p))
    return out


def other(stm):
    return "w" if stm == "b" else "b"


def victim(board, a, c, black):
    """Square jumped over between a and c, or -1 when there is none."""
    r1, c1 = rc(a)
    r2, c2 = rc(c)
    if abs(r2 - r1) != abs(c2 - c1) or r1 == r2:
        return -1
    dr = (r2 > r1) - (r2 < r1)
    dc = (c2 > c1) - (c2 < c1)
    r, c = r1 + dr, c1 + dc
    while (r, c) != (r2, c2):
        s = SQ.get((r, c))
        if s is None:
            return -1
        if board[s] != EMPTY:
            return s if is_black(board[s]) != black else -1
        r += dr
        c += dc
    return -1


def apply_move(board, mv):
    """Play the move tuple (start, square, ...) and return the new board."""
    b = bytearray(board)
    piece = b[mv[0]]
    black = is_black(piece)
    cur = mv[0]
    for dest in mv[1:]:
        v = victim(b, cur, dest, black)
        if v >= 0:
            b[v] = EMPTY
        b[cur] = EMPTY
        b[dest] = piece
        cur = dest
    if piece == BM and cur // 4 == 7:
        b[cur] = BK
    elif piece == WM and cur // 4 == 0:
        b[cur] = WK
    return b


def evaluate(board, stm):
    """Static score of the position, seen from the side to move."""
    score = 0
    mob = [0, 0]
    for i in range(32):
        p = board[i]
        if p == EMPTY:
            continue
        black = is_black(p)
        side = 0 if black else 1
        r = i // 4
        if is_king(p):
            score += 260 if black else -260
            for d in range(4):
                n = 0
                for s in RAY[i][d]:
                    if n >= 2 or board[s] != EMPTY:
                        break
                    n += 1
                mob[side] += n
        else:
            score += 100 if black else -100
            score += 12 * r if black else -12 * (7 - r)
            if (black and r == 0) or (not black and r == 7):
                score += 18 if black else -18
            for d in FORWARD[p]:
                s = N1[i][d]
                if s >= 0 and board[s] == EMPTY:
                    mob[side] += 1
    score += 3 * (mob[0] - mob[1])
    return score if stm == "b" else -score


def order_moves(moves):
    """Captures first (longest first), then the remaining moves in order."""
    return sorted(moves, key=lambda m: (0 if len(m) > 2 else 1, -len(m)))


def quiesce(ctx, board, stm, alpha, beta, qd=0):
    """Extend forcing capture sequences instead of cutting the tree."""
    ctx[0] += 1
    if ctx[1] or ctx[0] > BUDGET:
        ctx[1] = True
        return evaluate(board, stm)
    if qd > 14:
        return evaluate(board, stm)
    caps = gen_moves(board, stm, True)
    if not caps:
        return evaluate(board, stm)
    best = -INF
    for mv in order_moves(caps):
        v = -quiesce(ctx, apply_move(board, mv), other(stm), -beta, -alpha, qd + 1)
        if v > best:
            best = v
            if v > alpha:
                alpha = v
        if alpha >= beta:
            break
    return best


def negamax(ctx, board, stm, depth, alpha, beta):
    """Alpha beta negamax with a deterministic node budget."""
    ctx[0] += 1
    if ctx[1] or ctx[0] > BUDGET:
        ctx[1] = True
        return evaluate(board, stm)
    if depth <= 0:
        return quiesce(ctx, board, stm, alpha, beta)
    moves = gen_moves(board, stm)
    if not moves:
        return -INF
    best = -INF
    for mv in order_moves(moves):
        v = -negamax(ctx, apply_move(board, mv), other(stm), depth - 1, -beta, -alpha)
        if v > best:
            best = v
            if v > alpha:
                alpha = v
        if alpha >= beta:
            break
    return best


def choose(board, stm, candidates):
    """Pick the best move among candidates, a list of (text, move tuple)."""
    if not candidates:
        return None
    ordered = sorted(candidates, key=lambda x: (0 if len(x[1]) > 2 else 1, -len(x[1])))
    best_text = ordered[0][0]
    ctx = [0, False]
    for depth in range(1, MAXDEPTH + 1):
        alpha = -INF
        score = -INF
        text = None
        for t, mv in ordered:
            v = -negamax(ctx, apply_move(board, mv), other(stm), depth - 1, -INF, -alpha)
            if v > score:
                score = v
                text = t
            if v > alpha:
                alpha = v
        if ctx[1]:
            break
        if text is not None:
            best_text = text
    return best_text


def parse_pos(text):
    """Split a position string into board bytes, side to move and ncap."""
    board = bytearray(text[:32].encode())
    stm = text[32] if len(text) > 32 else "b"
    try:
        ncap = int(text[33:])
    except ValueError:
        ncap = 0
    return board, stm, ncap


def parse_move(text):
    """Turn a move string such as 'a3c5e7' into a tuple of square indices."""
    if len(text) < 4 or len(text) % 2:
        return None
    out = []
    for k in range(0, len(text), 2):
        i = IDX.get(text[k:k + 2])
        if i is None:
            return None
        out.append(i)
    return tuple(out)


def move_text(mv):
    """Move tuple back to its string form."""
    return "".join(NAMES[i] for i in mv)


def request(url, body=None, method="GET"):
    """Send one JSON request and return the decoded answer."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode() or "{}")


def post(url, body):
    return request(url, body, "POST")


def get_game(base):
    """Read the current game object from the environment."""
    try:
        return request(base + "/game", None, "GET")
    except Exception:
        return post(base + "/game", {})


def run_env():
    """Play the game offered by the environment until it is done."""
    base = os.environ.get("MAKEFUN_ENV_URL", "").rstrip("/")
    if not base:
        print("MAKEFUN_ENV_URL is not set")
        return 1
    game = post(base + "/game", {})
    idle = 0
    while game.get("status") != "done":
        status = game.get("status")
        if status == "your_move":
            board, stm, ncap = parse_pos(game.get("position", ""))
            offered = list(game.get("legal_moves") or [])
            cands = []
            for text in offered:
                mv = parse_move(text)
                if mv:
                    cands.append((text, mv))
            pick = choose(board, stm, cands)
            if pick is None and offered:
                pick = offered[0]
            if pick is None:
                print("no legal move offered")
                break
            game = post(base + "/move", {"game": game.get("game"), "move": pick})
            idle = 0
            continue
        time.sleep(0.5)
        idle += 1
        game = get_game(base)
        if idle > (10 if status == "over" else 60):
            break
    print("game status:", game.get("status"))
    return 0


def make_pos(pieces, stm="b", ncap=0):
    """Build a position string from a mapping of square names to pieces."""
    cells = ["."] * 32
    for name, ch in pieces.items():
        cells[IDX[name]] = ch
    return "".join(cells) + stm + str(ncap)


START = make_pos({**{n: "b" for n in NAMES[:12]}, **{n: "w" for n in NAMES[20:]}})
TAUT = make_pos({"b2": "b", "d2": "b", "c3": "w"})
MULTI = make_pos({"a3": "b", "b4": "w", "d6": "w"})
CROWN = make_pos({"b6": "b", "c7": "w", "e7": "w"})


def selftest():
    """Generate legal moves for the start position and the built-in tests."""
    cases = [
        ("start", START, {"a3b4", "c3b4", "c3d4", "e3d4", "e3f4", "g3f4", "g3h4"}),
        ("tautology capture", TAUT, {"b2d4", "d2b4"}),
        ("multi jump", MULTI, {"a3c5e7"}),
        ("crowning", CROWN, {"b6d8"}),
    ]
    ok = True
    for label, pos, expect in cases:
        board = bytearray(pos[:32].encode())
        texts = sorted(move_text(m) for m in gen_moves(board, pos[32]))
        print("%-18s %2d moves  %s" % (label, len(texts), " ".join(texts)))
        if set(texts) != expect:
            ok = False
            print("  FAIL expected %s" % " ".join(sorted(expect)))
    board = bytearray(CROWN[:32].encode())
    mv = [m for m in gen_moves(board, "b") if move_text(m) == "b6d8"][0]
    promoted = apply_move(board, mv)[IDX["d8"]] == BK
    print("crowning promotes to king:", "ok" if promoted else "FAIL")
    ok = ok and promoted
    board = bytearray(TAUT[:32].encode())
    cands = [(t, parse_move(t)) for t in ("b2d4", "d2b4")]
    pick = choose(board, "b", cands)
    print("search picks a capture:", pick)
    ok = ok and pick in ("b2d4", "d2b4")
    print("selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    return run_env()


if __name__ == "__main__":
    sys.exit(main() or 0)
