"""Konwersja planu lekcji z librus-apix na strukturę przyjazną Home Assistantowi.

Moduł celowo nie importuje niczego z Home Assistanta — dzięki temu da się go
testować zwykłym pytestem, bez uruchamiania HA.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, Dict, List

DNI_PL = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]

# Librus zapisuje salę jako „s. 210", „s. 12a", „s. WF" itp.
_SALA_RE = re.compile(r"\bs\.\s*([A-Za-z0-9./-]+)")


def poniedzialek(d: date) -> date:
    """Data poniedziałku tygodnia, w którym leży `d`."""
    return d - timedelta(days=d.weekday())


def rozbij_nauczyciela_sale(tekst: str) -> tuple[str, str]:
    """„Kowalska Anna s. 210" -> („Kowalska Anna", „210"); bez sali -> (tekst, „")."""
    tekst = (tekst or "").replace("\xa0", " ").strip()
    m = _SALA_RE.search(tekst)
    if not m:
        return tekst, ""
    return tekst[: m.start()].strip(" -,"), m.group(1)


def konwertuj_tydzien(dni: List[List[Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """List[List[Period]] z librus-apix -> {'YYYY-MM-DD': [lekcja, ...]}.

    Puste okienka (Period bez przedmiotu) są pomijane, lekcje posortowane po numerze.
    Pole `zmiana` to tekst dymka z Librusa (np. „odwołane", „zastępstwo"); pusty
    string oznacza zwykłą lekcję. Szczegóły zastępstwa trafiają do osobnych pól.
    """
    plan: Dict[str, List[Dict[str, Any]]] = {}
    for dzien in dni or []:
        for p in dzien or []:
            przedmiot = (getattr(p, "subject", "") or "").strip()
            if not przedmiot:
                continue
            zmiana, szczegoly = "", {}
            for klucz, wartosc in (getattr(p, "info", {}) or {}).items():
                zmiana = (klucz or "").strip()
                if isinstance(wartosc, dict):
                    szczegoly = wartosc
            nauczyciel, sala = rozbij_nauczyciela_sale(getattr(p, "teacher_and_classroom", ""))
            plan.setdefault(p.date, []).append(
                {
                    "numer": int(p.number),
                    "od": p.date_from,
                    "do": p.date_to,
                    "przedmiot": przedmiot,
                    "nauczyciel": nauczyciel,
                    "sala": sala,
                    "zmiana": zmiana,
                    "zastepstwo_nauczyciel": szczegoly.get("teacher_swap", ""),
                    "zastepstwo_przedmiot": szczegoly.get("subject_swap", ""),
                    "zastepstwo_sala": szczegoly.get("classroom_swap", ""),
                }
            )
    for lekcje in plan.values():
        lekcje.sort(key=lambda l: l["numer"])
    return plan


def zmiany_w_planie(plan: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Lista lekcji z niepustą `zmiana` (odwołane, zastępstwa), z dodaną datą."""
    wynik = []
    for d in sorted(plan):
        for l in plan[d]:
            if l.get("zmiana"):
                wynik.append({"data": d, **l})
    return wynik
