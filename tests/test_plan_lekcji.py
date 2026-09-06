"""Testy czystego konwertera planu lekcji (bez Home Assistanta)."""

from datetime import date
import importlib.util
import pathlib

from librus_apix.timetable import Period

# import bezpośrednio z pliku — custom_components/librus_apix/__init__.py ciągnie HA,
# a ten moduł celowo jest od HA niezależny
_p = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "librus_apix" / "plan_lekcji.py"
_spec = importlib.util.spec_from_file_location("plan_lekcji", _p)
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)


def _period(subject, teacher, d, nr, od, do, info=None):
    return Period(subject, teacher, d, od, do, "Monday", info or {}, nr, None, None)


def test_poniedzialek():
    assert pl.poniedzialek(date(2026, 9, 6)) == date(2026, 8, 31)   # niedziela -> poniedziałek
    assert pl.poniedzialek(date(2026, 8, 31)) == date(2026, 8, 31)  # poniedziałek -> ten sam


def test_rozbij_nauczyciela_sale():
    assert pl.rozbij_nauczyciela_sale("Pietrzyk Katarzyna s. 210") == ("Pietrzyk Katarzyna", "210")
    assert pl.rozbij_nauczyciela_sale("Płatek Przemysław s. WF") == ("Płatek Przemysław", "WF")
    assert pl.rozbij_nauczyciela_sale("Wata Anita") == ("Wata Anita", "")
    assert pl.rozbij_nauczyciela_sale("") == ("", "")


def test_konwertuj_pomija_puste_i_sortuje():
    dni = [[
        _period("", "", "2026-09-07", 1, "08:00", "08:45"),                       # okienko
        _period("Matematyka", "Bartoń Wiktoria s. 12", "2026-09-07", 5, "11:50", "12:35"),
        _period("Język polski", "Wata Anita s. 3", "2026-09-07", 2, "08:55", "09:40"),
    ]]
    plan = pl.konwertuj_tydzien(dni)
    assert list(plan) == ["2026-09-07"]
    assert [l["numer"] for l in plan["2026-09-07"]] == [2, 5]
    l = plan["2026-09-07"][1]
    assert l["przedmiot"] == "Matematyka" and l["nauczyciel"] == "Bartoń Wiktoria" and l["sala"] == "12"
    assert l["zmiana"] == "" and l["zastepstwo_nauczyciel"] == ""


def test_konwertuj_zmiany_i_zastepstwo():
    dni = [[
        _period("Historia", "Kot Daria s. 7", "2026-09-07", 4, "10:45", "11:30",
                info={"zastępstwo": {"teacher_swap": "Kot Daria", "subject_swap": "Historia", "classroom_swap": "7", "date_added": "2026-09-05"}}),
        _period("Język polski", "Wata Anita s. 3", "2026-09-07", 2, "08:55", "09:40", info={"odwołane": ""}),
    ], []]
    plan = pl.konwertuj_tydzien(dni)
    zm = pl.zmiany_w_planie(plan)
    assert [z["numer"] for z in zm] == [2, 4]
    assert zm[0]["zmiana"] == "odwołane" and zm[0]["data"] == "2026-09-07"
    assert zm[1]["zmiana"] == "zastępstwo" and zm[1]["zastepstwo_nauczyciel"] == "Kot Daria"


def test_konwertuj_pusty_tydzien():
    assert pl.konwertuj_tydzien([]) == {}
    assert pl.konwertuj_tydzien([[], [], [], [], [], [], []]) == {}
    assert pl.zmiany_w_planie({}) == []
