import csv, json, os, sqlite3
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox, simpledialog, filedialog

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tugas.db")
TEMA = {"terang": ("#e6ecfb", "#ffffff", "#17213f", "#2b50d8"),
        "gelap": ("#0d1327", "#161e38", "#eef1fb", "#4a6cf0")}


def jalankan(sql, data=()):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    with conn:
        hasil = conn.execute(sql, data).fetchall()
    conn.close()
    return hasil


def siapkan_db():
    jalankan("CREATE TABLE IF NOT EXISTS tugas (id INTEGER PRIMARY KEY AUTOINCREMENT,"
             " judul TEXT NOT NULL, selesai INTEGER DEFAULT 0)")
    kolom = [k["name"] for k in jalankan("PRAGMA table_info(tugas)")]
    for nama in ("dibuat", "selesai_pada"):
        if nama not in kolom:
            jalankan(f"ALTER TABLE tugas ADD COLUMN {nama} TEXT")


def cek_judul(judul, kecuali=0):
    judul = " ".join(judul.split())
    lain = jalankan("SELECT judul FROM tugas WHERE id != ?", (kecuali,))
    pesan = ""
    if not judul:
        pesan = "Judul tugas wajib diisi"
    elif len(judul) > 100:
        pesan = "Judul maksimal 100 karakter"
    elif judul.lower() in (b["judul"].lower() for b in lain):
        pesan = "Tugas dengan judul itu sudah ada"
    if pesan:
        messagebox.showwarning("Periksa judul", pesan)
        return None
    return judul


def muat(*_):
    tabel.delete(*tabel.get_children())
    kata = cari.get().strip().lower()
    for b in jalankan("SELECT * FROM tugas ORDER BY id"):
        status = "Selesai" if b["selesai"] else "Belum"
        if kata in b["judul"].lower() and saring.get() in ("Semua", status):
            tabel.insert("", "end", iid=b["id"], values=(status, b["judul"]))
    gambar_grafik()


def gambar_grafik():
    _, kertas, teks, biru = TEMA[tema]
    semua = jalankan("SELECT * FROM tugas")
    total, beres = len(semua), sum(b["selesai"] for b in semua)
    persen = round(beres * 100 / total) if total else 0
    ringkasan.config(text=f"{beres} dari {total} tugas selesai ({persen}%)")
    grafik.delete("all")
    hari_list = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]
    jumlah = [sum(b["selesai_pada"] == h.isoformat() for b in semua) for h in hari_list]
    for i, (h, n) in enumerate(zip(hari_list, jumlah)):
        x, tinggi = 20 + i * 75, n / max(1, *jumlah) * 55
        grafik.create_rectangle(x, 80 - tinggi, x + 45, 80, fill=biru, width=0)
        grafik.create_text(x + 22, 70 - tinggi, text=n, fill=teks)
        nama = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"][h.weekday()]
        grafik.create_text(x + 22, 93, text=nama, fill=teks)


def tambah(*_):
    judul = cek_judul(masukan.get())
    if judul:
        jalankan("INSERT INTO tugas (judul, selesai, dibuat) VALUES (?, 0, ?)",
                 (judul, date.today().isoformat()))
        masukan.delete(0, "end")
        muat()


def terpilih():
    if not tabel.selection():
        messagebox.showinfo("Pilih tugas", "Klik salah satu tugas terlebih dahulu")
        return None
    return jalankan("SELECT * FROM tugas WHERE id = ?", (tabel.selection()[0],))[0]


def tandai(*_):
    t = terpilih()
    if t:
        baru = 0 if t["selesai"] else 1
        jalankan("UPDATE tugas SET selesai = ?, selesai_pada = ? WHERE id = ?",
                 (baru, date.today().isoformat() if baru else None, t["id"]))
        muat()


def ubah():
    t = terpilih()
    if t:
        isi = simpledialog.askstring("Ubah tugas", "Judul baru:", initialvalue=t["judul"])
        judul = cek_judul(isi, t["id"]) if isi is not None else None
        if judul:
            jalankan("UPDATE tugas SET judul = ? WHERE id = ?", (judul, t["id"]))
            muat()


def hapus():
    t = terpilih()
    if t and messagebox.askyesno("Hapus", f"Hapus tugas \"{t['judul']}\"?"):
        jalankan("DELETE FROM tugas WHERE id = ?", (t["id"],))
        muat()


def ekspor(jenis):
    berkas = filedialog.asksaveasfilename(defaultextension=f".{jenis}",
                                          initialfile=f"tugas_{date.today()}.{jenis}",
                                          filetypes=[(jenis.upper(), f"*.{jenis}")])
    if not berkas:
        return
    data = [{**dict(b), "selesai": bool(b["selesai"])} for b in jalankan("SELECT * FROM tugas")]
    try:
        if jenis == "json":
            with open(berkas, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        else:
            with open(berkas, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, ["id", "judul", "selesai", "dibuat", "selesai_pada"], delimiter=";")
                w.writeheader()
                for d in data:
                    if d["judul"].startswith(("=", "+", "-", "@")):
                        d["judul"] = "'" + d["judul"]
                    w.writerow({**d, "selesai": "Ya" if d["selesai"] else "Tidak"})
        messagebox.showinfo("Ekspor", "Data berhasil disimpan")
    except OSError as e:
        messagebox.showerror("Ekspor gagal", str(e))


def pakai_tema():
    latar, kertas, teks, biru = TEMA[tema]
    app.config(bg=latar)
    gaya.configure(".", background=latar, foreground=teks, fieldbackground=kertas, font=("Segoe UI", 10))
    gaya.configure("TButton", background=kertas)
    gaya.map("TButton", background=[("active", biru)], foreground=[("active", "white")])
    gaya.configure("Treeview", background=kertas, fieldbackground=kertas, foreground=teks, rowheight=28)
    gaya.map("Treeview", background=[("selected", biru)], foreground=[("selected", "white")])
    gaya.map("TCombobox", fieldbackground=[("readonly", kertas)])
    grafik.config(bg=kertas)
    gambar_grafik()


def ganti_tema():
    global tema
    tema = "gelap" if tema == "terang" else "terang"
    pakai_tema()


def baris():
    f = ttk.Frame(app)
    f.pack(fill="x", padx=16, pady=5)
    return f


siapkan_db()
tema = "terang"
app = tk.Tk()
app.title("Aplikasi Daftar Tugas")
app.geometry("580x640")
app.minsize(560, 560)
gaya = ttk.Style()
gaya.theme_use("clam")

atas = baris()
ttk.Label(atas, text="Daftar Tugas", font=("Segoe UI", 20, "bold")).pack(side="left")
ttk.Button(atas, text="Mode Terang/Gelap", command=ganti_tema).pack(side="right")
ringkasan = ttk.Label(baris())
ringkasan.pack(anchor="w")
grafik = tk.Canvas(app, height=105, highlightthickness=0)
grafik.pack(fill="x", padx=16)

f = baris()
masukan = ttk.Entry(f)
masukan.pack(side="left", fill="x", expand=True)
masukan.bind("<Return>", tambah)
ttk.Button(f, text="Tambah", command=tambah).pack(side="left", padx=(8, 0))

f = baris()
ttk.Label(f, text="Cari:").pack(side="left")
cari = ttk.Entry(f)
cari.pack(side="left", fill="x", expand=True, padx=8)
cari.bind("<KeyRelease>", muat)
saring = ttk.Combobox(f, values=["Semua", "Belum", "Selesai"], state="readonly", width=10)
saring.set("Semua")
saring.pack(side="left")
saring.bind("<<ComboboxSelected>>", muat)

bawah = ttk.Frame(app)
bawah.pack(side="bottom", fill="x", padx=16, pady=10)
for teks_tombol, aksi in [("Selesai/Belum", tandai), ("Edit", ubah), ("Hapus", hapus),
                          ("Ekspor CSV", lambda: ekspor("csv")), ("Ekspor JSON", lambda: ekspor("json"))]:
    ttk.Button(bawah, text=teks_tombol, command=aksi).pack(side="left", expand=True, fill="x", padx=2)

tabel = ttk.Treeview(app, columns=("status", "judul"), show="headings")
tabel.heading("status", text="Status")
tabel.heading("judul", text="Judul Tugas")
tabel.column("status", width=80, stretch=False)
tabel.pack(fill="both", expand=True, padx=16, pady=5)
tabel.bind("<Double-1>", tandai)

pakai_tema()
muat()
app.mainloop()
