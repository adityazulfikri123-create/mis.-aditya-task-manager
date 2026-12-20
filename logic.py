"""Logika aplikasi: validasi input dan fungsi bantu (tanpa Kivy, tanpa SQLite).

Semua fungsi di sini murni (input -> output) sehingga mudah diuji otomatis.
"""
import calendar
from datetime import date, datetime, timedelta

MAX_TITLE = 100
MAX_COURSE = 60
MAX_DESC = 300
MAX_SUBTASK = 80
MAX_NAME = 20

FILTERS = ("Semua", "Belum Selesai", "Selesai")
_FILTER_MAP = {"Semua": None, "Belum Selesai": 0, "Selesai": 1}

PRIORITIES = ("Rendah", "Sedang", "Tinggi")   # disimpan sebagai 0, 1, 2
DEFAULT_PRIORITY = "Sedang"
SORTS = ("Tenggat", "Prioritas", "Terbaru")

REPEATS = ("Tidak", "Harian", "Mingguan", "Bulanan")
_REPEAT_CODE = {"Tidak": "none", "Harian": "daily",
                "Mingguan": "weekly", "Bulanan": "monthly"}
_CODE_REPEAT = {v: k for k, v in _REPEAT_CODE.items()}

FOCUS_DURATIONS = (15, 25, 45)   # menit

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
           "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
_DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
_DAYS_SHORT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


class ValidationError(Exception):
    """Input pengguna tidak valid; pesan siap ditampilkan di form."""


# ---------- prioritas & pengulangan ----------
def priority_to_int(label):
    if label not in PRIORITIES:
        raise ValidationError("Prioritas harus Rendah, Sedang, atau Tinggi.")
    return PRIORITIES.index(label)


def priority_to_label(value):
    return PRIORITIES[value] if value in (0, 1, 2) else DEFAULT_PRIORITY


def repeat_to_code(label):
    if label not in _REPEAT_CODE:
        raise ValidationError("Pengulangan harus Tidak, Harian, Mingguan, atau Bulanan.")
    return _REPEAT_CODE[label]


def repeat_to_label(code):
    return _CODE_REPEAT.get(code, "Tidak")


def next_due_date(due_iso, repeat_code):
    """Tenggat berikutnya untuk tugas berulang; None bila tidak berulang."""
    if repeat_code not in ("daily", "weekly", "monthly"):
        return None
    d = datetime.strptime(due_iso, "%Y-%m-%d").date()
    if repeat_code == "daily":
        n = d + timedelta(days=1)
    elif repeat_code == "weekly":
        n = d + timedelta(days=7)
    else:
        year = d.year + (1 if d.month == 12 else 0)
        month = 1 if d.month == 12 else d.month + 1
        day = min(d.day, calendar.monthrange(year, month)[1])  # 31 Jan -> 28/29 Feb
        n = date(year, month, day)
    return n.isoformat()


# ---------- validasi ----------
def validate_task(title, course, due_date, description,
                  priority=DEFAULT_PRIORITY, repeat="Tidak"):
    """Memeriksa dan merapikan input tugas.

    Mengembalikan (judul, mata_kuliah, tenggat, deskripsi, prioritas_int, kode_ulang).
    """
    title = (title or "").strip()
    course = (course or "").strip()
    due_date = (due_date or "").strip()
    description = (description or "").strip()

    if not title:
        raise ValidationError("Judul tugas wajib diisi.")
    if len(title) > MAX_TITLE:
        raise ValidationError(f"Judul maksimal {MAX_TITLE} karakter.")
    if not course:
        raise ValidationError("Mata kuliah wajib diisi.")
    if len(course) > MAX_COURSE:
        raise ValidationError(f"Mata kuliah maksimal {MAX_COURSE} karakter.")
    if not due_date:
        raise ValidationError("Tanggal tenggat wajib diisi.")
    try:
        datetime.strptime(due_date, "%Y-%m-%d")
    except ValueError:
        raise ValidationError(
            "Tanggal tidak valid. Gunakan format YYYY-MM-DD dan tanggal yang "
            "ada di kalender, contoh 2026-12-31."
        ) from None
    if len(description) > MAX_DESC:
        raise ValidationError(f"Deskripsi maksimal {MAX_DESC} karakter.")
    return (title, course, due_date, description,
            priority_to_int(priority), repeat_to_code(repeat))


def validate_subtask(title):
    title = (title or "").strip()
    if not title:
        raise ValidationError("Nama subtugas wajib diisi.")
    if len(title) > MAX_SUBTASK:
        raise ValidationError(f"Subtugas maksimal {MAX_SUBTASK} karakter.")
    return title


def normalize_name(name):
    """Nama panggilan untuk sapaan (boleh kosong)."""
    name = " ".join((name or "").split())
    if len(name) > MAX_NAME:
        raise ValidationError(f"Nama maksimal {MAX_NAME} karakter.")
    return name


# ---------- filter, urutan, angka ----------
def filter_to_done(label):
    """Mengubah label filter di layar menjadi parameter query (None/0/1)."""
    if label not in _FILTER_MAP:
        raise ValueError(f"Filter tidak dikenal: {label!r}")
    return _FILTER_MAP[label]


def next_sort(current):
    if current not in SORTS:
        return SORTS[0]
    return SORTS[(SORTS.index(current) + 1) % len(SORTS)]


def percent(part, total):
    return int(round(part * 100 / total)) if total else 0


def format_timer(seconds):
    """Detik -> 'MM:SS'."""
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def streak(done_dates, today):
    """Jumlah hari berturut-turut ada tugas selesai.

    done_dates: himpunan string 'YYYY-MM-DD'. Bila hari ini belum ada,
    hitungan dimulai dari kemarin (streak belum putus sampai hari berakhir).
    """
    day = today if today.isoformat() in done_dates else today - timedelta(days=1)
    count = 0
    while day.isoformat() in done_dates:
        count += 1
        day -= timedelta(days=1)
    return count


def last_days(today, n=7):
    """n tanggal terakhir (lama -> baru) sebagai list ISO."""
    return [(today - timedelta(days=i)).isoformat() for i in range(n - 1, -1, -1)]


def day_short(iso):
    return _DAYS_SHORT[datetime.strptime(iso, "%Y-%m-%d").date().weekday()]


# ---------- teks tampilan ----------
def greeting(hour):
    if hour < 11:
        return "Selamat pagi"
    if hour < 15:
        return "Selamat siang"
    if hour < 18:
        return "Selamat sore"
    return "Selamat malam"


def format_date(due_date):
    """'2026-11-25' -> '25 Nov 2026'."""
    d = datetime.strptime(due_date, "%Y-%m-%d").date()
    return f"{d.day} {_MONTHS[d.month - 1]} {d.year}"


def format_long_date(d):
    """date -> 'Sabtu, 19 Des 2026'."""
    return f"{_DAYS[d.weekday()]}, {d.day} {_MONTHS[d.month - 1]} {d.year}"


def describe_due(due_date, done, today=None):
    """Teks tenggat untuk kartu dan penanda terlambat: (teks, terlambat)."""
    today = today or date.today()
    try:
        d = datetime.strptime(due_date, "%Y-%m-%d").date()
    except ValueError:
        return due_date, False
    base = f"Tenggat {format_date(due_date)}"
    if done:
        return base, False
    delta = (d - today).days
    if delta < 0:
        return f"{base} · terlambat {-delta} hari", True
    if delta == 0:
        return f"{base} · hari ini", False
    if delta == 1:
        return f"{base} · besok", False
    return f"{base} · {delta} hari lagi", False


def today_summary(due_today, overdue, total):
    """Kalimat ringkasan harian di beranda."""
    if total == 0:
        return "Mulai dengan menambah tugas pertamamu."
    if due_today == 0 and overdue == 0:
        return "Tidak ada tugas jatuh tempo hari ini. Santai dulu!"
    parts = []
    if due_today:
        parts.append(f"{due_today} tugas jatuh tempo hari ini")
    if overdue:
        parts.append(f"{overdue} terlambat")
    return " · ".join(parts)
