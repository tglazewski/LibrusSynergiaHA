"""Testy wyznaczania semestru (bez HA)."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest

_sciezka = Path(__file__).parent.parent / "custom_components" / "librus_apix" / "semestr.py"
_spec = importlib.util.spec_from_file_location("semestr", _sciezka)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


@pytest.mark.parametrize(
    ("dzien", "semestr"),
    [
        (date(2026, 9, 1), 1),
        (date(2026, 12, 31), 1),
        (date(2027, 1, 1), 1),
        (date(2027, 1, 31), 1),
        (date(2027, 2, 1), 2),
        (date(2027, 6, 30), 2),
        (date(2027, 8, 31), 2),
    ],
)
def test_biezacy_semestr(dzien, semestr):
    assert _mod.biezacy_semestr(dzien) == semestr
