"""Wing Analyzer - GUI (tkinter + matplotlib). Pokretanje: python app.py"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

import wing_core as wc

FIELDS = [  # (kljuc, labela, jedinica)
    ("name", "Naziv letelice", ""),
    ("span", "Raspon krila b", "m"),
    ("root_chord", "Korenska tetiva cr", "m"),
    ("tip_chord", "Vršna tetiva ct", "m"),
    ("sweep_le", "Strela napadne ivice", "deg"),
    ("mass", "Masa letelice", "kg"),
    ("clmax", "CLmax", "-"),
    ("e", "Oswald faktor e", "-"),
    ("cruise_speed", "Brzina krstarenja", "m/s"),
    ("altitude", "Visina leta (uslov analize)", "m"),
    ("dT", "Odstupanje od ISA (dT)", "K"),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Analiza krila | Geometrija i performanse")
        self.geometry("1150x760")
        self.result = None
        self.vars = {}
        nb = self.nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        self.t_input = ttk.Frame(nb); self.t_calc = ttk.Frame(nb)
        self.t_anal = ttk.Frame(nb); self.t_rep = ttk.Frame(nb)
        for t, n in ((self.t_input, "1. Ulazni podaci"), (self.t_calc, "2. Kalkulacije"),
                     (self.t_anal, "3. Analiza"), (self.t_rep, "4. Izveštaj")):
            nb.add(t, text=n)
        self.build_input(); self.build_calc(); self.build_analysis(); self.build_report()
        ttk.Label(self, text=f"Proračun: {wc.BACKEND}", relief="sunken", anchor="w").pack(fill="x")
        self.run()

    # ---------------- tab 1
    def build_input(self):
        left = ttk.LabelFrame(self.t_input, text="Osnovni podaci"); left.pack(side="left", fill="y", padx=10, pady=10)
        for i, (k, lab, unit) in enumerate(FIELDS):
            ttk.Label(left, text=lab).grid(row=i, column=0, sticky="w", padx=6, pady=4)
            v = tk.StringVar(value=str(wc.DEFAULT_INPUT[k]))
            ttk.Entry(left, textvariable=v, width=22).grid(row=i, column=1, padx=6)
            ttk.Label(left, text=unit).grid(row=i, column=2, sticky="w")
            self.vars[k] = v
            if k != "name":
                v.trace_add("write", lambda *a: self.live_preview())
        bf = ttk.Frame(left); bf.grid(row=len(FIELDS), column=0, columnspan=3, pady=10)
        ttk.Button(bf, text="Preračunaj", command=self.run).pack(side="left", padx=4)
        ttk.Button(bf, text="Učitaj podatke", command=self.load).pack(side="left", padx=4)
        ttk.Button(bf, text="Sačuvaj podatke", command=self.save).pack(side="left", padx=4)
        right = ttk.LabelFrame(self.t_input, text="Oblik krila"); right.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.fig_in = Figure(figsize=(6, 4), dpi=100)
        self.cv_in = FigureCanvasTkAgg(self.fig_in, right); self.cv_in.get_tk_widget().pack(fill="both", expand=True)

    def read_input(self):
        d = {}
        for k, _, _ in FIELDS:
            s = self.vars[k].get().strip()
            d[k] = s if k == "name" else float(s.replace(",", "."))
        return d

    def live_preview(self):
        try:
            inp = self.read_input()
            if wc.validate(inp): return
            r = wc.compute(inp)
            self.fig_in.clear(); wc.fig_planform(self.fig_in, r); self.fig_in.tight_layout(); self.cv_in.draw_idle()
        except ValueError:
            pass

    def save(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(self.read_input(), f, indent=2, ensure_ascii=False)

    def load(self):
        p = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if p:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                if k in self.vars: self.vars[k].set(str(v))
            self.run()

    # ---------------- tab 2
    def build_calc(self):
        cols = ("Velicina", "Vrednost", "Jedinica")
        self.tree = ttk.Treeview(self.t_calc, columns=cols, show="headings", height=30)
        for c, w in zip(cols, (380, 180, 100)):
            self.tree.heading(c, text=c); self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("sec", background="#dbe9f6", font=("TkDefaultFont", 10, "bold"))
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

    def fill_calc(self, r):
        self.tree.delete(*self.tree.get_children())
        rows = [
            ("GEOMETRIJA KRILA", None, None),
            ("Raspon krila b", f"{r['span']:.3f}", "m"),
            ("Površina krila S", f"{r['S']:.3f}", "m2"),
            ("Suženje λ", f"{r['lambda']:.3f}", "-"),
            ("Srednja geometrijska tetiva (S/b)", f"{r['c_mean']:.3f}", "m"),
            ("Srednja aerodinamicka tetiva MAC", f"{r['MAC']:.3f}", "m"),
            ("Položaj MAC po rasponu yMAC", f"{r['yMAC']:.3f}", "m"),
            ("Položaj napadne ivice MAC xMAC", f"{r['xMAC']:.3f}", "m"),
            ("Strela c/4", f"{r['sweep_c4']:.2f}", "deg"),
            ("Izduzenost krila AR", f"{r['AR']:.2f}", "-"),
            ("OPTERECENJE KRILA", None, None),
            ("Opterecenje krila W/S", f"{r['wing_loading']:.1f}", "kg/m2"),
            ("Opterecenje krila W/S", f"{r['wing_loading_N']:.0f}", "N/m2"),
            ("USLOV ANALIZE - VAZDUH", None, None),
            ("Visina", f"{r['altitude']:.0f}", "m"),
            ("Temperatura", f"{r['T']-273.15:.1f}", "C"),
            ("Pritisak", f"{r['p']:.0f}", "Pa"),
            ("Gustina vazduha rho", f"{r['rho']:.4f}", "kg/m3"),
            ("Relativna gustina sigma", f"{r['sigma']:.4f}", "-"),
            ("Gustinska visina", f"{r['h_density']:.0f}", "m"),
            ("PERFORMANSE", None, None),
            ("Brzina sloma Vs (uslov analize)", f"{r['Vs']*3.6:.1f}", "km/h"),
            ("Brzina sloma Vs (nivo mora)", f"{r['Vs_sl']*3.6:.1f}", "km/h"),
            ("CL u krstarenju", f"{r['CL_cruise']:.3f}", "-"),
            ("CDi u krstarenju", f"{r['CDi_cruise']:.5f}", "-"),
            ("Machov broj", f"{r['mach']:.3f}", "-"),
        ]
        for a, b, c in rows:
            if b is None: self.tree.insert("", "end", values=(a, "", ""), tags=("sec",))
            else: self.tree.insert("", "end", values=(a, b, c))

    # ---------------- tab 3
    def build_analysis(self):
        self.nb_an = ttk.Notebook(self.t_anal); self.nb_an.pack(fill="both", expand=True)
        self.canvases = []
        for title, fn in wc.FIGURES:
            fr = ttk.Frame(self.nb_an); self.nb_an.add(fr, text=title)
            fig = Figure(figsize=(9, 5), dpi=100)
            cv = FigureCanvasTkAgg(fig, fr)
            NavigationToolbar2Tk(cv, fr).update()
            cv.get_tk_widget().pack(fill="both", expand=True)
            self.canvases.append((fig, cv, fn))

    def fill_analysis(self, r):
        for fig, cv, fn in self.canvases:
            fig.clear(); fn(fig, r)
            try: fig.tight_layout()
            except Exception: pass
            cv.draw_idle()

    # ---------------- tab 4
    def build_report(self):
        bar = ttk.Frame(self.t_rep); bar.pack(fill="x", padx=10, pady=6)
        ttk.Button(bar, text="Izvezi PDF", command=self.export_pdf).pack(side="left")
        ttk.Button(bar, text="Izvezi tekst", command=self.export_txt).pack(side="left", padx=6)
        self.txt = tk.Text(self.t_rep, font=("Courier New", 10), wrap="none")
        self.txt.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def export_pdf(self):
        if not self.result: return
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if p:
            wc.export_pdf(self.result, p); messagebox.showinfo("Gotovo", f"Sacuvano: {p}")

    def export_txt(self):
        if not self.result: return
        p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Tekst", "*.txt")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(wc.report_text(self.result))

    # ---------------- pokretanje
    def run(self):
        try:
            inp = self.read_input()
        except ValueError:
            messagebox.showerror("Greška", "Proverite brojčana polja. Unesite važeće brojeve."); return
        errs = wc.validate(inp)
        if errs:
            messagebox.showerror("Proverite unos", "\n".join(errs)); return
        self.result = r = wc.compute(inp)
        self.fill_calc(r); self.fill_analysis(r)
        self.txt.delete("1.0", "end"); self.txt.insert("1.0", wc.report_text(r))
        self.fig_in.clear(); wc.fig_planform(self.fig_in, r); self.fig_in.tight_layout(); self.cv_in.draw_idle()


if __name__ == "__main__":
    App().mainloop()


