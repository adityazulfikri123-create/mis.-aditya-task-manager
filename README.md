# Aditya Task Manager v2.0 (Final Project)

Aplikasi manajemen tugas kuliah berbasis **Python 3 + Kivy + SQLite**, dapat dijalankan di laptop dan dikemas menjadi **APK Android** (Buildozer).
Pembuat: Aditya Zulpikri (NPM 24130030), Informatika.

## Fitur
**Inti:** tambah, ubah, hapus (dengan konfirmasi), selesai/buka lagi, filter, penghitung, SQLite, validasi.
**Final project:**
- Beranda pintar: sapaan sesuai jam + nama, tanggal, ringkasan "jatuh tempo hari ini / terlambat"
- Prioritas berwarna, pencarian, 3 mode urut, hapus semua yang selesai
- Layar Detail tugas dengan **subtugas** (checklist) dan bilah progres
- **Tugas berulang** (harian/mingguan/bulanan): saat selesai otomatis dibuat tugas berikutnya
- **Urungkan hapus** (toast "Urungkan", subtugas ikut kembali)
- **Mode Fokus** (timer 15/25/45 menit, ring animasi, sesi tercatat, bisa ditautkan ke tugas)
- **Statistik**: total, terlambat, streak hari beruntun, menit fokus, grafik batang 7 hari, per mata kuliah
- **Tema Gelap/Terang** (tersimpan), nama panggilan, **backup/pulihkan JSON**
- Navigasi bawah 4 tab, tombol Back Android, migrasi otomatis database lama

## Menjalankan di laptop
```
python -m venv .venv
.venv\Scripts\activate        (Windows)   atau   source .venv/bin/activate
pip install -r requirements.txt
python test_skenario.py       # tes otomatis (harus OK)
python dokumentasi/buat_data_contoh.py   # opsional: data demo
python main.py
```
Membuat APK Android: lihat `dokumentasi/TUTORIAL_APK.md`.

## Struktur
| Berkas | Peran |
|---|---|
| main.py | Tampilan/kontroler: 6 layar, popup, toast, navigasi, tema |
| todo.kv | Tata letak dan gaya Kivy |
| logic.py | Validasi dan fungsi murni (tanggal ulang, streak, timer, sapaan) |
| database.py | Seluruh SQLite (tugas, subtugas, sesi fokus, pengaturan, backup) |
| backup.py | Ekspor/impor JSON |
| theme.py | Palet warna Gelap/Terang |
| test_skenario.py | 58 tes otomatis |
| buildozer.spec, .github/workflows | Konfigurasi build APK |
| assets/ | Ikon dan layar pembuka |
| dokumentasi/ | Tutorial APK, panduan final project, uji manual, skrip pembantu |

## Status verifikasi (jujur)
- **Teruji otomatis (58 tes lulus):** logic, database, backup, migrasi, plus pemeriksaan statis kecocokan `main.py` dan `todo.kv`.
- **Belum dijalankan:** tampilan Kivy dan build APK (lingkungan penyusun tidak bisa memasang Kivy/Android SDK). Jalankan sesuai `TUTORIAL_APK.md`; bila ada error, kirim pesan error-nya untuk diperbaiki.
