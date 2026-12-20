"""Aditya Task Manager v2 (final project) - Python 3 + Kivy + SQLite.

Berkas ini = lapisan tampilan/kontroler. Validasi ada di logic.py, SQLite di
database.py, backup di backup.py, warna di theme.py, tata letak di todo.kv.
"""
import os
import time
from datetime import date, datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (BooleanProperty, ListProperty, NumericProperty,
                             ObjectProperty, StringProperty)
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, SlideTransition
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import escape_markup, platform

import backup
from database import DatabaseError, TaskRepository
from logic import (DEFAULT_PRIORITY, FOCUS_DURATIONS, ValidationError,
                   day_short, describe_due, filter_to_done, format_long_date,
                   format_timer, greeting, last_days, next_sort,
                   normalize_name, percent, priority_to_label, repeat_to_label,
                   streak, today_summary, validate_subtask, validate_task)
from theme import DEFAULT_THEME, PALETTES

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Urutan layar untuk menentukan arah animasi perpindahan
SCREEN_ORDER = ["list", "focus", "stats", "settings", "detail", "form"]
MAIN_TABS = ("list", "focus", "stats", "settings")


# ============================ WIDGET DASAR ============================
class RoundButton(Button):
    """Tombol bersudut membulat dengan warna latar yang dapat diatur."""
    bg_color = ListProperty([0.106, 0.247, 0.451, 1])


class NavItem(Button):
    """Satu tombol pada bilah navigasi bawah."""
    active = BooleanProperty(False)


class FormInput(TextInput):
    """Kolom input bersudut membulat (gaya ada di todo.kv)."""


class DescInput(FormInput):
    """Kolom input banyak baris."""


class EmptyState(BoxLayout):
    message = StringProperty("")
    hint = StringProperty("")


class TaskCard(BoxLayout):
    task_id = NumericProperty(0)
    display_title = StringProperty("")
    course = StringProperty("")
    due_text = StringProperty("")
    desc_text = StringProperty("")
    extra_text = StringProperty("")        # subtugas + pengulangan
    priority_text = StringProperty("Sedang")
    priority_color = ListProperty([1, 1, 1, 1])
    done = BooleanProperty(False)
    overdue = BooleanProperty(False)
    sub_progress = NumericProperty(0)      # 0-100
    has_subs = BooleanProperty(False)


class SubtaskRow(BoxLayout):
    sub_id = NumericProperty(0)
    text = StringProperty("")
    done = BooleanProperty(False)


class BarChart(Widget):
    """Diagram batang sederhana (digambar dengan canvas)."""
    values = ListProperty([])
    labels = ListProperty([])

    def __init__(self, **kw):
        super().__init__(**kw)
        for prop in ("pos", "size", "values", "labels"):
            self.bind(**{prop: self.redraw})

    def redraw(self, *args):
        app = App.get_running_app()
        self.canvas.clear()
        self.clear_widgets()
        n = len(self.values)
        if app is None or n == 0 or self.width <= 0 or self.height <= 0:
            return
        top = max(max(self.values), 1)
        slot = self.width / n
        bar_w = slot * 0.5
        label_h = dp(18)
        chart_h = max(self.height - label_h - dp(18), dp(10))
        with self.canvas:
            for i, v in enumerate(self.values):
                h = max(dp(4), chart_h * v / top)
                Color(*(app.c_accent if v else app.c_chip))
                RoundedRectangle(pos=(self.x + i * slot + (slot - bar_w) / 2,
                                      self.y + label_h),
                                 size=(bar_w, h), radius=[dp(5)])
        for i, v in enumerate(self.values):
            h = max(dp(4), chart_h * v / top)
            self.add_widget(Label(
                text=str(v), font_size="11sp", color=app.c_text,
                size_hint=(None, None), size=(slot, dp(16)),
                pos=(self.x + i * slot, self.y + label_h + h + dp(1))))
            if i < len(self.labels):
                self.add_widget(Label(
                    text=self.labels[i], font_size="11sp", color=app.c_muted,
                    size_hint=(None, None), size=(slot, label_h),
                    pos=(self.x + i * slot, self.y)))


class TimerRing(Widget):
    progress = NumericProperty(1.0)   # sisa waktu 0..1


class Toast(BoxLayout):
    message = StringProperty("")
    action_text = StringProperty("")
    on_action = ObjectProperty(None, allownone=True)

    def do_action(self):
        callback = self.on_action
        self.close()
        if callback:
            callback()

    def close(self):
        if self.parent is not None:
            self.parent.remove_widget(self)


class ConfirmDeletePopup(Popup):
    message = StringProperty("")
    confirm_text = StringProperty("Hapus")
    on_confirm = ObjectProperty(None, allownone=True)

    def confirm(self):
        callback = self.on_confirm
        self.dismiss()
        if callback:
            callback()


class MessagePopup(Popup):
    message = StringProperty("")


# ============================ LAYAR ============================
class ListScreen(Screen):
    current_filter = StringProperty("Semua")
    sort_mode = StringProperty("Tenggat")
    search_text = StringProperty("")
    pending_count = NumericProperty(0)
    greeting_text = StringProperty("")
    date_text = StringProperty("")
    summary_text = StringProperty("")

    def on_pre_enter(self, *args):
        # Ditunda satu frame agar widget (ids) siap sebelum diisi
        Clock.schedule_once(lambda dt: self.refresh(), 0)

    def set_filter(self, label):
        self.current_filter = label
        self.refresh()

    def set_search(self, text):
        self.search_text = text
        self.refresh()

    def cycle_sort(self):
        self.sort_mode = next_sort(self.sort_mode)
        self.refresh()

    def refresh(self):
        """Membaca ulang database lalu membangun ulang daftar kartu."""
        app = App.get_running_app()
        today = date.today()
        try:
            tasks = app.repo.list_tasks(filter_to_done(self.current_filter),
                                        self.search_text, self.sort_mode)
            self.pending_count = app.repo.count_pending()
            total = app.repo.count_all()
            due_today, overdue_n = app.repo.count_due(today.isoformat())
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
            return

        hello = greeting(datetime.now().hour)
        self.greeting_text = f"{hello}, {app.user_name}" if app.user_name else hello
        self.date_text = format_long_date(today)
        self.summary_text = today_summary(due_today, overdue_n, total)

        container = self.ids.task_list
        container.clear_widgets()
        if not tasks:
            if total == 0:
                msg, hint = ("Belum ada tugas",
                             "Ketuk tombol + Tambah Tugas untuk mencatat tugas pertamamu.")
            elif self.search_text.strip():
                msg, hint = ("Tugas tidak ditemukan",
                             "Coba kata kunci lain atau hapus pencarian.")
            else:
                msg, hint = ("Tidak ada tugas di filter ini",
                             "Coba pilih filter lain di atas.")
            container.add_widget(EmptyState(message=msg, hint=hint))
            return
        for t in tasks:
            container.add_widget(app.make_card(t, today))


class DetailScreen(Screen):
    task_id = ObjectProperty(None, allownone=True)
    display_title = StringProperty("")
    course = StringProperty("")
    due_text = StringProperty("")
    desc_text = StringProperty("Tidak ada deskripsi.")
    priority_text = StringProperty("Sedang")
    priority_color = ListProperty([1, 1, 1, 1])
    repeat_text = StringProperty("Tidak berulang")
    done = BooleanProperty(False)
    overdue = BooleanProperty(False)
    sub_text = StringProperty("")
    sub_progress = NumericProperty(0)
    error_text = StringProperty("")

    def load(self, task_id):
        app = App.get_running_app()
        try:
            t = app.repo.get(task_id)
            subs = app.repo.list_subtasks(task_id) if t else []
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
            return False
        if t is None:
            return False
        self.task_id = task_id
        self.display_title = escape_markup(t["title"])
        self.course = t["course"]
        self.due_text, self.overdue = describe_due(t["due_date"], bool(t["done"]))
        self.desc_text = t["description"] or "Tidak ada deskripsi."
        label = priority_to_label(t["priority"])
        self.priority_text = label
        self.priority_color = app.priority_color(label)
        rep = repeat_to_label(t["repeat"])
        self.repeat_text = "Tidak berulang" if rep == "Tidak" else f"Berulang: {rep}"
        self.done = bool(t["done"])
        done_n = sum(1 for s in subs if s["done"])
        self.sub_progress = percent(done_n, len(subs))
        self.sub_text = (f"Subtugas {done_n}/{len(subs)} selesai" if subs
                         else "Belum ada subtugas")
        box = self.ids.sub_list
        box.clear_widgets()
        for s in subs:
            box.add_widget(SubtaskRow(sub_id=s["id"], text=escape_markup(s["title"]),
                                      done=bool(s["done"])))
        return True

    def add_subtask(self):
        app = App.get_running_app()
        try:
            title = validate_subtask(self.ids.in_sub.text)
            app.repo.add_subtask(self.task_id, title)
        except ValidationError as exc:
            self.error_text = str(exc)
            return
        except DatabaseError as exc:
            self.error_text = str(exc)
            return
        self.error_text = ""
        self.ids.in_sub.text = ""
        self.load(self.task_id)

    def toggle_sub(self, sub_id, currently_done):
        app = App.get_running_app()
        try:
            app.repo.set_subtask_done(sub_id, not currently_done)
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
        self.load(self.task_id)

    def delete_sub(self, sub_id):
        app = App.get_running_app()
        try:
            app.repo.delete_subtask(sub_id)
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
        self.load(self.task_id)


class FormScreen(Screen):
    """Satu form dipakai bersama untuk tambah dan ubah tugas."""
    task_id = ObjectProperty(None, allownone=True)
    screen_title = StringProperty("Tambah Tugas")
    error_text = StringProperty("")
    priority = StringProperty(DEFAULT_PRIORITY)
    repeat = StringProperty("Tidak")

    def load(self, task=None):
        self.error_text = ""
        if task is None:
            self.task_id = None
            self.screen_title = "Tambah Tugas"
            values = ("", "", "", "")
            self.priority = DEFAULT_PRIORITY
            self.repeat = "Tidak"
        else:
            self.task_id = task["id"]
            self.screen_title = "Ubah Tugas"
            values = (task["title"], task["course"], task["due_date"], task["description"])
            self.priority = priority_to_label(task["priority"])
            self.repeat = repeat_to_label(task["repeat"])
        ids = self.ids
        ids.in_title.text, ids.in_course.text, ids.in_due.text, ids.in_desc.text = values

    def fill_today(self):
        self.ids.in_due.text = date.today().isoformat()

    def save(self):
        app = App.get_running_app()
        ids = self.ids
        try:
            title, course, due, desc, prio, rep = validate_task(
                ids.in_title.text, ids.in_course.text, ids.in_due.text,
                ids.in_desc.text, self.priority, self.repeat)
        except ValidationError as exc:
            self.error_text = str(exc)   # form tetap terbuka, isian tidak hilang
            return
        try:
            if self.task_id is None:
                saved_id = app.repo.add(title, course, due, desc, prio, rep)
            else:
                saved_id = self.task_id
                if not app.repo.update(saved_id, title, course, due, desc, prio, rep):
                    self.error_text = "Tugas tidak ditemukan (mungkin sudah dihapus)."
                    return
        except DatabaseError as exc:
            self.error_text = str(exc)
            return
        self.error_text = ""
        app.after_form_save(saved_id)


class FocusScreen(Screen):
    """Timer fokus (Pomodoro) dengan pencatatan sesi."""
    minutes = NumericProperty(25)
    remaining = NumericProperty(25 * 60)
    running = BooleanProperty(False)
    progress = NumericProperty(1.0)
    time_text = StringProperty("25:00")
    task_id = ObjectProperty(None, allownone=True)
    task_label = StringProperty("Tanpa tugas terkait")
    summary_text = StringProperty("")
    _end = 0.0
    _event = None

    def on_pre_enter(self, *args):
        Clock.schedule_once(lambda dt: self.refresh_summary(), 0)

    def refresh_summary(self):
        app = App.get_running_app()
        try:
            s = app.repo.focus_summary(date.today().isoformat())
        except DatabaseError:
            return
        self.summary_text = (f"Hari ini {s['today_minutes']} menit · "
                             f"total {s['total_minutes']} menit · {s['sessions']} sesi")

    def link_task(self, task_id):
        app = App.get_running_app()
        t = app.repo.get(task_id) if task_id is not None else None
        self.task_id = t["id"] if t else None
        self.task_label = f"Fokus pada: {t['title']}" if t else "Tanpa tugas terkait"

    def set_minutes(self, minutes):
        if self.running:
            return
        self.minutes = minutes
        self.reset()

    def toggle(self):
        if self.running:
            self._stop()
            return
        if self.remaining <= 0:
            self.reset()
        self._end = time.monotonic() + self.remaining
        self.running = True
        self._event = Clock.schedule_interval(self._tick, 0.25)

    def _stop(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None
        self.running = False

    def reset(self):
        self._stop()
        self.remaining = self.minutes * 60
        self._update()

    def _update(self):
        total = max(self.minutes * 60, 1)
        self.time_text = format_timer(self.remaining)
        self.progress = max(self.remaining / total, 0.0)

    def _tick(self, dt):
        left = self._end - time.monotonic()
        self.remaining = max(0, int(left + 0.999))
        self._update()
        if left <= 0:
            self._finish()
            return False
        return True

    def _finish(self):
        self._stop()
        app = App.get_running_app()
        try:
            app.repo.add_focus_session(self.minutes, self.task_id)
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
        self.remaining = 0
        self._update()
        self.refresh_summary()
        app.show_message("Sesi fokus selesai",
                         f"Kerja bagus! {self.minutes} menit fokus tercatat.\n"
                         "Istirahat sejenak sebelum sesi berikutnya.")


class StatsScreen(Screen):
    total = NumericProperty(0)
    done_count = NumericProperty(0)
    pending = NumericProperty(0)
    overdue = NumericProperty(0)
    high_pending = NumericProperty(0)
    percent_done = NumericProperty(0)
    streak_days = NumericProperty(0)
    focus_minutes = NumericProperty(0)
    week_values = ListProperty([])
    week_labels = ListProperty([])
    course_text = StringProperty("")

    def on_pre_enter(self, *args):
        Clock.schedule_once(lambda dt: self.refresh(), 0)

    def refresh(self):
        app = App.get_running_app()
        today = date.today()
        try:
            s = app.repo.stats(today.isoformat())
            days = last_days(today, 7)
            self.week_values = app.repo.completed_per_day(days)
            self.streak_days = streak(app.repo.done_dates(), today)
            self.focus_minutes = app.repo.focus_summary(today.isoformat())["total_minutes"]
        except DatabaseError as exc:
            app.show_message("Kesalahan database", str(exc))
            return
        self.week_labels = [day_short(d) for d in days]
        self.total, self.done_count = s["total"], s["done"]
        self.pending, self.overdue = s["pending"], s["overdue"]
        self.high_pending = s["high_pending"]
        self.percent_done = percent(s["done"], s["total"])
        lines = [f"{c}: {d}/{t} selesai" for c, t, d in s["by_course"][:6]]
        self.course_text = "\n".join(lines) if lines else "Belum ada data."


class SettingsScreen(Screen):
    status_text = StringProperty("")

    def on_pre_enter(self, *args):
        Clock.schedule_once(lambda dt: self._fill(), 0)

    def _fill(self):
        self.ids.in_name.text = App.get_running_app().user_name

    def save_name(self):
        app = App.get_running_app()
        try:
            name = normalize_name(self.ids.in_name.text)
            app.repo.set_setting("nama", name)
        except ValidationError as exc:
            self.status_text = str(exc)
            return
        except DatabaseError as exc:
            self.status_text = str(exc)
            return
        app.user_name = name
        self.status_text = "Nama disimpan."

    def export_backup(self):
        app = App.get_running_app()
        try:
            path = backup.export_json(app.repo, app.backup_dir)
        except (backup.BackupError, DatabaseError) as exc:
            self.status_text = str(exc)
            return
        self.status_text = f"Backup tersimpan:\n{path}"

    def ask_import(self):
        app = App.get_running_app()
        path = backup.latest_backup(app.backup_dir)
        if path is None:
            self.status_text = "Belum ada berkas backup. Buat backup dulu."
            return
        ConfirmDeletePopup(
            title="Pulihkan backup?",
            message=f"Seluruh tugas sekarang akan DIGANTI dengan isi:\n{os.path.basename(path)}",
            confirm_text="Pulihkan",
            on_confirm=lambda: self._import(path),
        ).open()

    def _import(self, path):
        app = App.get_running_app()
        try:
            n = backup.import_json(app.repo, path)
        except (backup.BackupError, DatabaseError) as exc:
            self.status_text = str(exc)
            return
        self.status_text = f"{n} tugas dipulihkan."


# ============================ APLIKASI ============================
class AdityaTaskManagerApp(App):
    title = "Aditya Task Manager"
    repo = ObjectProperty(None)
    user_name = StringProperty("")
    theme_name = StringProperty(DEFAULT_THEME)
    current_screen = StringProperty("list")
    show_nav = BooleanProperty(True)
    # warna tema (diisi apply_theme)
    c_bg = ListProperty([0, 0, 0, 1])
    c_card = ListProperty([0, 0, 0, 1])
    c_card_done = ListProperty([0, 0, 0, 1])
    c_chip = ListProperty([0, 0, 0, 1])
    c_input = ListProperty([0, 0, 0, 1])
    c_accent = ListProperty([0, 0, 0, 1])
    c_warm = ListProperty([0, 0, 0, 1])
    c_muted = ListProperty([0, 0, 0, 1])
    c_danger = ListProperty([0, 0, 0, 1])
    c_text = ListProperty([1, 1, 1, 1])
    c_on_accent = ListProperty([0, 0, 0, 1])
    c_line = ListProperty([0, 0, 0, 1])

    form_back = "list"
    sm = None
    _toast = None

    # ---- siklus hidup ----
    def build(self):
        if platform in ("android", "ios"):
            data_dir = self.user_data_dir
            Window.softinput_mode = "below_target"
        else:
            data_dir = BASE_DIR
            Window.size = (400, 780)
        self.backup_dir = os.path.join(data_dir, "backup")
        self.apply_theme(DEFAULT_THEME)
        try:
            self.repo = TaskRepository(os.path.join(data_dir, "todo.db"))
            self.user_name = self.repo.get_setting("nama", "")
            self.apply_theme(self.repo.get_setting("tema", DEFAULT_THEME))
        except DatabaseError as exc:
            return Label(text=f"Database tidak dapat dibuka:\n{exc}", halign="center")
        Window.bind(on_keyboard=self._on_keyboard)
        root = Builder.load_file(os.path.join(BASE_DIR, "todo.kv"))
        self.sm = root.ids.sm
        self.sm.transition = SlideTransition(duration=0.18)
        self.sm.bind(current=self._on_screen_change)
        return root

    def apply_theme(self, name):
        if name not in PALETTES:
            name = DEFAULT_THEME
        pal = PALETTES[name]
        self.theme_name = name
        for key, value in pal.items():
            setattr(self, f"c_{key}", list(value))
        Window.clearcolor = pal["bg"]

    def set_theme(self, name):
        self.apply_theme(name)
        try:
            self.repo.set_setting("tema", name)
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))

    def priority_color(self, label):
        return {"Rendah": self.c_accent, "Sedang": self.c_warm,
                "Tinggi": self.c_danger}.get(label, self.c_warm)

    # ---- navigasi ----
    def _on_screen_change(self, sm, name):
        self.current_screen = name
        self.show_nav = name in MAIN_TABS

    def go(self, name):
        cur = self.sm.current
        if name == cur:
            return
        self.sm.transition.direction = (
            "left" if SCREEN_ORDER.index(name) > SCREEN_ORDER.index(cur) else "right")
        self.sm.current = name

    def go_back(self):
        self.go(self.form_back if self.sm.current == "form" else "list")

    def open_detail(self, task_id):
        if self.sm.get_screen("detail").load(task_id):
            self.go("detail")
        else:
            self.show_message("Tugas tidak ditemukan", "Tugas ini sudah tidak ada.")
            self.sm.get_screen("list").refresh()

    def open_form(self, task_id=None):
        task = None
        if task_id is not None:
            try:
                task = self.repo.get(task_id)
            except DatabaseError as exc:
                self.show_message("Kesalahan database", str(exc))
                return
            if task is None:
                self.show_message("Tugas tidak ditemukan", "Tugas ini sudah tidak ada.")
                return
        self.form_back = "detail" if self.sm.current == "detail" else "list"
        self.sm.get_screen("form").load(task)
        self.go("form")

    def after_form_save(self, task_id):
        self.sm.get_screen("list").refresh()
        if self.form_back == "detail" and self.sm.get_screen("detail").load(task_id):
            self.go("detail")
        else:
            self.go("list")

    def start_focus(self, task_id):
        focus = self.sm.get_screen("focus")
        focus.link_task(task_id)
        self.go("focus")

    def _on_keyboard(self, window, key, *args):
        if key == 27 and self.sm.current != "list":   # tombol Back Android
            if self.sm.current in ("form", "detail"):
                self.go_back()
            else:
                self.go("list")
            return True
        return False

    # ---- kartu tugas ----
    def make_card(self, t, today):
        due_text, overdue = describe_due(t["due_date"], bool(t["done"]), today)
        label = priority_to_label(t["priority"])
        extras = []
        if t["sub_total"]:
            extras.append(f"Subtugas {t['sub_done']}/{t['sub_total']}")
        if t["repeat"] != "none":
            extras.append(f"Ulang: {repeat_to_label(t['repeat'])}")
        return TaskCard(
            task_id=t["id"], display_title=escape_markup(t["title"]),
            course=t["course"], due_text=due_text, desc_text=t["description"],
            extra_text=" · ".join(extras), priority_text=label,
            priority_color=self.priority_color(label), done=bool(t["done"]),
            overdue=overdue, has_subs=bool(t["sub_total"]),
            sub_progress=percent(t["sub_done"], t["sub_total"]))

    def _refresh_views(self):
        self.sm.get_screen("list").refresh()
        if self.sm.current == "detail":
            self.sm.get_screen("detail").load(self.sm.get_screen("detail").task_id)

    # ---- aksi pada tugas ----
    def toggle_done(self, task_id, currently_done):
        msg = None
        try:
            if currently_done:
                self.repo.set_done(task_id, False)
            else:
                res = self.repo.complete_task(task_id)
                if res["next_id"]:
                    msg = f"Tugas berulang dibuat untuk {res['next_due']}"
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
        self._refresh_views()
        if msg:
            self.show_toast(msg)

    def ask_delete(self, task_id):
        try:
            task = self.repo.get(task_id)
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
            return
        if task is None:
            self.sm.get_screen("list").refresh()
            return
        ConfirmDeletePopup(
            title="Hapus tugas?",
            message=f'Tugas "{task["title"]}" akan dihapus permanen.',
            on_confirm=lambda: self.delete_task(task_id),
        ).open()

    def delete_task(self, task_id):
        snap = None
        try:
            snap = self.repo.snapshot(task_id)
            self.repo.delete(task_id)
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
        if self.sm.current == "detail":
            self.go("list")
        self.sm.get_screen("list").refresh()
        if snap:
            self.show_toast("Tugas dihapus", "Urungkan", lambda: self.undo_delete(snap))

    def undo_delete(self, snap):
        try:
            self.repo.restore(snap)
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
        self.sm.get_screen("list").refresh()

    def ask_clear_done(self):
        try:
            n = len(self.repo.list_tasks(1))
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
            return
        if n == 0:
            self.show_message("Tidak ada tugas selesai",
                              "Belum ada tugas selesai yang bisa dihapus.")
            return
        ConfirmDeletePopup(
            title=f"Hapus {n} tugas selesai?",
            message=f"{n} tugas yang sudah selesai akan dihapus permanen.",
            on_confirm=self.clear_done,
        ).open()

    def clear_done(self):
        try:
            self.repo.delete_done()
        except DatabaseError as exc:
            self.show_message("Kesalahan database", str(exc))
        self.sm.get_screen("list").refresh()

    # ---- pesan ----
    def show_message(self, title, message):
        MessagePopup(title=title, message=message).open()

    def show_toast(self, message, action_text="", on_action=None, seconds=5):
        if self._toast is not None:
            self._toast.close()
        toast = Toast(message=message, action_text=action_text, on_action=on_action)
        self.root.add_widget(toast)
        self._toast = toast
        Clock.schedule_once(lambda dt: toast.close(), seconds)


if __name__ == "__main__":
    AdityaTaskManagerApp().run()
