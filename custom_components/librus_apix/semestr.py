"""Biezacy semestr roku szkolnego (bez importow HA - latwe do testowania)."""

from datetime import date
from typing import Optional


def biezacy_semestr(dzis: Optional[date] = None) -> int:
    """Zwroc numer biezacego semestru (1 lub 2) wg polskiego roku szkolnego.

    Semestr 1: wrzesien (9) - styczen (1)
    Semestr 2: luty (2) - czerwiec (6)
    Lipiec-sierpien to wakacje - zwracamy 2 (ostatni semestr roku).
    """
    m = (dzis or date.today()).month
    return 1 if m >= 9 or m == 1 else 2
