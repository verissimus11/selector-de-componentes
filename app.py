#!/usr/bin/env python3
"""
app.py — GUI para Selector de Componentes Electrónicos v2.0
Requiere: Python 3.10+ con tkinter (incluido en la instalación estándar)
"""

import csv
import io
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from contextlib import redirect_stdout

from calculators import (calc_rc_filter, calc_voltage_divider,
                         calc_highpass_filter, calc_bandpass_filter, calc_notch_filter)
from ic_database import search_ic
from grades import GRADES, print_grade_info
from components_db import search_resistor, search_capacitor

# ── Paleta ────────────────────────────────────────────────────────────────────
BG      = "#12121f"   # fondo principal
BG2     = "#1a1a2e"   # fondo tarjeta / panel
HEADER  = "#0f3460"   # barra superior
ACCENT  = "#1a1a3e"   # tab inactivo
SEL     = "#533483"   # tab activo
BTN     = "#e94560"   # botón calcular
BTN_HVR = "#c73550"
FG      = "#eaeaea"   # texto principal
FG2     = "#7a7a9a"   # texto secundario / hints
ENTRY   = "#0d0d1a"   # fondo inputs
OUT_BG  = "#0a0a14"   # fondo resultado
OUT_FG  = "#00ff88"   # texto resultado (verde consola)
MONO    = "Consolas"

EMOJI_FIX = {
    "🟢": "[COM]", "🔵": "[IND]", "🟡": "[AUT]", "🔴": "[MIL]",
    "⚠": "(!)", "◀": "<--",
}

SI_MULT = {
    "T": 1e12, "G": 1e9, "M": 1e6, "k": 1e3, "K": 1e3,
    "m": 1e-3, "u": 1e-6, "µ": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15,
}


def parse_si(s: str):
    """Convierte string con sufijo SI a float. Devuelve None si está vacío o inválido."""
    s = s.strip().replace(",", ".").replace(" ", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        if len(s) > 1 and s[-1] in SI_MULT:
            try:
                return float(s[:-1]) * SI_MULT[s[-1]]
            except ValueError:
                pass
        return None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Selector de Componentes Electrónicos v2.0")
        self.geometry("960x640")
        self.minsize(800, 540)
        self.configure(bg=BG)
        self._bom: list[dict] = []   # lista de componentes para BOM export
        self._styles()
        self._build()

    # ── Estilos ───────────────────────────────────────────────────────────────

    def _styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")

        s.configure(".", background=BG, foreground=FG, font=("Segoe UI", 10))

        s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=[0, 0, 0, 0])
        s.configure("TNotebook.Tab",
                    background=ACCENT, foreground=FG2,
                    padding=[18, 9], font=("Segoe UI", 10, "bold"))
        s.map("TNotebook.Tab",
              background=[("selected", SEL), ("active", "#2a2a5e")],
              foreground=[("selected", "#ffffff"), ("active", FG)])

        s.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 10))
        s.configure("H.TLabel", background=BG, foreground=FG,
                    font=("Segoe UI", 13, "bold"))
        s.configure("Sub.TLabel", background=BG, foreground=FG2,
                    font=("Segoe UI", 9))

        s.configure("TLabelframe", background=BG, bordercolor=SEL,
                    relief="solid", borderwidth=1)
        s.configure("TLabelframe.Label", background=BG, foreground=FG2,
                    font=("Segoe UI", 9))

        s.configure("TEntry", fieldbackground=ENTRY, foreground=FG,
                    insertcolor=FG, bordercolor="#333366", relief="flat")
        s.configure("TCombobox", fieldbackground=ENTRY, foreground=FG,
                    background=ENTRY, selectbackground=SEL,
                    arrowcolor=FG2)
        s.map("TCombobox",
              fieldbackground=[("readonly", ENTRY)],
              foreground=[("readonly", FG)],
              selectbackground=[("readonly", SEL)])

        s.configure("Btn.TButton",
                    background=BTN, foreground="#ffffff",
                    font=("Segoe UI", 11, "bold"),
                    padding=[24, 10], borderwidth=0, relief="flat")
        s.map("Btn.TButton",
              background=[("active", BTN_HVR), ("pressed", "#a02040")])

        # scrollbar oscura
        s.configure("TScrollbar", background=BG2, troughcolor=ENTRY,
                    bordercolor=BG, arrowcolor=FG2, relief="flat")

    # ── Estructura principal ──────────────────────────────────────────────────

    def _build(self):
        # Barra superior
        bar = tk.Frame(self, bg=HEADER, height=52)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="⚡  Selector de Componentes Electrónicos",
                 bg=HEADER, fg="#ffffff",
                 font=("Segoe UI", 14, "bold")).pack(side="left", padx=20, pady=14)
        tk.Label(bar, text="v2.0", bg=HEADER, fg=FG2,
                 font=("Segoe UI", 10)).pack(side="right", padx=20)

        # Barra BOM
        bom_bar = tk.Frame(self, bg=BG2, height=30)
        bom_bar.pack(fill="x")
        bom_bar.pack_propagate(False)
        self._bom_lbl = tk.Label(bom_bar, text="BOM: 0 items",
                                  bg=BG2, fg=FG2, font=("Segoe UI", 9))
        self._bom_lbl.pack(side="left", padx=14, pady=6)
        tk.Button(bom_bar, text="+ Añadir al BOM", bg=SEL, fg="#fff",
                  font=("Segoe UI", 8, "bold"), relief="flat", cursor="hand2",
                  command=self._bom_add_dialog).pack(side="left", padx=6, pady=4)
        tk.Button(bom_bar, text="Exportar .csv", bg=BG2, fg=FG2,
                  font=("Segoe UI", 8), relief="flat", cursor="hand2",
                  command=self._bom_export).pack(side="left", padx=4, pady=4)
        tk.Button(bom_bar, text="Limpiar BOM", bg=BG2, fg=FG2,
                  font=("Segoe UI", 8), relief="flat", cursor="hand2",
                  command=self._bom_clear).pack(side="left", padx=4, pady=4)

        # Notebook
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        nb.add(self._tab_rc(nb),         text="  Filtro RC   ")
        nb.add(self._tab_divider(nb),    text="  Divisor     ")
        nb.add(self._tab_components(nb), text="  Componentes ")
        nb.add(self._tab_grades(nb),     text="  Grados      ")

    # ── Helpers comunes ───────────────────────────────────────────────────────

    def _result_box(self, parent):
        box = scrolledtext.ScrolledText(
            parent,
            bg=OUT_BG, fg=OUT_FG,
            font=(MONO, 10),
            insertbackground=FG,
            relief="flat", borderwidth=0,
            wrap="none",
            state="disabled",
        )
        box.vbar.configure(bg=BG2, troughcolor=ENTRY)
        return box

    def _show(self, box, text):
        for old, new in EMOJI_FIX.items():
            text = text.replace(old, new)
        box.config(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.config(state="disabled")

    def _capture(self, fn, *args, **kw):
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                fn(*args, **kw)
        except Exception as e:
            return f"\n  ⚠  Error inesperado: {e}\n"
        return buf.getvalue() or "  (sin resultados)\n"

    def _entry(self, parent, hint="", width=14):
        e = ttk.Entry(parent, width=width)
        if hint:
            e.insert(0, hint)
            e.config(foreground=FG2)
            e._hint = hint
            e.bind("<FocusIn>",  lambda ev, en=e: self._hint_in(en))
            e.bind("<FocusOut>", lambda ev, en=e: self._hint_out(en))
        else:
            e._hint = None
        return e

    def _hint_in(self, e):
        if e.get() == e._hint:
            e.delete(0, "end")
            e.config(foreground=FG)

    def _hint_out(self, e):
        if not e.get():
            e.insert(0, e._hint)
            e.config(foreground=FG2)

    def _val(self, e):
        v = e.get().strip()
        if hasattr(e, "_hint") and v == e._hint:
            return None
        return parse_si(v)

    def _series_cb(self, parent):
        cb = ttk.Combobox(parent, values=["E12", "E24", "E96"],
                          width=7, state="readonly")
        cb.set("E24")
        return cb

    def _grade_cb(self, parent):
        opts = [f"{g}  —  {GRADES[g]['name']}" for g in ("COM", "IND", "AUT", "MIL")]
        cb = ttk.Combobox(parent, values=opts, width=22, state="readonly")
        cb.current(1)
        return cb

    def _grade_key(self, cb):
        return cb.get().split()[0]   # "IND  —  Industrial" → "IND"

    def _row(self, frm, r, lbl, widget, hint=""):
        ttk.Label(frm, text=lbl, style="TLabel").grid(
            row=r, column=0, sticky="e", padx=(0, 8), pady=6)
        widget.grid(row=r, column=1, sticky="w", pady=6)
        if hint:
            ttk.Label(frm, text=hint, style="Sub.TLabel").grid(
                row=r, column=2, sticky="w", padx=6)

    def _split_panel(self, nb, left_width=290):
        """Devuelve (frame_tab, frame_izq, frame_der)."""
        tab = tk.Frame(nb, bg=BG)
        left = tk.Frame(tab, bg=BG, width=left_width)
        left.pack(side="left", fill="y", padx=(18, 10), pady=18)
        left.pack_propagate(False)
        sep = tk.Frame(tab, bg=BG2, width=2)
        sep.pack(side="left", fill="y", pady=12)
        right = tk.Frame(tab, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 18), pady=18)
        return tab, left, right

    # ── Tab: Filtro RC ────────────────────────────────────────────────────────

    def _tab_rc(self, nb):
        tab, left, right = self._split_panel(nb)

        ttk.Label(left, text="Filtros RC", style="H.TLabel").pack(anchor="w")
        ttk.Label(left, text="Paso bajo · Paso alto · Paso banda · Notch",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 8))

        # Selector de tipo de filtro
        type_bar = tk.Frame(left, bg=BG)
        type_bar.pack(anchor="w", pady=(0, 10))
        self._filter_type = tk.StringVar(value="lp")
        for val, lbl in [("lp","Paso bajo"), ("hp","Paso alto"),
                         ("bp","Paso banda"), ("notch","Notch")]:
            tk.Radiobutton(
                type_bar, text=lbl, variable=self._filter_type, value=val,
                command=self._switch_filter,
                bg=BG, fg=FG, selectcolor=SEL,
                activebackground=BG, activeforeground=FG,
                font=("Segoe UI", 9, "bold"),
            ).pack(side="left", padx=(0, 8))

        # Paneles de inputs por tipo
        self._frm_lp    = self._build_lp_hp_inputs(left, "lp")
        self._frm_hp    = self._build_lp_hp_inputs(left, "hp")
        self._frm_bp    = self._build_bp_inputs(left)
        self._frm_notch = self._build_notch_inputs(left)
        self._frm_lp.pack(anchor="w")   # paso bajo por defecto

        # Serie y Grado (comunes a todos los tipos)
        common = tk.Frame(left, bg=BG)
        common.pack(anchor="w", pady=(10, 0))
        self.rc_ser = self._series_cb(common)
        self.rc_grd = self._grade_cb(common)
        self._row(common, 0, "Serie:", self.rc_ser)
        self._row(common, 1, "Grado:", self.rc_grd)

        ttk.Button(left, text="Calcular", style="Btn.TButton",
                   command=self._calc_rc).pack(pady=18, anchor="w")

        ttk.Label(right, text="Resultados", style="H.TLabel").pack(anchor="w")
        self.rc_out = self._result_box(right)
        self.rc_out.pack(fill="both", expand=True, pady=8)
        self._show(self.rc_out,
                   "\n  Selecciona el tipo de filtro y los parametros.\n\n"
                   "  Paso bajo/alto:  da 2 de {R, C, fc, tau}\n"
                   "  Paso banda:      da f_low y f_high\n"
                   "  Notch (Twin-T):  da solo la frecuencia a rechazar\n\n"
                   "  Ejemplos:\n"
                   "    fc = 10k    →  corte a 10 kHz\n"
                   "    C  = 100n   →  condensador 100 nF fijo\n"
                   "    f_low = 1k  f_high = 10k  →  paso banda 1-10 kHz\n")
        return tab

    def _build_lp_hp_inputs(self, parent, tag):
        frm = tk.Frame(parent, bg=BG)
        R   = self._entry(frm, "opcional")
        C   = self._entry(frm, "opcional")
        fc  = self._entry(frm, "opcional")
        tau = self._entry(frm, "opcional")
        tol = self._entry(frm, "opcional", width=10)
        self._row(frm, 0, "R  (Ω):",  R,   "ej: 1k5 · 10k")
        self._row(frm, 1, "C  (F):",  C,   "ej: 100n · 4u7")
        self._row(frm, 2, "fc (Hz):", fc,  "ej: 10k · 1M")
        self._row(frm, 3, "tau(s):",  tau, "ej: 16u")
        self._row(frm, 4, "Tol (%):", tol, "ej: 1 · 5 (worst-case)")
        # guardar referencias con prefijo lp_ o hp_
        setattr(self, f"{tag}_R",   R)
        setattr(self, f"{tag}_C",   C)
        setattr(self, f"{tag}_fc",  fc)
        setattr(self, f"{tag}_tau", tau)
        setattr(self, f"{tag}_tol", tol)
        return frm

    def _build_bp_inputs(self, parent):
        frm = tk.Frame(parent, bg=BG)
        self.bp_flow  = self._entry(frm)
        self.bp_fhigh = self._entry(frm)
        self.bp_R = self._entry(frm, "opcional")
        self.bp_C = self._entry(frm, "opcional")
        self.bp_tol = self._entry(frm, "opcional", width=10)
        self._row(frm, 0, "f_low  (Hz):",  self.bp_flow,  "corte inferior")
        self._row(frm, 1, "f_high (Hz):",  self.bp_fhigh, "corte superior")
        self._row(frm, 2, "R  (Ω):",       self.bp_R,     "fija R (opcional)")
        self._row(frm, 3, "C  (F):",       self.bp_C,     "fija C (opcional)")
        self._row(frm, 4, "Tol (%):",      self.bp_tol,   "ej: 1 · 5 (worst-case)")
        return frm

    def _build_notch_inputs(self, parent):
        frm = tk.Frame(parent, bg=BG)
        self.notch_fn  = self._entry(frm)
        self.notch_R   = self._entry(frm, "opcional")
        self.notch_C   = self._entry(frm, "opcional")
        self.notch_tol = self._entry(frm, "opcional", width=10)
        self._row(frm, 0, "fn  (Hz):", self.notch_fn,  "frecuencia a rechazar")
        self._row(frm, 1, "R  (Ω):",  self.notch_R,   "fija R (opcional)")
        self._row(frm, 2, "C  (F):",  self.notch_C,   "fija C (opcional)")
        self._row(frm, 3, "Tol (%):", self.notch_tol, "ej: 0.1 para -40dB")
        return frm

    def _switch_filter(self):
        for frm in (self._frm_lp, self._frm_hp, self._frm_bp, self._frm_notch):
            frm.pack_forget()
        {"lp": self._frm_lp, "hp": self._frm_hp,
         "bp": self._frm_bp, "notch": self._frm_notch}[self._filter_type.get()].pack(anchor="w")

    def _calc_rc(self):
        t      = self._filter_type.get()
        series = self.rc_ser.get()
        grade  = self._grade_key(self.rc_grd)

        def _tol_pct(entry):
            """Lee tolerancia en % de la entrada (ej. '1' → 0.01). None = auto."""
            v = self._val(entry)
            return v / 100.0 if v is not None else None

        if t in ("lp", "hp"):
            fn  = calc_rc_filter if t == "lp" else calc_highpass_filter
            tag = t
            out = self._capture(fn,
                R=self._val(getattr(self, f"{tag}_R")),
                C=self._val(getattr(self, f"{tag}_C")),
                fc=self._val(getattr(self, f"{tag}_fc")),
                tau=self._val(getattr(self, f"{tag}_tau")),
                series=series, grade=grade,
                tol=_tol_pct(getattr(self, f"{tag}_tol")))

        elif t == "bp":
            fl = self._val(self.bp_flow)
            fh = self._val(self.bp_fhigh)
            if fl is None or fh is None:
                self._show(self.rc_out, "\n  f_low y f_high son obligatorios para paso banda.\n")
                return
            out = self._capture(calc_bandpass_filter,
                fl, fh,
                R=self._val(self.bp_R), C=self._val(self.bp_C),
                series=series, grade=grade,
                tol=_tol_pct(self.bp_tol))

        else:  # notch
            fn = self._val(self.notch_fn)
            if fn is None:
                self._show(self.rc_out, "\n  Introduce la frecuencia a rechazar (fn).\n")
                return
            out = self._capture(calc_notch_filter,
                fn,
                R=self._val(self.notch_R), C=self._val(self.notch_C),
                series=series, grade=grade,
                tol=_tol_pct(self.notch_tol))

        self._show(self.rc_out, out)

    # ── Tab: Divisor ──────────────────────────────────────────────────────────

    def _tab_divider(self, nb):
        tab, left, right = self._split_panel(nb)

        ttk.Label(left, text="Divisor de Tensión", style="H.TLabel").pack(anchor="w")
        ttk.Label(left, text="Calcula R1 y R2 para obtener Vout desde Vin",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 14))

        frm = tk.Frame(left, bg=BG)
        frm.pack(anchor="w")

        self.dv_Vin   = self._entry(frm)
        self.dv_Vout  = self._entry(frm)
        self.dv_Iload = self._entry(frm, "opcional")
        self.dv_Rload = self._entry(frm, "opcional")
        self.dv_ser   = self._series_cb(frm)
        self.dv_grd   = self._grade_cb(frm)

        self._row(frm, 0, "Vin   (V):",    self.dv_Vin,   "ej: 12 · 5 · 3.3")
        self._row(frm, 1, "Vout  (V):",    self.dv_Vout,  "ej: 3.3 · 1.8 · 2.5")
        self._row(frm, 2, "I carga (A):",  self.dv_Iload, "ej: 10m · 100u")
        self._row(frm, 3, "R carga (Ω):",  self.dv_Rload, "ej: 10k (imp. entrada)")
        self._row(frm, 4, "Serie:",        self.dv_ser)
        self._row(frm, 5, "Grado:",        self.dv_grd)

        ttk.Button(left, text="Calcular", style="Btn.TButton",
                   command=self._calc_div).pack(pady=22, anchor="w")

        ttk.Label(right, text="Resultados", style="H.TLabel").pack(anchor="w")
        self.dv_out = self._result_box(right)
        self.dv_out.pack(fill="both", expand=True, pady=8)
        self._show(self.dv_out,
                   "\n  Ingresa Vin y Vout y presiona Calcular.\n\n"
                   "  Ejemplo:\n"
                   "    Vin  = 12\n"
                   "    Vout = 3.3\n"
                   "    I carga = 10m  (10 mA, opcional)\n")
        return tab

    def _calc_div(self):
        Vin  = self._val(self.dv_Vin)
        Vout = self._val(self.dv_Vout)
        if Vin is None or Vout is None:
            self._show(self.dv_out, "\n  ⚠  Vin y Vout son obligatorios.\n")
            return
        out = self._capture(
            calc_voltage_divider,
            Vin, Vout,
            I_load=self._val(self.dv_Iload),
            R_load=self._val(self.dv_Rload),
            series=self.dv_ser.get(),
            grade=self._grade_key(self.dv_grd),
        )
        self._show(self.dv_out, out)

    # ── Tab: Componentes ─────────────────────────────────────────────────────

    def _tab_components(self, nb):
        tab, left, right = self._split_panel(nb, left_width=310)

        ttk.Label(left, text="Buscar Componente", style="H.TLabel").pack(anchor="w")
        ttk.Label(left, text="Resistencias · Condensadores · ICs",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 10))

        # Selector de tipo
        type_bar = tk.Frame(left, bg=BG)
        type_bar.pack(anchor="w", pady=(0, 12))
        self._comp_type = tk.StringVar(value="resistencia")
        for val, lbl in [("resistencia", "Resistencia"), ("condensador", "Condensador"), ("ic", "IC")]:
            tk.Radiobutton(
                type_bar, text=lbl, variable=self._comp_type, value=val,
                command=self._switch_comp_type,
                bg=BG, fg=FG, selectcolor=SEL,
                activebackground=BG, activeforeground=FG,
                font=("Segoe UI", 10, "bold"),
            ).pack(side="left", padx=(0, 12))

        # Paneles de filtros (solo uno visible a la vez)
        self._frm_r  = self._build_res_filters(left)
        self._frm_c  = self._build_cap_filters(left)
        self._frm_ic = self._build_ic_filters(left)
        self._frm_r.pack(anchor="w")   # resistencia por defecto

        ttk.Button(left, text="Buscar", style="Btn.TButton",
                   command=self._search_component).pack(pady=18, anchor="w")

        # Resultados
        ttk.Label(right, text="Resultados", style="H.TLabel").pack(anchor="w")
        self.comp_out = self._result_box(right)
        self.comp_out.pack(fill="both", expand=True, pady=8)
        self._show(self.comp_out,
                   "\n  Selecciona el tipo de componente (arriba izq.) y presiona Buscar.\n\n"
                   "  Resistencias:  Vishay CRCW · WSL · TNPU · CMF · ERA · Yageo RC\n"
                   "  Condensadores: Murata GRM · Kemet C/T · AVX · Würth · Samsung CL\n"
                   "  ICs:           74xx · OpAmp · Reguladores · MCU · Sensores\n\n"
                   "  Deja todos los filtros vacíos para listar toda la familia.\n")
        return tab

    def _switch_comp_type(self):
        self._frm_r.pack_forget()
        self._frm_c.pack_forget()
        self._frm_ic.pack_forget()
        {"resistencia": self._frm_r,
         "condensador": self._frm_c,
         "ic":          self._frm_ic}[self._comp_type.get()].pack(anchor="w")

    def _build_res_filters(self, parent):
        frm = tk.Frame(parent, bg=BG)
        self.r_q   = self._entry(frm, width=18)
        self.r_ser = ttk.Combobox(frm, width=12, state="readonly",
                                  values=["", "CRCW", "WSL", "TNPU", "CMF",
                                          "MRS-25", "ERA", "RC", "RCWP", "ACAS"])
        self.r_ser.set("")
        self.r_mar = ttk.Combobox(frm, width=16, state="readonly",
                                  values=["", "Vishay", "Vishay Dale", "Panasonic", "Yageo"])
        self.r_mar.set("")
        self.r_mnt = ttk.Combobox(frm, width=10, state="readonly",
                                  values=["", "SMD", "THT"])
        self.r_mnt.set("")
        self.r_tol = ttk.Combobox(frm, width=10, state="readonly",
                                  values=["", "0.01%", "0.1%", "1%", "5%"])
        self.r_tol.set("")
        self.r_wv  = self._entry(frm, "opcional", width=12)
        self.r_cur = self._entry(frm, "opcional", width=12)
        self._row(frm, 0, "Búsqueda:", self.r_q,   "nombre, serie, aplicación…")
        self._row(frm, 1, "Serie:",    self.r_ser)
        self._row(frm, 2, "Marca:",    self.r_mar)
        self._row(frm, 3, "Montaje:",  self.r_mnt)
        self._row(frm, 4, "Toleran.:", self.r_tol)
        ttk.Label(frm, text="── Check potencia ──", style="Sub.TLabel").grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(8, 2))
        self._row(frm, 6, "V trabajo (V):", self.r_wv,  "ej: 12 · 5")
        self._row(frm, 7, "Corriente (A):", self.r_cur, "ej: 10m · 100u")
        return frm

    def _build_cap_filters(self, parent):
        frm = tk.Frame(parent, bg=BG)
        self.c_q    = self._entry(frm, width=18)
        self.c_ser  = ttk.Combobox(frm, width=12, state="readonly",
                                   values=["", "GRM", "GRM HiCap", "C", "T",
                                           "AVX MLCC", "FK", "EEU-FR", "WCAP-CSGP", "CL"])
        self.c_ser.set("")
        self.c_mar  = ttk.Combobox(frm, width=16, state="readonly",
                                   values=["", "Murata", "Kemet", "Kyocera AVX",
                                           "Panasonic", "Würth Elektronik", "Samsung"])
        self.c_mar.set("")
        self.c_tp   = ttk.Combobox(frm, width=16, state="readonly",
                                   values=["", "MLCC", "MLCC HiCap", "Tantalo",
                                           "Film PET/PP", "Electrolítico Al"])
        self.c_tp.set("")
        self.c_diel = ttk.Combobox(frm, width=12, state="readonly",
                                   values=["", "C0G", "NP0", "X5R", "X7R", "X8R", "Y5V"])
        self.c_diel.set("")
        self.c_mnt  = ttk.Combobox(frm, width=10, state="readonly",
                                   values=["", "SMD", "THT"])
        self.c_mnt.set("")
        self._row(frm, 0, "Búsqueda:", self.c_q,    "nombre, serie, aplicación…")
        self._row(frm, 1, "Serie:",    self.c_ser)
        self._row(frm, 2, "Marca:",    self.c_mar)
        self._row(frm, 3, "Tipo:",     self.c_tp)
        self._row(frm, 4, "Dieléct.:", self.c_diel)
        self._row(frm, 5, "Montaje:",  self.c_mnt)
        ttk.Label(frm, text="── Derating de tensión ──", style="Sub.TLabel").grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(8, 2))
        self.c_wv = self._entry(frm, "opcional", width=12)
        self._row(frm, 7, "V trabajo (V):", self.c_wv, "ej: 12 · 5 · 3.3")
        return frm

    def _build_ic_filters(self, parent):
        frm = tk.Frame(parent, bg=BG)
        self.ic_q   = self._entry(frm, width=18)
        self.ic_fam = ttk.Combobox(frm, width=12, state="readonly",
                                   values=["", "74xx", "opamp", "reg", "mcu",
                                           "mem", "com", "pwr", "sensor"])
        self.ic_fam.set("")
        self.ic_fn  = self._entry(frm, width=18)
        self.ic_pkg = self._entry(frm, width=18)
        self.ic_grd = ttk.Combobox(frm, width=12, state="readonly",
                                   values=["", "COM", "IND", "AUT", "MIL"])
        self.ic_grd.set("")
        self.ic_Av  = self._entry(frm, "opcional", width=10)
        self.ic_fsig = self._entry(frm, "opcional", width=12)
        self._row(frm, 0, "Búsqueda:",   self.ic_q,    "nombre, número de parte…")
        self._row(frm, 1, "Familia:",    self.ic_fam)
        self._row(frm, 2, "Función:",    self.ic_fn,   "ej: amplificador, sensor")
        self._row(frm, 3, "Encapsul.:",  self.ic_pkg,  "ej: DIP, SOIC, QFN")
        self._row(frm, 4, "Grado:",      self.ic_grd)
        ttk.Label(frm, text="── Validación GBW (Op-Amps) ──", style="Sub.TLabel").grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(8, 2))
        self._row(frm, 6, "Ganancia Av:",   self.ic_Av,   "ej: 10 · 100")
        self._row(frm, 7, "f_señal (Hz):",  self.ic_fsig, "ej: 10k · 100k")
        return frm

    def _search_component(self):
        t = self._comp_type.get()
        if t == "resistencia":
            out = self._capture(
                search_resistor,
                query=self.r_q.get().strip() or None,
                serie=self.r_ser.get() or None,
                marca=self.r_mar.get() or None,
                montaje=self.r_mnt.get() or None,
                tolerancia=self.r_tol.get() or None,
                working_voltage=self._val(self.r_wv),
                current=self._val(self.r_cur),
            )
        elif t == "condensador":
            out = self._capture(
                search_capacitor,
                query=self.c_q.get().strip() or None,
                serie=self.c_ser.get() or None,
                marca=self.c_mar.get() or None,
                tipo=self.c_tp.get() or None,
                dielectrico=self.c_diel.get() or None,
                montaje=self.c_mnt.get() or None,
                working_voltage=self._val(self.c_wv),
            )
        else:
            Av   = self._val(self.ic_Av)
            fsig = self._val(self.ic_fsig)
            out = self._capture(
                search_ic,
                query=self.ic_q.get().strip() or None,
                familia=self.ic_fam.get() or None,
                funcion=self.ic_fn.get().strip() or None,
                encapsulado=self.ic_pkg.get().strip() or None,
                grade=self.ic_grd.get() or None,
                Av=Av, f_sig=fsig,
            )
        self._show(self.comp_out, out)

    # ── BOM (Bill of Materials) ───────────────────────────────────────────────

    def _bom_refresh(self):
        self._bom_lbl.config(text=f"BOM: {len(self._bom)} item(s)")

    def _bom_add_dialog(self):
        """Diálogo rápido para añadir un componente al BOM manualmente."""
        win = tk.Toplevel(self)
        win.title("Añadir al BOM")
        win.configure(bg=BG)
        win.resizable(False, False)
        fields = [
            ("Ref (ej: R1):",        ""),
            ("Valor (ej: 10k):",     ""),
            ("Footprint (ej: 0603):", ""),
            ("MPN:",                  ""),
            ("Descripción:",          ""),
            ("Qty:",                  "1"),
        ]
        entries = {}
        for i, (lbl, default) in enumerate(fields):
            tk.Label(win, text=lbl, bg=BG, fg=FG, font=("Segoe UI", 10)).grid(
                row=i, column=0, sticky="e", padx=10, pady=4)
            e = tk.Entry(win, bg=ENTRY, fg=FG, insertbackground=FG,
                         font=("Segoe UI", 10), width=28, relief="flat")
            e.insert(0, default)
            e.grid(row=i, column=1, padx=8, pady=4)
            entries[lbl] = e

        def _add():
            self._bom.append({
                "Ref":         entries["Ref (ej: R1):"].get().strip(),
                "Value":       entries["Valor (ej: 10k):"].get().strip(),
                "Footprint":   entries["Footprint (ej: 0603):"].get().strip(),
                "MPN":         entries["MPN:"].get().strip(),
                "Description": entries["Descripción:"].get().strip(),
                "Qty":         entries["Qty:"].get().strip() or "1",
            })
            self._bom_refresh()
            win.destroy()

        tk.Button(win, text="Añadir", bg=BTN, fg="#fff",
                  font=("Segoe UI", 10, "bold"), relief="flat",
                  command=_add).grid(row=len(fields), column=0, columnspan=2,
                                     pady=12, ipadx=20, ipady=6)

    def _bom_export(self):
        if not self._bom:
            messagebox.showinfo("BOM vacío", "Añade componentes antes de exportar.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Exportar BOM",
        )
        if not path:
            return
        fieldnames = ["Ref", "Value", "Footprint", "MPN", "Description", "Qty"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(self._bom)
        messagebox.showinfo("BOM exportado",
                            f"{len(self._bom)} item(s) guardados en:\n{path}")

    def _bom_clear(self):
        if self._bom and messagebox.askyesno("Limpiar BOM",
                                              f"Eliminar {len(self._bom)} item(s)?"):
            self._bom.clear()
            self._bom_refresh()

    # ── Tab: Grados ───────────────────────────────────────────────────────────

    def _tab_grades(self, nb):
        tab = tk.Frame(nb, bg=BG)
        ttk.Label(tab, text="Grados de Componentes", style="H.TLabel").pack(
            anchor="w", padx=20, pady=(18, 2))
        ttk.Label(tab, text="Estándares de calidad y temperatura de operación",
                  style="Sub.TLabel").pack(anchor="w", padx=20, pady=(0, 10))

        box = self._result_box(tab)
        box.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        out = self._capture(
            lambda: [print_grade_info(g) for g in ("COM", "IND", "AUT", "MIL")]
        )
        self._show(box, out)
        return tab


if __name__ == "__main__":
    app = App()
    app.mainloop()
