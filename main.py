#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py
Punto de entrada — menú interactivo del Selector de Componentes Electrónicos.
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from series import SERIES
from grades import GRADES, print_grade_info
from calculators import calc_rc_filter, calc_voltage_divider
from ic_database import search_ic


# ─────────────────────────────────────────────
#  HELPERS DE ENTRADA
# ─────────────────────────────────────────────

def _parse_val(prompt: str) -> float | None:
    """Lee un valor físico con sufijo SI (10k, 100n, 4.7µ, …). None si vacío."""
    multipliers = {
        "k": 1e3, "K": 1e3, "M": 1e6,
        "m": 1e-3, "u": 1e-6, "µ": 1e-6,
        "n": 1e-9, "p": 1e-12,
    }
    while True:
        raw = input(f"  {prompt}: ").strip()
        if raw == "":
            return None
        raw = raw.replace(",", ".").replace(" ", "")
        try:
            for suffix, mul in multipliers.items():
                if raw.endswith(suffix):
                    return float(raw[:-1]) * mul
            return float(raw)
        except ValueError:
            print("  ⚠ Valor no válido, inténtalo de nuevo.")


def _ask_series() -> str:
    s = input("  Serie normalizada [E12/E24/E96] (Enter=E24): ").strip().upper() or "E24"
    return s if s in SERIES else "E24"


def _ask_grade() -> str:
    print("\n  Grados disponibles:")
    for k, g in GRADES.items():
        print(f"    {k:<5}  {g['color']}  {g['name']:<25}  {g['temp']}")
    grade = input("\n  Elige grado [COM/IND/AUT/MIL] (Enter=IND): ").strip().upper() or "IND"
    return grade if grade in GRADES else "IND"


# ─────────────────────────────────────────────
#  SUBMENÚS
# ─────────────────────────────────────────────

def menu_rc():
    print("\n  ─ Filtro RC paso bajo ─")
    print("  Introduce DOS de los siguientes valores (deja vacío el que quieres calcular).")
    print("  Ejemplos de unidades:  10k · 4700 · 0.001M  |  100n · 0.1µ · 1e-7  |  1k · 159.15")
    R  = _parse_val("R  (ej: 10k, 4700)")
    C  = _parse_val("C  (ej: 100n, 0.1µ)")
    fc = _parse_val("fc (ej: 1k, 10000 Hz)")
    series = _ask_series()
    grade  = _ask_grade()
    calc_rc_filter(R=R, C=C, fc=fc, series=series, grade=grade)


def menu_divider():
    print("\n  ─ Divisor de tensión ─")
    try:
        Vin  = float(input("  Vin  (V): ").replace(",", "."))
        Vout = float(input("  Vout (V): ").replace(",", "."))
        raw  = input("  Corriente de carga máx. (A, Enter=sin restricción): ").strip()
        I_load = float(raw.replace(",", ".")) if raw else None
    except ValueError:
        print("  ⚠ Valores no válidos.")
        return
    series = _ask_series()
    grade  = _ask_grade()
    calc_voltage_divider(Vin, Vout, I_load=I_load, series=series, grade=grade)


def menu_ic():
    print("\n  ─ Búsqueda de ICs ─")
    print("  (Deja en blanco los campos que no quieras filtrar)")
    query = input("  Texto libre  (ej: can bus, stepper, spi flash): ").strip()
    fam   = input("  Familia      (ej: 74xx, opamp, mcu, reg, com, pwr, sensor): ").strip()
    func  = input("  Función      (ej: lógica, amplificador, memoria, comunicación): ").strip()
    pkg   = input("  Encapsulado  (ej: DIP, SOIC, QFP, SOT-23): ").strip()
    print()
    print("  Grado:  COM=Comercial  IND=Industrial  AUT=Automotriz  MIL=Militar  (Enter=todos)")
    grade = input("  Grado: ").strip() or None
    search_ic(
        query=query,
        familia=fam or None,
        funcion=func or None,
        encapsulado=pkg or None,
        grade=grade,
    )


def menu_grades():
    print("\n  ─ Información de grados de componentes ─")
    for k in GRADES:
        print_grade_info(k)
    print()


# ─────────────────────────────────────────────
#  MENÚ PRINCIPAL
# ─────────────────────────────────────────────

MENU_OPTIONS = {
    "1": ("Filtro RC          →  valores normalizados",        menu_rc),
    "2": ("Divisor de tensión →  R1/R2 normalizados",          menu_divider),
    "3": ("Búsqueda de ICs    →  catálogo integrado",          menu_ic),
    "4": ("Grados de componentes  COM/IND/AUT/MIL",            menu_grades),
    "0": ("Salir", None),
}


def main():
    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║     SELECTOR DE COMPONENTES ELECTRÓNICOS  v2.0      ║")
    print("║  Series: E12 · E24 · E96  |  Grados: COM/IND/AUT/MIL ║")
    print("╚══════════════════════════════════════════════════════╝")

    while True:
        print("\n  ┌─ MENÚ ────────────────────────────────────────────┐")
        for k, (desc, _) in MENU_OPTIONS.items():
            print(f"  │  {k}.  {desc:<49}│")
        print("  └───────────────────────────────────────────────────┘")

        choice = input("\n  Elige opción: ").strip()

        if choice == "0":
            print("\n  ¡Hasta luego!\n")
            break
        elif choice in MENU_OPTIONS and MENU_OPTIONS[choice][1]:
            try:
                MENU_OPTIONS[choice][1]()
            except KeyboardInterrupt:
                print("\n  (cancelado)")
        else:
            print("  ⚠  Opción no válida.")


if __name__ == "__main__":
    main()
