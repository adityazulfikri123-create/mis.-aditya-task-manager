"""Membuat MOCKUP ILUSTRATIF desain antarmuka (bukan screenshot aplikasi)."""
from PIL import Image, ImageDraw, ImageFont
import os
import sys

S = 2  # skala
W, H = 400, 780
NAVY = (11, 31, 58); CARD = (18, 48, 90); CARD_DONE = (15, 39, 72)
CHIP = (27, 63, 115); INPUT = (14, 40, 80); CYAN = (34, 211, 238)
ORANGE = (251, 146, 60); MUTED = (157, 180, 214); WHITE = (255, 255, 255)
DANGER = (239, 68, 68)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(sz, bold=False):
    return ImageFont.truetype(FB if bold else F, int(sz * S))


class Canvas:
    def __init__(self, label):
        self.im = Image.new("RGB", (W * S, (H + 34) * S), (30, 30, 30))
        self.d = ImageDraw.Draw(self.im, "RGBA")
        self.d.rectangle([0, 0, W * S, H * S], fill=NAVY)
        self.d.rectangle([0, H * S, W * S, (H + 34) * S], fill=(60, 20, 20))
        self.t(8, H + 9, label, 10, (255, 200, 200))

    def rr(self, x, y, w, h, fill, r=12, outline=None):
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S],
                                 radius=r * S, fill=fill, outline=outline,
                                 width=S if outline else 0)

    def t(self, x, y, s, sz, col=WHITE, bold=False, anchor="la"):
        self.d.text((x * S, y * S), s, font=font(sz, bold), fill=col,
                    anchor=anchor)

    def btn(self, x, y, w, h, s, fill, col=WHITE, sz=12):
        self.rr(x, y, w, h, fill)
        self.t(x + w / 2, y + h / 2, s, sz, col, True, "mm")

    def save(self, p):
        self.im.save(p)


def header(c):
    c.t(16, 22, "Aditya Task Manager", 20, WHITE, True)
    c.t(16, 50, "Kelola tugas kuliahmu dengan rapi", 10, MUTED)
    c.btn(292, 18, 92, 40, "Statistik", CHIP, WHITE, 12)


def summary(c, n, y=70):
    c.rr(16, y, 368, 60, CARD, 16)
    c.t(52, y + 30, str(n), 30, ORANGE, True, "mm")
    c.t(86, y + 30, "tugas belum selesai", 13, MUTED, False, "lm")


def search(c, text="", y=140):
    c.rr(16, y, 368, 44, INPUT, 12, outline=(51, 89, 153))
    c.t(30, y + 13, text if text else "Cari judul, mata kuliah, atau deskripsi", 12,
        WHITE if text else (110, 132, 170))


def sortrow(c, mode="Tenggat", y=240):
    c.btn(16, y, 180, 34, "Urut: " + mode, CHIP, WHITE, 11)
    c.btn(204, y, 180, 34, "Hapus yang selesai", CHIP, (255, 140, 140), 11)


def chips(c, active, y=192):
    for lbl, x, w in [("Semua", 16, 112), ("Belum Selesai", 136, 128),
                      ("Selesai", 272, 112)]:
        on = lbl == active
        c.btn(x, y, w, 38, lbl, CYAN if on else CHIP, NAVY if on else WHITE, 12)


def card(c, y, title, course, due, desc, done=False, overdue=False, prio="Sedang"):
    h = 150
    c.rr(16, y, 368, h, CARD_DONE if done else CARD, 16)
    pc = {"Rendah": CYAN, "Sedang": ORANGE, "Tinggi": DANGER}[prio]
    bar = MUTED if done else pc
    c.rr(16, y + 14, 4, h - 28, bar, 2)
    tcol = MUTED if done else WHITE
    c.t(34, y + 14, title, 15 if len(title) < 30 else 12.5, tcol, True)
    if done:
        w = c.d.textlength(title, font=font(15, True)) / S
        c.d.line([34 * S, (y + 23) * S, (34 + w) * S, (y + 23) * S],
                 fill=MUTED, width=S)
    c.t(34, y + 40, course, 11, MUTED)
    c.t(372, y + 40, "Prioritas " + prio, 10.5, MUTED if done else pc, True, "ra")
    c.t(34, y + 60, due, 11, MUTED if done else ((255, 140, 140) if overdue else CYAN),
        True)
    c.t(34, y + 82, desc, 11, (217, 229, 247))
    by = y + h - 52
    if done:
        c.btn(30, by, 102, 40, "Buka lagi", CHIP)
    else:
        c.btn(30, by, 102, 40, "Selesai", CYAN, NAVY)
    c.btn(140, by, 102, 40, "Ubah", CHIP)
    c.btn(250, by, 122, 40, "Hapus", CHIP, (255, 140, 140))


def fab(c):
    c.btn(16, H - 72, 368, 54, "+ Tambah Tugas", ORANGE, NAVY, 15)


def form(c, title, vals, err=None, focus=None):
    c.btn(16, 18, 92, 44, "Kembali", CHIP)
    c.t(122, 40, title, 19, WHITE, True, "lm")
    labels = ["Judul tugas", "Mata kuliah", "Tanggal tenggat (YYYY-MM-DD)",
              "Prioritas", "Deskripsi singkat (opsional)"]
    hints = ["Contoh: Laporan praktikum 3", "Contoh: Pemrograman Mobile",
             "2026-12-31", "", "Catatan tambahan"]
    y = 80
    for i, lb in enumerate(labels):
        c.t(16, y, lb, 10.5, MUTED)
        y += 22
        h = 90 if i == 4 else (42 if i == 3 else 48)
        w = 272 if i == 2 else 368
        if i == 3:
            for k, (nm, col) in enumerate([("Rendah", CYAN), ("Sedang", ORANGE), ("Tinggi", DANGER)]):
                on = nm == vals[3]
                c.btn(16 + k * 126, y, 116, 42, nm, col if on else CHIP, NAVY if on and nm != "Tinggi" else WHITE, 12)
            y += h + 8
            continue
        c.rr(16, y, w, h, INPUT, 12, outline=CYAN if focus == i else (51, 89, 153))
        v = vals[i]
        c.t(30, y + 14, v if v else hints[i], 13,
            WHITE if v else (110, 132, 170))
        if i == 2:
            c.btn(296, y, 88, 48, "Hari ini", CHIP, WHITE, 12)
        y += h + 8
    if err:
        c.t(16, y, err[0], 10.5, (255, 153, 153))
        if len(err) > 1:
            c.t(16, y + 16, err[1], 10.5, (255, 153, 153))
        y += 44
    c.btn(16, y + 6, 128, 50, "Batal", CHIP, WHITE, 13)
    c.btn(154, y + 6, 230, 50, "Simpan Tugas", ORANGE, NAVY, 14)


def base_list(c, n, active, mode="Tenggat", q=""):
    header(c); summary(c, n); search(c, q); chips(c, active); sortrow(c, mode)


def main(out):
    os.makedirs(out, exist_ok=True)
    LB = "MOCKUP ILUSTRATIF DESAIN - bukan screenshot aplikasi yang dijalankan"
    T1 = ("Laporan Praktikum Pemrograman Mobile", "Pemrograman Mobile",
          "Tenggat 28 Nov 2026 · 9 hari lagi",
          "Aplikasi to-do list Kivy, laporan, kode sumber.")
    T2 = ("Kuis Basis Data Bab 4", "Basis Data",
          "Tenggat 27 Nov 2026 · 8 hari lagi", "Normalisasi sampai 3NF.")
    T3 = ("Resume Jurnal Jaringan Komputer", "Jaringan Komputer",
          "Tenggat 22 Nov 2026", "Minimal 2 halaman.")
    y1, y2 = 284, 442

    c = Canvas(LB); base_list(c, 2, "Semua", "Prioritas")
    card(c, y1, *T1, prio="Tinggi"); card(c, y2, *T3, done=True, prio="Rendah"); fab(c)
    c.save(f"{out}/mockup_1_beranda.png")

    c = Canvas(LB); base_list(c, 0, "Semua")
    c.rr(16, 284, 368, 200, CARD, 18)
    c.t(200, 360, "Belum ada tugas", 18, WHITE, True, "mm")
    c.t(200, 395, "Ketuk tombol + Tambah Tugas untuk", 12, MUTED, False, "mm")
    c.t(200, 413, "mencatat tugas pertamamu.", 12, MUTED, False, "mm")
    fab(c); c.save(f"{out}/mockup_2_kosong.png")

    c = Canvas(LB); form(c, "Tambah Tugas", ["", "", "", "Sedang", ""], focus=0)
    c.save(f"{out}/mockup_3_tambah.png")

    c = Canvas(LB)
    form(c, "Ubah Tugas", ["Laporan Praktikum Pemrograman Mobile",
                           "Pemrograman Mobile", "31-12-2026", "Tinggi",
                           "Aplikasi to-do list Kivy."],
         err=["Tanggal tidak valid. Gunakan format YYYY-MM-DD dan",
              "tanggal yang ada di kalender, contoh 2026-12-31."], focus=2)
    c.save(f"{out}/mockup_4_ubah_validasi.png")

    c = Canvas(LB); base_list(c, 2, "Semua"); card(c, y1, *T2); fab(c)
    c.d.rectangle([0, 0, W * S, H * S], fill=(0, 0, 0, 160))
    c.rr(28, 270, 344, 210, (11, 31, 58), 14, outline=CYAN)
    c.t(48, 290, "Hapus tugas?", 17, WHITE, True)
    c.d.line([48 * S, 322 * S, 352 * S, 322 * S], fill=CYAN, width=S)
    c.t(200, 354, 'Tugas "Kuis Basis Data Bab 4" akan', 12, WHITE, False, "mm")
    c.t(200, 372, "dihapus permanen dan tidak dapat", 12, WHITE, False, "mm")
    c.t(200, 390, "dikembalikan.", 12, WHITE, False, "mm")
    c.btn(48, 424, 140, 40, "Batal", CHIP)
    c.btn(200, 424, 152, 40, "Hapus", DANGER)
    c.save(f"{out}/mockup_5_konfirmasi_hapus.png")

    c = Canvas(LB); base_list(c, 2, "Selesai")
    card(c, y1, *T3, done=True, prio="Rendah"); fab(c)
    c.save(f"{out}/mockup_6_filter_selesai.png")

    c = Canvas(LB); base_list(c, 2, "Semua", "Terbaru", "basis")
    card(c, y1, *T2); fab(c)
    c.save(f"{out}/mockup_7_pencarian.png")

    c = Canvas(LB)
    c.btn(16, 18, 92, 44, "Kembali", CHIP); c.t(122, 40, "Statistik Tugas", 19, WHITE, True, "lm")
    def box(x, y, w, v, cap, col=WHITE):
        c.rr(x, y, w, 96, CARD, 16); c.t(x + w / 2, y + 36, v, 28, col, True, "mm")
        c.t(x + w / 2, y + 72, cap, 10.5, MUTED, False, "mm")
    box(16, 80, 116, "3", "Total tugas"); box(142, 80, 116, "2", "Belum selesai", ORANGE)
    box(268, 80, 116, "1", "Selesai", CYAN)
    box(16, 186, 178, "0", "Terlambat"); box(206, 186, 178, "1", "Prioritas tinggi", DANGER)
    c.rr(16, 292, 368, 84, CARD, 16); c.t(34, 312, "Progres penyelesaian: 33%", 13, WHITE, True)
    c.rr(34, 340, 332, 12, CHIP, 6); c.rr(34, 340, 110, 12, CYAN, 6)
    c.rr(16, 388, 368, 200, CARD, 16); c.t(34, 404, "Per mata kuliah", 13, WHITE, True)
    for k, ln in enumerate(["Basis Data: 0/1 selesai", "Jaringan Komputer: 1/1 selesai",
                            "Pemrograman Mobile: 0/1 selesai"]):
        c.t(34, 436 + k * 24, ln, 12, MUTED)
    c.save(f"{out}/mockup_8_statistik.png")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "mockup_desain")
