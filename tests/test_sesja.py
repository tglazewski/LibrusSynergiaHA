"""Testy odnawiania sesji i zachowania danych (wymagaja pytest-homeassistant-custom-component)."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.config_entries import ConfigEntryState
from librus_apix.exceptions import AuthorizationError, TokenError
from librus_apix.student_information import StudentInformation
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.librus_apix import LibrusApiClient
from custom_components.librus_apix.const import DOMAIN
from custom_components.librus_apix.sensor import LibrusDataUpdateCoordinator

UCZEN = StudentInformation("Jan Test", "5a", 7, "Anna Test", "SP 1", 13)
POBIERZ = "librus_apix.student_information.get_student_information"
NOWY = "custom_components.librus_apix.new_client"


@pytest.fixture(autouse=True)
def _wlacz_integracje(enable_custom_integrations):
    yield


async def test_wygasla_sesja_loguje_ponownie(hass):
    klient = LibrusApiClient("u", "p")
    with patch(NOWY) as nowy, patch(POBIERZ, side_effect=[TokenError("expired"), UCZEN]):
        assert await klient.async_get_student_information() == UCZEN
    assert nowy.call_count == 2


async def test_dwa_bledy_sesji_zwracaja_none(hass):
    klient = LibrusApiClient("u", "p")
    with patch(NOWY), patch(POBIERZ, side_effect=TokenError("expired")) as pobierz:
        assert await klient.async_get_student_information() is None
    assert pobierz.call_count == 2


def _klient(**zmiany):
    dane = {
        "student_information": UCZEN,
        "grades": [{"subject": "Matematyka", "grade": "5", "date": "2026-12-01",
                    "category": "Test", "teacher": "X", "semester": 1}],
        "messages": [{"author": "A", "title": "T", "date": "2026-12-01", "href": "h1"}],
        "homework": [],
        "schedule": [{"data": "2026-12-30", "tytul": "T", "przedmiot": "P", "godzina": "8"}],
        "timetable": {},
        **zmiany,
    }
    k = MagicMock()
    for nazwa, wynik in dane.items():
        setattr(k, f"async_get_{nazwa}", AsyncMock(return_value=wynik))
    return k


async def test_blad_pobierania_zachowuje_poprzednie_dane(hass):
    koordynator = LibrusDataUpdateCoordinator(hass, _klient())
    await koordynator.async_refresh()
    assert koordynator.last_update_success
    koordynator.client = _klient(student_information=None, messages=None, homework=None, schedule=None)
    await koordynator.async_refresh()
    assert koordynator.data["student_info"] == UCZEN
    assert [m["href"] for m in koordynator.data["wiadomosci"]] == ["h1"]
    assert len(koordynator.data["terminarz"]) == 1
    # Pusta lista to prawdziwa odpowiedz, a nie blad
    koordynator.client = _klient(messages=[], schedule=[])
    await koordynator.async_refresh()
    assert koordynator.data["wiadomosci"] == []
    assert koordynator.data["terminarz"] == []


@pytest.mark.parametrize(
    ("blad", "stan"),
    [
        (ConnectionError("timeout"), ConfigEntryState.SETUP_RETRY),
        (AuthorizationError("zle haslo"), ConfigEntryState.SETUP_ERROR),
    ],
)
async def test_start_bez_librusa(hass, blad, stan):
    wpis = MockConfigEntry(domain=DOMAIN, data={"username": "u", "password": "p"})
    wpis.add_to_hass(hass)
    with patch(NOWY) as nowy:
        nowy.return_value.get_token.side_effect = blad
        await hass.config_entries.async_setup(wpis.entry_id)
        await hass.async_block_till_done()
    assert wpis.state is stan
