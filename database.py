"""Lapisan akses data: seluruh operasi SQLite ada di sini (tanpa Kivy).

Semua query memakai parameter (?) agar input pengguna tidak pernah disisipkan
langsung ke perintah SQL. Database versi lama dimigrasi otomatis.
"""
import sqlite3
from contextlib import contextmanager

from logic import ValidationError, next_due_date, validate_subtask, validate_task


class DatabaseError(Exception):
    """Kesalahan operasi database yang pesannya aman ditampilkan ke pengguna."""


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS tasks (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        title        TEXT NOT NULL,
        course       TEXT NOT NULL,
        due_date     TEXT NOT NULL,
        description  TEXT NOT NULL DEFAULT '',
        done         INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1)),
        created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        priority     INTEGER NOT NULL DEFAULT 1 CHECK (priority IN (0, 1, 2)),
        repeat       TEXT NOT NULL DEFAULT 'none'
                     CHECK (repeat IN ('none', 'daily', 'weekly', 'monthly')),
        completed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS subtasks (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
        title   TEXT NOT NULL,
        done    INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
    )""",
    """CREATE TABLE IF NOT EXISTS focus_sessions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id     INTEGER,
        minutes     INTEGER NOT NULL CHECK (minutes > 0),
        finished_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )""",
    """CREATE TABLE IF NOT EXISTS settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""",
]

# Kolom yang ditambahkan pada versi lebih baru (untuk migrasi database lama).
_MIGRATIONS = {
    "priority": "ALTER TABLE tasks ADD COLUMN priority INTEGER NOT NULL "
                "DEFAULT 1 CHECK (priority IN (0, 1, 2))",
    "repeat": "ALTER TABLE tasks ADD COLUMN repeat TEXT NOT NULL DEFAULT 'none' "
              "CHECK (repeat IN ('none', 'daily', 'weekly', 'monthly'))",
    "completed_at": "ALTER TABLE tasks ADD COLUMN completed_at TEXT",
}

# Daftar putih urutan: nama dari pengguna TIDAK PERNAH disisipkan ke SQL.
_SORT_SQL = {
    "Tenggat": "done ASC, due_date ASC, id ASC",
    "Prioritas": "done ASC, priority DESC, due_date ASC, id ASC",
    "Terbaru": "id DESC",
}

_SELECT_TASK = (
    "SELECT tasks.*, "
    "(SELECT COUNT(*) FROM subtasks s WHERE s.task_id = tasks.id) AS sub_total, "
    "(SELECT COUNT(*) FROM subtasks s WHERE s.task_id = tasks.id AND s.done = 1) "
    "AS sub_done FROM tasks"
)


class TaskRepository:
    """Menyimpan dan membaca data aplikasi pada berkas SQLite."""

    def __init__(self, db_path):
        self.db_path = db_path
        with self._connection() as conn:
            for sql in SCHEMA:
                conn.execute(sql)
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(tasks)")]
            for name, sql in _MIGRATIONS.items():
                if name not in cols:
                    conn.execute(sql)

    @contextmanager
    def _connection(self):
        try:
            conn = sqlite3.connect(self.db_path)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database tidak dapat dibuka: {exc}") from exc
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Operasi database gagal: {exc}") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ======================= TUGAS =======================
    def add(self, title, course, due_date, description="", priority=1,
            repeat="none"):
        """Menambah tugas baru; mengembalikan id tugas."""
        with self._connection() as conn:
            return self._insert_task(conn, title, course, due_date,
                                     description, priority, repeat)

    @staticmethod
    def _insert_task(conn, title, course, due_date, description, priority,
                     repeat, task_id=None):
        cur = conn.execute(
            "INSERT INTO tasks (id, title, course, due_date, description, "
            "priority, repeat) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (task_id, title, course, due_date, description, priority, repeat),
        )
        return cur.lastrowid

    def update(self, task_id, title, course, due_date, description="",
               priority=1, repeat="none"):
        """Mengubah detail tugas; True bila tugas ditemukan."""
        with self._connection() as conn:
            cur = conn.execute(
                "UPDATE tasks SET title=?, course=?, due_date=?, description=?, "
                "priority=?, repeat=? WHERE id=?",
                (title, course, due_date, description, priority, repeat, task_id),
            )
            return cur.rowcount > 0

    def set_done(self, task_id, done):
        """Menandai selesai/belum selesai (mencatat waktu selesai)."""
        with self._connection() as conn:
            cur = conn.execute(
                "UPDATE tasks SET done=?, completed_at = CASE WHEN ? = 1 "
                "THEN datetime('now', 'localtime') ELSE NULL END WHERE id=?",
                (1 if done else 0, 1 if done else 0, task_id),
            )
            return cur.rowcount > 0

    def complete_task(self, task_id):
        """Menyelesaikan tugas. Tugas berulang otomatis membuat tugas berikutnya.

        Mengembalikan dict {'found': bool, 'next_id': id|None, 'next_due': str|None}.
        """
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            if row is None:
                return {"found": False, "next_id": None, "next_due": None}
            conn.execute(
                "UPDATE tasks SET done=1, completed_at=datetime('now','localtime') "
                "WHERE id=?", (task_id,))
            next_id = next_due = None
            if not row["done"]:
                next_due = next_due_date(row["due_date"], row["repeat"])
                if next_due:
                    next_id = self._insert_task(
                        conn, row["title"], row["course"], next_due,
                        row["description"], row["priority"], row["repeat"])
            return {"found": True, "next_id": next_id, "next_due": next_due}

    def delete(self, task_id):
        with self._connection() as conn:
            return conn.execute("DELETE FROM tasks WHERE id=?", (task_id,)).rowcount > 0

    def delete_done(self):
        """Menghapus semua tugas selesai; mengembalikan jumlahnya."""
        with self._connection() as conn:
            return conn.execute("DELETE FROM tasks WHERE done=1").rowcount

    def snapshot(self, task_id):
        """Salinan tugas + subtugasnya (untuk fitur Urungkan hapus)."""
        task = self.get(task_id)
        if task is None:
            return None
        return {"task": task, "subtasks": self.list_subtasks(task_id)}

    def restore(self, snap):
        """Mengembalikan tugas hasil snapshot() dengan id yang sama."""
        t = snap["task"]
        with self._connection() as conn:
            self._insert_task(conn, t["title"], t["course"], t["due_date"],
                              t["description"], t["priority"], t["repeat"], t["id"])
            if t["done"]:
                conn.execute("UPDATE tasks SET done=1, completed_at=? WHERE id=?",
                             (t.get("completed_at"), t["id"]))
            for s in snap["subtasks"]:
                conn.execute("INSERT INTO subtasks (task_id, title, done) VALUES (?, ?, ?)",
                             (t["id"], s["title"], s["done"]))

    def get(self, task_id):
        with self._connection() as conn:
            row = conn.execute(_SELECT_TASK + " WHERE tasks.id=?", (task_id,)).fetchone()
        return dict(row) if row else None

    def list_tasks(self, done=None, keyword="", sort="Tenggat"):
        """done: None semua/0 belum/1 selesai. keyword: cari judul, mata kuliah,
        deskripsi. sort: 'Tenggat', 'Prioritas', atau 'Terbaru'."""
        if sort not in _SORT_SQL:
            raise ValueError(f"Urutan tidak dikenal: {sort!r}")
        where, params = [], []
        if done is not None:
            where.append("done=?")
            params.append(1 if done else 0)
        kw = (keyword or "").strip()
        if kw:
            esc = kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            like = f"%{esc}%"
            where.append("(title LIKE ? ESCAPE '\\' OR course LIKE ? ESCAPE '\\' "
                         "OR description LIKE ? ESCAPE '\\')")
            params += [like, like, like]
        sql = _SELECT_TASK
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY " + _SORT_SQL[sort]
        with self._connection() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def count_pending(self):
        with self._connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM tasks WHERE done=0").fetchone()[0]

    def count_all(self):
        with self._connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]

    def count_due(self, today_iso):
        """(jatuh tempo hari ini, terlambat) untuk tugas yang belum selesai."""
        with self._connection() as conn:
            due = conn.execute("SELECT COUNT(*) FROM tasks WHERE done=0 AND due_date=?",
                               (today_iso,)).fetchone()[0]
            late = conn.execute("SELECT COUNT(*) FROM tasks WHERE done=0 AND due_date<?",
                                (today_iso,)).fetchone()[0]
        return due, late

    # ======================= SUBTUGAS =======================
    def add_subtask(self, task_id, title):
        with self._connection() as conn:
            if conn.execute("SELECT 1 FROM tasks WHERE id=?", (task_id,)).fetchone() is None:
                raise DatabaseError("Tugas tidak ditemukan.")
            return conn.execute("INSERT INTO subtasks (task_id, title) VALUES (?, ?)",
                                (task_id, title)).lastrowid

    def list_subtasks(self, task_id):
        with self._connection() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM subtasks WHERE task_id=? ORDER BY id", (task_id,))]

    def set_subtask_done(self, sub_id, done):
        with self._connection() as conn:
            return conn.execute("UPDATE subtasks SET done=? WHERE id=?",
                                (1 if done else 0, sub_id)).rowcount > 0

    def delete_subtask(self, sub_id):
        with self._connection() as conn:
            return conn.execute("DELETE FROM subtasks WHERE id=?", (sub_id,)).rowcount > 0

    # ======================= STATISTIK =======================
    def stats(self, today_iso):
        with self._connection() as conn:
            total, done = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(done), 0) FROM tasks").fetchone()
            overdue = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE done=0 AND due_date < ?",
                (today_iso,)).fetchone()[0]
            high = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE done=0 AND priority=2").fetchone()[0]
            by_course = [(r[0], r[1], r[2]) for r in conn.execute(
                "SELECT course, COUNT(*), SUM(done) FROM tasks "
                "GROUP BY course ORDER BY COUNT(*) DESC, course ASC")]
        return {"total": total, "done": done, "pending": total - done,
                "overdue": overdue, "high_pending": high, "by_course": by_course}

    def completed_per_day(self, days):
        """Jumlah tugas selesai per tanggal untuk daftar tanggal ISO `days`."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT substr(completed_at, 1, 10) AS d, COUNT(*) FROM tasks "
                "WHERE completed_at IS NOT NULL GROUP BY d").fetchall()
        counts = {r[0]: r[1] for r in rows}
        return [counts.get(d, 0) for d in days]

    def done_dates(self):
        """Himpunan tanggal ISO yang punya tugas selesai (untuk streak)."""
        with self._connection() as conn:
            return {r[0] for r in conn.execute(
                "SELECT DISTINCT substr(completed_at, 1, 10) FROM tasks "
                "WHERE completed_at IS NOT NULL")}

    # ======================= FOKUS =======================
    def add_focus_session(self, minutes, task_id=None):
        with self._connection() as conn:
            return conn.execute("INSERT INTO focus_sessions (task_id, minutes) VALUES (?, ?)",
                                (task_id, minutes)).lastrowid

    def focus_summary(self, today_iso):
        with self._connection() as conn:
            total, sessions = conn.execute(
                "SELECT COALESCE(SUM(minutes), 0), COUNT(*) FROM focus_sessions").fetchone()
            today = conn.execute(
                "SELECT COALESCE(SUM(minutes), 0) FROM focus_sessions "
                "WHERE substr(finished_at, 1, 10) = ?", (today_iso,)).fetchone()[0]
        return {"total_minutes": total, "today_minutes": today, "sessions": sessions}

    # ======================= PENGATURAN =======================
    def get_setting(self, key, default=None):
        with self._connection() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key, value):
        with self._connection() as conn:
            conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                         "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                         (key, str(value)))

    # ======================= BACKUP =======================
    def export_data(self):
        """Seluruh tugas (beserta subtugas) sebagai struktur dict siap JSON."""
        tasks = []
        for t in self.list_tasks(sort="Terbaru"):
            tasks.append({
                "title": t["title"], "course": t["course"], "due_date": t["due_date"],
                "description": t["description"], "priority": t["priority"],
                "repeat": t["repeat"], "done": t["done"],
                "completed_at": t["completed_at"],
                "subtasks": [{"title": s["title"], "done": s["done"]}
                             for s in self.list_subtasks(t["id"])],
            })
        return {"app": "Aditya Task Manager", "version": 2, "tasks": tasks}

    def import_data(self, data, replace=True):
        """Memulihkan tugas dari export_data(). Semua-atau-tidak-sama-sekali.

        Mengembalikan jumlah tugas yang diimpor.
        """
        try:
            items = data["tasks"]
            if not isinstance(items, list):
                raise TypeError("tasks bukan daftar")
            clean = []
            for it in items:
                title, course, due, desc, _p, _r = validate_task(
                    it["title"], it["course"], it["due_date"],
                    it.get("description", ""))
                prio = int(it.get("priority", 1))
                repeat = it.get("repeat", "none")
                if prio not in (0, 1, 2) or repeat not in (
                        "none", "daily", "weekly", "monthly"):
                    raise ValueError("prioritas/pengulangan tidak valid")
                subs = [(validate_subtask(s["title"]), 1 if s.get("done") else 0)
                        for s in it.get("subtasks", [])]
                clean.append((title, course, due, desc, prio, repeat,
                              1 if it.get("done") else 0, it.get("completed_at"), subs))
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise DatabaseError(f"Berkas backup tidak valid: {exc}") from exc
        with self._connection() as conn:
            if replace:
                conn.execute("DELETE FROM tasks")
            for title, course, due, desc, prio, repeat, done, comp, subs in clean:
                tid = self._insert_task(conn, title, course, due, desc, prio, repeat)
                if done:
                    conn.execute("UPDATE tasks SET done=1, completed_at=? WHERE id=?",
                                 (comp, tid))
                for st, sd in subs:
                    conn.execute("INSERT INTO subtasks (task_id, title, done) "
                                 "VALUES (?, ?, ?)", (tid, st, sd))
        return len(clean)
