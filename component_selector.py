#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
component_selector.py
Herramienta de selección de componentes electrónicos normalizados.
Calculadoras: Filtro RC, Divisor de tensión, Búsqueda de ICs
Grados: Comercial, Industrial, Automotriz (AEC-Q), Militar (MIL-SPEC)
"""

import sys
import io
import math
import itertools

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ─────────────────────────────────────────────
#  SERIES NORMALIZADAS E12 / E24 / E96
# ─────────────────────────────────────────────

E12_BASE = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
E24_BASE = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
            3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]
E96_BASE = [
    1.00,1.02,1.05,1.07,1.10,1.13,1.15,1.18,1.21,1.24,1.27,1.30,
    1.33,1.37,1.40,1.43,1.47,1.50,1.54,1.58,1.62,1.65,1.69,1.74,
    1.78,1.82,1.87,1.91,1.96,2.00,2.05,2.10,2.15,2.21,2.26,2.32,
    2.37,2.43,2.49,2.55,2.61,2.67,2.74,2.80,2.87,2.94,3.01,3.09,
    3.16,3.24,3.32,3.40,3.48,3.57,3.65,3.74,3.83,3.92,4.02,4.12,
    4.22,4.32,4.42,4.53,4.64,4.75,4.87,4.99,5.11,5.23,5.36,5.49,
    5.62,5.76,5.90,6.04,6.19,6.34,6.49,6.65,6.81,6.98,7.15,7.32,
    7.50,7.68,7.87,8.06,8.25,8.45,8.66,8.87,9.09,9.31,9.53,9.76,
]

DECADES = [1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4,
           1e-3,  1e-2,  1e-1,  1e0,  1e1,  1e2,  1e3,  1e4,  1e5,  1e6, 1e7]


def expand_series(base):
    values = []
    for decade in DECADES:
        for v in base:
            values.append(round(v * decade, 10))
    return sorted(set(values))


E12 = expand_series(E12_BASE)
E24 = expand_series(E24_BASE)
E96 = expand_series(E96_BASE)

SERIES = {"E12": E12, "E24": E24, "E96": E96}


def nearest_normalized(value, series="E24", n=3):
    vals = SERIES[series]
    sorted_by_err = sorted(vals, key=lambda v: abs(v - value) / value)
    return sorted_by_err[:n]


def format_value(v, unit="Ω"):
    prefixes = [(1e6,"M"),(1e3,"k"),(1e0,""),(1e-3,"m"),(1e-6,"µ"),(1e-9,"n"),(1e-12,"p")]
    for factor, prefix in prefixes:
        if v >= factor * 0.9999:
            num = v / factor
            if num == int(num):
                return f"{int(num)}{prefix}{unit}"
            return f"{num:.2g}{prefix}{unit}"
    return f"{v:.3g} {unit}"


def error_pct(real, target):
    return (real - target) / target * 100


# ─────────────────────────────────────────────
#  GRADOS DE COMPONENTES
# ─────────────────────────────────────────────

GRADES = {
    "COM": {
        "name": "Comercial",
        "temp": "0 °C a +70 °C",
        "tolerancia_tipica": "±5% – ±20%",
        "descripcion": "Uso general, electrónica de consumo.",
        "normas": ["JEDEC"],
        "color": "🟢",
    },
    "IND": {
        "name": "Industrial",
        "temp": "-40 °C a +85 °C",
        "tolerancia_tipica": "±1% – ±5%",
        "descripcion": "Automatización, equipos de medida, telecomunicaciones.",
        "normas": ["JEDEC", "IEC 60068"],
        "color": "🔵",
    },
    "AUT": {
        "name": "Automotriz (AEC-Q)",
        "temp": "-40 °C a +125/150 °C",
        "tolerancia_tipica": "±1% – ±5%",
        "descripcion": "Electrónica de automoción. Cualificación AEC-Q100/101/200.",
        "normas": ["AEC-Q100 (ICs activos)", "AEC-Q101 (discr. activos)",
                   "AEC-Q200 (pasivos)", "IATF 16949"],
        "color": "🟡",
    },
    "MIL": {
        "name": "Militar (MIL-SPEC)",
        "temp": "-55 °C a +125/175 °C",
        "tolerancia_tipica": "±0.1% – ±1%",
        "descripcion": "Defensa, aeroespacial. Alta fiabilidad, lotes controlados.",
        "normas": ["MIL-PRF-55182 (resistencias)", "MIL-PRF-123 (condensadores)",
                   "MIL-PRF-38534 (híbridos)", "MIL-STD-750 (semiconductores)"],
        "color": "🔴",
    },
}


def print_grade_info(grade_key):
    g = GRADES.get(grade_key.upper())
    if not g:
        print(f"  Grado desconocido. Opciones: {', '.join(GRADES)}")
        return
    print(f"\n  {g['color']}  {g['name']}")
    print(f"  Temperatura:  {g['temp']}")
    print(f"  Tolerancia:   {g['tolerancia_tipica']}")
    print(f"  Aplicación:   {g['descripcion']}")
    print(f"  Normas:       {', '.join(g['normas'])}")


# ─────────────────────────────────────────────
#  CALCULADORA FILTRO RC
# ─────────────────────────────────────────────

def calc_rc_filter(R=None, C=None, fc=None, tau=None, series="E24", grade="IND"):
    """
    Calcula un filtro RC paso bajo. Proporciona dos de: R, C, fc (Hz) o tau (s).
    Devuelve los valores normalizados más cercanos y el error.
    """
    print("\n" + "═"*58)
    print("  FILTRO RC — PASO BAJO")
    print("═"*58)

    if fc is not None and tau is None:
        tau = 1 / (2 * math.pi * fc)
    if tau is not None and fc is None:
        fc = 1 / (2 * math.pi * tau)

    given = sum(x is not None for x in [R, C, fc, tau])
    if given < 2:
        print("  ⚠  Necesitas al menos dos de: R, C, fc, tau")
        return

    if R is None and C is not None and fc is not None:
        R = 1 / (2 * math.pi * fc * C)
    elif C is None and R is not None and fc is not None:
        C = 1 / (2 * math.pi * fc * R)

    print(f"\n  Objetivo:")
    print(f"    R  = {format_value(R)}")
    print(f"    C  = {format_value(C, 'F')}")
    print(f"    fc = {format_value(fc, 'Hz')}")
    print(f"    τ  = {format_value(tau, 's')}")

    print(f"\n  Valores normalizados ({series}) — top 5 combinaciones:")
    best_combos = []
    r_candidates = nearest_normalized(R, series, 4)
    c_candidates = nearest_normalized(C, series, 4)

    for rn, cn in itertools.product(r_candidates[:3], c_candidates[:3]):
        fc_real = 1 / (2 * math.pi * rn * cn)
        err = error_pct(fc_real, fc)
        best_combos.append((rn, cn, fc_real, err))

    best_combos.sort(key=lambda x: abs(x[3]))

    print(f"\n  {'R norm':>12}  {'C norm':>12}  {'fc real':>12}  {'Error':>8}")
    print(f"  {'-'*54}")
    for i, (rn, cn, fc_r, err) in enumerate(best_combos[:5]):
        mark = "  ◀ mejor" if i == 0 else ""
        print(f"  {format_value(rn):>12}  {format_value(cn,'F'):>12}  {format_value(fc_r,'Hz'):>12}  {err:>+7.2f}%{mark}")

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()


# ─────────────────────────────────────────────
#  CALCULADORA DIVISOR DE TENSIÓN
# ─────────────────────────────────────────────

def calc_voltage_divider(Vin, Vout, I_load=None, series="E24", grade="IND"):
    """
    Calcula un divisor de tensión resistivo.
    Ratio = Vout/Vin = R2 / (R1 + R2)
    """
    print("\n" + "═"*58)
    print("  DIVISOR DE TENSIÓN")
    print("═"*58)

    ratio = Vout / Vin
    if ratio <= 0 or ratio >= 1:
        print("  ⚠  Vout debe ser menor que Vin y mayor que 0.")
        return

    print(f"\n  Objetivo:  {Vin} V  →  {Vout} V   (ratio = {ratio:.4f})")
    if I_load:
        R_total_max = Vout / (10 * I_load)
        print(f"  Corriente carga: {format_value(I_load,'A')}  →  R_total ≤ {format_value(R_total_max)}")
    else:
        R_total_max = None

    vals = SERIES[series]
    rango = [v for v in vals if 100 <= v <= 1e6]

    combos = []
    for r2 in rango:
        r1_ideal = r2 * (1 / ratio - 1)
        r1_candidates = nearest_normalized(r1_ideal, series, 2)
        for r1 in r1_candidates:
            vout_real = Vin * r2 / (r1 + r2)
            err = error_pct(vout_real, Vout)
            r_total = r1 + r2
            if R_total_max and r_total > R_total_max:
                continue
            combos.append((r1, r2, vout_real, err, r_total))

    combos.sort(key=lambda x: abs(x[3]))

    print(f"\n  {'R1':>10}  {'R2':>10}  {'Vout real':>10}  {'Error':>8}  {'R total':>10}")
    print(f"  {'-'*56}")
    for i, (r1, r2, vr, err, rt) in enumerate(combos[:8]):
        mark = "  ◀" if i == 0 else ""
        print(f"  {format_value(r1):>10}  {format_value(r2):>10}  {vr:>9.3f}V  {err:>+7.3f}%  {format_value(rt):>10}{mark}")

    print(f"\n  Grado recomendado:")
    print_grade_info(grade)
    print()


# ─────────────────────────────────────────────
#  CATÁLOGO DE ICs
# ─────────────────────────────────────────────

IC_DB = [
    # familia, parte, función, encapsulado, voltaje, grado, descripcion
    ("74xx",  "74HC00",     "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "NAND ×4"),
    ("74xx",  "74HC04",     "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "Inversor ×6"),
    ("74xx",  "74HC74",     "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "Flip-Flop D ×2"),
    ("74xx",  "74HC595",    "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "Registro despl. 8b SPI→paralelo"),
    ("74xx",  "74HC138",    "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "Decodificador 3→8"),
    ("74xx",  "74HC245",    "lógica",       "DIP/SOIC",    "2–6V",    "COM/IND",     "Bus transceiver octal"),
    ("opamp", "LM358",      "amplificador", "DIP/SOIC",    "3–32V",   "COM/IND",     "Op-Amp ×2, single supply"),
    ("opamp", "LM741",      "amplificador", "DIP",         "±22V",    "COM/IND",     "Op-Amp clásico"),
    ("opamp", "TL071",      "amplificador", "DIP/SOIC",    "±18V",    "COM/IND",     "Op-Amp JFET bajo ruido"),
    ("opamp", "MCP6002",    "amplificador", "SOT-23/SOIC", "1.8–6V",  "COM/IND",     "Op-Amp ×2 rail-to-rail"),
    ("opamp", "OPA2134",    "amplificador", "DIP/SOIC",    "±18V",    "COM/IND",     "Op-Amp audio alta fidelidad"),
    ("opamp", "AD8221",     "amplificador", "SOIC/MSOP",   "±18V",    "IND",         "Amp. de instrumentación precision"),
    ("opamp", "INA128",     "amplificador", "DIP/SOIC",    "±18V",    "COM/IND",     "Amp. de instrumentación bajo ruido"),
    ("reg",   "LM7805",     "regulador",    "TO-220",      "7–35V",   "COM/IND",     "Regulador lineal 5V 1A"),
    ("reg",   "LM7812",     "regulador",    "TO-220",      "14.5–35V","COM/IND",     "Regulador lineal 12V 1A"),
    ("reg",   "LM7905",     "regulador",    "TO-220",      "-7–-35V", "COM/IND",     "Regulador lineal -5V 1A"),
    ("reg",   "LM317",      "regulador",    "TO-220",      "Ajust.",  "COM/IND",     "Regulador ajustable 1.25–37V"),
    ("reg",   "LM1117-3.3", "regulador",    "SOT-223",     "4.75–15V","COM/IND",     "LDO 3.3V 800mA"),
    ("reg",   "LM1117-5.0", "regulador",    "SOT-223",     "6.5–15V", "COM/IND",     "LDO 5V 800mA"),
    ("reg",   "TPS7A4700",  "regulador",    "HTSSOP",      "3–36V",   "IND",         "LDO ultra bajo ruido"),
    ("reg",   "TLE4269",    "regulador",    "TO-92/SOIC",  "5–40V",   "AUT",         "LDO 5V automotriz AEC-Q100"),
    ("reg",   "LM2596",     "regulador",    "TO-263",      "4.5–40V", "COM/IND",     "Buck switching 3A ajustable"),
    ("reg",   "LM2577",     "regulador",    "TO-220",      "3.5–40V", "COM/IND",     "Boost switching ajustable"),
    ("mcu",   "ATmega328P", "microcontrol.","DIP/TQFP",    "1.8–5.5V","COM/IND",     "8b AVR, Arduino UNO"),
    ("mcu",   "ATmega2560", "microcontrol.","TQFP",        "1.8–5.5V","COM/IND",     "8b AVR 256k, Arduino MEGA"),
    ("mcu",   "STM32F103",  "microcontrol.","LQFP",        "2–3.6V",  "IND",         "ARM Cortex-M3 72MHz"),
    ("mcu",   "STM32F407",  "microcontrol.","LQFP",        "1.8–3.6V","IND",         "ARM Cortex-M4 168MHz FPU"),
    ("mcu",   "STM32G0B1",  "microcontrol.","QFP/QFN",     "1.7–3.6V","IND",         "Cortex-M0+ CAN-FD"),
    ("mcu",   "PIC16F877A", "microcontrol.","DIP/TQFP",    "2–5.5V",  "COM/IND",     "8b PIC Microchip"),
    ("mcu",   "PIC18F4550", "microcontrol.","DIP/TQFP",    "2–5.5V",  "COM/IND",     "8b PIC USB 2.0"),
    ("mcu",   "TMS320F2809","microcontrol.","LQFP",        "3.3V",    "IND",         "DSP control motores TI"),
    ("mcu",   "ESP32-S3",   "microcontrol.","QFN",         "3–3.6V",  "COM/IND",     "Xtensa LX7 WiFi+BT5 8MB PSRAM"),
    ("mcu",   "RP2040",     "microcontrol.","QFN",         "1.8–3.3V","COM/IND",     "ARM Cortex-M0+ dual-core 133MHz"),
    ("mem",   "24LC256",    "memoria",      "DIP/SOIC",    "2.5–5.5V","COM/IND",     "EEPROM I2C 256 kbit"),
    ("mem",   "W25Q64",     "memoria",      "SOIC",        "2.7–3.6V","COM/IND",     "Flash SPI 64Mbit"),
    ("mem",   "AT24CM02",   "memoria",      "SOIC",        "1.7–5.5V","COM/IND/AUT", "EEPROM I2C 2Mbit AEC-Q100"),
    ("mem",   "IS42S16400", "memoria",      "TSOP",        "3.3V",    "COM/IND",     "SDRAM 64Mbit 16b"),
    ("com",   "MAX232",     "comunicación", "DIP/SOIC",    "5V",      "COM/IND",     "RS-232 ↔ TTL ×2"),
    ("com",   "MAX3232",    "comunicación", "SOIC/TSSOP",  "3–5.5V",  "COM/IND",     "RS-232 ↔ TTL 3.3V ×2"),
    ("com",   "SN65HVD230", "comunicación", "SOIC/DFN",    "3.3V",    "IND/AUT",     "CAN bus transceiver 1Mbps"),
    ("com",   "MAX485",     "comunicación", "DIP/SOIC",    "5V",      "COM/IND",     "RS-485/422 half-duplex"),
    ("com",   "TJA1043",    "comunicación", "SO14",        "5V",      "AUT",         "CAN FD transceiver AEC-Q100"),
    ("com",   "CH340G",     "comunicación", "SOIC",        "3.3–5V",  "COM/IND",     "USB-UART bridge"),
    ("com",   "FT232RL",    "comunicación", "SSOP",        "3.3–5V",  "COM/IND",     "USB-UART bridge FTDI"),
    ("pwr",   "IR2104",     "driver",       "DIP/SOIC",    "10–20V",  "COM/IND",     "Gate driver half-bridge"),
    ("pwr",   "L298N",      "driver",       "Multiwatt",   "5–46V",   "COM/IND",     "Driver doble H-bridge 2A"),
    ("pwr",   "DRV8825",    "driver",       "HTSSOP",      "8.2–45V", "COM/IND",     "Driver stepper motor 2.5A"),
    ("pwr",   "A4988",      "driver",       "QFN",         "8–35V",   "COM/IND",     "Driver stepper motor 2A"),
    ("pwr",   "LTC3780",    "driver",       "SSOP",        "4–30V",   "IND",         "Buck-boost controlador 4 fases"),
    ("sensor","LM35",       "sensor",       "TO-92",       "4–20V",   "COM/IND",     "Sensor temperatura 10mV/°C"),
    ("sensor","DS18B20",    "sensor",       "TO-92",       "3–5.5V",  "COM/IND",     "Sensor temperatura 1-Wire ±0.5°C"),
    ("sensor","ADXL345",    "sensor",       "QFN-16",      "2–3.6V",  "COM/IND",     "Acelerómetro 3 ejes I2C/SPI"),
    ("sensor","TMP175",     "sensor",       "SOIC/MSOP",   "2.7–5.5V","COM/IND/AUT", "Sensor temp. I2C AEC-Q100"),
    ("sensor","MPU6050",    "sensor",       "QFN-24",      "2.4–3.5V","COM/IND",     "IMU 6DOF giroscopio+accel. I2C"),
    ("sensor","BMP280",     "sensor",       "LGA-8",       "1.7–3.6V","COM/IND",     "Presión barométrica + temperatura I2C/SPI"),
    ("sensor","INA219",     "sensor",       "SOIC/MSOP",   "3–5.5V",  "COM/IND",     "Monitor corriente/tensión I2C 26V"),
    ("sensor","HC-SR04",    "sensor",       "módulo",      "5V",      "COM",         "Sensor ultrasonidos distancia"),
]

GRADE_FILTER_MAP = {
    "COM": "COM", "COMERCIAL": "COM",
    "IND": "IND", "INDUSTRIAL": "IND",
    "AUT": "AUT", "AUTO": "AUT", "AUTOMOCION": "AUT", "AUTOMOTRIZ": "AUT",
    "MIL": "MIL", "MILITAR": "MIL",
}


def search_ic(query="", familia=None, funcion=None, encapsulado=None, grade=None):
    """
    Busca ICs en el catálogo por texto libre, familia, función, encapsulado o grado.
    """
    print("\n" + "═"*70)
    print("  BÚSQUEDA DE INTEGRADOS")
    print("═"*70)

    grade_key = None
    if grade:
        grade_key = GRADE_FILTER_MAP.get(
            grade.upper().replace(" ","").replace("Ó","O").replace("Á","A")
        )

    results = []
    for row in IC_DB:
        fam, parte, func, pkg, volt, grado_ic, desc = row
        text = f"{fam} {parte} {func} {pkg} {desc}".lower()

        if query and query.lower() not in text:
            continue
        if familia and familia.lower() not in fam.lower():
            continue
        if funcion and funcion.lower() not in func.lower():
            continue
        if encapsulado and encapsulado.lower() not in pkg.lower():
            continue
        if grade_key and grade_key not in grado_ic:
            continue
        results.append(row)

    if not results:
        print(f"\n  Sin resultados para: query={query!r} familia={familia!r} "
              f"funcion={funcion!r} pkg={encapsulado!r} grade={grade!r}")
        return

    print(f"\n  {len(results)} resultado(s) encontrado(s):\n")
    grade_icons = {"COM":"🟢","IND":"🔵","AUT":"🟡","MIL":"🔴"}
    header = f"  {'Parte':<14} {'Familia':<8} {'Función':<14} {'Encaps.':<14} {'Tensión':<12} {'Grado':<16} Descripción"
    print(header)
    print(f"  {'-'*100}")
    for fam, parte, func, pkg, volt, grado_ic, desc in results:
        icons = "".join(grade_icons.get(g,"") for g in ["COM","IND","AUT","MIL"] if g in grado_ic)
        print(f"  {parte:<14} {fam:<8} {func:<14} {pkg:<14} {volt:<12} {icons} {grado_ic:<12} {desc}")
    print()


# ─────────────────────────────────────────────
#  MENÚ INTERACTIVO
# ─────────────────────────────────────────────

def menu_grade():
    print("\n  Grados disponibles:")
    for k, g in GRADES.items():
        print(f"    {k:<5}  {g['color']}  {g['name']:<25}  {g['temp']}")
    grade = input("\n  Elige grado [COM/IND/AUT/MIL] (Enter=IND): ").strip().upper() or "IND"
    return grade if grade in GRADES else "IND"


def menu_series():
    s = input("  Serie normalizada [E12/E24/E96] (Enter=E24): ").strip().upper() or "E24"
    return s if s in SERIES else "E24"


def menu_rc():
    print("\n  ─ Filtro RC paso bajo ─")
    print("  Introduce dos de los siguientes valores (deja en blanco el que quieres calcular).")
    print("  Unidades: R en Ω/kΩ/MΩ  |  C en F/µF/nF/pF  |  fc en Hz/kHz")

    def parse_val(prompt):
        while True:
            raw = input(f"  {prompt}: ").strip()
            if raw == "":
                return None
            raw = raw.replace(",", ".").replace(" ", "")
            try:
                multipliers = {"k":1e3,"K":1e3,"M":1e6,"m":1e-3,
                               "u":1e-6,"µ":1e-6,"n":1e-9,"p":1e-12}
                for suffix, mul in multipliers.items():
                    if raw.endswith(suffix):
                        return float(raw[:-1]) * mul
                return float(raw)
            except ValueError:
                print("  ⚠ Valor no válido, inténtalo de nuevo.")

    R  = parse_val("R  (ej: 10k, 4700, 0.001M)")
    C  = parse_val("C  (ej: 100n, 0.1µ, 1e-7)")
    fc = parse_val("fc (ej: 1k, 159.15, 10000)")
    series = menu_series()
    grade  = menu_grade()
    calc_rc_filter(R=R, C=C, fc=fc, series=series, grade=grade)


def menu_divider():
    print("\n  ─ Divisor de tensión ─")
    try:
        Vin  = float(input("  Vin  (V): ").replace(",","."))
        Vout = float(input("  Vout (V): ").replace(",","."))
        raw  = input("  Corriente carga máx. (A, Enter=sin restricción): ").strip()
        I_load = float(raw.replace(",",".")) if raw else None
    except ValueError:
        print("  ⚠ Valores no válidos.")
        return
    series = menu_series()
    grade  = menu_grade()
    calc_voltage_divider(Vin, Vout, I_load, series, grade)


def menu_ic():
    print("\n  ─ Búsqueda de ICs ─")
    print("  (Deja en blanco lo que no quieras filtrar)")
    query  = input("  Texto libre (ej: can bus, motor, spi): ").strip()
    fam    = input("  Familia     (ej: 74xx, opamp, mcu, reg, com, pwr, sensor): ").strip()
    func   = input("  Función     (ej: lógica, amplificador, memoria, comunicación): ").strip()
    pkg    = input("  Encapsulado (ej: DIP, SOIC, QFP, SOT-23): ").strip()
    print()
    print("  Grado:  COM=Comercial  IND=Industrial  AUT=Automotriz  MIL=Militar  (Enter=todos)")
    grade = input("  Grado: ").strip() or None
    search_ic(query=query, familia=fam or None, funcion=func or None,
              encapsulado=pkg or None, grade=grade)


def menu_grades():
    print("\n  ─ Información de grados de componentes ─")
    for k in GRADES:
        print_grade_info(k)


def main():
    print("\n╔══════════════════════════════════════════════════╗")
    print("║   SELECTOR DE COMPONENTES ELECTRÓNICOS  v1.1    ║")
    print("╚══════════════════════════════════════════════════╝")

    options = {
        "1": ("Filtro RC  →  valores normalizados",        menu_rc),
        "2": ("Divisor de tensión  →  R1/R2 normalizados", menu_divider),
        "3": ("Búsqueda de ICs   (catálogo integrado)",    menu_ic),
        "4": ("Grados: COM / IND / AUT / MIL",             menu_grades),
        "0": ("Salir", None),
    }

    while True:
        print("\n  ┌─ MENÚ ──────────────────────────────────────┐")
        for k, (desc, _) in options.items():
            print(f"  │  {k}. {desc:<43}│")
        print("  └─────────────────────────────────────────────┘")
        choice = input("\n  Elige opción: ").strip()

        if choice == "0":
            print("\n  ¡Hasta luego!\n")
            break
        elif choice in options and options[choice][1]:
            try:
                options[choice][1]()
            except KeyboardInterrupt:
                print("\n  (cancelado)")
        else:
            print("  ⚠  Opción no válida.")


if __name__ == "__main__":
    main()
