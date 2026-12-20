# Panduan Memahami dan Menjelaskan Aditya Task Manager

Dokumen belajar untuk presentasi. Bahasa dibuat sederhana. Ingat catatan penilaian dosen: *mahasiswa harus dapat menjelaskan kode yang ditulis*. Baca pelan-pelan sambil membuka kodenya di Visual Studio Code.

> Status jujur: logika (logic.py) dan database (database.py) sudah diuji otomatis (37 tes lulus). Tampilan Kivy (main.py, todo.kv) belum pernah dijalankan saat dokumen ini dibuat. Jalankan `python main.py` sebelum presentasi dan ikuti `PANDUAN_PENGUJIAN_MANUAL.md`. Jangan mengatakan di depan dosen bahwa semua tampilan sudah diuji bila belum.

## 1. Gambaran besar dalam 30 detik
Aplikasi ini mencatat tugas kuliah. Pengguna mengisi form, data divalidasi, disimpan di SQLite, lalu ditampilkan sebagai kartu. Kodenya dibagi tiga lapis agar rapi:

| Lapis | Berkas | Tugasnya |
|---|---|---|
| Tampilan | main.py + todo.kv | Menampilkan layar, menerima ketukan |
| Logika | logic.py | Mengecek input benar atau salah |
| Data | database.py | Membaca/menulis SQLite |

Alur: **pengguna mengisi form → validate_task() → TaskRepository → todo.db → refresh() menampilkan ulang.**

## 1b. Fitur tambahan (sebutkan sebagai nilai lebih)
| Fitur | Cara kerja singkat |
|---|---|
| Prioritas | Kolom `priority` (0 rendah, 1 sedang, 2 tinggi); warna kartu mengikuti prioritas |
| Pencarian | `WHERE title LIKE ? OR course LIKE ? OR description LIKE ?`; karakter `%` dan `_` di-escape agar dicari apa adanya |
| Urutan | Tombol bergantian Tenggat / Prioritas / Terbaru; nama urutan dipetakan lewat daftar putih ke `ORDER BY` (aman dari injeksi) |
| Hapus yang selesai | `DELETE ... WHERE done=1`, didahului popup konfirmasi |
| Statistik | `repo.stats()` memakai `COUNT`, `SUM`, `GROUP BY course`; persentase dihitung `percent()` |
| Migrasi | Database lama tanpa kolom `priority` otomatis ditambah lewat `ALTER TABLE` |

## 2. Fungsi setiap berkas
- **database.py**: kelas `TaskRepository`. Berisi `add`, `update`, `delete`, `set_done`, `get`, `list_tasks`, `count_pending`, `count_all`. Juga `DatabaseError`, kesalahan khusus database.
- **logic.py**: `validate_task` (cek input), `filter_to_done` (ubah label filter jadi angka), `describe_due` (teks "5 hari lagi"/"terlambat"), `ValidationError`.
- **main.py**: kelas Kivy. `AdityaTaskManagerApp` (aplikasi utama), `ListScreen` (layar daftar), `FormScreen` (form tambah/ubah), `TaskCard` (satu kartu), `ConfirmDeletePopup` (popup hapus), `MessagePopup` (popup pesan), `RoundButton`, `FormInput`.
- **todo.kv**: bahasa tata letak Kivy. Mengatur posisi, warna, ukuran, dan tombol memanggil fungsi apa.
- **test_skenario.py**: tes otomatis. **requirements.txt**: daftar library (kivy). **todo.db**: file database.

## 3. Bagian penting kode
**database.py**
- `_connection()` membuka koneksi SQLite, otomatis `commit` bila sukses, `rollback` bila gagal, dan selalu menutup koneksi. Kesalahan SQLite diubah menjadi `DatabaseError` supaya pesannya bisa ditampilkan.
- `SCHEMA` = perintah `CREATE TABLE IF NOT EXISTS tasks ...`. Dijalankan di `__init__`, jadi tabel otomatis dibuat.
- Semua query memakai `?` (parameter), contoh `INSERT ... VALUES (?, ?, ?, ?)`, supaya teks pengguna tidak bisa menyusup sebagai perintah SQL.

**logic.py**
- `validate_task` membersihkan spasi (`strip`), lalu memeriksa berurutan: judul kosong, judul > 100, mata kuliah kosong, mata kuliah > 60, tanggal kosong, format tanggal, deskripsi > 300. Bila salah, `raise ValidationError("pesan")`.
- Tanggal diperiksa dengan `datetime.strptime(due_date, "%Y-%m-%d")`. Karena ini membaca kalender sungguhan, `2026-02-30` ditolak.

**main.py**
- `build()` menentukan lokasi `todo.db` (folder aplikasi di komputer, `user_data_dir` di Android), membuat `TaskRepository`, memuat `todo.kv`.
- `ListScreen.refresh()` adalah jantung tampilan: ambil data dari database, hapus kartu lama, buat kartu baru, perbarui angka belum selesai.
- `FormScreen.load()` mengosongkan form (tambah) atau mengisinya (ubah). `FormScreen.save()` memvalidasi lalu memanggil `add` atau `update`.
- `ask_delete()` membuka popup; `delete_task()` baru dipanggil bila tombol Hapus di popup ditekan.

## 4. Alur aplikasi dari dibuka sampai dipakai
1. `python main.py` → `AdityaTaskManagerApp().run()` → `build()`.
2. Database dibuka/dibuat, `todo.kv` dimuat, muncul `ListScreen`.
3. `on_pre_enter` memanggil `refresh()` → kartu dan angka tampil.
4. Pengguna mengetuk tombol → kv memanggil fungsi (mis. `app.open_form()`).
5. Setelah simpan/hapus/selesai → `refresh()` lagi.

## 5. Bagaimana tugas disimpan di SQLite
Saat Simpan Tugas ditekan dan validasi lolos, `repo.add(...)` menjalankan `INSERT` ke tabel `tasks`, lalu `commit`. Data tertulis di file `todo.db` di disk, jadi tidak hilang saat aplikasi ditutup. Saat aplikasi dibuka lagi, `list_tasks()` menjalankan `SELECT` dan data muncul kembali.

## 6. Mengubah dan menghapus
- **Ubah:** tombol Ubah → `open_form(task_id)` → `repo.get(id)` mengambil data → `FormScreen.load(task)` mengisi form. Saat Simpan, karena `task_id` ada, yang dipanggil `repo.update(...)` (perintah `UPDATE ... WHERE id=?`).
- **Hapus:** tombol Hapus → `ask_delete()` → popup. **Batal** hanya menutup popup (data tidak disentuh). **Hapus** di popup → `confirm()` → `delete_task()` → `DELETE ... WHERE id=?`.
- **Selesai:** `set_done(id, True/False)` mengubah kolom `done` (1/0).

## 7. Filter
Tiga tombol memanggil `set_filter('Semua' | 'Belum Selesai' | 'Selesai')`. `filter_to_done` mengubahnya menjadi `None`, `0`, atau `1`. Lalu `list_tasks(done)` menambahkan `WHERE done=?` bila bukan None. Urutan: `ORDER BY done ASC, due_date ASC` (belum selesai dulu, tenggat terdekat dulu). Format tanggal YYYY-MM-DD dipilih karena urutan teksnya sama dengan urutan tanggal.

## 8. Validasi input
Aturan ada di satu fungsi (`validate_task`) supaya mudah diuji dan tidak tercecer di tampilan. Bila gagal, pesan ditampilkan di form (`error_text`) dan isian tidak dihapus.

## 9. Pengujian
Tes memakai `unittest`. Setiap tes membuat database sementara (`tempfile`), jadi tidak mengganggu `todo.db` asli. Skenario dosen ada di `test_skenario_minimal_lengkap`: tambah 2 → ubah tenggat → tandai selesai → buka database baru (meniru tutup-buka) → cek data. Yang BELUM diuji otomatis: tampilan Kivy (hanya dicek statis: sintaks dan kecocokan nama).

## 10. Kivy singkat
Kivy adalah library Python untuk aplikasi dengan layar sentuh. **Widget** = komponen (Label, Button). **Layout** = pengatur posisi (BoxLayout vertikal/horizontal). **Screen/ScreenManager** = pindah-pindah layar. **Property** (StringProperty dll.) = variabel yang bila berubah, tampilan ikut berubah otomatis. **File .kv** = deskripsi tampilan agar kode Python tidak penuh urusan tata letak. `app.xxx()` di kv memanggil method pada kelas aplikasi; `root` merujuk widget induk aturan itu.

## 11. Python singkat (yang dipakai di sini)
Fungsi (`def`), kelas dan method, `try/except` untuk menangkap kesalahan, `raise` untuk melempar kesalahan, dictionary (`task["title"]`), list comprehension, f-string, modul `datetime`, `sqlite3`, `unittest`, `with` (menutup resource otomatis).

## 12. SQLite singkat
SQLite = database dalam satu file, tanpa server, bawaan Python (`import sqlite3`). Data disimpan di tabel berisi baris dan kolom. Perintah dasar: `INSERT` (tambah), `SELECT` (baca), `UPDATE` (ubah), `DELETE` (hapus). `PRIMARY KEY AUTOINCREMENT` membuat id unik otomatis.

## 13. Pertanyaan yang mungkin ditanyakan dosen
1. **Mengapa kode dipisah jadi beberapa berkas?** Agar tiap bagian punya satu tugas: tampilan, logika, data. Lebih mudah dibaca, diuji, dan diperbaiki; sesuai petunjuk soal.
2. **Apa fungsi `todo.kv`?** Menyimpan tata letak dan gaya tampilan Kivy agar terpisah dari kode Python.
3. **Bagaimana data tidak hilang saat aplikasi ditutup?** Data ditulis ke file SQLite `todo.db` di disk, bukan hanya di memori.
4. **Kapan tabel dibuat?** Saat `TaskRepository` dibuat, lewat `CREATE TABLE IF NOT EXISTS`; bila sudah ada, tidak diulang.
5. **Apa itu `?` pada query?** Parameter. Nilai dikirim terpisah dari perintah SQL sehingga aman dari SQL injection dan teks aneh (misalnya tanda kutip).
6. **Bagaimana validasi tanggal bekerja?** `datetime.strptime` dengan format `%Y-%m-%d`. Bila tidak cocok atau tanggal tidak ada di kalender (30 Februari), muncul `ValueError`, yang diubah menjadi `ValidationError`.
7. **Apa beda `ValidationError` dan `DatabaseError`?** Pertama: kesalahan input pengguna. Kedua: kesalahan penyimpanan/SQLite. Keduanya ditangkap dan pesannya ditampilkan.
8. **Bagaimana konfirmasi hapus bekerja?** Tombol Hapus di kartu hanya membuka popup. Data baru dihapus saat tombol Hapus di popup ditekan; Batal hanya menutup popup.
9. **Apa fungsi `refresh()`?** Membaca ulang database dan membangun ulang daftar serta angka penghitung, agar tampilan selalu sama dengan isi database.
10. **Bagaimana filter bekerja?** Label tombol diubah `filter_to_done` menjadi None/0/1, lalu dipakai pada `WHERE done=?`.
11. **Bagaimana jumlah tugas belum selesai dihitung?** `SELECT COUNT(*) FROM tasks WHERE done=0`, hasilnya disimpan di `pending_count` dan tampil di kartu ringkasan.
12. **Bagaimana form tambah dan ubah memakai satu layar?** `FormScreen.task_id` kosong (None) berarti tambah; berisi id berarti ubah. Saat simpan dipilih `add` atau `update`.
13. **Mengapa tanggal disimpan sebagai teks YYYY-MM-DD?** Mudah diurutkan karena urutan teks sama dengan urutan tanggal, dan mudah dibaca.
14. **Apa itu ScreenManager?** Pengelola beberapa layar dan perpindahannya. Di sini ada layar `list` dan `form`.
15. **Bagaimana Anda menguji aplikasi?** Tes otomatis `unittest` untuk logika dan database (37 tes), termasuk skenario minimal dosen; lalu uji manual tampilan sesuai daftar. (Sebutkan hanya yang benar-benar sudah dikerjakan.)
16. **Apa yang terjadi bila database tidak bisa dibuka?** `TaskRepository` melempar `DatabaseError`; `build()` menangkapnya dan menampilkan pesan, bukan crash tanpa keterangan.
17. **Mengapa lokasi database berbeda di Android?** Folder aplikasi di Android tidak bisa ditulis; Kivy menyediakan `user_data_dir` untuk data aplikasi.
18. **Apa itu `Property` di Kivy?** Variabel yang bisa diamati; saat nilainya berubah, bagian kv yang memakainya diperbarui otomatis.
19. **Bagaimana menandai tugas selesai?** Kolom `done` diubah menjadi 1 lewat `set_done`; kartu lalu tampil redup dan tercoret setelah `refresh()`.
20. **Fitur apa yang Anda tambahkan di luar soal, dan mengapa?** Prioritas, pencarian, pengurutan, hapus yang selesai, dan statistik, agar aplikasi lebih berguna saat tugas banyak.
21. **Mengapa nama urutan tidak langsung dimasukkan ke SQL?** Karena `ORDER BY` tidak bisa memakai parameter `?`; maka dipakai daftar putih (dictionary) sehingga hanya pilihan yang dikenal yang dapat dipakai.
22. **Apa yang terjadi bila database lama dipakai di versi baru?** Saat `TaskRepository` dibuat, kolom `priority` dicek lewat `PRAGMA table_info`; bila belum ada, ditambah dengan `ALTER TABLE` dan data lama tetap utuh.
23. **Apa kekurangan aplikasi ini dan rencana perbaikannya?** Tanggal masih diketik (bisa diganti date picker), belum ada pencarian dan pengingat, belum diuji di Android (rencana: Buildozer).

## 14. Tips presentasi
- Mulai dari alur 5 langkah (bagian 4), lalu tunjukkan satu fitur dari layar sampai database.
- Siapkan demo skenario dosen: tambah 2 tugas, ubah tenggat, tandai selesai, tutup-buka aplikasi.
- Bila ditanya sesuatu yang belum Anda pahami, katakan jujur dan tunjukkan bagian kodenya; lebih baik daripada menebak.
