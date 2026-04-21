#!/usr/bin/env python3
"""
components_db.py
Base de datos de resistencias y condensadores (marcas reales).
"""

import re
from series import nearest_normalized, format_value, error_pct

# ── Parsing de valores con sufijo SI ─────────────────────────────────────────
_SI     = {"k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "m": 1e-3, "u": 1e-6,
           "n": 1e-9, "p": 1e-12}
_RNG_RE = re.compile(r"([\d.]+)\s*(mΩ|kΩ|MΩ|Ω|nF|µF|pF|uF|µ)")
_MULT   = {"Ω": 1, "mΩ": 1e-3, "kΩ": 1e3, "MΩ": 1e6,
           "pF": 1e-12, "nF": 1e-9, "µF": 1e-6, "uF": 1e-6}


def _parse_val(s: str):
    """'10k' → 10000.0  |  '4k7' → 4700.0  |  '470' → 470.0  |  None si no es un valor."""
    s = s.strip().replace(",", ".").replace(" ", "").rstrip("Ω").rstrip("F")
    # formato 4k7 → 4.7k
    m = re.match(r"^(\d+)[kKmMuUnNpP](\d+)$", s)
    if m:
        suf = re.search(r"[kKmMuUnNpP]", s).group()
        s = f"{m.group(1)}.{m.group(2)}{suf}"
    m = re.match(r"^([\d.]+)([kKMmGuUnNpP]?)$", s)
    if m:
        n, sf = m.groups()
        return float(n) * _SI.get(sf, 1)
    return None


def _in_range(val: float, rng: str) -> bool:
    """Comprueba si val cae dentro del rango textual '1Ω – 10MΩ'."""
    nums = _RNG_RE.findall(rng)
    if len(nums) >= 2:
        lo = float(nums[0][0]) * _MULT.get(nums[0][1], 1)
        hi = float(nums[1][0]) * _MULT.get(nums[1][1], 1)
        return lo <= val <= hi
    return True  # no se pudo parsear → no filtrar


# ── Potencia máxima por encapsulado SMD (nominal; aplicar derating 50%) ───────
SMD_PMAX = {
    "0201": 31e-3, "0402": 63e-3, "0603": 100e-3, "0805": 125e-3,
    "1206": 250e-3, "2010": 500e-3, "2512": 1.0, "4026": 3.0,
}

# ── Modelo de pérdida de capacitancia por DC bias (fracción retenida a Vrated) ─
# (retención_en_Vrated, mensaje de advertencia)
DIEL_DCBIAS = {
    "C0G":            (1.00, "C0G/NP0: sin pérdida por DC bias — ideal para filtros precisos"),
    "NP0":            (1.00, "NP0/C0G: sin pérdida por DC bias — ideal para filtros precisos"),
    "X7R":            (0.50, "X7R: retiene ~50% a Vrated — usar Vrated >= 2xVwork"),
    "X5R":            (0.30, "X5R: retiene ~30% a Vrated — usar Vrated >= 3xVwork"),
    "X6S":            (0.40, "X6S: retiene ~40% a Vrated"),
    "Y5V":            (0.10, "Y5V: retiene solo ~10% a Vrated — NO usar en filtros RC"),
    "Z5U":            (0.20, "Z5U: alta pérdida — solo desacoplo no critico"),
    "MnO2":           (0.90, "Tantalo MnO2: pérdida leve por DC bias"),
    "Polymer":        (0.92, "Tantalo Polymer: pérdida muy leve por DC bias"),
    "Polyester":      (1.00, "Film PET: sin pérdida significativa por DC bias"),
    "Polypropylene":  (1.00, "Film PP: sin pérdida por DC bias — el mejor para filtros de audio"),
    "Al electrolítico": (0.95, "Electrolítico Al: capacitancia estable (ESR aumenta con edad)"),
}


def _parse_voltages(s: str) -> list[float]:
    """Extrae todos los valores de tensión de un string tipo '4V / 6.3V / 25V'."""
    return sorted(float(m) for m in re.findall(r"([\d.]+)\s*V", s))


def _parse_power_str(s: str) -> float | None:
    """Parsea el mayor valor de potencia de un string: '1/20W – 1W' → 1.0"""
    values = []
    for m in re.finditer(r"(\d+)/(\d+)\s*W", s):
        values.append(int(m.group(1)) / int(m.group(2)))
    for m in re.finditer(r"([\d.]+)\s*mW", s):
        values.append(float(m.group(1)) * 1e-3)
    for m in re.finditer(r"([\d.]+)\s*W", s):
        values.append(float(m.group(1)))
    return max(values) if values else None


def _pkg_power_check(pkgs: str, P_calc: float) -> list[str]:
    """
    Compara P_calc contra la Pmax derated (50%) de cada encapsulado en pkgs.
    Devuelve lista de líneas de resultado.
    """
    lines = []
    for pkg, pmax in SMD_PMAX.items():
        if pkg not in pkgs:
            continue
        derated = pmax * 0.5
        if P_calc > pmax:
            status = "[!!] SOBREPASA Pmax — NO USAR"
        elif P_calc > derated:
            status = "[!]  Supera derating 50% — riesgo de degradacion"
        else:
            status = "[OK] Seguro con derating 50%"
        lines.append(
            f"    {pkg}: Pmax={format_value(pmax,'W')}  derating={format_value(derated,'W')}  {status}"
        )
    return lines


def _dcbias_check(diel: str, cap_val: float | None,
                  working_voltage: float, voltages: list[float]) -> list[str]:
    """
    Analiza pérdida de capacitancia por DC bias para un condensador MLCC/tantalo.
    Devuelve lista de líneas de advertencia.
    """
    lines = []
    V_recom = working_voltage * 2.0
    V_min   = working_voltage * 1.5

    # Encontrar Vrated seguro disponible en la serie
    safe_v    = [v for v in voltages if v >= V_min]
    recom_v   = [v for v in voltages if v >= V_recom]
    unavail_v = not safe_v

    if unavail_v:
        lines.append(f"  │  [!!] PELIGRO: sin Vrated >= {V_min:.0f}V — NO usar a {working_voltage}V DC")
        return lines
    if not recom_v:
        lines.append(f"  │  [!]  Vrated minimo seguro: {safe_v[0]:.0f}V  (recomendado >= {V_recom:.0f}V)")
        Vrated_sel = safe_v[0]
    else:
        lines.append(f"  │  [OK] Vrated recomendado: {recom_v[0]:.0f}V  (derating 50% sobre {working_voltage}V)")
        Vrated_sel = recom_v[0]

    # Modelo de pérdida de capacitancia
    factor, msg = 1.0, ""
    for key, (f, m) in DIEL_DCBIAS.items():
        if key.upper() in diel.upper():
            factor, msg = f, m
            break

    if factor < 1.0 and cap_val is not None:
        # Interpolación lineal: pérdida proporcional a V/Vrated
        v_ratio    = min(working_voltage / Vrated_sel, 1.0)
        cap_factor = max(0.05, 1.0 - (1.0 - factor) * v_ratio)
        cap_real   = cap_val * cap_factor
        lines.append(f"  │  DC Bias ({msg[:40]}...)" if len(msg) > 40 else f"  │  DC Bias: {msg}")
        lines.append(
            f"  │    A {working_voltage}V/{Vrated_sel:.0f}V: C real ≈ {cap_factor*100:.0f}%"
            f" → {format_value(cap_real,'F')} en vez de {format_value(cap_val,'F')}"
        )
        if cap_factor < 0.7:
            lines.append(
                f"  │    (!) Para obtener {format_value(cap_val,'F')} real → montar"
                f" {format_value(cap_val/cap_factor,'F')} nominales"
            )
    elif factor == 1.0 and msg:
        lines.append(f"  │  DC Bias: {msg}")

    return lines


# (serie, marca, tipo, montaje, encapsulados, potencia, tolerancias, tcr, rango, grados, descripcion, ejemplo_pn)

RESISTOR_DB = [
    ("CRCW",   "Vishay Dale",      "Thick Film",     "SMD",
     "0201 / 0402 / 0603 / 0805 / 1206 / 2010 / 2512",
     "1/20W – 1W",     "1% · 5%",         "±100 ppm/°C",
     "1Ω – 10MΩ",      "COM / IND / AUT (AEC-Q200)",
     "Chip resistor thick film. El más universal en SMD. E24/E96 disponible.",
     "CRCW0603 1K00 F KEA  →  0603 · 1kΩ · ±1%"),

    ("WSL",    "Vishay Dale",      "Current Sense",  "SMD",
     "2010 / 2512 / 4026 (Kelvin)",
     "1W – 3W",        "1%",               "±75 ppm/°C",
     "0.001Ω – 1Ω",   "COM / IND",
     "Shunt de baja resistencia para medida de corriente. 4 terminales (Kelvin) en WSL4026.",
     "WSL2512 1L00 F EA  →  2512 · 1mΩ · ±1%"),

    ("TNPU",   "Vishay",           "Thin Film",      "SMD",
     "0402 / 0603 / 0805 / 1206",
     "1/16W – 1/4W",   "0.01% · 0.1%",    "±2 – ±5 ppm/°C",
     "10Ω – 1MΩ",      "COM / IND / AUT (AEC-Q200)",
     "Ultra-precisión thin film. Muy bajo TCR. Para referencias de tensión y medida de alta precisión.",
     "TNPU0603 100R B EEA  →  0603 · 100Ω · ±0.1%"),

    ("CMF",    "Vishay Dale",      "Metal Film",     "THT",
     "Axial (CMF50 / CMF55 / CMF60)",
     "0.25W – 2W",     "0.1% · 1%",        "±15 – ±50 ppm/°C",
     "1Ω – 2MΩ",       "COM / IND / MIL",
     "Metal film THT de precisión. Bajo ruido, alta estabilidad. Versión MIL disponible.",
     "CMF60 1K0000 FH EB  →  axial · 1kΩ · ±1%"),

    ("MRS-25", "Vishay",           "Metal Film",     "THT",
     "Axial DO-204",
     "0.6W",           "1%",               "±50 ppm/°C",
     "1Ω – 1MΩ",       "COM / IND",
     "Resistencia metal film THT clásica. Ideal para prototipado y reparación.",
     "MRS25 000001001 FRP00"),

    ("ERA",    "Panasonic",        "Thin Film",      "SMD",
     "0402 / 0603 / 0805 / 1206",
     "1/16W – 1/4W",   "0.1% · 1%",        "±25 ppm/°C",
     "1Ω – 1MΩ",       "COM / IND",
     "Thin film Panasonic. Buena alternativa a TNPU. Alta estabilidad a largo plazo.",
     "ERA3AEB1001V  →  0603 · 1kΩ · ±0.1%"),

    ("RC",     "Yageo",            "Thick Film",     "SMD",
     "0201 / 0402 / 0603 / 0805 / 1206 / 2512",
     "1/20W – 1W",     "1% · 5%",          "±100 ppm/°C",
     "1Ω – 10MΩ",      "COM / IND",
     "Alternativa económica a CRCW. Mismo rendimiento, menor coste. Muy disponible en distribuidores.",
     "RC0603GR-071KL  →  0603 · 1kΩ · ±2%"),

    ("RCWP",   "Vishay",           "Wirewound",      "SMD",
     "2010 / 2512",
     "1W – 3W",        "1%",               "±30 ppm/°C",
     "0.01Ω – 10Ω",   "COM / IND",
     "Wirewound chip para alta potencia y corriente. Baja resistencia de valor.",
     "RCWP2512R010FKEA  →  2512 · 10mΩ · ±1%"),

    ("ACAS",   "Vishay",           "Array Thick Film","SMD",
     "0404 / 0612 / 0508 / 1206",
     "1/16W – 1/8W por resistor",  "2%",   "±200 ppm/°C",
     "10Ω – 1MΩ",      "COM / IND",
     "Array de resistencias. Ahorra espacio, mismo valor en 4/8 resistores.",
     "ACAS0612 4K70 J T  →  4 resistores · 4.7kΩ · ±5%"),
]


# ── CONDENSADORES ─────────────────────────────────────────────────────────────
# (serie, marca, tipo, montaje, encapsulados, capacidad, voltajes, dielectrico, grados, descripcion, ejemplo_pn)

CAPACITOR_DB = [
    ("GRM",    "Murata",           "MLCC",           "SMD",
     "0201 / 0402 / 0603 / 0805 / 1206 / 1210",
     "0.1pF – 100µF",
     "4V / 6.3V / 10V / 16V / 25V / 50V / 100V / 250V / 630V",
     "C0G(NP0) · X5R · X7R · X6S · Y5V",
     "COM / IND / AUT (AEC-Q200)",
     "MLCC más universal. C0G=RF/precisión (±30ppm). X7R=desacoplo general. X5R=alta capacidad.",
     "GRM188R7 1C 104 KA93D  →  0603 · X7R · 100nF · ±10% · 16V"),

    ("GRM HiCap", "Murata",        "MLCC HiCap",     "SMD",
     "0805 / 1206 / 1210 / 1812",
     "1µF – 100µF",
     "4V / 6.3V / 10V / 16V / 25V",
     "X5R · X7R",
     "COM / IND / AUT (AEC-Q200)",
     "MLCC alta capacidad Murata. Sustituye electrolíticos de bajo valor en diseño compacto.",
     "GRM31CR61A476ME15L  →  1210 · X5R · 47µF · 10V"),

    ("C",      "Kemet",            "MLCC",           "SMD",
     "0402 / 0603 / 0805 / 1206 / 1210 / 1812",
     "1pF – 100µF",
     "6.3V / 10V / 16V / 25V / 50V / 100V / 200V",
     "C0G · X5R · X7R · X8R",
     "COM / IND / AUT (AEC-Q200)",
     "MLCC Kemet alta fiabilidad. X8R = estable hasta +150°C. AEC-Q200 en toda la gama.",
     "C0603C104K5RACTU  →  0603 · X5R · 100nF · ±10% · 50V"),

    ("T",      "Kemet",            "Tantalo",        "SMD",
     "A(0402) / B(0805) / C(1206) / D(2312) / E(7343)",
     "0.1µF – 1000µF",
     "2.5V / 4V / 6.3V / 10V / 16V / 20V / 25V / 35V",
     "MnO2 · Polymer (baja ESR)",
     "COM / IND",
     "Alta capacidad, muy estable vs temperatura. Polymer = ESR muy baja. ATENCIÓN: polaridad estricta.",
     "T491B106M010AT  →  B(0805) · 10µF · ±20% · 10V"),

    ("AVX MLCC","Kyocera AVX",     "MLCC",           "SMD",
     "0402 / 0603 / 0805 / 1206",
     "0.1pF – 47µF",
     "10V / 16V / 25V / 50V / 100V / 200V",
     "C0G · X5R · X7R",
     "COM / IND / AUT (AEC-Q200)",
     "MLCC AVX especializado en alta temperatura y automotriz. Alternativa directa a Murata/Kemet.",
     "08055C104KAT2A  →  0805 · C0G · 100nF · ±10% · 50V"),

    ("FK",     "Kemet",            "Film PET/PP",    "THT",
     "Radial pitch 5mm / 7.5mm / 10mm",
     "1nF – 10µF",
     "50V / 63V / 100V / 250V / 400V / 630V",
     "Polyester(PET) · Polypropylene(PP)",
     "COM / IND",
     "Film para audio y circuitos de precisión. PP: bajo Da, audio hi-fi. PET: propósito general.",
     "FKP2 0.1µF 630V  →  PP · 100nF · 630V"),

    ("EEU-FR", "Panasonic",        "Electrolítico Al","THT",
     "Radial 5mm / 7.5mm / 10mm pitch",
     "1µF – 10000µF",
     "6.3V / 10V / 16V / 25V / 35V / 50V / 100V",
     "Al electrolítico — baja ESR",
     "COM / IND",
     "Electrolítico Al para filtrado bulk y fuentes. Serie FR = 105°C, baja ESR.",
     "EEU-FR1H101  →  100µF · 50V · 105°C · baja ESR"),

    ("WCAP-CSGP","Würth Elektronik","MLCC",          "SMD",
     "0402 / 0603 / 0805 / 1206",
     "1pF – 47µF",
     "10V / 16V / 25V / 50V / 100V",
     "C0G · X5R · X7R",
     "COM / IND",
     "MLCC Würth. Gran disponibilidad en distribuidores europeos (Farnell, Mouser, RS).",
     "885012205037  →  0402 · X5R · 100nF · 10V"),

    ("CL",     "Samsung",          "MLCC",           "SMD",
     "0201 / 0402 / 0603 / 0805 / 1206",
     "0.1pF – 100µF",
     "4V / 6.3V / 10V / 16V / 25V / 50V / 100V",
     "C0G · X5R · X7R",
     "COM / IND",
     "MLCC Samsung muy económica. Excelente disponibilidad. Alternativa en BOM sensible a precio.",
     "CL10B104KB8NNNC  →  0603 · X5R · 100nF · ±10% · 50V"),
]


# ── BÚSQUEDA ──────────────────────────────────────────────────────────────────

def _print_nearest(value: float, unit: str = "Ω"):
    """Tabla de valores normalizados E12/E24/E96 más cercanos al valor dado."""
    print(f"\n  Valores normalizados más cercanos a {format_value(value, unit)}:")
    print(f"  {'Serie':<6}  {'1º más cercano':>16}  {'2º':>14}  {'3º':>14}")
    print(f"  {'─'*56}")
    for ser_name in ("E12", "E24", "E96"):
        try:
            cands = nearest_normalized(value, ser_name, n=3)
            errs  = [error_pct(c, value) for c in cands]
            cols  = [f"{format_value(c, unit)} ({e:+.1f}%)" for c, e in zip(cands, errs)]
            print(f"  {ser_name:<6}  {cols[0]:>16}  {cols[1]:>14}  {cols[2]:>14}")
        except Exception:
            pass
    print()


def search_resistor(query=None, serie=None, marca=None, montaje=None, tolerancia=None,
                    working_voltage=None, current=None, power=None, top=20):
    """
    Busca resistencias en RESISTOR_DB.
    Parámetros de análisis de potencia (opcionales):
      working_voltage : tensión máxima aplicada a la resistencia (V)
      current         : corriente que circula por la resistencia (A)
      power           : potencia directa si ya está calculada (W)
    Si se proporciona working_voltage + query (valor R), calcula P = V²/R.
    Si se proporciona current + query (valor R), calcula P = I²·R.
    """
    print("\n" + "═" * 70)
    print("  RESISTENCIAS  —  Base de datos")
    print("═" * 70)

    query_val = _parse_val(query) if query else None

    if query_val is not None:
        _print_nearest(query_val, "Ω")

    # ── Cálculo de potencia ──────────────────────────────────────────────────
    P_calc = None
    if power is not None:
        P_calc = power
    elif working_voltage is not None and query_val and query_val > 0:
        P_calc = (working_voltage ** 2) / query_val
    elif current is not None and query_val and query_val > 0:
        P_calc = (current ** 2) * query_val

    if P_calc is not None:
        print(f"\n  Analisis de potencia:")
        print(f"    P calculada  = {format_value(P_calc, 'W')}")
        print(f"    Derating 50% → usar encapsulados con Pmax >= {format_value(P_calc * 2, 'W')}")

    results = []
    for row in RESISTOR_DB:
        s, m, tipo, mnt, pkgs, pot, tols, tcr, rango, grd, desc, pn = row
        hay = f"{s} {m} {tipo} {mnt} {pkgs} {tols} {rango} {desc} {pn}".lower()

        if query:
            if query_val is not None:
                if not _in_range(query_val, rango):
                    continue
            elif query.lower() not in hay:
                continue
        if serie      and serie.lower()      not in s.lower():   continue
        if marca      and marca.lower()      not in m.lower():   continue
        if montaje    and montaje.lower()    not in mnt.lower(): continue
        if tolerancia and tolerancia         not in tols:        continue
        results.append(row)

    if not results:
        print("  Sin resultados de series con los filtros actuales.")
        if tolerancia in ("0.01%", "0.1%"):
            print("  Sugerencia: esa precision corresponde a TNPU (Vishay) o ERA (Panasonic).")
        print()
        return []

    print(f"\n  {len(results)} serie(s) encontrada(s)\n")
    for row in results[:top]:
        s, m, tipo, mnt, pkgs, pot, tols, tcr, rango, grd, desc, pn = row
        print(f"  ┌─ {s}  ·  {m}")
        print(f"  │  Tipo: {tipo:<20} Montaje: {mnt}")
        print(f"  │  Encapsulados: {pkgs}")
        print(f"  │  Rango R:   {rango:<24} Potencia: {pot}")
        print(f"  │  Tolerancia: {tols:<18} TCR: {tcr}")
        print(f"  │  Grados: {grd}")
        print(f"  │  {desc}")
        if pn:
            print(f"  │  PN ej: {pn}")
        # ── Check de potencia por encapsulado ────────────────────────────────
        if P_calc is not None and mnt.upper() == "SMD":
            pwr_lines = _pkg_power_check(pkgs, P_calc)
            if pwr_lines:
                print(f"  │  --- Check potencia (P={format_value(P_calc,'W')}) ---")
                for ln in pwr_lines:
                    print(f"  │ {ln}")
        print(f"  └{'─'*66}\n")

    return results


def search_capacitor(query=None, serie=None, marca=None, tipo=None,
                     dielectrico=None, montaje=None, working_voltage=None, top=20):
    """
    Busca condensadores en CAPACITOR_DB.
    working_voltage : tensión DC de trabajo en el circuito (V).
      Si se indica, la herramienta:
      - Marca las tensiones de Vrated seguras (>= Vwork×1.5) y recomendadas (>= Vwork×2).
      - Calcula la capacitancia real estimada por pérdida de DC bias en MLCC/tantalo.
    """
    print("\n" + "═" * 70)
    print("  CONDENSADORES  —  Base de datos")
    print("═" * 70)

    query_val = _parse_val(query) if query else None

    if query_val is not None:
        _print_nearest(query_val, "F")

    if working_voltage is not None:
        V_min  = working_voltage * 1.5
        V_recom = working_voltage * 2.0
        print(f"\n  Tension de trabajo: {working_voltage}V")
        print(f"  Vrated minimo aceptable: {V_min:.1f}V  (x1.5)")
        print(f"  Vrated recomendado:      {V_recom:.1f}V  (x2.0 — derating 50%)")

    results = []
    for row in CAPACITOR_DB:
        s, m, tp, mnt, pkgs, cap, volts, diel, grd, desc, pn = row
        hay = f"{s} {m} {tp} {mnt} {diel} {cap} {desc} {pn}".lower()

        if query:
            if query_val is not None:
                if not _in_range(query_val, cap):
                    continue
            elif query.lower() not in hay:
                continue
        if serie       and serie.lower()       not in s.lower():   continue
        if marca       and marca.lower()       not in m.lower():   continue
        if tipo        and tipo.lower()        not in tp.lower():  continue
        if dielectrico and dielectrico.upper() not in diel.upper():continue
        if montaje     and montaje.lower()     not in mnt.lower(): continue
        results.append(row)

    if not results:
        print("  Sin resultados de series con los filtros actuales.")
        if dielectrico in ("X7R", "X5R") and tipo and "Electrolítico" in tipo:
            print("  Sugerencia: los electrolíticos no usan dielectrico X5R/X7R.")
        print()
        return []

    print(f"\n  {len(results)} serie(s) encontrada(s)\n")
    for row in results[:top]:
        s, m, tp, mnt, pkgs, cap, volts, diel, grd, desc, pn = row
        print(f"  ┌─ {s}  ·  {m}")
        print(f"  │  Tipo: {tp:<20} Montaje: {mnt}")
        print(f"  │  Encapsulados: {pkgs}")
        print(f"  │  Capacidad: {cap:<24} Voltajes: {volts}")
        print(f"  │  Dieléctrico: {diel}")
        print(f"  │  Grados: {grd}")
        print(f"  │  {desc}")
        if pn:
            print(f"  │  PN ej: {pn}")
        # ── Derating de tensión + DC bias ────────────────────────────────────
        if working_voltage is not None:
            voltages = _parse_voltages(volts)
            is_mlcc  = "MLCC" in tp or "mlcc" in tp.lower()
            is_tant  = "Tantal" in tp or "tantal" in tp.lower()
            if voltages:
                dc_lines = _dcbias_check(
                    diel, query_val, working_voltage, voltages
                ) if (is_mlcc or is_tant) else []
                if not dc_lines:
                    # para film / electrolítico: solo check de tensión
                    safe_v  = [v for v in voltages if v >= working_voltage * 1.5]
                    recom_v = [v for v in voltages if v >= working_voltage * 2.0]
                    if not safe_v:
                        dc_lines = [f"  │  [!!] PELIGRO: sin Vrated >= {working_voltage*1.5:.0f}V — NO usar a {working_voltage}V"]
                    elif not recom_v:
                        dc_lines = [f"  │  [!]  Vrated minimo seguro: {safe_v[0]:.0f}V (recomendado >= {working_voltage*2:.0f}V)"]
                    else:
                        dc_lines = [f"  │  [OK] Vrated recomendado: {recom_v[0]:.0f}V"]
                for ln in dc_lines:
                    print(ln)
        print(f"  └{'─'*66}\n")

    return results
