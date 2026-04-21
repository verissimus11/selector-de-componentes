#!/usr/bin/env python3
"""
ic_database.py
Catálogo de circuitos integrados y función de búsqueda.
"""

from grades import GRADES, GRADE_ALIASES

# GBW (Gain-Bandwidth Product) en Hz para op-amps conocidos.
# None = no aplica (comparadores, amps de instrumentación digitales, etc.)
OPAMP_GBW: dict[str, float | None] = {
    "LM358":   1.0e6,
    "LM324":   1.0e6,
    "LM741":   1.0e6,
    "TL071":   3.0e6,
    "TL074":   3.0e6,
    "MCP6002": 1.0e6,
    "OPA2134": 8.0e6,
    "NE5532":  10.0e6,
    "AD8221":  0.825e6,
    "INA128":  1.3e6,
    "INA219":  None,    # monitor digital, no aplica
    "LM393":   1.3e6,
    "LM311":   1.3e6,
}

# Esquema: (familia, parte, función, encapsulado, voltaje, grados, descripción)
IC_DB = [
    # ── Lógica 74xx ──────────────────────────────────────────────────────────
    ("74xx",  "74HC00",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "NAND ×4"),
    ("74xx",  "74HC02",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "NOR ×4"),
    ("74xx",  "74HC04",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Inversor ×6"),
    ("74xx",  "74HC08",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "AND ×4"),
    ("74xx",  "74HC32",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "OR ×4"),
    ("74xx",  "74HC74",      "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Flip-Flop D ×2"),
    ("74xx",  "74HC595",     "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Registro despl. 8b SPI→paralelo"),
    ("74xx",  "74HC165",     "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Registro despl. paralelo→SPI 8b"),
    ("74xx",  "74HC138",     "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Decodificador 3→8"),
    ("74xx",  "74HC245",     "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Bus transceiver octal"),
    ("74xx",  "74HC4051",    "lógica",        "DIP/SOIC",      "2–6V",     "COM/IND",     "Multiplexor analógico 8:1"),
    # ── Op-Amps ───────────────────────────────────────────────────────────────
    ("opamp", "LM358",       "amplificador",  "DIP/SOIC",      "3–32V",    "COM/IND",     "Op-Amp ×2, single supply"),
    ("opamp", "LM324",       "amplificador",  "DIP/SOIC",      "3–32V",    "COM/IND",     "Op-Amp ×4, single supply"),
    ("opamp", "LM741",       "amplificador",  "DIP",           "±22V",     "COM/IND",     "Op-Amp clásico"),
    ("opamp", "TL071",       "amplificador",  "DIP/SOIC",      "±18V",     "COM/IND",     "Op-Amp JFET bajo ruido"),
    ("opamp", "TL074",       "amplificador",  "DIP/SOIC",      "±18V",     "COM/IND",     "Op-Amp JFET ×4 bajo ruido"),
    ("opamp", "MCP6002",     "amplificador",  "SOT-23/SOIC",   "1.8–6V",   "COM/IND",     "Op-Amp ×2 rail-to-rail"),
    ("opamp", "OPA2134",     "amplificador",  "DIP/SOIC",      "±18V",     "COM/IND",     "Op-Amp audio alta fidelidad"),
    ("opamp", "NE5532",      "amplificador",  "DIP/SOIC",      "±22V",     "COM/IND",     "Op-Amp audio doble bajo ruido"),
    ("opamp", "AD8221",      "amplificador",  "SOIC/MSOP",     "±18V",     "IND",         "Amp. instrumentación precisión"),
    ("opamp", "INA128",      "amplificador",  "DIP/SOIC",      "±18V",     "COM/IND",     "Amp. instrumentación bajo ruido"),
    ("opamp", "INA219",      "amplificador",  "SOIC/MSOP",     "3–5.5V",   "COM/IND",     "Monitor corriente+tensión I2C"),
    ("opamp", "LM393",       "amplificador",  "DIP/SOIC",      "2–36V",    "COM/IND",     "Comparador de tensión ×2"),
    ("opamp", "LM311",       "amplificador",  "DIP/SOIC",      "5–15V",    "COM/IND",     "Comparador de tensión precisión"),
    # ── Reguladores ──────────────────────────────────────────────────────────
    ("reg",   "LM7805",      "regulador",     "TO-220",        "7–35V",    "COM/IND",     "Regulador lineal 5V 1A"),
    ("reg",   "LM7812",      "regulador",     "TO-220",        "14.5–35V", "COM/IND",     "Regulador lineal 12V 1A"),
    ("reg",   "LM7905",      "regulador",     "TO-220",        "-7–-35V",  "COM/IND",     "Regulador lineal -5V 1A"),
    ("reg",   "LM317",       "regulador",     "TO-220",        "Ajust.",   "COM/IND",     "Regulador ajustable 1.25–37V"),
    ("reg",   "LM337",       "regulador",     "TO-220",        "Ajust.",   "COM/IND",     "Regulador ajustable negativo -37V"),
    ("reg",   "LM1117-3.3",  "regulador",     "SOT-223",       "4.75–15V", "COM/IND",     "LDO 3.3V 800mA"),
    ("reg",   "LM1117-5.0",  "regulador",     "SOT-223",       "6.5–15V",  "COM/IND",     "LDO 5V 800mA"),
    ("reg",   "TPS7A4700",   "regulador",     "HTSSOP",        "3–36V",    "IND",         "LDO ultra bajo ruido"),
    ("reg",   "TLE4269",     "regulador",     "TO-92/SOIC",    "5–40V",    "AUT",         "LDO 5V automotriz AEC-Q100"),
    ("reg",   "LM2596",      "regulador",     "TO-263",        "4.5–40V",  "COM/IND",     "Buck switching 3A ajustable"),
    ("reg",   "LM2577",      "regulador",     "TO-220",        "3.5–40V",  "COM/IND",     "Boost switching ajustable"),
    ("reg",   "XL6009",      "regulador",     "SOP-8",         "3–32V",    "COM/IND",     "Boost/buck-boost 4A"),
    ("reg",   "UC3843",      "regulador",     "DIP/SOIC",      "Ajust.",   "COM/IND",     "Controlador PWM flyback/boost"),
    # ── Microcontroladores ───────────────────────────────────────────────────
    ("mcu",   "ATmega328P",  "microcontrol.", "DIP/TQFP",      "1.8–5.5V", "COM/IND",     "8b AVR 32k, Arduino UNO"),
    ("mcu",   "ATmega2560",  "microcontrol.", "TQFP",          "1.8–5.5V", "COM/IND",     "8b AVR 256k, Arduino MEGA"),
    ("mcu",   "ATtiny85",    "microcontrol.", "DIP/SOIC",      "1.8–5.5V", "COM/IND",     "8b AVR 8k tiny"),
    ("mcu",   "STM32F103",   "microcontrol.", "LQFP",          "2–3.6V",   "IND",         "ARM Cortex-M3 72MHz"),
    ("mcu",   "STM32F407",   "microcontrol.", "LQFP",          "1.8–3.6V", "IND",         "ARM Cortex-M4 168MHz FPU"),
    ("mcu",   "STM32G0B1",   "microcontrol.", "QFP/QFN",       "1.7–3.6V", "IND",         "Cortex-M0+ CAN-FD"),
    ("mcu",   "PIC16F877A",  "microcontrol.", "DIP/TQFP",      "2–5.5V",   "COM/IND",     "8b PIC Microchip 14k"),
    ("mcu",   "PIC18F4550",  "microcontrol.", "DIP/TQFP",      "2–5.5V",   "COM/IND",     "8b PIC USB 2.0"),
    ("mcu",   "TMS320F2809", "microcontrol.", "LQFP",          "3.3V",     "IND",         "DSP control motores TI"),
    ("mcu",   "ESP32-S3",    "microcontrol.", "QFN",           "3–3.6V",   "COM/IND",     "Xtensa LX7 dual-core WiFi+BT5"),
    ("mcu",   "RP2040",      "microcontrol.", "QFN",           "1.8–3.3V", "COM/IND",     "ARM Cortex-M0+ dual-core 133MHz"),
    ("mcu",   "SAMD21G18",   "microcontrol.", "QFP/QFN",       "1.62–3.6V","COM/IND",     "ARM Cortex-M0+ 48MHz USB, Arduino Zero"),
    # ── Memoria ──────────────────────────────────────────────────────────────
    ("mem",   "24LC256",     "memoria",       "DIP/SOIC",      "2.5–5.5V", "COM/IND",     "EEPROM I2C 256 kbit"),
    ("mem",   "24LC512",     "memoria",       "DIP/SOIC",      "2.5–5.5V", "COM/IND",     "EEPROM I2C 512 kbit"),
    ("mem",   "W25Q64",      "memoria",       "SOIC",          "2.7–3.6V", "COM/IND",     "Flash SPI 64Mbit"),
    ("mem",   "W25Q128",     "memoria",       "SOIC",          "2.7–3.6V", "COM/IND",     "Flash SPI 128Mbit"),
    ("mem",   "AT24CM02",    "memoria",       "SOIC",          "1.7–5.5V", "COM/IND/AUT", "EEPROM I2C 2Mbit AEC-Q100"),
    ("mem",   "IS42S16400",  "memoria",       "TSOP",          "3.3V",     "COM/IND",     "SDRAM 64Mbit 16b"),
    # ── Comunicaciones ───────────────────────────────────────────────────────
    ("com",   "MAX232",      "comunicación",  "DIP/SOIC",      "5V",       "COM/IND",     "RS-232 ↔ TTL ×2"),
    ("com",   "MAX3232",     "comunicación",  "SOIC/TSSOP",    "3–5.5V",   "COM/IND",     "RS-232 ↔ TTL 3.3V ×2"),
    ("com",   "SN65HVD230",  "comunicación",  "SOIC/DFN",      "3.3V",     "IND/AUT",     "CAN bus transceiver 1Mbps"),
    ("com",   "MAX485",      "comunicación",  "DIP/SOIC",      "5V",       "COM/IND",     "RS-485/422 half-duplex"),
    ("com",   "TJA1043",     "comunicación",  "SO14",          "5V",       "AUT",         "CAN FD transceiver AEC-Q100"),
    ("com",   "MCP2515",     "comunicación",  "DIP/SOIC",      "2.7–5.5V", "COM/IND",     "Controlador CAN SPI 1Mbps"),
    ("com",   "CH340G",      "comunicación",  "SOIC",          "3.3–5V",   "COM/IND",     "USB-UART bridge"),
    ("com",   "FT232RL",     "comunicación",  "SSOP",          "3.3–5V",   "COM/IND",     "USB-UART bridge FTDI"),
    ("com",   "CP2102",      "comunicación",  "QFN-28",        "3–3.6V",   "COM/IND",     "USB-UART bridge Silicon Labs"),
    ("com",   "NRF24L01",    "comunicación",  "QFN-20",        "1.9–3.6V", "COM/IND",     "Transceiver RF 2.4GHz SPI"),
    ("com",   "HC-05",       "comunicación",  "módulo",        "3.3V",     "COM",         "Módulo Bluetooth SPP"),
    # ── Drivers de potencia ───────────────────────────────────────────────────
    ("pwr",   "IR2104",      "driver",        "DIP/SOIC",      "10–20V",   "COM/IND",     "Gate driver half-bridge"),
    ("pwr",   "L298N",       "driver",        "Multiwatt",     "5–46V",    "COM/IND",     "Driver doble H-bridge 2A"),
    ("pwr",   "DRV8825",     "driver",        "HTSSOP",        "8.2–45V",  "COM/IND",     "Driver stepper motor 2.5A"),
    ("pwr",   "A4988",       "driver",        "QFN",           "8–35V",    "COM/IND",     "Driver stepper motor 2A"),
    ("pwr",   "TB6612FNG",   "driver",        "SSOP",          "2.5–13.5V","COM/IND",     "Driver dual H-bridge 1.2A"),
    ("pwr",   "LTC3780",     "driver",        "SSOP",          "4–30V",    "IND",         "Buck-boost 4 fases controlador"),
    ("pwr",   "ULN2003",     "driver",        "DIP/SOIC",      "50V",      "COM/IND",     "Darlington array ×7 500mA"),
    ("pwr",   "ULN2803",     "driver",        "DIP/SOIC",      "50V",      "COM/IND",     "Darlington array ×8 500mA"),
    # ── Sensores ──────────────────────────────────────────────────────────────
    ("sensor","LM35",        "sensor",        "TO-92",         "4–20V",    "COM/IND",     "Temperatura 10mV/°C"),
    ("sensor","DS18B20",     "sensor",        "TO-92",         "3–5.5V",   "COM/IND",     "Temperatura 1-Wire ±0.5°C"),
    ("sensor","TMP175",      "sensor",        "SOIC/MSOP",     "2.7–5.5V", "COM/IND/AUT", "Temperatura I2C AEC-Q100"),
    ("sensor","ADXL345",     "sensor",        "QFN-16",        "2–3.6V",   "COM/IND",     "Acelerómetro 3 ejes I2C/SPI"),
    ("sensor","MPU6050",     "sensor",        "QFN-24",        "2.4–3.5V", "COM/IND",     "IMU 6DOF giroscopio+accel. I2C"),
    ("sensor","BMP280",      "sensor",        "LGA-8",         "1.7–3.6V", "COM/IND",     "Presión barométrica + temp. I2C/SPI"),
    ("sensor","DHT22",       "sensor",        "módulo",        "3.3–5.5V", "COM/IND",     "Temperatura + humedad 1-wire"),
    ("sensor","HC-SR04",     "sensor",        "módulo",        "5V",       "COM",         "Ultrasonidos distancia"),
    ("sensor","GP2Y0A21",    "sensor",        "módulo",        "4.5–5.5V", "COM/IND",     "Sensor IR distancia 10–80 cm"),
    ("sensor","ACS712",      "sensor",        "SOIC",          "5V",       "COM/IND",     "Sensor corriente efecto Hall ±5/20/30A"),
]

GRADE_ICONS = {"COM": "[COM]", "IND": "[IND]", "AUT": "[AUT]", "MIL": "[MIL]"}


def search_ic(
    query: str = "",
    familia: str = None,
    funcion: str = None,
    encapsulado: str = None,
    grade: str = None,
    top: int = 30,
    Av: float = None,
    f_sig: float = None,
) -> list[tuple]:
    """
    Busca ICs en IC_DB con filtros combinables.
    Si se proporcionan Av y f_sig, calcula GBW_req = Av × f_sig × 10
    y marca/filtra op-amps según su GBW en OPAMP_GBW.
    Devuelve lista de filas que cumplen todos los criterios activos.
    """
    print("\n" + "═"*72)
    print("  BÚSQUEDA DE INTEGRADOS")
    print("═"*72)

    grade_key = None
    if grade:
        grade_key = GRADE_ALIASES.get(
            grade.upper().replace(" ", "").replace("Ó", "O").replace("Á", "A")
        )

    # Validación GBW
    gbw_req = None
    if Av is not None and f_sig is not None:
        gbw_req = Av * f_sig * 10
        _fmt_gbw = _fmt_freq(gbw_req)
        print(f"\n  Validacion GBW: Av={Av} x f_sig={_fmt_freq(f_sig)} x10 → GBW_req = {_fmt_gbw}")
        print(f"  Solo se muestran op-amps con GBW >= {_fmt_gbw}  (señalados con [OK] o [LENTO])")

    results = []
    for row in IC_DB:
        fam, parte, func, pkg, volt, grado_ic, desc = row
        haystack = f"{fam} {parte} {func} {pkg} {desc}".lower()

        if query and query.lower() not in haystack:
            continue
        if familia and familia.lower() not in fam.lower():
            continue
        if funcion and funcion.lower() not in func.lower():
            continue
        if encapsulado and encapsulado.lower() not in pkg.lower():
            continue
        if grade_key and grade_key not in grado_ic:
            continue

        # Filtrar/marcar por GBW si se proporcionaron Av y f_sig
        if gbw_req is not None and fam == "opamp":
            gbw = OPAMP_GBW.get(parte)
            if gbw is None:
                continue          # sin datos GBW — omitir en búsqueda con GBW
            if gbw < gbw_req:
                continue          # demasiado lento — excluir

        results.append(row)

    results = results[:top]

    if not results:
        active = {k: v for k, v in
                  [("query", query), ("familia", familia), ("funcion", funcion),
                   ("encapsulado", encapsulado), ("grade", grade),
                   ("Av", Av), ("f_sig", f_sig)] if v}
        print(f"\n  Sin resultados con los filtros actuales.")
        if active:
            print(f"  Filtros: {active}")
        return []

    print(f"\n  {len(results)} resultado(s):\n")
    hdr_gbw = "  GBW" if gbw_req else ""
    print(f"  {'Parte':<14} {'Fam.':<8} {'Función':<14} {'Encaps.':<14} "
          f"{'Tensión':<12} {'Grado':<16} {'GBW':<10} Descripción")
    print(f"  {'-'*108}")
    for fam, parte, func, pkg, volt, grado_ic, desc in results:
        icons = "".join(GRADE_ICONS.get(g, "") for g in ["COM","IND","AUT","MIL"] if g in grado_ic)
        gbw_str = ""
        if fam == "opamp":
            gbw_val = OPAMP_GBW.get(parte)
            if gbw_val is not None:
                gbw_str = _fmt_freq(gbw_val)
                if gbw_req is not None:
                    gbw_str += " [OK]" if gbw_val >= gbw_req else " [LENTO]"
            else:
                gbw_str = "N/A"
        print(f"  {parte:<14} {fam:<8} {func:<14} {pkg:<14} {volt:<12} "
              f"{icons} {grado_ic:<12} {gbw_str:<12} {desc}")
    print()
    return results


def _fmt_freq(hz: float) -> str:
    """Formatea Hz a kHz/MHz con 2 decimales."""
    if hz >= 1e6:
        return f"{hz/1e6:.2f}MHz"
    if hz >= 1e3:
        return f"{hz/1e3:.1f}kHz"
    return f"{hz:.0f}Hz"


if __name__ == "__main__":
    search_ic(query="can bus", grade="AUT")
    search_ic(familia="opamp", encapsulado="DIP")
    search_ic(query="stepper")
