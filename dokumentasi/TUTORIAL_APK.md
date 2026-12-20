# Tutorial: dari kode sampai menjadi aplikasi Android (APK)

Panduan ini untuk laptop Windows (langkah untuk macOS/Linux mirip). Kerjakan berurutan. **Jangan lompat ke build APK sebelum aplikasi berjalan baik di laptop**, karena error di laptop jauh lebih mudah diperbaiki.

> Catatan jujur: kode ini sudah lulus 58 tes otomatis (logika, database, dan pemeriksaan kecocokan `main.py` dengan `todo.kv`), tetapi **tampilan Kivy belum pernah dijalankan** oleh pembuatnya. Kemungkinan ada error kecil saat pertama dijalankan. Itu normal: salin pesan error lengkapnya ke Claude dan minta perbaikan. Begitu pula untuk build APK: workflow dan `buildozer.spec` belum pernah dijalankan.

---

## TAHAP 1 - Jalankan di laptop (wajib)

1. **Pasang Python 3.12** dari python.org. Saat instalasi centang **"Add python.exe to PATH"**. (Hindari Python 3.13 untuk Kivy 2.3.)
2. **Pasang Visual Studio Code** dan ekstensi *Python*.
3. Ekstrak `Aditya_Task_Manager.zip`, lalu di VS Code pilih **File > Open Folder** dan buka folder `Aditya_Task_Manager`.
4. Buka terminal (**Terminal > New Terminal**) dan jalankan:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   (Bila PowerShell menolak `activate`, jalankan sekali: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)
5. Jalankan tes otomatis. Hasil yang benar: `OK`
   ```
   python test_skenario.py
   ```
6. (Opsional) isi data contoh agar tampilan terlihat penuh:
   ```
   python dokumentasi/buat_data_contoh.py
   ```
7. Jalankan aplikasi:
   ```
   python main.py
   ```
   Jendela 400x780 piksel (meniru layar ponsel) akan terbuka.
8. Uji semua fitur memakai daftar di `dokumentasi/PANDUAN_PENGUJIAN_MANUAL.md`. Ambil screenshot (Win+Shift+S) dan simpan ke folder `screenshots/`.
9. **Bila ada error** di terminal: salin seluruh teks error (dari `Traceback` sampai baris terakhir), kirim ke Claude beserta nama layar yang sedang dibuka.

---

## TAHAP 2 - Build APK

Pilih SALAH SATU cara. **Cara A paling mudah** karena tidak butuh Linux.

### Cara A - GitHub Actions (disarankan, tanpa Linux)

1. Buat akun di github.com. Buat repository baru (mis. `aditya-task-manager`), **Public** atau Private.
2. Unggah seluruh isi folder proyek ke repository (tombol *Add file > Upload files*, tarik semua berkas dan folder, termasuk folder `.github` dan `assets`). Atau pakai Git:
   ```
   git init
   git add .
   git commit -m "Aditya Task Manager v2"
   git branch -M main
   git remote add origin https://github.com/USERNAME/aditya-task-manager.git
   git push -u origin main
   ```
   Pastikan folder `.github/workflows/build-apk.yml` ikut terunggah (folder berawalan titik kadang tersembunyi di Windows: aktifkan *View > Hidden items*).
3. Buka tab **Actions** di repository. Pilih workflow **Build APK** lalu klik **Run workflow** (atau otomatis berjalan setiap push).
4. Tunggu. Build pertama bisa **20-60 menit** (mengunduh Android SDK/NDK). Tanda hijau = sukses.
5. Klik run yang sukses, turun ke bagian **Artifacts**, unduh **aditya-task-manager-apk** (berbentuk ZIP berisi file `.apk`).
6. Bila gagal (tanda merah): buka run tersebut, klik langkah yang merah, salin ~50 baris log terakhir ke Claude untuk diperbaiki.

### Cara B - WSL2 (Ubuntu di dalam Windows)

1. Di PowerShell (Administrator): `wsl --install -d Ubuntu`, restart, lalu buat username/password Ubuntu.
2. Di terminal Ubuntu:
   ```
   sudo apt update
   sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev build-essential ccache
   python3 -m venv ~/bvenv && source ~/bvenv/bin/activate
   pip install --upgrade pip buildozer cython==0.29.36
   ```
3. Salin proyek ke dalam Linux (jangan build dari `/mnt/c`, sangat lambat dan sering error):
   ```
   cp -r /mnt/c/Users/NAMA_KAMU/Documents/Aditya_Task_Manager ~/atm
   cd ~/atm
   ```
4. Build (pertama kali 30-90 menit, perlu internet stabil):
   ```
   buildozer -v android debug
   ```
   Jawab `y` bila diminta. Hasil: `bin/adityataskmanager-2.0.0-arm64-v8a_armeabi-v7a-debug.apk`.
5. Salin ke Windows: `cp bin/*.apk /mnt/c/Users/NAMA_KAMU/Desktop/`

---

## TAHAP 3 - Pasang di HP

1. Kirim file `.apk` ke HP (kabel USB, WhatsApp ke diri sendiri, atau Google Drive).
2. Di HP buka file tersebut. Bila diminta, izinkan **"Instal aplikasi tidak dikenal"** untuk aplikasi pengelola file/browser yang kamu pakai.
3. Buka **Aditya Task Manager**. Layar pembuka biru akan muncul sebentar.
4. Uji ulang fitur di HP (Back, keyboard, tema, timer fokus, backup).
5. Lewat kabel USB (opsional): aktifkan *Opsi Pengembang > Debugging USB*, lalu `adb install -r namafile.apk` dan lihat log dengan `adb logcat | findstr python`.

Android bisa menampilkan peringatan "aplikasi tidak diverifikasi / Play Protect" untuk APK debug buatan sendiri. Itu wajar untuk aplikasi yang tidak lewat Play Store.

---

## Masalah yang sering terjadi

| Gejala | Penyebab umum | Solusi |
|---|---|---|
| `ModuleNotFoundError: kivy` | venv belum aktif / belum install | Aktifkan `.venv`, jalankan `pip install -r requirements.txt` |
| Jendela hitam atau error OpenGL | Driver grafis lama | Perbarui driver; coba `set KIVY_GL_BACKEND=angle_sdl2` lalu `python main.py` |
| Error di `todo.kv` (BuilderException) | Salah ketik/indentasi kv | Kirim pesan error ke Claude; jangan ubah indentasi manual |
| Teks tidak terlihat | Warna tema | Coba ganti tema di Pengaturan, laporkan layarnya |
| Build APK gagal "Aidl not found / license" | Lisensi SDK | `android.accept_sdk_license = True` sudah ada; ulangi build |
| Build APK gagal mengunduh | Internet putus | Ulangi; di WSL jalankan lagi `buildozer android debug` (melanjutkan) |
| APK terpasang tapi langsung tertutup | Error saat start di Android | Lihat `adb logcat`, kirim log ke Claude |
| Backup tidak terlihat di Android | Disimpan di folder privat aplikasi | Wajar: backup dipakai untuk Pulihkan di dalam aplikasi; di laptop ada di folder `backup/` |

---

## Checklist akhir sebelum dikumpulkan
- [ ] `python test_skenario.py` menghasilkan OK
- [ ] Semua item `PANDUAN_PENGUJIAN_MANUAL.md` dicentang di laptop
- [ ] Screenshot asli ada di `screenshots/`
- [ ] APK terpasang dan berjalan di HP; screenshot dari HP
- [ ] Laporan diperbarui dengan hasil nyata (jangan menulis pengujian yang belum dilakukan)
- [ ] Kamu sudah bisa menjelaskan alur kode (baca `PANDUAN_FINAL_PROJECT.md`)
