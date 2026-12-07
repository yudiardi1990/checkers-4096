"""English draughts (8x8) engine for make.fun tiny-checkers-01.

Squares are the 32 dark squares of a1..h8 in reading order:
a1 c1 e1 g1 b2 d2 f2 h2 a3 ... b8 d8 f8 h8.
Internal board: list of 32 ints, 0 empty, 1 black man, 2 black king,
3 white man, 4 white king.  Side 0 is black, side 1 is white.
Black advances toward rank 8, white advances toward rank 1.
"""
import json
import os
import sys
import time
import urllib.request

NAMES = []
for _r in range(8):
    for _c in range(4):
        NAMES.append("abcdefgh"[2 * _c + (_r & 1)] + str(_r + 1))
IDX = {n: i for i, n in enumerate(NAMES)}

NB = []
for _i in range(32):
    _r, _f = _i >> 2, 2 * (_i & 3) + ((_i >> 2) & 1)
    _n = []
    for _dr, _df in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        _r2, _f2 = _r + _dr, _f + _df
        _n.append(_r2 * 4 + (_f2 >> 1) if 0 <= _r2 < 8 and 0 <= _f2 < 8 else -1)
    NB.append(_n)
JMP = [[(NB[NB[_i][_d]][_d] if NB[_i][_d] >= 0 else -1) for _d in range(4)]
       for _i in range(32)]
FWD = ((2, 3), (0, 1))
PROM = ((28, 29, 30, 31), (0, 1, 2, 3))
MATE = 100000
INF = 1000000
PIECE = {"b": 1, "B": 2, "w": 3, "W": 4}


def parse_position(pos):
    parts = (pos or "").split()
    cells = parts[0] if parts else ""
    board = [0] * 32
    for i, ch in enumerate(cells[:32]):
        board[i] = PIECE.get(ch, 0)
    side = 1 if (parts[1] if len(parts) > 1 else "b") == "w" else 0
    plies = 0
    if len(parts) > 2:
        try:
            plies = int(parts[2])
        except ValueError:
            plies = 0
    return board, side, plies


def board_str(board):
    chars = ".bBwW"
    return "".join(chars[p] for p in board)


def move_str(path):
    return "".join(NAMES[i] for i in path)


def split_move(text):
    out = []
    i = 0
    while i + 1 < len(text):
        name = text[i:i + 2]
        if name not in IDX:
            return None
        out.append(IDX[name])
        i += 2
    return out if len(out) >= 2 else None


def rowcol(i):
    r = i >> 2
    return r, 2 * (i & 3) + (r & 1)


def side_of(piece):
    return (piece + 1) // 2 - 1


def is_own(piece, side):
    return piece != 0 and side_of(piece) == side


def man_of(piece):
    return piece == 1 or piece == 3


def gen_caps(board, side, back_capture=True):
    out = []
    for i in range(32):
        p = board[i]
        if p == 0 or not is_own(p, side):
            continue
        _caps_dfs(board, side, i, p, [i], [], out, back_capture)
    return out


def _caps_dfs(board, side, cur, piece, path, caps, out, back_capture):
    man = man_of(piece)
    fwd = FWD[side]
    found = False
    for d in range(4):
        if man and not back_capture and d not in fwd:
            continue
        over = NB[cur][d]
        if over < 0:
            continue
        land = JMP[cur][d]
        if land < 0:
            continue
        if board[over] == 0 or is_own(board[over], side):
            continue
        if board[land] != 0:
            continue
        found = True
        taken = board[over]
        path.append(land)
        caps.append((over, taken))
        if man and land in PROM[side]:
            out.append((tuple(path), tuple(caps), piece))
        else:
            board[cur] = 0
            board[over] = 0
            board[land] = piece
            _caps_dfs(board, side, land, piece, path, caps, out, back_capture)
            board[land] = 0
            board[over] = taken
            board[cur] = piece
        path.pop()
        caps.pop()
    if not found:
        out.append((tuple(path), tuple(caps), piece))


def gen_quiet(board, side):
    out = []
    for i in range(32):
        p = board[i]
        if p == 0 or not is_own(p, side):
            continue
        if man_of(p):
            dirs = FWD[side]
        else:
            dirs = (0, 1, 2, 3)
        for d in dirs:
            j = NB[i][d]
            if j >= 0 and board[j] == 0:
                out.append(((i, j), (), p))
    return out


def gen_moves(board, side, back_capture=True):
    caps = gen_caps(board, side, back_capture)
    if caps:
        return caps
    return gen_quiet(board, side)
