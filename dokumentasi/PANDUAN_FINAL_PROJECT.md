# Panduan Memahami Final Project: Aditya Task Manager v2

Baca sambil membuka kodenya. Tujuan: kamu bisa menjelaskan SETIAP fitur, bukan hanya menjalankannya.

## 1. Arsitektur (jawaban untuk "bagaimana struktur programnya?")
```
Pengguna -> todo.kv / main.py (tampilan, kontroler)
                |-> logic.py   (aturan, fungsi murni, tanpa Kivy/SQLite)
                |-> database.py (semua SQL) <-> todo.db
                |-> backup.py   (JSON)   |  theme.py (warna)
```
Prinsip: tampilan tidak berisi SQL, database tidak tahu soal tampilan, logika tidak bergantung keduanya. Karena itu 58 tes otomatis bisa menguji logika dan database tanpa membuka Kivy.

## 2. Skema database (5 tabel)
- `tasks`: id, title, course, due_date, description, done, created_at, **priority** (0/1/2), **repeat** (none/daily/weekly/monthly), **completed_at**
- `subtasks`: id, task_id (FOREIGN KEY ... ON DELETE CASCADE), title, done
- `focus_sessions`: id, task_id, minutes, finished_at
- `settings`: key, value (tema, nama)
Migrasi: saat aplikasi dibuka, `PRAGMA table_info(tasks)` memeriksa kolom; yang belum ada ditambah `ALTER TABLE`. Database versi 1 tetap bisa dipakai.

## 3. Cara kerja tiap fitur baru
| Fitur | Inti cara kerjanya | Lokasi kode |
|---|---|---|
| Beranda pintar | `greeting(hour)` memilih sapaan; `count_due()` menghitung jatuh tempo hari ini dan terlambat; `today_summary()` merangkai kalimat | logic.py, ListScreen.refresh |
| Prioritas | Kolom `priority`; warna garis kartu dari `priority_color()` | database.py, main.py |
| Pencarian | `LIKE ?` pada 3 kolom; karakter `%` dan `_` di-escape | database.list_tasks |
| Urut | Kamus nama->ORDER BY (daftar putih), `next_sort()` bergantian | database.py, logic.py |
| Subtugas | Tabel `subtasks`; `sub_total`/`sub_done` dihitung subquery di `_SELECT_TASK`; persen -> `ThinBar` | database.py, DetailScreen |
| Tugas berulang | `complete_task()` menandai selesai lalu, bila `repeat` bukan none, `INSERT` tugas baru dengan `next_due_date()` (31 Jan + bulanan = 28/29 Feb) dalam satu transaksi | database.py, logic.py |
| Urungkan hapus | `snapshot()` menyalin tugas + subtugas sebelum `delete()`; toast "Urungkan" memanggil `restore()` dengan id yang sama | database.py, main.py (Toast) |
| Mode Fokus | `Clock.schedule_interval` tiap 0,25 dtk menghitung sisa waktu dari `time.monotonic()` (akurat walau frame tersendat); selesai -> `add_focus_session()`; ring digambar `Line(circle=...)` dengan sudut = progres x 360 | FocusScreen, todo.kv |
| Statistik | `stats()`, `completed_per_day()` (GROUP BY tanggal dari `completed_at`), `streak()` menghitung hari beruntun mundur dari hari ini, `BarChart` menggambar batang dengan canvas | database.py, logic.py, BarChart |
| Tema | `PALETTES` di theme.py; `apply_theme()` mengisi properti `c_bg`, `c_card`, ...; kv memakai `app.c_...` sehingga semua layar berubah seketika; pilihan disimpan di `settings` | theme.py, main.py |
| Backup | `export_data()` -> JSON; `import_data()` memvalidasi SEMUA item dulu, baru menulis dalam satu transaksi (gagal = data lama utuh) | database.py, backup.py |
| Navigasi | `ScreenManager` + `NavItem`; `SCREEN_ORDER` menentukan arah animasi; `show_nav` menyembunyikan bilah di Form/Detail; Back Android lewat `on_keyboard` kode 27 | main.py, todo.kv |

## 4. Alur demo 5 menit (urutan yang disarankan)
1. Buka aplikasi (data contoh sudah terisi): tunjukkan sapaan, ringkasan, kartu berwarna.
2. Tambah tugas baru (prioritas Tinggi, ulang Mingguan) -> tunjukkan validasi dengan judul kosong.
3. Buka Detail -> tambah 3 subtugas -> centang 1 -> progres naik.
4. Tekan Selesai pada tugas berulang -> toast "tugas berulang dibuat".
5. Hapus tugas -> popup -> Hapus -> **Urungkan**.
6. Tab Fokus -> Mulai (jelaskan timer) -> Reset.
7. Tab Statistik -> grafik dan streak.
8. Pengaturan -> ganti tema Terang -> ekspor backup.
9. Tutup-buka aplikasi: data dan tema bertahan (skenario dosen).
10. Tunjukkan APK terpasang di HP (bila sudah).

## 5. Pertanyaan yang mungkin ditanyakan + jawaban singkat
1. **Mengapa kode dipisah-pisah?** Agar tiap lapisan punya satu tugas dan logika/database bisa diuji tanpa tampilan.
2. **Bagaimana tugas berulang bekerja?** Saat Selesai ditekan, `complete_task()` menandai selesai lalu membuat salinan dengan tenggat berikutnya dari `next_due_date()`, semua dalam satu transaksi.
3. **Bagaimana menghindari duplikat tugas berulang bila Selesai ditekan dua kali?** Penyalinan hanya terjadi bila status sebelumnya belum selesai (`if not row["done"]`).
4. **Apa itu FOREIGN KEY dan ON DELETE CASCADE?** Subtugas terhubung ke tugas; saat tugas dihapus, subtugasnya ikut terhapus otomatis. `PRAGMA foreign_keys = ON` perlu dinyalakan di tiap koneksi SQLite.
5. **Bagaimana Urungkan bisa mengembalikan data?** Sebelum dihapus disimpan salinan (snapshot); Urungkan memasukkan lagi dengan id yang sama.
6. **Mengapa timer memakai `time.monotonic()`?** Jam monotonic tidak terpengaruh perubahan jam sistem dan menjaga akurasi walau interval Clock tidak tepat.
7. **Bagaimana tema bisa berubah semua layar sekaligus?** Warna disimpan sebagai properti aplikasi; kv mengikat (bind) ke properti itu, jadi saat nilainya berubah semua widget digambar ulang otomatis.
8. **Bagaimana streak dihitung?** Ambil tanggal-tanggal yang punya tugas selesai; hitung mundur hari berturut-turut dari hari ini (atau kemarin bila hari ini belum ada).
9. **Bagaimana pencarian aman dari SQL injection?** Parameter `?`, dan `%`/`_` di-escape; nama urutan dipetakan lewat daftar putih.
10. **Mengapa tanggal disimpan YYYY-MM-DD?** Urutan teks = urutan kronologis, mudah dibandingkan di SQL (`due_date < ?`).
11. **Apa fungsi migrasi database?** Menambah kolom baru tanpa menghapus data pengguna lama.
12. **Bagaimana backup menjaga data bila file rusak?** Seluruh isi divalidasi dulu; hanya bila valid, data diganti dalam satu transaksi. Jika gagal, rollback.
13. **Bagaimana aplikasi tahu sedang di Android?** `kivy.utils.platform`; di Android database di `user_data_dir`.
14. **Apa itu Buildozer / python-for-android?** Alat yang mengemas Python + Kivy + kode kita menjadi APK, lewat Android SDK/NDK.
15. **Bagaimana kamu menguji?** 58 tes `unittest` untuk logika/database/backup/migrasi, pemeriksaan statis kv-main, dan uji manual layar (sebutkan hanya yang sudah kamu lakukan).
16. **Apa keterbatasan aplikasi?** Backup tersimpan di folder aplikasi (di Android tidak mudah diakses langsung), belum ada notifikasi saat aplikasi tertutup, belum sinkronisasi antar perangkat. Rencana: notifikasi (plyer/pyjnius), ekspor ke penyimpanan bersama, cloud sync.
17. **Mengapa ada layar Detail terpisah?** Agar kartu daftar ringkas, sementara subtugas dan aksi lengkap ada di Detail.
18. **Apa beda `refresh()` dan `load()`?** `ListScreen.refresh()` membangun ulang seluruh daftar dari database; `DetailScreen.load(id)` mengisi satu tugas dan subtugasnya.

## 6. Tips
- Latih alur demo sampai lancar, lengkap dengan data contoh.
- Jangan menyebut fitur "sudah diuji" bila belum kamu jalankan sendiri.
- Bila ditanya bagian yang belum paham, tunjukkan lokasi kodenya dan jelaskan sejauh yang kamu tahu.
