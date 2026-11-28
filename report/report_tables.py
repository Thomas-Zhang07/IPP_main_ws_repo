"""Shared report tables generated from the simulation metrics.

The Feishu builders used to keep two hard-coded copies of the robustness
table; one copy reported the mechanical result as the row's "Worst" even
when another sampled metric was larger.  Build the table from ``winners.csv``
instead so the sign and the maximum cannot drift.
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINNERS = ROOT / "sound_wave_sim_figures" / "data" / "search2" / "winners.csv"

ROBUST_ROWS = (
    ("3-board triple", "triple_18.500_14.750_10.500_5.250"),
    ("2-board pair", "pair_16.000_5.250"),
    ("V 135°", "v135_05.25"),
)

WINNER_ROWS = (
    ("1", "triple_18.500_14.750_10.500_5.250",
     "triple 18.50 / 14.75 / 10.50 / 5.25"),
    ("2", "pair_16.000_5.250", "pair 16.00 / 5.25"),
    ("3", "v135_05.25", "V 135° / y 5.25 mm"),
)


def _db(value: str) -> str:
    if value in ("", None):
        return "not run"
    number = float(value)
    sign = "+" if number >= 0 else "−"
    return f"{sign}{abs(number):.2f}"


def _signed(value: str, digits: int = 2) -> str:
    number = float(value)
    sign = "+" if number >= 0 else "−"
    return f"{sign}{abs(number):.{digits}f}"


def winners_table(path: Path = WINNERS) -> list[list[str]]:
    """Return the leader table from ``winners.csv`` (no hard-coded numbers)."""
    with open(path, newline="", encoding="utf-8") as fh:
        rows = {row["key"]: row for row in csv.DictReader(fh)}
    table = [[
        "Rank", "Layout", "Boards", "Span", "SL_cmd", "SL_diag",
        "SRANGE₀", "DI0",
    ]]
    for rank, key, label in WINNER_ROWS:
        row = rows[key]
        table.append([
            rank,
            label,
            str(int(float(row["boards"]))),
            f"{float(row['span_mm']):.0f} mm",
            _signed(row["SL_cmd"]),
            _signed(row["SL_diag"]),
            f"{float(row['SRANGE_0dB']):.0f}°",
            f"{float(row['DI0']):.1f} dB",
        ])
    return table


def robust_table(path: Path = WINNERS) -> list[list[str]]:
    """Return the robustness table with each row's Worst = max of its terms."""
    with open(path, newline="", encoding="utf-8") as fh:
        rows = {row["key"]: row for row in csv.DictReader(fh)}
    table = [[
        "Candidate", "4-bit phase", "Mechanical", "k drift", "Element", "Worst",
    ]]
    for label, key in ROBUST_ROWS:
        row = rows[key]
        values = [
            row.get("SL_4bit", ""),
            row.get("SL_mech", ""),
            row.get("SL_drift", ""),
            row.get("element_env", ""),
        ]
        numbers = [float(value) for value in values if value not in ("", None)]
        worst = max(numbers) if numbers else None
        element = _db(values[3]) + (" dB" if values[3] else "")
        worst_cell = "not run" if worst is None else _db(f"{worst:.3f}") + " dB"
        table.append([
            label, _db(values[0]), _db(values[1]), _db(values[2]),
            element, worst_cell,
        ])
    return table
