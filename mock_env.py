# mock env for local protocol testing (not part of entry)
import http.server, json, threading, random
import ref_engine as R

class Game:
    def __init__(self, n, seed):
        rnd = random.Random(seed)
        self.n = n
        bd = bytearray()
        m = {'.': R.E, 'b': R.BM, 'B': R.BK, 'w': R.WM, 'W': R.WK}
        pos = "bbbbbbbbbbbb........wwwwwwwwwwww"
        for ch in pos:
            bd.append(m[ch])
        self.bd = bd
        self.stm = 'b'
        self.moves = []
        self.no_cap = 0
        self.over = False
        self.bot = R.Engine(777 + n)
        self.budget = 8000
        # play 3 ballot plies, then house plies until it is the player's turn
        col = 'b' if self.n % 2 == 1 else 'w'
        while self.stm != col and not self.over:
            mv = self.bot.best_move(bytearray(self.bd), self.stm, 1000)
            self.apply(mv)

    def apply(self, mv):
        u = self.bot.make(self.bd, mv)
        if len(mv) > 3:
            self.no_cap = 0
        else:
            self.no_cap += 1
        self.moves.append(R.ms(mv))
        self.stm = 'w' if self.stm == 'b' else 'b'
        if self.no_cap >= 40 or len(self.moves) >= 400:
            self.over = True

    def state(self, your_colour):
        legal = None
        if not self.over and self.stm == your_colour:
            legal = [R.ms(m) for m in self.bot.legal_moves(self.bd, self.stm)]
        return {
            "game": self.n, "games": 3, "level": 4, "colour": your_colour,
            "position": ''.join('.bBwW'[x] for x in self.bd) + ' ' + self.stm + ' ' + str(self.no_cap),
            "moves": self.moves, "status": ("over" if self.over else ("your_move" if legal is not None else "wait")),
            "legal_moves": legal, "next_game": None if self.over else self.n,
        }

games = {}
lock = threading.Lock()
counter = [0]

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        ln = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(ln) or b'{}')
        with lock:
            if self.path == '/game':
                if not games or (games and list(games.values())[-1].over and len(games) < 3):
                    counter[0] += 1
                    games[counter[0]] = Game(counter[0], 1000 + counter[0])
                g = list(games.values())[-1]
                col = 'b' if g.n % 2 == 1 else 'w'
                if len(games) >= 3 and g.over:
                    res = {"status": "done", "stop": True, "games": 3, "wins": 1, "draws": 0, "losses": 2}
                    out = res
                else:
                    out = g.state(col)
            elif self.path == '/move':
                g = list(games.values())[-1]
                col = 'b' if g.n % 2 == 1 else 'w'
                legal = [R.ms(m) for m in g.bot.legal_moves(g.bd, g.stm)]
                if body["move"] not in legal:
                    print("ILLEGAL:", body["move"], "legal:", legal, "pos:", g.state(col)["position"], flush=True)
                    self.send_response(400)
                    self.end_headers()
                    return
                g.apply(g.bot.legal_moves(g.bd, g.stm)[legal.index(body["move"])])
                if not g.over and g.stm != col:
                    mv = g.bot.best_move(bytearray(g.bd), g.stm, g.budget)
                    g.apply(mv)
                out = g.state(col)
            else:
                out = {}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

http.server.HTTPServer(('127.0.0.1', 8899), H).serve_forever()
