# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## How to Run

```bash
# GUI app (main entry point)
py app.py

# CLI app (legacy)
py main.py

# Test a calculator directly
py calculators.py
py series.py
```

No external dependencies — only Python 3.10+ stdlib + tkinter (included in standard Python install on Windows).

## Architecture

The project is a **Spanish-language electronic component selector** with two interfaces over the same logic layer:

```
app.py          ← tkinter GUI (4 tabs: Filtro RC, Divisor, Componentes, Grados)
main.py         ← CLI menu (legacy, still functional)
    │
    ├── calculators.py      ← calc_rc_filter(), calc_voltage_divider()
    ├── ic_database.py      ← IC_DB tuple list + search_ic()
    ├── components_db.py    ← RESISTOR_DB, CAPACITOR_DB + search_resistor/capacitor()
    ├── grades.py           ← GRADES dict, print_grade_info(), suggest_grade()
    └── series.py           ← E12/E24/E96 expanded arrays, nearest_normalized(), format_value()
```

`component_selector.py` is a legacy monolithic v1.1 — everything in one file. Do not extend it; the modular v2.0 structure above is the active codebase.

## Key Patterns

**All calculator/search functions print their output and also return data.** The GUI captures stdout via `contextlib.redirect_stdout` into `io.StringIO` and displays it in a `ScrolledText` widget. Never use `sys.stdout.write` — always `print()`.

**SI unit parsing** is duplicated in two places: `app.py::parse_si()` (for GUI inputs) and `components_db.py::_parse_val()` (for value-aware search queries). Both handle suffixes: `k/K=1e3`, `M=1e6`, `m=1e-3`, `u/µ=1e-6`, `n=1e-9`, `p=1e-12`. Format `4k7` (→ 4700) is supported in `_parse_val` only.

**Emoji in output** render broken in Consolas (Windows GDI). `app.py::_show()` applies `EMOJI_FIX` dict to replace `🟢🔵🟡🔴⚠◀` with ASCII equivalents before displaying. Grade dropdowns in the GUI use plain text `"IND  —  Industrial"` — `_grade_key()` extracts the code via `split()[0]`.

**`nearest_normalized(value, series, n)`** returns the `n` closest E-series values by relative error (`|v - target| / target`). Used in `calc_rc_filter` for R/C candidates and in `search_resistor/capacitor` when the query parses as a numeric value.

## Data Schemas

**RESISTOR_DB** — tuple of 12 fields:
`(serie, marca, tipo, montaje, encapsulados, potencia, tolerancias, tcr, rango, grados, descripcion, ejemplo_pn)`

**CAPACITOR_DB** — tuple of 11 fields:
`(serie, marca, tipo, montaje, encapsulados, capacidad, voltajes, dielectrico, grados, descripcion, ejemplo_pn)`

**IC_DB** — tuple of 7 fields:
`(familia, parte, funcion, encapsulado, voltaje, grados_ic, descripcion)`

**GRADES** — dict keyed by `"COM"/"IND"/"AUT"/"MIL"` with subkeys: `name, temp, tolerancia_tipica, descripcion, normas, color`.

## Voltage Divider Constraint

`R_total_max = Vin / (10 × I_load)` — divider current must be ≥ 10× load current. The resistor search range is `10Ω – 1MΩ` (not 100Ω). Both were bugs in earlier versions; the current code is correct.

## Grades

| Code | Temp range       | Typical use          |
|------|------------------|----------------------|
| COM  | 0 to +70 °C      | Prototypes, consumer |
| IND  | -40 to +85 °C    | Default for designs  |
| AUT  | -40 to +125 °C   | Automotive (AEC-Q)   |
| MIL  | -55 to +175 °C   | Defense/aerospace    |
