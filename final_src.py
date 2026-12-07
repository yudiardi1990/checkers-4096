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


def gen_caps(board, start, piece, out):
    """Collect every maximal capture chain of the piece standing on start."""
    black = is_black(piece)
    king = is_king(piece)

    def jumps(b, cur, d):
        """(victim, landing) pairs for a jump in diagonal direction d."""
        if king:
            ray = RAY[cur][d]
            k = 0
            while k < len(ray) and b[ray[k]] == EMPTY:
                k += 1
            if k >= len(ray):
                return []
            victim = ray[k]
            if is_black(b[victim]) == black:
                return []
            res = []
            for s in ray[k + 1:]:
                if b[s] != EMPTY:
                    break
                res.append((victim, s))
            return res
        over = N1[cur][d]
        dest = N2[cur][d]
        if over < 0 or dest < 0 or b[over] == EMPTY:
            return []
        if is_black(b[over]) == black or b[dest] != EMPTY:
            return []
        return [(over, dest)]

    def rec(b, cur, path):
        more = False
        for d in range(4):
            for victim, dest in jumps(b, cur, d):
                more = True
                nb = bytearray(b)
                nb[victim] = EMPTY
                nb[cur] = EMPTY
                nb[dest] = piece
                if not king and ((black and dest // 4 == 7) or (not black and dest // 4 == 0)):
                    nb[dest] = BK if black else WK
                    out.append((start,) + tuple(path + [dest]))
                else:
                    rec(nb, dest, path + [dest])
        if not more and path:
            out.append((start,) + tuple(path))

    rec(board, start, [])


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


def main():
    if "--selftest" in sys.argv:
        return selftest()
    return run_env()


if __name__ == "__main__":
    sys.exit(main() or 0)
