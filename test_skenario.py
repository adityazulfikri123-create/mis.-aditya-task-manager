"""Pengujian otomatis Aditya Task Manager.

Menguji lapisan logika (logic.py) dan akses data (database.py) secara nyata.
Antarmuka Kivy (main.py, todo.kv) TIDAK dijalankan di sini; untuk itu tersedia
pemeriksaan statis (TestKonsistensiAntarmuka) dan daftar uji manual di README.

Jalankan: python test_skenario.py
"""
import ast
import os
import re
import tempfile
import unittest
from datetime import date

from database import DatabaseError, TaskRepository
from datetime import date
from logic import (MAX_DESC, MAX_TITLE, ValidationError, describe_due,
                   filter_to_done, next_sort, percent, priority_to_label,
                   validate_task)

BASE = os.path.dirname(os.path.abspath(__file__))


class DasarDB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "uji.db")
        self.repo = TaskRepository(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def tambah(self, judul="Laporan", mk="Basis Data", tgl="2026-12-01", desk=""):
        return self.repo.add(*validate_task(judul, mk, tgl, desk))


class TestSkenarioMinimal(DasarDB):
    """Skenario uji minimal dari dosen."""

    def test_skenario_minimal_lengkap(self):
        a = self.tambah("Tugas A", "Pemrograman Mobile", "2026-12-01")
        b = self.tambah("Tugas B", "Basis Data", "2026-12-05")
        self.assertEqual(self.repo.count_all(), 2)           # 2 tugas
        self.repo.update(a, "Tugas A", "Pemrograman Mobile", "2026-12-20", "")
        self.repo.set_done(b, True)                          # satu selesai
        repo2 = TaskRepository(self.path)                    # tutup-buka
        self.assertEqual(repo2.get(a)["due_date"], "2026-12-20")
        self.assertEqual(repo2.get(b)["done"], 1)
        self.assertEqual(repo2.count_pending(), 1)
        self.assertEqual(repo2.count_all(), 2)


class TestFitur(DasarDB):
    def test_tambah_valid(self):
        tid = self.tambah("Kuis", "Jaringan", "2026-11-30", "Bab 1-3")
        t = self.repo.get(tid)
        self.assertEqual((t["title"], t["course"], t["due_date"],
                          t["description"], t["done"]),
                         ("Kuis", "Jaringan", "2026-11-30", "Bab 1-3", 0))

    def test_ubah_tugas(self):
        tid = self.tambah()
        self.assertTrue(self.repo.update(tid, "Baru", "Kalkulus", "2027-01-02", "x"))
        t = self.repo.get(tid)
        self.assertEqual((t["title"], t["course"]), ("Baru", "Kalkulus"))

    def test_ubah_id_tidak_ada(self):
        self.assertFalse(self.repo.update(999, "a", "b", "2026-01-01", ""))

    def test_hapus_setelah_konfirmasi(self):
        tid = self.tambah()
        self.assertTrue(self.repo.delete(tid))
        self.assertIsNone(self.repo.get(tid))

    def test_batal_hapus_data_tetap(self):
        # Batal = delete() tidak dipanggil oleh popup; data harus tetap ada.
        tid = self.tambah()
        self.assertIsNotNone(self.repo.get(tid))
        self.assertEqual(self.repo.count_all(), 1)

    def test_tandai_selesai_dan_buka_lagi(self):
        tid = self.tambah()
        self.repo.set_done(tid, True)
        self.assertEqual(self.repo.get(tid)["done"], 1)
        self.repo.set_done(tid, False)
        self.assertEqual(self.repo.get(tid)["done"], 0)

    def test_filter_dan_penghitung(self):
        a = self.tambah("A", tgl="2026-12-03")
        b = self.tambah("B", tgl="2026-12-02")
        c = self.tambah("C", tgl="2026-12-01")
        self.repo.set_done(c, True)
        semua = self.repo.list_tasks(filter_to_done("Semua"))
        belum = self.repo.list_tasks(filter_to_done("Belum Selesai"))
        selesai = self.repo.list_tasks(filter_to_done("Selesai"))
        self.assertEqual(len(semua), 3)
        self.assertEqual([t["title"] for t in belum], ["B", "A"])  # urut tenggat
        self.assertEqual([t["title"] for t in selesai], ["C"])
        self.assertEqual(self.repo.count_pending(), 2)
        self.repo.set_done(a, True)
        self.assertEqual(self.repo.count_pending(), 1)

    def test_daftar_kosong(self):
        self.assertEqual(self.repo.list_tasks(), [])
        self.assertEqual(self.repo.count_pending(), 0)

    def test_data_bertahan_setelah_buka_ulang(self):
        self.tambah("Bertahan")
        self.assertEqual(TaskRepository(self.path).list_tasks()[0]["title"],
                         "Bertahan")

    def test_input_berbahaya_tersimpan_sebagai_teks(self):
        judul = "x'); DROP TABLE tasks;--"
        self.tambah(judul)
        self.assertEqual(self.repo.list_tasks()[0]["title"], judul)
        self.assertEqual(self.repo.count_all(), 1)

    def test_kesalahan_database_dibungkus(self):
        bad = os.path.join(self.tmp.name, "tidak", "ada", "x.db")
        with self.assertRaises(DatabaseError):
            TaskRepository(bad)


class TestFiturTambahan(DasarDB):
    """Fitur di luar soal: prioritas, pencarian, urutan, statistik, hapus selesai."""

    def test_prioritas_tersimpan_dan_diubah(self):
        tid = self.repo.add(*validate_task("A", "MK", "2026-12-01", "", "Tinggi"))
        self.assertEqual(self.repo.get(tid)["priority"], 2)
        self.repo.update(tid, "A", "MK", "2026-12-01", "", 0)
        self.assertEqual(priority_to_label(self.repo.get(tid)["priority"]), "Rendah")

    def test_prioritas_bawaan_sedang(self):
        self.assertEqual(self.repo.get(self.tambah())["priority"], 1)

    def test_pencarian(self):
        self.tambah("Laporan Praktikum", "Pemrograman Mobile", desk="Kivy")
        self.tambah("Kuis Bab 4", "Basis Data")
        self.assertEqual(len(self.repo.list_tasks(keyword="laporan")), 1)   # tanpa beda huruf
        self.assertEqual(len(self.repo.list_tasks(keyword="basis")), 1)     # mata kuliah
        self.assertEqual(len(self.repo.list_tasks(keyword="kivy")), 1)      # deskripsi
        self.assertEqual(len(self.repo.list_tasks(keyword="tidakada")), 0)
        self.assertEqual(len(self.repo.list_tasks(keyword="  ")), 2)        # kosong = semua

    def test_pencarian_karakter_khusus(self):
        self.tambah("Diskon 100% benar", "MK")
        self.tambah("Judul biasa", "MK")
        self.assertEqual(len(self.repo.list_tasks(keyword="%")), 1)  # % bukan wildcard
        self.assertEqual(len(self.repo.list_tasks(keyword="_")), 0)

    def test_pencarian_digabung_filter(self):
        a = self.tambah("Tugas satu", "MK")
        self.tambah("Tugas dua", "MK")
        self.repo.set_done(a, True)
        self.assertEqual(len(self.repo.list_tasks(1, "tugas")), 1)
        self.assertEqual(len(self.repo.list_tasks(0, "tugas")), 1)

    def test_urutan(self):
        a = self.repo.add(*validate_task("A", "MK", "2026-12-09", "", "Rendah"))
        b = self.repo.add(*validate_task("B", "MK", "2026-12-08", "", "Tinggi"))
        c = self.repo.add(*validate_task("C", "MK", "2026-12-07", "", "Sedang"))
        judul = lambda s: [t["title"] for t in self.repo.list_tasks(sort=s)]
        self.assertEqual(judul("Tenggat"), ["C", "B", "A"])
        self.assertEqual(judul("Prioritas"), ["B", "C", "A"])
        self.assertEqual(judul("Terbaru"), ["C", "B", "A"])
        with self.assertRaises(ValueError):
            self.repo.list_tasks(sort="x; DROP TABLE tasks")

    def test_siklus_urutan(self):
        self.assertEqual(next_sort("Tenggat"), "Prioritas")
        self.assertEqual(next_sort("Prioritas"), "Terbaru")
        self.assertEqual(next_sort("Terbaru"), "Tenggat")
        self.assertEqual(next_sort("aneh"), "Tenggat")

    def test_hapus_semua_selesai(self):
        a = self.tambah("A")
        b = self.tambah("B")
        c = self.tambah("C")
        self.repo.set_done(a, True)
        self.repo.set_done(b, True)
        self.assertEqual(self.repo.delete_done(), 2)
        self.assertEqual([t["title"] for t in self.repo.list_tasks()], ["C"])
        self.assertEqual(self.repo.delete_done(), 0)

    def test_statistik(self):
        self.repo.add(*validate_task("A", "Basis Data", "2026-11-01", "", "Tinggi"))  # terlambat
        b = self.repo.add(*validate_task("B", "Basis Data", "2026-12-30", "", "Sedang"))
        self.repo.add(*validate_task("C", "Jaringan", "2026-12-30", "", "Rendah"))
        self.repo.set_done(b, True)
        s = self.repo.stats("2026-11-19")
        self.assertEqual((s["total"], s["done"], s["pending"]), (3, 1, 2))
        self.assertEqual(s["overdue"], 1)
        self.assertEqual(s["high_pending"], 1)
        self.assertEqual(s["by_course"][0], ("Basis Data", 2, 1))
        self.assertEqual(percent(1, 3), 33)

    def test_statistik_kosong(self):
        s = self.repo.stats("2026-11-19")
        self.assertEqual((s["total"], s["done"], s["by_course"]), (0, 0, []))
        self.assertEqual(percent(0, 0), 0)

    def test_migrasi_database_lama(self):
        import sqlite3
        lama = os.path.join(self.tmp.name, "lama.db")
        con = sqlite3.connect(lama)
        con.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "title TEXT NOT NULL, course TEXT NOT NULL, due_date TEXT NOT NULL, "
                    "description TEXT NOT NULL DEFAULT '', done INTEGER NOT NULL DEFAULT 0, "
                    "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        con.execute("INSERT INTO tasks (title, course, due_date) VALUES ('Lama','MK','2026-12-01')")
        con.commit(); con.close()
        repo = TaskRepository(lama)
        self.assertEqual(repo.list_tasks()[0]["priority"], 1)   # data lama utuh
        repo.add("Baru", "MK", "2026-12-02", "", 2)             # kolom baru berfungsi
        self.assertEqual(repo.count_all(), 2)


class TestVersi2(DasarDB):
    """Fitur final project: subtugas, pengulangan, fokus, pengaturan, backup, dll."""

    def test_next_due_date(self):
        from logic import next_due_date
        self.assertEqual(next_due_date("2026-12-31", "daily"), "2027-01-01")
        self.assertEqual(next_due_date("2026-12-25", "weekly"), "2027-01-01")
        self.assertEqual(next_due_date("2026-12-15", "monthly"), "2027-01-15")
        self.assertEqual(next_due_date("2026-01-31", "monthly"), "2026-02-28")
        self.assertEqual(next_due_date("2028-01-31", "monthly"), "2028-02-29")
        self.assertIsNone(next_due_date("2026-12-31", "none"))

    def test_validasi_pengulangan(self):
        self.assertEqual(validate_task("A", "B", "2026-12-31", "", "Sedang", "Mingguan")[5], "weekly")
        with self.assertRaises(ValidationError):
            validate_task("A", "B", "2026-12-31", "", "Sedang", "Tahunan")

    def test_tugas_berulang_membuat_berikutnya(self):
        tid = self.repo.add(*validate_task("Rutin", "MK", "2026-12-01", "x", "Tinggi", "Mingguan"))
        hasil = self.repo.complete_task(tid)
        self.assertTrue(hasil["found"])
        self.assertEqual(hasil["next_due"], "2026-12-08")
        baru = self.repo.get(hasil["next_id"])
        self.assertEqual((baru["title"], baru["done"], baru["priority"], baru["repeat"]),
                         ("Rutin", 0, 2, "weekly"))
        self.assertEqual(self.repo.get(tid)["done"], 1)
        self.assertEqual(self.repo.count_all(), 2)

    def test_selesai_dua_kali_tidak_menggandakan(self):
        tid = self.repo.add(*validate_task("Rutin", "MK", "2026-12-01", "", "Sedang", "Harian"))
        self.repo.complete_task(tid)
        self.assertIsNone(self.repo.complete_task(tid)["next_id"])
        self.assertEqual(self.repo.count_all(), 2)

    def test_tugas_biasa_tidak_membuat_berikutnya(self):
        tid = self.tambah()
        self.assertIsNone(self.repo.complete_task(tid)["next_id"])
        self.assertFalse(self.repo.complete_task(999)["found"])

    def test_waktu_selesai_tercatat(self):
        tid = self.tambah()
        self.assertIsNone(self.repo.get(tid)["completed_at"])
        self.repo.set_done(tid, True)
        self.assertIsNotNone(self.repo.get(tid)["completed_at"])
        self.repo.set_done(tid, False)
        self.assertIsNone(self.repo.get(tid)["completed_at"])

    def test_subtugas(self):
        from logic import validate_subtask
        tid = self.tambah()
        a = self.repo.add_subtask(tid, validate_subtask(" Riset "))
        self.repo.add_subtask(tid, "Tulis")
        self.repo.set_subtask_done(a, True)
        t = self.repo.get(tid)
        self.assertEqual((t["sub_total"], t["sub_done"]), (2, 1))
        self.assertEqual([s["title"] for s in self.repo.list_subtasks(tid)], ["Riset", "Tulis"])
        self.repo.delete_subtask(a)
        self.assertEqual(self.repo.get(tid)["sub_total"], 1)
        with self.assertRaises(ValidationError):
            validate_subtask("  ")
        with self.assertRaises(DatabaseError):
            self.repo.add_subtask(999, "x")

    def test_hapus_tugas_menghapus_subtugas(self):
        tid = self.tambah()
        self.repo.add_subtask(tid, "a")
        self.repo.delete(tid)
        self.assertEqual(self.repo.list_subtasks(tid), [])

    def test_urungkan_hapus(self):
        tid = self.tambah("Penting")
        self.repo.add_subtask(tid, "langkah 1")
        self.repo.set_done(tid, True)
        snap = self.repo.snapshot(tid)
        self.repo.delete(tid)
        self.assertIsNone(self.repo.get(tid))
        self.repo.restore(snap)
        t = self.repo.get(tid)
        self.assertEqual((t["title"], t["done"], t["sub_total"]), ("Penting", 1, 1))

    def test_hitung_jatuh_tempo(self):
        self.tambah("A", tgl="2026-11-19")
        self.tambah("B", tgl="2026-11-18")
        self.tambah("C", tgl="2026-12-01")
        d = self.tambah("D", tgl="2026-11-19")
        self.repo.set_done(d, True)
        self.assertEqual(self.repo.count_due("2026-11-19"), (1, 1))

    def test_selesai_per_hari_dan_streak(self):
        from logic import last_days, streak
        import sqlite3
        for k, tgl in enumerate(["2026-11-17", "2026-11-18", "2026-11-19", "2026-11-19"]):
            tid = self.tambah(f"T{k}")
            self.repo.set_done(tid, True)
            con = sqlite3.connect(self.path)
            con.execute("UPDATE tasks SET completed_at=? WHERE id=?", (tgl + " 10:00:00", tid))
            con.commit(); con.close()
        hari = date(2026, 11, 19)
        self.assertEqual(self.repo.completed_per_day(last_days(hari, 7)), [0, 0, 0, 0, 1, 1, 2])
        self.assertEqual(streak(self.repo.done_dates(), hari), 3)
        self.assertEqual(streak({"2026-11-18"}, hari), 1)    # hari ini belum ada, belum putus
        self.assertEqual(streak({"2026-11-16"}, hari), 0)    # sudah putus
        self.assertEqual(streak(set(), hari), 0)

    def test_sesi_fokus(self):
        tid = self.tambah()
        self.repo.add_focus_session(25, tid)
        self.repo.add_focus_session(15)
        hari_ini = date.today().isoformat()
        s = self.repo.focus_summary(hari_ini)
        self.assertEqual((s["total_minutes"], s["sessions"], s["today_minutes"]), (40, 2, 40))
        self.assertEqual(self.repo.focus_summary("2000-01-01")["today_minutes"], 0)
        with self.assertRaises(DatabaseError):
            self.repo.add_focus_session(0)

    def test_pengaturan(self):
        self.assertEqual(self.repo.get_setting("tema", "Gelap"), "Gelap")
        self.repo.set_setting("tema", "Terang")
        self.repo.set_setting("tema", "Gelap")
        self.assertEqual(self.repo.get_setting("tema"), "Gelap")

    def test_format_timer_dan_sapaan(self):
        from logic import format_timer, greeting, normalize_name, format_long_date, today_summary
        self.assertEqual(format_timer(1500), "25:00")
        self.assertEqual(format_timer(65), "01:05")
        self.assertEqual(format_timer(-3), "00:00")
        self.assertEqual(greeting(7), "Selamat pagi")
        self.assertEqual(greeting(13), "Selamat siang")
        self.assertEqual(greeting(16), "Selamat sore")
        self.assertEqual(greeting(21), "Selamat malam")
        self.assertEqual(normalize_name("  Adit   ya "), "Adit ya")
        with self.assertRaises(ValidationError):
            normalize_name("x" * 21)
        self.assertEqual(format_long_date(date(2026, 12, 19)), "Sabtu, 19 Des 2026")
        self.assertIn("2 tugas jatuh tempo", today_summary(2, 1, 5))
        self.assertIn("Mulai", today_summary(0, 0, 0))

    def test_backup_ekspor_impor(self):
        import backup, json
        a = self.repo.add(*validate_task("A", "MK", "2026-12-01", "d", "Tinggi", "Harian"))
        self.repo.add_subtask(a, "s1")
        b = self.tambah("B")
        self.repo.set_done(b, True)
        path = backup.export_json(self.repo, os.path.join(self.tmp.name, "bk"))
        self.assertEqual(backup.latest_backup(os.path.join(self.tmp.name, "bk")), path)
        repo2 = TaskRepository(os.path.join(self.tmp.name, "lain.db"))
        repo2.add("lama", "x", "2026-01-01")
        self.assertEqual(backup.import_json(repo2, path), 2)       # mengganti isi lama
        hasil = {t["title"]: t for t in repo2.list_tasks()}
        self.assertEqual(set(hasil), {"A", "B"})
        self.assertEqual((hasil["A"]["priority"], hasil["A"]["repeat"], hasil["A"]["sub_total"]), (2, "daily", 1))
        self.assertEqual(hasil["B"]["done"], 1)

    def test_backup_rusak_tidak_mengubah_data(self):
        import backup
        self.tambah("Aman")
        rusak = os.path.join(self.tmp.name, "rusak.json")
        with open(rusak, "w") as f:
            f.write("{bukan json")
        with self.assertRaises(backup.BackupError):
            backup.import_json(self.repo, rusak)
        with self.assertRaises(DatabaseError):
            self.repo.import_data({"tasks": [{"title": "", "course": "x", "due_date": "2026-01-01"}]})
        with self.assertRaises(DatabaseError):
            self.repo.import_data({"salah": 1})
        self.assertEqual(self.repo.count_all(), 1)
        self.assertEqual(self.repo.list_tasks()[0]["title"], "Aman")

    def test_migrasi_dari_versi_1(self):
        import sqlite3
        lama = os.path.join(self.tmp.name, "v1.db")
        con = sqlite3.connect(lama)
        con.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, "
                    "course TEXT NOT NULL, due_date TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', "
                    "done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        con.execute("INSERT INTO tasks (title, course, due_date) VALUES ('Lama','MK','2026-12-01')")
        con.commit(); con.close()
        repo = TaskRepository(lama)
        t = repo.list_tasks()[0]
        self.assertEqual((t["priority"], t["repeat"], t["completed_at"]), (1, "none", None))
        repo.add_subtask(t["id"], "ok")
        self.assertEqual(repo.get(t["id"])["sub_total"], 1)

    def test_theme_lengkap(self):
        from theme import PALETTES
        kunci = set(PALETTES["Gelap"])
        self.assertEqual(kunci, set(PALETTES["Terang"]))
        for pal in PALETTES.values():
            for v in pal.values():
                self.assertEqual(len(v), 4)


class TestValidasi(unittest.TestCase):
    def cek(self, args, fragmen):
        with self.assertRaises(ValidationError) as cm:
            validate_task(*args)
        self.assertIn(fragmen, str(cm.exception))

    def test_valid_dan_dirapikan(self):
        self.assertEqual(validate_task("  A ", " B ", " 2026-12-31 ", " c "),
                         ("A", "B", "2026-12-31", "c", 1, "none"))
        self.assertEqual(validate_task("A", "B", "2026-12-31", "", "Tinggi")[4], 2)
        self.assertEqual(validate_task("A", "B", "2026-12-31", "", "Rendah")[4], 0)

    def test_judul_kosong(self):
        self.cek(("", "MK", "2026-12-31", ""), "Judul tugas wajib")
        self.cek(("   ", "MK", "2026-12-31", ""), "Judul tugas wajib")
        self.cek((None, "MK", "2026-12-31", ""), "Judul tugas wajib")

    def test_mk_kosong(self):
        self.cek(("J", "", "2026-12-31", ""), "Mata kuliah wajib")

    def test_tanggal_kosong(self):
        self.cek(("J", "MK", "", ""), "Tanggal tenggat wajib")

    def test_format_tanggal_salah(self):
        self.cek(("J", "MK", "31-12-2026", ""), "Tanggal tidak valid")
        self.cek(("J", "MK", "besok", ""), "Tanggal tidak valid")

    def test_tanggal_tidak_ada_di_kalender(self):
        self.cek(("J", "MK", "2026-02-30", ""), "Tanggal tidak valid")
        self.cek(("J", "MK", "2026-13-01", ""), "Tanggal tidak valid")

    def test_batas_panjang(self):
        self.cek(("x" * (MAX_TITLE + 1), "MK", "2026-12-31", ""), "Judul maksimal")
        self.cek(("J", "MK", "2026-12-31", "x" * (MAX_DESC + 1)),
                 "Deskripsi maksimal")
        validate_task("x" * MAX_TITLE, "MK", "2026-12-31", "x" * MAX_DESC)

    def test_prioritas_tidak_valid(self):
        self.cek(("J", "MK", "2026-12-31", "", "Darurat"), "Prioritas harus")

    def test_filter_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            filter_to_done("Lainnya")


class TestTeksTenggat(unittest.TestCase):
    def test_status_tenggat(self):
        hari = date(2026, 11, 19)
        self.assertEqual(describe_due("2026-11-18", False, hari),
                         ("Tenggat 18 Nov 2026 · terlambat 1 hari", True))
        self.assertIn("hari ini", describe_due("2026-11-19", False, hari)[0])
        self.assertIn("besok", describe_due("2026-11-20", False, hari)[0])
        self.assertIn("5 hari lagi", describe_due("2026-11-24", False, hari)[0])
        self.assertEqual(describe_due("2026-11-01", True, hari),
                         ("Tenggat 1 Nov 2026", False))


class TestKonsistensiAntarmuka(unittest.TestCase):
    """Pemeriksaan STATIS (bukan menjalankan Kivy): main.py dan todo.kv saling cocok.

    Memeriksa indentasi kv, properti/method yang dirujuk lewat `app.` dan `root.`,
    id widget, nama layar, dan argumen pembuatan widget pada main.py.
    """

    UMUM = {"dismiss", "size", "pos", "x", "y", "width", "height", "center_x",
            "center_y", "top", "right", "ids", "parent", "children", "name",
            "state", "text", "opacity", "disabled", "texture_size", "line_height",
            "focus", "open", "size_hint", "title", "manager", "minimum_height",
            "cursor_color", "children"}
    KIVY = {"BoxLayout", "Label", "ScrollView", "Widget", "FloatLayout",
            "ScreenManager", "Button", "TextInput", "Screen", "Popup", "Line",
            "Color", "Rectangle", "RoundedRectangle"}

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(BASE, "main.py"), encoding="utf-8") as f:
            cls.main_src = f.read()
        with open(os.path.join(BASE, "todo.kv"), encoding="utf-8") as f:
            cls.kv = f.read()
        cls.tree = ast.parse(cls.main_src)
        cls.classes = {n.name: n for n in cls.tree.body if isinstance(n, ast.ClassDef)}
        cls.rules = cls._split_rules(cls.kv)

    @staticmethod
    def _split_rules(kv):
        rules, name, buf = {}, None, []
        for line in kv.splitlines():
            m = re.match(r"^<(\w+)(?:@\w+)?>:", line)
            if m or re.match(r"^[A-Z]\w*:\s*$", line):
                if name:
                    rules[name] = buf
                name = m.group(1) if m else "ROOT"
                buf = []
            elif name is not None:
                buf.append(line)
        if name:
            rules[name] = buf
        return rules

    @classmethod
    def _members(cls, cname, seen=None):
        """Properti dan method kelas (termasuk induk di main.py)."""
        node = cls.classes.get(cname)
        out = set()
        if node is None:
            return out
        for n in node.body:
            if isinstance(n, ast.FunctionDef):
                out.add(n.name)
            elif isinstance(n, ast.Assign):
                out.update(t.id for t in n.targets if isinstance(t, ast.Name))
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                out.add(n.target.id)
        for b in node.bases:
            if isinstance(b, ast.Name):
                out |= cls._members(b.id)
        return out

    def test_sintaks_dan_indentasi(self):
        for no, line in enumerate(self.kv.splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            self.assertNotIn("\t", line, f"todo.kv baris {no}: ada tab")
            indent = len(line) - len(line.lstrip(" "))
            self.assertEqual(indent % 4, 0, f"todo.kv baris {no}: indentasi bukan kelipatan 4")

    def test_app_di_kv_ada_di_main(self):
        members = self._members("AdityaTaskManagerApp")
        for nama in set(re.findall(r"\bapp\.(\w+)", self.kv)):
            self.assertIn(nama, members, f"app.{nama} tidak ada di AdityaTaskManagerApp")

    def test_root_di_kv_ada_di_kelas(self):
        for rule, lines in self.rules.items():
            if rule == "ROOT":
                continue
            body = "\n".join(lines)
            used = set(re.findall(r"\broot\.(\w+)", body))
            if rule in self.classes:
                allowed = self._members(rule) | self.UMUM
            else:  # kelas dinamis (mis. StatBox@BoxLayout): properti dideklarasi di kv
                allowed = set(re.findall(r"^    (\w+):", body, re.M)) | self.UMUM
            for nama in used:
                self.assertIn(nama, allowed, f"<{rule}>: root.{nama} tidak ada pada kelas")

    def test_kelas_kv_ada_di_main(self):
        for rule in self.rules:
            if rule == "ROOT":
                continue
            dinamis = f"<{rule}@" in self.kv
            self.assertTrue(rule in self.classes or dinamis, f"kelas {rule} tidak ada di main.py")
        for nama in set(re.findall(r"^\s+([A-Z]\w+):\s*$", self.kv, re.M)):
            ok = (nama in self.classes or nama in self.KIVY
                  or f"<{nama}@" in self.kv)
            self.assertTrue(ok, f"widget {nama} di kv tidak dikenal")

    def test_id_dan_layar(self):
        for ident in set(re.findall(r"\bids\.(\w+)", self.main_src)):
            self.assertIn(f"id: {ident}", self.kv, f"id {ident} tidak ada di kv")
        urutan = re.search(r"SCREEN_ORDER = \[(.*?)\]", self.main_src, re.S).group(1)
        layar = set(re.findall(r'"(\w+)"', urutan))
        for nama in set(re.findall(r"name: '(\w+)'", self.kv)):
            self.assertIn(nama, layar)
        dipakai = (set(re.findall(r"app\.go\('(\w+)'\)", self.kv))
                   | set(re.findall(r"get_screen\([\"'](\w+)[\"']\)", self.kv + self.main_src))
                   | set(re.findall(r"self\.go\([\"'](\w+)[\"']\)", self.main_src)))
        for nama in dipakai:
            self.assertIn(nama, layar, f"layar {nama} tidak terdaftar")

    def test_argumen_pembuatan_widget(self):
        target = {"TaskCard", "SubtaskRow", "EmptyState", "Toast",
                  "ConfirmDeletePopup", "MessagePopup"}
        for node in ast.walk(self.tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in target):
                allowed = self._members(node.func.id) | self.UMUM
                for kw in node.keywords:
                    self.assertIn(kw.arg, allowed, f"{node.func.id}({kw.arg}=...) tidak valid")

    def test_semua_tombol_memanggil_method_yang_ada(self):
        for nama in re.findall(r"on_release: root\.(\w+)\(", self.kv):
            adaa = nama == "dismiss" or any(nama in self._members(c) for c in
                       ("ListScreen", "DetailScreen", "FormScreen", "FocusScreen",
                        "StatsScreen", "SettingsScreen", "ConfirmDeletePopup", "Toast"))
            self.assertTrue(adaa, f"root.{nama}() tidak ada di kelas layar mana pun")


if __name__ == "__main__":
    unittest.main(verbosity=2)
