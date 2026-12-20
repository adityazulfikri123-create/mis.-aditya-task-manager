"""Mengisi database dengan DATA CONTOH untuk demo/screenshot.

Pemakaian:  python dokumentasi/buat_data_contoh.py [jalur_db]
Bawaan jalur_db = todo.db di folder proyek. Data lama pada berkas itu DIHAPUS.
"""
import os
import sqlite3
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from database import TaskRepository   # noqa: E402
from logic import validate_task       # noqa: E402

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "todo.db")
if os.path.exists(path):
    os.remove(path)
repo = TaskRepository(path)
hari = date.today()
iso = lambda n: (hari + timedelta(days=n)).isoformat()

a = repo.add(*validate_task("Final Project Pemrograman Mobile", "Pemrograman Mobile", iso(3),
                            "Aplikasi Android Aditya Task Manager + laporan.", "Tinggi", "Tidak"))
for s in ("Uji aplikasi di laptop", "Build APK", "Ambil screenshot", "Susun laporan"):
    repo.add_subtask(a, s)
repo.set_subtask_done(repo.list_subtasks(a)[0]["id"], True)
repo.set_subtask_done(repo.list_subtasks(a)[1]["id"], True)
repo.add(*validate_task("Kuis Basis Data Bab 4", "Basis Data", iso(1), "Normalisasi sampai 3NF.", "Sedang"))
repo.add(*validate_task("Resume jurnal jaringan", "Jaringan Komputer", iso(-2), "Minimal 2 halaman.", "Sedang"))
repo.add(*validate_task("Latihan soal Kalkulus", "Kalkulus", iso(0), "", "Rendah", "Harian"))
repo.add(*validate_task("Rapat kelompok", "Manajemen Proyek", iso(6), "Bahas pembagian tugas.", "Sedang", "Mingguan"))
# beberapa tugas selesai pada hari-hari sebelumnya (untuk grafik dan streak)
for k, offset in enumerate([-6, -5, -3, -2, -1, -1, 0]):
    t = repo.add(*validate_task(f"Tugas selesai {k + 1}", "Basis Data" if k % 2 else "Kalkulus", iso(offset), "", "Sedang"))
    repo.set_done(t, True)
    con = sqlite3.connect(path)
    con.execute("UPDATE tasks SET completed_at=? WHERE id=?", (iso(offset) + " 14:00:00", t))
    con.commit(); con.close()
repo.add_focus_session(25, a)
repo.add_focus_session(25, a)
repo.add_focus_session(15)
print("Data contoh dibuat di", os.path.abspath(path))
