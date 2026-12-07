Buat engine checkers (English draughts 8x8) terkuat dalam Python 3.13 stdlib-only di file main.py pada direktori ini, untuk kompetisi make.fun tiny-checkers-01.

KONTRAK RUNTIME:
- main.py berjalan sebagai `python3 -P -s /bot/main.py`. Env di $MAKEFUN_ENV_URL (HTTP POST JSON):
  - POST /game body {} -> info game (fields: status, game, games, level, colour, ballot, start_position, moves, position, plies, no_capture_plies, legal_moves, result, outcome, move_limit_ms, clock_ms, clock_left_ms, next_game). status "done" = trial selesai.
  - POST /move body {"game": n, "move": "<move>"} -> jawaban house (game object sama, position terbaru).
  - Move = rantai square digabung, contoh "c3d4", "a3c5e7".
- Loop: POST /game sampai status done; saat status "your_move" dan next_game null, cari move terbaik dari legal_moves, POST /move, lanjut.
- Position = 32 char (urutan dark squares a1 c1 e1 g1 b2 d2 f2 h2 a3 ... b8 d8 f8 h8) '.' kosong, 'b'/'B' black man/king, 'w'/'W' white man/king; lalu side-to-move 'b'/'w' dan plies sejak capture terakhir. Contoh start: "bbbbbbbbbbbb........wwwwwwwwwwww b 0".
- ATURAN: man jalan diagonal maju 1; capture wajib bila ada (pilih bebas); multi-jump wajib dilanjutkan dengan piece sama sampai habis; man yang capai far rank jadi king dan MOVE BERAKHIR (king baru tidak boleh lanjut jump); king jalan/jump 4 arah diagonal; sisi tanpa legal move kalah; 40 plies tanpa capture = draw (dicek sebelum no-move), 400 plies = draw.

KEPUTUSAN DESAIN (ikuti):
1. Ukuran final main.py <= 4096 bytes. Tulis dulu source engine yang BESAR dan KUAT (~12-20KB, file src_engine.py), lalu buat main.py = unpacker zlib/lzma yang meng-exec payload terkompres (payload boleh disimpan sebagai string base64 di main.py; payload+unpacker dihitung dalam 4096 bytes). Uji: python3 -c "import lzma,base64;print(len(open('src_engine.py','rb').read()))" lalu kompres dan cek main.py <= 4096.
2. Pencarian: alpha-beta negamax dengan iterative deepening berbasis NODE BUDGET (bukan waktu! determinisme wajib — jangan baca wall clock, jangan random tanpa seed). Transposition table sederhana (dict keyed by position bytes). Move ordering: captures dulu, lalu killer/history heuristic ringan. Node budget per move ~ 60000 node (atur agar move <= 6 detik worst case; Python ~ 30-60k node/detik untuk generator efisien). Quiescence: perpanjang capture chain.
3. Evaluasi: material (man 100, king 260), bonus advancement per rank untuk man (+4/rank), back-rank guard, piece count di center, penalty piece terisolasi. Tuning kasar cukup.
4. Generator legal moves: precompute tabel tetangga per index dark-square (index 0..31 mapping ke nama). Capture chain DFS.Representasi board: list of 32 ints (0 empty, 1 bm, 2 bk, 3 wm, 4 wk) untuk speed.
5. Protocol client: urllib.request, timeout aman. Jangan panggil model/NODE lain. Baca MAKEFUN_TRIAL_SEED bila perlu random (tidak perlu).
6. Testing: buat test_local.py (TIDAK ikut repo final, atau boleh di repo) yang mensimulasikan game vs bot house stand-in: alpha-beta depth 6-7 dengan eval material+rank (port konsep, JANGAN copy kode dari GitHub/engine lain — tulis sendiri). Jalankan beberapa game (rotasi warna, ballot bebas) dan laporkan winrate. Perbaiki engine sampai konsisten menang (>=80%) vs depth-6 stand-in dan tidak pernah illegal move / timeout (>10s per move di local test).
7. Pastikan main.py (unpacked path) punya semua: parse position -> internal, generate legal moves SESUAI format env, validasi terhadap legal_moves yang diberikan env (kalau hasil generator tidak ada di legal_moves, fallback pilih dari legal_moves — jangan pernah kirim move illegal).
8. Budget waktu total trial 360s utk ~24 game: dengan node budget 60k/move dan ~30-40 move, kalau terlalu lambat turunkan ke 30k. Selalu jauh di bawah 10s/move.

LANGKAH:
- Tulis src_engine.py berisi engine lengkap + CLI test mode.
- Tulis test_local.py dan jalankan test head-to-head singkat (2-4 game, depth stand-in 5-6) untuk sanity, perbaiki bug.
- Buat main.py terkompresi <= 4096 bytes dan test bahwa main.py benar2 jalan (mode self-test CLI: main.py --selftest melakukan beberapa generate-move dari posisi contoh dan print hasil).
- Commit di setiap tahap dengan git (pesan jelas).
Laporkan: ukuran main.py, hasil winrate test, node/detik terukur, dan hal yang belum selesai.

PENTING (jalur tulis):
- JANGAN pernah menulis file besar dalam satu panggilan Write. Tulis bertahap: buat file dengan kerangka kecil (<60 baris), lalu tambahkan logika per fungsi dengan panggilan Edit kecil (<80 baris tambahan per edit), satu fungsi/pasangan fungsi per edit, sampai engine lengkap.
- Kalau satu panggilan terasa lama, pecah lagi. Ini wajib karena stream model terputus pada output panjang.

PEMBATASAN KONTEKS (WAJIB):
- Jangan membaca file dari direktori kit makefun (../tiny-checkers-01-run-20261201-kit) sama sekali kecuali starter/main.py. Semua info protocol yang perlu ada sudah di TASK.md ini.
- Jangan cat/output file besar. Kerjakan hanya di dalam direktori repo ini.
