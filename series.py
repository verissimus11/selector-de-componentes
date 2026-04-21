#!/usr/bin/env python3
"""
series.py
Módulo independiente: series normalizadas E12/E24/E96, formato SI y utilidades.
"""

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

SI_PREFIXES = [(1e6,"M"),(1e3,"k"),(1e0,""),(1e-3,"m"),(1e-6,"µ"),(1e-9,"n"),(1e-12,"p")]


def nearest_normalized(value, series="E24", n=3):
    """Devuelve los n valores normalizados más cercanos al valor dado."""
    vals = SERIES[series]
    return sorted(vals, key=lambda v: abs(v - value) / value)[:n]


def format_value(v, unit="Ω"):
    """Formatea un valor numérico con prefijo SI."""
    for factor, prefix in SI_PREFIXES:
        if v >= factor * 0.9999:
            num = v / factor
            if num == int(num):
                return f"{int(num)}{prefix}{unit}"
            return f"{num:.2g}{prefix}{unit}"
    return f"{v:.3g} {unit}"


def error_pct(real, target):
    """Error porcentual (real vs objetivo)."""
    return (real - target) / target * 100


if __name__ == "__main__":
    print("Series disponibles:", list(SERIES.keys()))
    print("Valores E24 cerca de 10kΩ:", [format_value(v) for v in nearest_normalized(10e3, "E24", 5)])
    print("Valores E96 cerca de 100nF:", [format_value(v, "F") for v in nearest_normalized(100e-9, "E96", 5)])
