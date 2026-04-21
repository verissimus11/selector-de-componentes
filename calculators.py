#!/usr/bin/env python3
"""
calculators.py
Calculadoras de componentes: Filtro RC (paso bajo/alto/banda/notch), Divisor de tensión.
Depende de series.py y grades.py.
"""

import math
import itertools

from series import nearest_normalized, format_value, error_pct, SERIES
from grades import GRADES, print_grade_info


# Tolerancia de componente típica por grado (usado en Worst-Case si tol=None)
_GRADE_TOL_DEFAULT = {
    "COM": 0.05,    # 5%  — partes comerciales estándar
    "IND": 0.01,    # 1%  — partes industriales de precisión
    "AUT": 0.01,    # 1%  — AEC-Q200 típico
    "MIL": 0.001,   # 0.1% — MIL-SPEC
}


# ─────────────────────────────────────────────
#  HELPERS INTERNOS
# ─────────────────────────────────────────────

def _resolve_rc(R, C, fc, tau):
    """
    Resuelve dependencias entre R, C, fc y tau.
    Calcula tau desde fc (o viceversa) y el parámetro faltante R o C.
    Devuelve (R, C, fc, tau) o None si hay menos de 2 datos.
    """
    if fc is not None and tau is None:
        tau = 1 / (2 * math.pi * fc)
    elif tau is not None and fc is None:
        fc = 1 / (2 * math.pi * tau)

    if sum(x is not None for x in [R, C, fc, tau]) < 2:
        return None

    if R is None and C is not None and fc is not None:
        R = 1 / (2 * math.pi * fc * C)
    elif C is None and R is not None and fc is not None:
        C = 1 / (2 * math.pi * fc * R)

    return R, C, fc, tau


def _grade_line(series, grade):
    """Línea de serie/grado estandarizada para todas las calculadoras."""
    return f"  Serie: {series}  |  Grado: {GRADES[grade]['color']} {GRADES[grade]['name']}"


def _filter_combos(R, C, fc, series, top):
    """Genera y ordena las top combinaciones R×C normalizadas para un filtro 1er orden."""
    r_cands = nearest_normalized(R, series, 4)
    c_cands = nearest_normalized(C, series, 4)
    combos = []
    for rn, cn in itertools.product(r_cands, c_cands):
        fc_real  = 1 / (2 * math.pi * rn * cn)
        tau_real = rn * cn
        combos.append({
            "R": rn, "C": cn,
            "fc": fc_real, "tau": tau_real,
            "error_pct": error_pct(fc_real, fc),
        })
    combos.sort(key=lambda x: abs(x["error_pct"]))
    return combos[:top]


def _print_filter_table(combos):
    """Imprime tabla de combinaciones R/C para filtros de 1er orden."""
    print(f"\n  {'R norm':>12}  {'C norm':>12}  {'fc real':>12}  {'τ real':>12}  {'Error':>8}")
    print(f"  {'-'*62}")
    for i, c in enumerate(combos):
        mark = "  ◀ mejor" if i == 0 else ""
        print(
            f"  {format_value(c['R']):>12}  {format_value(c['C'],'F'):>12}"
            f"  {format_value(c['fc'],'Hz'):>12}  {format_value(c['tau'],'s'):>12}"
            f"  {c['error_pct']:>+7.2f}%{mark}"
        )


def _print_worst_case(fc_nom: float, tol: float):
    """
    Imprime análisis Worst-Case de la frecuencia de corte.
    fc_max → R*(1-tol) y C*(1-tol)
    fc_min → R*(1+tol) y C*(1+tol)
    """
    fc_max     = fc_nom / (1 - tol) ** 2
    fc_min     = fc_nom / (1 + tol) ** 2
    spread_pct = (fc_max - fc_min) / fc_nom * 100
    tol_pct    = tol * 100

    print(f"\n  Analisis Worst-Case (tolerancia componentes ±{tol_pct:.2g}%):")
    print(f"  {'fc nominal':>14}  {'fc minima':>14}  {'fc maxima':>14}  {'Spread':>10}")
    print(f"  {'-'*58}")
    print(
        f"  {format_value(fc_nom,'Hz'):>14}"
        f"  {format_value(fc_min,'Hz'):>14}"
        f"  {format_value(fc_max,'Hz'):>14}"
        f"  {spread_pct:>+9.2f}%"
    )
    if spread_pct > 20:
        print(f"  [!!] Spread > 20% — considera componentes de mayor precision")
    elif spread_pct > 10:
        print(f"  [!]  Spread > 10% — revisa si la aplicacion lo tolera")


# ─────────────────────────────────────────────
#  FILTRO RC PASO BAJO
# ─────────────────────────────────────────────

def calc_rc_filter(
    R=None, C=None, fc=None, tau=None,
    series="E24", grade="IND",
    top=5, tol=None,
) -> list[dict]:
    """
    Filtro RC paso bajo de 1er orden.
    Proporciona al menos 2 de {R, C, fc, tau}.
    tol : tolerancia de componentes (ej. 0.01 para 1%). None = usa default del grado.
    Devuelve lista ordenada por error absoluto de fc.
    """
    print("\n" + "═"*60)
    print("  FILTRO RC — PASO BAJO  (1er orden)")
    print("═"*60)
    print("  Topología: IN --[R]--+-- OUT")
    print("                       |")
    print("                      [C]")
    print("                       |")
    print("                      GND")

    params = _resolve_rc(R, C, fc, tau)
    if params is None:
        print("  ⚠  Necesitas al menos 2 de: R, C, fc, tau")
        return []
    R, C, fc, tau = params

    print(f"\n  Parámetros objetivo:")
    print(f"    R  = {format_value(R)}")
    print(f"    C  = {format_value(C, 'F')}")
    print(f"    fc = {format_value(fc, 'Hz')}")
    print(f"    τ  = {format_value(tau, 's')}")
    print(_grade_line(series, grade))

    combos = _filter_combos(R, C, fc, series, top)
    _print_filter_table(combos)

    best = combos[0]
    print(f"\n  Recomendación: R = {format_value(best['R'])} · C = {format_value(best['C'],'F')}")
    print(f"  fc real = {format_value(best['fc'],'Hz')}  (error {best['error_pct']:+.2f}%)")

    tol_used = tol if tol is not None else _GRADE_TOL_DEFAULT.get(grade, 0.01)
    _print_worst_case(best['fc'], tol_used)

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()
    return combos


# ─────────────────────────────────────────────
#  FILTRO RC PASO ALTO
# ─────────────────────────────────────────────

def calc_highpass_filter(
    R=None, C=None, fc=None, tau=None,
    series="E24", grade="IND",
    top=5, tol=None,
) -> list[dict]:
    """
    Filtro RC paso alto de 1er orden.
    tol : tolerancia de componentes. None = usa default del grado.
    Misma matemática que paso bajo; topología: C en serie, R a GND.
    """
    print("\n" + "═"*60)
    print("  FILTRO RC — PASO ALTO  (1er orden)")
    print("═"*60)
    print("  Topología: IN --[C]--+-- OUT")
    print("                       |")
    print("                      [R]")
    print("                       |")
    print("                      GND")

    params = _resolve_rc(R, C, fc, tau)
    if params is None:
        print("  ⚠  Necesitas al menos 2 de: R, C, fc, tau")
        return []
    R, C, fc, tau = params

    print(f"\n  Parámetros objetivo:")
    print(f"    R  = {format_value(R)}")
    print(f"    C  = {format_value(C, 'F')}")
    print(f"    fc = {format_value(fc, 'Hz')}")
    print(f"    τ  = {format_value(tau, 's')}")
    print(_grade_line(series, grade))

    combos = _filter_combos(R, C, fc, series, top)
    _print_filter_table(combos)

    best = combos[0]
    print(f"\n  Recomendación: R = {format_value(best['R'])} · C = {format_value(best['C'],'F')}")
    print(f"  fc real = {format_value(best['fc'],'Hz')}  (error {best['error_pct']:+.2f}%)")

    tol_used = tol if tol is not None else _GRADE_TOL_DEFAULT.get(grade, 0.01)
    _print_worst_case(best['fc'], tol_used)

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()
    return combos


# ─────────────────────────────────────────────
#  FILTRO RC PASO BANDA
# ─────────────────────────────────────────────

def calc_bandpass_filter(
    f_low, f_high,
    R=None, C=None,
    series="E24", grade="IND",
    top=5, tol=None,
) -> dict:
    """
    Filtro paso banda: etapa paso alto (f_low) + etapa paso bajo (f_high) en cascada.
    tol : tolerancia de componentes. None = usa default del grado.
    """
    print("\n" + "═"*60)
    print("  FILTRO RC — PASO BANDA  (2 etapas 1er orden)")
    print("═"*60)
    print("  Topología:")
    print("    IN --[C1]--+--[R2]-- OUT")
    print("               |    |")
    print("              [R1] [C2]")
    print("               |    |")
    print("              GND  GND")
    print("         (HP, f_low) (LP, f_high)")

    if f_low >= f_high:
        print("  ⚠  f_low debe ser menor que f_high.")
        return {}

    fc_center = math.sqrt(f_low * f_high)
    bw        = f_high - f_low
    q         = fc_center / bw

    print(f"\n  Frecuencia inferior (HP): {format_value(f_low,  'Hz')}")
    print(f"  Frecuencia superior (LP): {format_value(f_high, 'Hz')}")
    print(f"  Frecuencia central:       {format_value(fc_center, 'Hz')}")
    print(f"  Ancho de banda (BW):      {format_value(bw, 'Hz')}")
    print(f"  Factor Q:                 {q:.2f}")
    print(_grade_line(series, grade))

    results = {}
    stage_info = [
        ("hp", f_low,  "Etapa PASO ALTO  (atenúa < f_low)"),
        ("lp", f_high, "Etapa PASO BAJO  (atenúa > f_high)"),
    ]
    for tag, fc_stage, label in stage_info:
        # Punto de partida si el usuario no fijó R ni C
        C_ref = C if C is not None else 10e-9
        R_ref = R if R is not None else 1 / (2 * math.pi * fc_stage * C_ref)
        C_ref = C if C is not None else 1 / (2 * math.pi * fc_stage * R_ref)

        combos = _filter_combos(R_ref, C_ref, fc_stage, series, top)
        results[tag] = combos

        best = combos[0]
        print(f"\n  -- {label}")
        print(f"  {'R norm':>12}  {'C norm':>12}  {'fc real':>12}  {'Error':>8}")
        print(f"  {'-'*50}")
        for i, c in enumerate(combos):
            mark = "  ◀ mejor" if i == 0 else ""
            print(
                f"  {format_value(c['R']):>12}  {format_value(c['C'],'F'):>12}"
                f"  {format_value(c['fc'],'Hz'):>12}  {c['error_pct']:>+7.2f}%{mark}"
            )
        print(f"  Mejor: R={format_value(best['R'])}  C={format_value(best['C'],'F')}"
              f"  →  fc={format_value(best['fc'],'Hz')} (error {best['error_pct']:+.2f}%)")

    hp, lp = results["hp"][0], results["lp"][0]
    print(f"\n  Lista de compra:")
    print(f"    HP → R1={format_value(hp['R'])}  C1={format_value(hp['C'],'F')}")
    print(f"    LP → R2={format_value(lp['R'])}  C2={format_value(lp['C'],'F')}")

    tol_used = tol if tol is not None else _GRADE_TOL_DEFAULT.get(grade, 0.01)
    print(f"\n  Worst-Case etapa HP (f_low):")
    _print_worst_case(hp['fc'], tol_used)
    print(f"\n  Worst-Case etapa LP (f_high):")
    _print_worst_case(lp['fc'], tol_used)

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()
    return results


# ─────────────────────────────────────────────
#  FILTRO NOTCH  (RECHAZO DE BANDA) — TWIN-T
# ─────────────────────────────────────────────

def calc_notch_filter(
    fn,
    R=None, C=None,
    series="E24", grade="IND",
    top=4, tol=None,
) -> list[dict]:
    """
    Filtro notch Twin-T. Rechaza frecuencias en torno a fn.
    tol : tolerancia de componentes. None = usa default del grado.
    Componentes:
        R1 = R2 = R   (rama resistiva serie)
        C3 = C        (condensador a GND en rama resistiva)
        C1 = C2 = C   (rama capacitiva serie)
        R3 = R/2      (resistencia a GND en rama capacitiva)
    Frecuencia de muesca: fn = 1 / (2·π·R·C)
    """
    print("\n" + "═"*60)
    print("  FILTRO NOTCH — TWIN-T  (rechazo de banda)")
    print("═"*60)
    print("  Topología Twin-T:")
    print("    IN --[R1]--+--[R2]-- OUT    IN --[C1]--+--[C2]-- OUT")
    print("               |                           |")
    print("              [C3]                        [R3=R/2]")
    print("               |                           |")
    print("              GND                         GND")
    print("        (rama resistiva)           (rama capacitiva)")
    print(f"\n  Frecuencia de muesca: {format_value(fn, 'Hz')}")
    print(_grade_line(series, grade))
    print()
    print("  (!) PRECISION CRITICA — Twin-T es muy sensible al desequilibrio RC:")
    print("      · Usar R de 0.1% (TNPU/ERA) y C de tipo C0G/NP0.")
    print("      · Con partes de 1%: atenuacion en fn puede caer de >60dB a ~20-25dB.")
    print("      · Regla: delta_RC < 0.3% para -40dB  |  delta_RC < 1% para -20dB.")
    print("      · Conectar seguidor op-amp (unity-gain buffer) en la salida.")

    # Punto de partida si el usuario no fijó R ni C
    if R is None and C is None:
        C = 10e-9
        R = 1 / (2 * math.pi * fn * C)
    elif R is None:
        R = 1 / (2 * math.pi * fn * C)
    elif C is None:
        C = 1 / (2 * math.pi * fn * R)

    r_cands = nearest_normalized(R, series, top)
    c_cands = nearest_normalized(C, series, top)

    combos = []
    seen = set()
    for rn, cn in itertools.product(r_cands, c_cands):
        if (rn, cn) in seen:
            continue
        seen.add((rn, cn))
        fn_real   = 1 / (2 * math.pi * rn * cn)
        r3        = nearest_normalized(rn / 2, series, 1)[0]
        c3        = nearest_normalized(cn * 2, series, 1)[0]
        r3_err    = error_pct(r3, rn / 2)
        c3_err    = error_pct(c3, cn * 2)
        combos.append({
            "R": rn, "C": cn,
            "R3": r3, "C3": c3,
            "R3_err": r3_err, "C3_err": c3_err,
            "fn": fn_real,
            "error_pct": error_pct(fn_real, fn),
        })

    combos.sort(key=lambda x: abs(x["error_pct"]))
    combos = combos[:top]

    print(f"\n  {'R1=R2':>10}  {'C3':>10}  {'C1=C2':>10}  {'R3(R/2)':>12}  {'fn real':>12}  {'Error':>8}")
    print(f"  {'-'*70}")
    for i, c in enumerate(combos):
        mark = "  ◀ mejor" if i == 0 else ""
        print(
            f"  {format_value(c['R']):>10}  {format_value(c['C3'],'F'):>10}"
            f"  {format_value(c['C']):>10}  {format_value(c['R3']):>8}({c['R3_err']:+.0f}%)"
            f"  {format_value(c['fn'],'Hz'):>12}  {c['error_pct']:>+7.2f}%{mark}"
        )

    best = combos[0]
    print(f"\n  Lista de compra Twin-T:")
    print(f"    R1 = R2 = {format_value(best['R'])}        (×2 unidades)")
    print(f"    C3      = {format_value(best['C3'],'F')}   (a GND, rama resistiva)")
    print(f"    C1 = C2 = {format_value(best['C'],'F')}   (×2 unidades)")
    print(f"    R3      = {format_value(best['R3'])}        (a GND, R/2, error {best['R3_err']:+.0f}%)")
    print(f"  fn real = {format_value(best['fn'],'Hz')}  (error {best['error_pct']:+.2f}%)")
    print(f"  (!) Para mayor rechazo conecta un seguidor op-amp en la salida.")

    tol_used = tol if tol is not None else _GRADE_TOL_DEFAULT.get(grade, 0.01)
    _print_worst_case(best['fn'], tol_used)

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()
    return combos


# ─────────────────────────────────────────────
#  DIVISOR DE TENSIÓN
# ─────────────────────────────────────────────

def calc_voltage_divider(
    Vin, Vout,
    I_load=None,
    R_load=None,
    series="E24", grade="IND",
    top=8,
) -> list[dict]:
    """
    Divisor de tensión resistivo: Vout = Vin · R2 / (R1 + R2).
    I_load : corriente de carga máxima. Fuerza R_total ≤ Vin / (10 · I_load).
    R_load : impedancia de entrada de la etapa siguiente (Ω).
             Si se indica, calcula Vout_real = Vin·(R2‖R_load)/(R1+(R2‖R_load))
             y advierte si R_load < 10·R2 (regla del 10%).
    """
    print("\n" + "═"*60)
    print("  DIVISOR DE TENSIÓN")
    print("═"*60)

    ratio = Vout / Vin
    if not (0 < ratio < 1):
        print("  ⚠  Vout debe cumplir: 0 < Vout < Vin")
        return []

    print(f"\n  Objetivo:  {Vin} V  →  {Vout} V   (ratio = {ratio:.5f})")

    R_total_max = None
    if I_load:
        R_total_max = Vin / (10 * I_load)
        print(f"  Carga:     {format_value(I_load,'A')}  →  R_total ≤ {format_value(R_total_max)}")

    if R_load is not None:
        print(f"  R_load:    {format_value(R_load)}  (impedancia de entrada etapa siguiente)")

    print(_grade_line(series, grade))

    rango = [v for v in SERIES[series] if 10 <= v <= 1e6]

    combos = []
    seen   = set()
    for r2 in rango:
        r1_ideal = r2 * (1.0 / ratio - 1.0)
        for r1 in nearest_normalized(r1_ideal, series, 2):
            key = (r1, r2)
            if key in seen:
                continue
            seen.add(key)
            r_total  = r1 + r2
            if R_total_max and r_total > R_total_max:
                continue
            vout_ideal = Vin * r2 / (r1 + r2)
            # Con carga real: R2 en paralelo con R_load
            if R_load is not None:
                r2_par    = (r2 * R_load) / (r2 + R_load)
                vout_real = Vin * r2_par / (r1 + r2_par)
            else:
                vout_real = vout_ideal
            combos.append({
                "R1": r1, "R2": r2,
                "Vout_ideal": vout_ideal,
                "Vout": vout_real,
                "error_pct": error_pct(vout_real, Vout),
                "R_total": r_total,
                "I_divider": Vin / r_total,
            })

    combos.sort(key=lambda x: abs(x["error_pct"]))
    combos = combos[:top]

    if not combos:
        print("  ⚠  Sin combinaciones válidas. Reduce I_load o usa E96.")
        return []

    if R_load is not None:
        print(f"\n  {'R1':>10}  {'R2':>10}  {'Vout ideal':>11}  {'Vout real':>10}  {'Error':>8}  {'R total':>10}  Rload/R2")
        print(f"  {'-'*82}")
        for i, c in enumerate(combos):
            mark   = "  ◀" if i == 0 else ""
            ratio_ = c["R2"] / R_load
            warn   = " [!] R_load < 10xR2 — error de carga significativo" if R_load < 10 * c["R2"] else ""
            print(
                f"  {format_value(c['R1']):>10}  {format_value(c['R2']):>10}"
                f"  {c['Vout_ideal']:>10.3f}V  {c['Vout']:>9.3f}V  {c['error_pct']:>+7.3f}%"
                f"  {format_value(c['R_total']):>10}  {ratio_:.3f}{warn}{mark}"
            )
        best = combos[0]
        if R_load < 10 * best["R2"]:
            print(f"\n  [!!] Regla del 10% violada: R_load ({format_value(R_load)}) < 10 × R2 ({format_value(best['R2'])})")
            print(f"       La impedancia de carga desplaza Vout: {best['Vout_ideal']:.4f}V → {best['Vout']:.4f}V")
            print(f"       Solución: reducir R1/R2 o añadir buffer (seguidor op-amp).")
    else:
        print(f"\n  {'R1':>10}  {'R2':>10}  {'Vout':>9}  {'Error':>8}  {'R total':>10}  {'I div.':>8}")
        print(f"  {'-'*65}")
        for i, c in enumerate(combos):
            mark = "  ◀" if i == 0 else ""
            print(
                f"  {format_value(c['R1']):>10}  {format_value(c['R2']):>10}"
                f"  {c['Vout']:>8.3f}V  {c['error_pct']:>+7.3f}%"
                f"  {format_value(c['R_total']):>10}  {format_value(c['I_divider'],'A'):>8}{mark}"
            )

    best = combos[0]
    print(f"\n  Recomendación: R1 = {format_value(best['R1'])} · R2 = {format_value(best['R2'])}")
    print(f"  Vout real = {best['Vout']:.4f} V  (error {best['error_pct']:+.3f}%)")
    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()
    return combos


# ─────────────────────────────────────────────
#  PRUEBA RÁPIDA
# ─────────────────────────────────────────────

if __name__ == "__main__":
    calc_rc_filter(C=100e-9, fc=10e3, series="E24", grade="IND")
    calc_highpass_filter(C=100e-9, fc=10e3, series="E24", grade="IND")
    calc_bandpass_filter(1e3, 10e3, series="E24", grade="IND")
    calc_notch_filter(1e3, series="E24", grade="IND")
    calc_voltage_divider(12, 3.3, I_load=10e-3, series="E24", grade="IND")
