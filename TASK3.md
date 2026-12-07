Tulis engine checkers English draughts lengkap dalam SATU file `final_src.py` (Python 3.13, stdlib only), di direktori ini. Tulis SEMUA kode sendiri, jangan baca atau cat file kode lain di repo. Tulis bertahap: kerangka dulu (<60 baris), lalu tambah logika per bagian dengan edit kecil (<=60 baris per edit), commit tiap 2-3 tahap.

SPESIFIKASI GAME (English draughts, 8x8, 32 dark squares):
- Papan = 32 char pada urutan square: a1 c1 e1 g1 b2 d2 f2 h2 a3 c3 e3 g3 ... b8 d8 f8 h8 (rank by rank). '.' kosong, 'b'/'B' black man/king, 'w'/'W' white man/king; lalu side-to-move ('b'/'w') dan jumlah plies sejak capture terakhir.
- Black menempati rank 1-3 dan bergerak ke rank lebih besar; white rank 6-8 ke rank lebih kecil. Man: langkah diagonal maju 1 ke square kosong. Capture wajib bila ada: lompati musuh diagonal ke square kosong tepat di belakangnya; multi-jump wajib dilanjutkan dengan piece yang sama sampai tidak ada lagi (boleh berbelok arah tiap hop). King: langkah/lompat 4 arah diagonal. Man yang mencapai far rank menjadi king dan LANGKAHNYA BERAKHIR (tidak boleh lanjut lompat). Sisi tanpa legal move kalah.
- Representasi internal yang disarankan: bytearray 32; precompute tabel tetangga 1-langkah dan 2-langkah (lompatan) per index per arah diagonal.

SPESIFIKASI SEARCH (alpha-beta negamax):
- Iterative deepening dengan NODE BUDGET deterministik (TANPA wall clock, TANPA random): budget node per langkah sekitar 12000-16000. Cek node di dalam search; bila lewat, kembalikan nilai evaluasi (statis) supaya deterministik.
- Quiescence: posisi dengan capture tersedia diperpanjang (jangan potong di tengah rangkaian capture).
- Move ordering: capture lebih dulu (yang terpanjang), sisanya urutan stabilitas.
- Evaluasi: material (man 100, king ~260), bonus advancement per rank untuk man, sedikit bonus menjaga back rank, mobility kecil. Nilai relatif terhadap sisi yang jalan.

SPESIFIKASI PROTOCOL ENV (HTTP JSON, stdlib urllib):
- Env URL dari environment variable MAKEFUN_ENV_URL.
- POST {ENV}/game body {} -> game object. POST {ENV}/move body {"game": <n>, "move": "<str>"} -> game object baru. Loop terus sampai game object punya "status": "done".
- Game object relevan: "status" ("your_move"/"over"/"done"/"wait"), "game", "position" (string 32+stm+ncap), "legal_moves" (daftar move string yang LEGAL menurut env).
- Move string = nama square yang diinjak piece secara berurutan digabung: langkah "c3d4", lompatan tunggal "c3e5", lompatan ganda "a3c5e7".
- Saat status "your_move": parse position, konversi setiap s dari legal_moves menjadi move internal (urutan square; midpoint antar dua square berturutan = square captured), evaluasi tiap kandidat dengan search, pilih terbaik, kirim. SELALU pilih dari legal_moves env (jangan percaya generator internal di root; generator internal hanya untuk search di dalam).
- Uji kecil: buat mode selftest di final_src.py (dipanggil dengan argumen --selftest): generate legal moves dari start position dan dari 3 posisi uji bawaan (ada unit clause, tautology capture, multi-jump, crowning), print hasil, tanpa network.

TARGET: file final_src.py hasil akhir harus bisa dikompres menjadi main.py <= 4096 byte (kita kompres dengan makefun compress di luar sesi ini — kamu cukup pastikan final_src.py di bawah ~16KB dan berjalan).
Selesai dengan: python3 final_src.py --selftest keluar tanpa error, lalu commit semua.
Laporkan ringkas apa yang sudah jalan.
