Tugas mekanis di repo ini (tiny-checkers entry make.fun):

1. Buat file `final_src.py` di root repo. Isinya HARUS sama dengan `ref_engine.py` (tanpa blok `if __name__` di akhir) diikuti seluruh isi `client_glue.py`. Tulis dengan BERTAHAP: buat final_src.py dengan 40-60 baris pertama (header + tabel SQ/IDX/N1/J2), lalu tambahkan sisanya per bagian dengan panggilan edit kecil (maksimal ~60 baris per edit): class Engine (method _caps, legal_moves, make, unmake, evaluate, search, best_move), lalu fungsi parse/ms/move_squares, lalu seluruh client glue (ENV_URL, _post, tuple_of, run, __main__). Verifikasi akhir: `python3 -c "import ast;ast.parse(open('final_src.py').read());print('ok')"` dan bandingkan `python3 - <<...` diff dengan ref_engine+client_glue — konten akhir harus identik secara semantik (boleh persis sama).
2. Jalankan: `node ../tiny-checkers-01-run-20261201-kit/cli/makefun.mjs compress final_src.py --out main.py` — catat ukuran main.py (harus <= 4096).
3. Commit: `git add final_src.py main.py && git commit -m "engine: alpha-beta node-budgeted checkers entry"` (kalau main.py sudah pernah dibuat sebelumnya, commit saja).
4. JANGAN mengubah logika engine. JANGAN membaca file di luar repo selain yang disebut di atas.

Laporkan: ukuran final_src.py, ukuran main.py, hasil syntax check, dan sha256 yang dicetak makefun compress.
