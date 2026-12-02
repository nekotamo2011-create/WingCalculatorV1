"""wing_core.py - most izmedju Pythona i C++ jezgra + grafikoni + izvestaj.
Ako C++ biblioteka nije kompajlirana, koristi se identican Python fallback."""
import ctypes, math, os, sys, subprocess, datetime

G0, R, T0, P0 = 9.80665, 287.05287, 288.15, 101325.0
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- C++ biblioteka
def _lib_name():
    return "wingcalc.dll" if sys.platform.startswith("win") else (
        "libwingcalc.dylib" if sys.platform == "darwin" else "libwingcalc.so")


def build_cpp():
    out = os.path.join(HERE, _lib_name())
    cmd = ["g++", "-O2", "-shared", "-fPIC", os.path.join(HERE, "wingcalc.cpp"), "-o", out]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except Exception:
        return False


def _load():
    path = os.path.join(HERE, _lib_name())
    if not os.path.exists(path):
        build_cpp()
    try:
        lib = ctypes.CDLL(path)
    except OSError:
        return None
    d = ctypes.c_double
    P = ctypes.POINTER(d)
    lib.atmosphere.argtypes = [d, d, P]
    lib.air_density.argtypes = [d, d]; lib.air_density.restype = d
    lib.density_altitude.argtypes = [d]; lib.density_altitude.restype = d
    lib.wing_geometry.argtypes = [d, d, d, d, P]
    lib.wing_loading_kg.argtypes = [d, d]; lib.wing_loading_kg.restype = d
    lib.stall_speed.argtypes = [d, d, d, d]; lib.stall_speed.restype = d
    lib.induced_cd.argtypes = [d, d, d]; lib.induced_cd.restype = d
    lib.required_cl.argtypes = [d, d, d, d]; lib.required_cl.restype = d
    return lib


LIB = _load()
BACKEND = "C++ (ctypes)" if LIB else "Python (fallback)"


# ---------------------------------------------------------------- Python fallback
def _py_atmosphere(h, dT):
    h = min(max(h, 0), 20000)
    L = -0.0065
    if h <= 11000:
        Ti = T0 + L * h
        p = P0 * (Ti / T0) ** (-G0 / (L * R))
    else:
        T11 = T0 + L * 11000
        p11 = P0 * (T11 / T0) ** (-G0 / (L * R))
        Ti = T11
        p = p11 * math.exp(-G0 * (h - 11000) / (R * T11))
    T = Ti + dT
    rho = p / (R * T)
    return T, p, rho, rho / (P0 / (R * T0)), math.sqrt(1.4 * R * T)


# ---------------------------------------------------------------- javni API
def atmosphere(h, dT=0.0):
    """vraca (T[K], p[Pa], rho[kg/m3], sigma, a[m/s])"""
    if LIB:
        o = (ctypes.c_double * 5)()
        LIB.atmosphere(h, dT, o)
        return tuple(o)
    return _py_atmosphere(h, dT)


def air_density(h, dT=0.0):
    return LIB.air_density(h, dT) if LIB else _py_atmosphere(h, dT)[2]


def density_altitude(rho):
    if LIB:
        return LIB.density_altitude(rho)
    lo, hi = 0.0, 20000.0
    if rho >= air_density(0): return 0.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if air_density(mid) > rho else (lo, mid)
    return (lo + hi) / 2


def wing_geometry(b, cr, ct, sweep_le):
    if LIB:
        o = (ctypes.c_double * 9)()
        LIB.wing_geometry(b, cr, ct, sweep_le, o)
        v = list(o)
    else:
        S = 0.5 * b * (cr + ct); lam = ct / cr
        mac = 2 / 3 * cr * (1 + lam + lam ** 2) / (1 + lam)
        ymac = b / 6 * (1 + 2 * lam) / (1 + lam)
        t = math.tan(math.radians(sweep_le)); dc = (cr - ct) / (b / 2)
        v = [S, lam, mac, ymac, b * b / S, ymac * t, S / b,
             math.degrees(math.atan(t - .25 * dc)), math.degrees(math.atan(t - .5 * dc))]
    keys = ["S", "lambda", "MAC", "yMAC", "AR", "xMAC", "c_mean", "sweep_c4", "sweep_c2"]
    return dict(zip(keys, v))


def stall_speed(m, S, rho, clmax):
    return LIB.stall_speed(m, S, rho, clmax) if LIB else math.sqrt(2 * m * G0 / (rho * S * clmax))


def induced_cd(cl, e, ar):
    return LIB.induced_cd(cl, e, ar) if LIB else cl * cl / (math.pi * e * ar)


def required_cl(m, S, rho, V):
    return LIB.required_cl(m, S, rho, V) if LIB else 2 * m * G0 / (rho * V * V * S)


# ---------------------------------------------------------------- glavni proracun
DEFAULT_INPUT = dict(name="Cessna 172 (primer)", span=11.0, root_chord=1.63, tip_chord=1.13,
                     sweep_le=0.0, mass=1111.0, clmax=1.6, e=0.8,
                     altitude=1500.0, dT=0.0, cruise_speed=60.0)


def compute(inp):
    g = wing_geometry(inp["span"], inp["root_chord"], inp["tip_chord"], inp["sweep_le"])
    T, p, rho, sigma, a = atmosphere(inp["altitude"], inp["dT"])
    r = dict(inp)
    r.update(g)
    r.update(T=T, p=p, rho=rho, sigma=sigma, a=a, h_density=density_altitude(rho))
    r["wing_loading"] = inp["mass"] / g["S"]                   # kg/m2
    r["wing_loading_N"] = inp["mass"] * G0 / g["S"]            # N/m2
    r["Vs"] = stall_speed(inp["mass"], g["S"], rho, inp["clmax"])
    r["Vs_sl"] = stall_speed(inp["mass"], g["S"], air_density(0), inp["clmax"])
    r["CL_cruise"] = required_cl(inp["mass"], g["S"], rho, inp["cruise_speed"])
    r["CDi_cruise"] = induced_cd(r["CL_cruise"], inp["e"], g["AR"])
    r["mach"] = inp["cruise_speed"] / a
    r["class_AR"] = ("niska izduzenost (AR < 6)" if g["AR"] < 6 else
                     "srednja izduzenost (6 - 12)" if g["AR"] < 12 else
                     "visoka izduzenost - jedrilicarski tip (AR > 12)")
    return r


def validate(inp):
    errs = []
    if inp["span"] <= 0: errs.append("Raspon krila mora biti > 0.")
    if inp["root_chord"] <= 0 or inp["tip_chord"] <= 0: errs.append("Tetive moraju biti > 0.")
    if inp["tip_chord"] > inp["root_chord"] * 1.5: errs.append("Vrsna tetiva je mnogo veca od korenske.")
    if inp["mass"] <= 0: errs.append("Masa mora biti > 0.")
    if inp["clmax"] <= 0 or inp["e"] <= 0 or inp["e"] > 1.2: errs.append("Proveri CLmax i Oswald faktor e.")
    if not (0 <= inp["altitude"] <= 20000): errs.append("Visina mora biti 0 - 20000 m.")
    if inp["cruise_speed"] <= 0: errs.append("Brzina krstarenja mora biti > 0.")
    return errs


# ---------------------------------------------------------------- grafikoni
def _planform_pts(r):
    b, cr, ct = r["span"], r["root_chord"], r["tip_chord"]
    t = math.tan(math.radians(r["sweep_le"]))
    h = b / 2
    # desna polovina: koren LE (0,0) -> vrh LE (h, h*t) -> vrh TE -> koren TE
    return [(0, 0), (h, h * t), (h, h * t + ct), (0, cr)]


def fig_planform(fig, r):
    ax = fig.add_subplot(111)
    pts = _planform_pts(r)
    # pts su (spanwise, chordwise)
    R_ = [(sx, -cx) for sx, cx in pts]
    L_ = [(-sx, -cx) for sx, cx in pts]
    for poly in (R_, L_):
        ax.fill([p[0] for p in poly], [p[1] for p in poly], color="#9ecae1", ec="#08519c", lw=1.8, alpha=.85)
    y, x0, mac = r["yMAC"], r["xMAC"], r["MAC"]
    for s in (1, -1):
        ax.plot([s * y, s * y], [-x0, -x0 - mac], color="#d62728", lw=3,
                label="Srednja aerodinamicka tetiva (MAC)" if s == 1 else None)
    ax.plot([0, 0], [0, -r["root_chord"]], "k--", lw=.8)
    ax.set_aspect("equal"); ax.set_xlabel(f"Raspon y [m]  (b = {r['span']:.2f} m)"); ax.set_ylabel("Tetiva x [m]")
    ax.set_title(f"Osnova krila: S = {r['S']:.2f} m2, AR = {r['AR']:.2f}, MAC = {r['MAC']:.3f} m")
    ax.margins(y=0.35); ax.legend(loc="upper center"); ax.grid(alpha=.3)


def fig_chord(fig, r):
    ax = fig.add_subplot(111)
    h = r["span"] / 2
    ys = [-h, 0, h]
    cs = [r["tip_chord"], r["root_chord"], r["tip_chord"]]
    ax.plot(ys, cs, "-o", color="#08519c", lw=2, label="c(y)")
    ax.axhline(r["c_mean"], color="g", ls="--", label=f"Srednja geometrijska tetiva = {r['c_mean']:.3f} m")
    ax.axhline(r["MAC"], color="#d62728", ls="-.", label=f"MAC = {r['MAC']:.3f} m")
    ax.axvline(r["yMAC"], color="#d62728", ls=":"); ax.axvline(-r["yMAC"], color="#d62728", ls=":")
    ax.fill_between(ys, cs, alpha=.15)
    ax.set_ylim(0, r["root_chord"] * 1.3)
    ax.set_xlabel("Polozaj po rasponu y [m]"); ax.set_ylabel("Tetiva c [m]")
    ax.set_title("Raspodela tetive po rasponu"); ax.legend(); ax.grid(alpha=.3)


def fig_density(fig, r):
    ax = fig.add_subplot(121); ax2 = fig.add_subplot(122)
    hs = [i * 250 for i in range(0, 81)]
    for dT, c in ((-20, "#3182bd"), (0, "k"), (20, "#e6550d")):
        ax.plot([air_density(h, dT) for h in hs], [h / 1000 for h in hs], color=c, label=f"ISA {dT:+d} K")
    ax.plot(r["rho"], r["altitude"] / 1000, "r*", ms=16, label="Uslov analize")
    ax.set_xlabel("Gustina vazduha [kg/m3]"); ax.set_ylabel("Visina [km]")
    ax.set_title("Gustina vazduha"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    sig = [atmosphere(h, 0)[3] for h in hs]
    ax2.plot(sig, [h / 1000 for h in hs], "k")
    ax2.plot(r["sigma"], r["altitude"] / 1000, "r*", ms=16)
    ax2.set_xlabel("Relativna gustina sigma [-]"); ax2.set_title(f"sigma = {r['sigma']:.3f}\nGustinska visina = {r['h_density']:.0f} m")
    ax2.grid(alpha=.3)
    fig.tight_layout()


def fig_loading(fig, r):
    ax = fig.add_subplot(121); ax2 = fig.add_subplot(122)
    ms = [r["mass"] * (0.6 + 0.8 * i / 40) for i in range(41)]
    ax.plot(ms, [m / r["S"] for m in ms], color="#08519c", lw=2)
    ax.plot(r["mass"], r["wing_loading"], "r*", ms=16)
    ax.set_xlabel("Masa [kg]"); ax.set_ylabel("Opterecenje krila W/S [kg/m2]")
    ax.set_title("Opterecenje krila u funkciji mase"); ax.grid(alpha=.3)
    hs = [i * 250 for i in range(0, 41)]
    vs = [stall_speed(r["mass"], r["S"], air_density(h, r["dT"]), r["clmax"]) * 3.6 for h in hs]
    ax2.plot([h / 1000 for h in hs], vs, color="#e6550d", lw=2)
    ax2.plot(r["altitude"] / 1000, r["Vs"] * 3.6, "r*", ms=16)
    ax2.set_xlabel("Visina [km]"); ax2.set_ylabel("Brzina sloma Vs [km/h]")
    ax2.set_title("Brzina sloma u zavisnosti od visine"); ax2.grid(alpha=.3)
    fig.tight_layout()


def fig_ar(fig, r):
    ax = fig.add_subplot(121); ax2 = fig.add_subplot(122)
    cls = [i * 0.05 for i in range(0, 41)]
    for ar in (4, 8, 12, 20):
        ax.plot(cls, [induced_cd(c, r["e"], ar) for c in cls], label=f"AR = {ar}")
    ax.plot(cls, [induced_cd(c, r["e"], r["AR"]) for c in cls], "k--", lw=2.2, label=f"Ovo krilo AR = {r['AR']:.1f}")
    ax.plot(r["CL_cruise"], r["CDi_cruise"], "r*", ms=16)
    ax.set_xlabel("CL"); ax.set_ylabel("CDi"); ax.set_title("Indukovani otpor"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    # uticaj raspona pri konstantnoj povrsini
    bs = [r["span"] * (0.6 + 0.8 * i / 30) for i in range(31)]
    ax2.plot(bs, [b * b / r["S"] for b in bs], color="#31a354", lw=2)
    ax2.plot(r["span"], r["AR"], "r*", ms=16)
    ax2.set_xlabel("Raspon b [m] (S = const)"); ax2.set_ylabel("AR")
    ax2.set_title("Izduzenost u funkciji raspona"); ax2.grid(alpha=.3)
    fig.tight_layout()


FIGURES = [("Osnova krila", fig_planform), ("Raspodela tetive", fig_chord),
           ("Atmosfera / gustina", fig_density), ("Opterecenje i Vs", fig_loading),
           ("Izduzenost i otpor", fig_ar)]


# ---------------------------------------------------------------- izvestaj
def report_text(r):
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    ln = "=" * 62
    return f"""{ln}
 IZVESTAJ O GEOMETRIJI KRILA          {now}
{ln}
Letelica: {r['name']}      (proracun: {BACKEND})

1. ULAZNI PODACI
   Raspon krila b ................ {r['span']:.3f} m
   Korenska tetiva cr ............ {r['root_chord']:.3f} m
   Vrsna tetiva ct ............... {r['tip_chord']:.3f} m
   Strelasti ugao napadne ivice .. {r['sweep_le']:.2f} deg
   Masa letelice m ............... {r['mass']:.1f} kg
   CLmax ......................... {r['clmax']:.2f}
   Oswald faktor e ............... {r['e']:.2f}
   Brzina krstarenja ............. {r['cruise_speed']:.1f} m/s ({r['cruise_speed']*3.6:.0f} km/h)

2. USLOV ANALIZE (ATMOSFERA)
   Visina leta ................... {r['altitude']:.0f} m
   Odstupanje od ISA (dT) ........ {r['dT']:+.1f} K
   Temperatura ................... {r['T']:.2f} K ({r['T']-273.15:.1f} C)
   Pritisak ...................... {r['p']:.0f} Pa
   Gustina vazduha rho ........... {r['rho']:.4f} kg/m3
   Relativna gustina sigma ....... {r['sigma']:.4f}
   Gustinska visina .............. {r['h_density']:.0f} m
   Brzina zvuka .................. {r['a']:.1f} m/s

3. GEOMETRIJA KRILA
   Povrsina krila S .............. {r['S']:.3f} m2
   Suzenje lambda = ct/cr ........ {r['lambda']:.3f}
   Srednja geom. tetiva S/b ...... {r['c_mean']:.3f} m
   Srednja aerod. tetiva MAC ..... {r['MAC']:.3f} m
   Polozaj MAC po rasponu yMAC ... {r['yMAC']:.3f} m
   Polozaj napadne ivice MAC ..... {r['xMAC']:.3f} m
   Strela c/4 / c/2 .............. {r['sweep_c4']:.2f} / {r['sweep_c2']:.2f} deg
   Izduzenost AR = b2/S .......... {r['AR']:.2f}   -> {r['class_AR']}

4. OPTERECENJE I PERFORMANSE
   Opterecenje krila W/S ......... {r['wing_loading']:.1f} kg/m2  ({r['wing_loading_N']:.0f} N/m2)
   Brzina sloma (uslov analize) .. {r['Vs']:.1f} m/s ({r['Vs']*3.6:.0f} km/h)
   Brzina sloma (nivo mora) ...... {r['Vs_sl']:.1f} m/s ({r['Vs_sl']*3.6:.0f} km/h)
   CL u krstarenju ............... {r['CL_cruise']:.3f}
   CDi u krstarenju .............. {r['CDi_cruise']:.5f}
   Machov broj krstarenja ........ {r['mach']:.3f}

5. ZAKLJUCAK
{conclusions(r)}
{ln}"""


def conclusions(r):
    out = []
    out.append(f"   - Krilo ima {r['class_AR']}.")
    ws = r["wing_loading"]
    out.append("   - Opterecenje krila je " + ("nisko (laka/sporta letelica)." if ws < 60 else
               "umereno (opsta avijacija)." if ws < 150 else "visoko (brza letelica)."))
    out.append(f"   - Na visini {r['altitude']:.0f} m gustina je {r['sigma']*100:.1f}% gustine na nivou mora, "
               f"pa je Vs veca za {(r['Vs']/r['Vs_sl']-1)*100:.1f}%.")
    if r["CL_cruise"] > 0.8 * r["clmax"]:
        out.append("   - UPOZORENJE: CL u krstarenju je blizu CLmax - mala rezerva do sloma!")
    if r["mach"] > 0.3:
        out.append("   - Machov broj > 0.3: uticaj stišljivosti nije zanemarljiv.")
    return "\n".join(out)


def export_pdf(r, path):
    import matplotlib
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure
    with PdfPages(path) as pdf:
        f = Figure(figsize=(8.27, 11.69))
        f.text(0.06, 0.97, report_text(r), family="monospace", fontsize=7.2, va="top")
        pdf.savefig(f)
        for title, fn in FIGURES:
            f = Figure(figsize=(11.69, 6.5))
            fn(f, r)
            f.suptitle(title)
            pdf.savefig(f)
