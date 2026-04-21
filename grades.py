#!/usr/bin/env python3
"""
grades.py
Definición y utilidades de grados de componentes electrónicos.
COM, IND, AUT (AEC-Q), MIL (MIL-SPEC)
"""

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
        "normas": [
            "AEC-Q100 (ICs activos)",
            "AEC-Q101 (discr. activos)",
            "AEC-Q200 (pasivos)",
            "IATF 16949",
        ],
        "color": "🟡",
    },
    "MIL": {
        "name": "Militar (MIL-SPEC)",
        "temp": "-55 °C a +125/175 °C",
        "tolerancia_tipica": "±0.1% – ±1%",
        "descripcion": "Defensa, aeroespacial. Alta fiabilidad, lotes controlados.",
        "normas": [
            "MIL-PRF-55182 (resistencias)",
            "MIL-PRF-123 (condensadores)",
            "MIL-PRF-38534 (híbridos)",
            "MIL-STD-750 (semiconductores)",
        ],
        "color": "🔴",
    },
}

GRADE_ALIASES = {
    "COM": "COM", "COMERCIAL": "COM",
    "IND": "IND", "INDUSTRIAL": "IND",
    "AUT": "AUT", "AUTO": "AUT", "AUTOMOCION": "AUT", "AUTOMOTRIZ": "AUT",
    "MIL": "MIL", "MILITAR": "MIL",
}


def resolve_grade(raw: str) -> str | None:
    """Convierte un alias de grado al código canónico (COM/IND/AUT/MIL), o None."""
    key = raw.upper().replace(" ", "").replace("Ó", "O").replace("Á", "A")
    return GRADE_ALIASES.get(key)


def print_grade_info(grade_key: str):
    """Imprime la ficha completa de un grado."""
    g = GRADES.get(grade_key.upper())
    if not g:
        print(f"  Grado desconocido. Opciones: {', '.join(GRADES)}")
        return
    print(f"\n  {g['color']}  {g['name']}")
    print(f"  Temperatura:  {g['temp']}")
    print(f"  Tolerancia:   {g['tolerancia_tipica']}")
    print(f"  Aplicación:   {g['descripcion']}")
    print(f"  Normas:       {', '.join(g['normas'])}")


def suggest_grade(context: str) -> str:
    """
    Sugiere un grado a partir de palabras clave en el contexto.
    Devuelve el código canónico.
    """
    c = context.lower()
    if any(w in c for w in ["coche", "auto", "vehiculo", "aec", "automotriz"]):
        return "AUT"
    if any(w in c for w in ["militar", "defensa", "mil-spec", "aeroespacial"]):
        return "MIL"
    if any(w in c for w in ["industria", "industrial", "planta", "medida", "telecom"]):
        return "IND"
    return "COM"


if __name__ == "__main__":
    for key in GRADES:
        print_grade_info(key)
    print("\n\n  suggest_grade('para un coche eléctrico') →", suggest_grade("para un coche eléctrico"))
    print("  suggest_grade('prototipo casero')        →", suggest_grade("prototipo casero"))
