# Daftar uji manual antarmuka v2 (setelah `python main.py` berjalan)

Centang saat dilakukan. Ambil screenshot pada butir bertanda (SS). Isi data contoh dulu bila perlu:
`python dokumentasi/buat_data_contoh.py`

## Dasar (wajib dosen)
- [ ] Database kosong (hapus todo.db) -> "Belum ada tugas" (SS)
- [ ] Tambah tugas valid -> kartu muncul, angka "belum selesai" bertambah
- [ ] Judul kosong -> pesan "Judul tugas wajib diisi." (SS); isian lain tidak hilang
- [ ] Tanggal "31-12-2026" ditolak; tombol "Hari ini" mengisi tanggal
- [ ] Ubah tugas: form terisi, perubahan tersimpan
- [ ] Selesai / Buka lagi bekerja, angka berubah
- [ ] Filter Semua / Belum Selesai / Selesai
- [ ] Hapus -> popup -> Batal (tetap) -> Hapus (hilang) (SS popup)
- [ ] Tutup lalu buka lagi aplikasi: data masih ada

## Fitur final project
- [ ] Sapaan sesuai jam dan nama (setelah mengisi nama di Pengaturan) dan ringkasan harian di beranda (SS)
- [ ] Prioritas tampil berwarna di kartu; pencarian; tombol Urut (3 mode); Hapus yang selesai
- [ ] Detail: tombol Detail di kartu membuka layar detail (SS)
- [ ] Subtugas: tambah, centang (OK), hapus (X); progres bar di detail dan di kartu
- [ ] Pengulangan: buat tugas "Harian/Mingguan", tekan Selesai -> toast "Tugas berulang dibuat untuk ..." dan tugas baru muncul
- [ ] Urungkan: hapus tugas -> toast "Tugas dihapus" -> ketuk "Urungkan" -> tugas kembali beserta subtugasnya
- [ ] Fokus: pilih 15/25/45 menit, Mulai, Jeda, Reset; ring berkurang; (untuk uji cepat ubah sementara menit di kode) setelah selesai muncul popup dan angka menit bertambah (SS)
- [ ] Tombol "Fokus" di Detail menautkan tugas pada layar Fokus
- [ ] Statistik: angka, streak, grafik 7 hari, per mata kuliah (SS)
- [ ] Pengaturan: ganti tema Terang/Gelap -> seluruh layar berubah; tema bertahan setelah aplikasi ditutup-buka (SS tema terang)
- [ ] Ekspor backup lalu hapus beberapa tugas lalu Pulihkan -> data kembali
- [ ] Bilah navigasi bawah berpindah antar 4 tab; hilang di layar Form/Detail
- [ ] Tombol Back/Esc: dari Form/Detail kembali, dari tab lain ke Tugas
