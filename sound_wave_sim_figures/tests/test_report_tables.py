"""The shared robustness table takes each row's worst term, not one column."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "report"))

import report_tables as T  # noqa: E402


def test_worst_is_the_maximum_of_the_row(tmp_path):
    path = tmp_path / "winners.csv"
    path.write_text(
        "key,SL_4bit,SL_mech,SL_drift,element_env\n"
        "triple_18.500_14.750_10.500_5.250,-0.94,-0.14,-0.68,0.21\n"
        "pair_16.000_5.250,0.39,0.75,0.30,1.41\n"
        "v135_05.25,,,,\n",
        encoding="utf-8",
    )
    table = T.robust_table(path)
    assert table[1][-1] == "+0.21 dB"
    assert table[2][-1] == "+1.41 dB"
    assert table[3][-1] == "not run"


def test_winners_table_uses_the_csv(tmp_path):
    path = tmp_path / "winners.csv"
    path.write_text(
        "key,boards,span_mm,SL_cmd,SL_diag,SRANGE_0dB,DI0\n"
        "triple_18.500_14.750_10.500_5.250,3,505.750,-0.461,-0.860,35,41.414\n"
        "pair_16.000_5.250,2,331.0,0.309,-0.179,34,39.651\n"
        "v135_05.25,2,301.094,-0.297,-0.609,26,36.593\n",
        encoding="utf-8",
    )
    table = T.winners_table(path)
    assert table[3][6] == "26°"
    assert table[1][4] == "−0.46"
