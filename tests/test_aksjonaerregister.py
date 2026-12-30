"""
Tester for aksjonærregister-XML-generering i wenche/aksjonaerregister.py.

Bruker SKDs RF-1086 / RF-1086-U format med grp-/datadef-elementnavn.
"""

import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, patch

import httpx
import pytest

from wenche import konfig
from wenche.aksjonaerregister import (
    generer_hovedskjema_xml,
    generer_underskjema_xml,
    valider,
    valider_mot_brg,
)
from wenche.models import Aksjonaer, Aksjonaerregisteroppgave, Selskap


@pytest.fixture
def eksempel_selskap():
    return Selskap(
        navn="Test Holding AS",
        org_nummer="123456789",
        daglig_leder="Ola Nordmann",
        styreleder="Ola Nordmann",
        forretningsadresse="Testveien 1, 0001 Oslo",
        stiftelsesaar=2020,
        aksjekapital=30000,
        kontakt_epost="ola@test.no",
    )


@pytest.fixture
def eksempel_aksjonaer():
    return Aksjonaer(
        navn="Ola Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=300,
    )


@pytest.fixture
def eksempel_oppgave(eksempel_selskap, eksempel_aksjonaer):
    return Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )


@pytest.fixture
def oppgave_stiftelsesaar(eksempel_selskap, eksempel_aksjonaer):
    """Oppgave der regnskapsåret er det samme som stiftelsesåret (2020)."""
    return Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2020,
        aksjonaerer=[eksempel_aksjonaer],
    )


def _parse(xml_bytes: bytes) -> ET.Element:
    return ET.fromstring(xml_bytes)


# ---------------------------------------------------------------------------
# Hovedskjema — XML-struktur
# ---------------------------------------------------------------------------


def test_hovedskjema_er_gyldig_xml(eksempel_oppgave):
    xml_bytes = generer_hovedskjema_xml(eksempel_oppgave)
    root = _parse(xml_bytes)
    assert root is not None


def test_hovedskjema_returnerer_bytes(eksempel_oppgave):
    assert isinstance(generer_hovedskjema_xml(eksempel_oppgave), bytes)


def test_hovedskjema_skjemanummer(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    assert root.attrib["skjemanummer"] == "890"
    assert root.attrib["blankettnummer"] == "RF-1086"


def test_hovedskjema_orgnummer(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    orgnr = root.find(".//{*}EnhetOrganisasjonsnummer-datadef-18")
    assert orgnr is not None
    assert orgnr.text == "123456789"


def test_hovedskjema_inntektsaar(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    aar = root.find(".//GenerellInformasjon-grp-2587/Selskap-grp-2588/Inntektsar-datadef-692")
    assert aar is not None
    assert aar.text == "2024"


def test_hovedskjema_aksjekapital(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    ak = root.find(".//{*}Aksjekapital-datadef-87")
    assert ak is not None
    assert int(ak.text) == 30000


def test_hovedskjema_antall_aksjer(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    antall = root.find(".//{*}AksjerMvAntall-datadef-29167")
    assert antall is not None
    assert int(antall.text) == 100


def test_hovedskjema_paalydende(eksempel_oppgave):
    """Pålydende per aksje = aksjekapital / antall_aksjer = 30000 / 100 = 300."""
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    paalydende = root.find(".//{*}AksjeMvPalydende-datadef-23945")
    assert paalydende is not None
    # Heltallspålydende skal formateres uten desimalpunktum
    assert paalydende.text == "300"


def test_hovedskjema_paalydende_desimal():
    """
    Selskaper med fri pålydende (lovlig siden 2013) kan ha brøkdeler av en
    krone som pålydende. For 30 000 kr aksjekapital fordelt på 300 000 aksjer
    er pålydende 0,10. Skjemaet må representere dette eksakt, ikke trunkere
    til 0 som integer-divisjon ville gjort. RF-1086 tillater opptil 6
    desimaler (bekreftet i SSV-5278), og vi stripper etterstilte nuller for
    kompakt representasjon.
    """
    selskap = Selskap(
        navn="Fragmentert Holding AS",
        org_nummer="987654321",
        daglig_leder="Kari Nordmann",
        styreleder="Kari Nordmann",
        forretningsadresse="Testveien 2, 0001 Oslo",
        stiftelsesaar=2020,
        aksjekapital=30000,
        kontakt_epost="kari@test.no",
    )
    aksjonaer = Aksjonaer(
        navn="Kari Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=300000,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=0.10,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=selskap,
        regnskapsaar=2024,
        aksjonaerer=[aksjonaer],
    )
    root = _parse(generer_hovedskjema_xml(oppgave))
    paalydende = root.find(".//{*}AksjeMvPalydende-datadef-23945")
    assert paalydende is not None
    assert paalydende.text == "0.1"
    # Fjorår-pålydende skal også reflektere desimalverdien (ikke stiftelsesår)
    fjor = root.find(".//{*}AksjeMvPalydendeFjoraret-datadef-23944")
    assert fjor is not None
    assert fjor.text == "0.1"


def test_hovedskjema_kontakt_epost(eksempel_oppgave):
    root = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    epost = root.find(".//{*}KontaktpersonSkjemaEPost-datadef-30533")
    assert epost is not None
    assert epost.text == "ola@test.no"


# ---------------------------------------------------------------------------
# Underskjema — XML-struktur
# ---------------------------------------------------------------------------


def test_underskjema_er_gyldig_xml(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    xml_bytes = generer_underskjema_xml(aksjonaer, eksempel_oppgave)
    root = _parse(xml_bytes)
    assert root is not None


def test_underskjema_returnerer_bytes(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    assert isinstance(generer_underskjema_xml(aksjonaer, eksempel_oppgave), bytes)


def test_underskjema_skjemanummer(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    assert root.attrib["skjemanummer"] == "923"
    assert root.attrib["blankettnummer"] == "RF-1086-U"


def test_underskjema_fodselsnummer(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    fnr = root.find(".//{*}AksjonarFodselsnummer-datadef-1156")
    assert fnr is not None
    assert fnr.text == "20916997389"


def test_underskjema_antall_aksjer(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    antall = root.find(".//{*}AksjonarAksjerAntall-datadef-17741")
    assert antall is not None
    assert int(antall.text) == 100


def test_underskjema_anskaffelsesverdi(oppgave_stiftelsesaar):
    """Anskaffelsesverdi = innbetalt_kapital_per_aksje * antall_aksjer = 300 * 100 = 30000.
    Transaksjonsfelter skal kun være med i stiftelsesåret."""
    aksjonaer = oppgave_stiftelsesaar.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, oppgave_stiftelsesaar))
    verdi = root.find(".//{*}AksjeAnskaffelsesverdi-datadef-17636")
    assert verdi is not None
    assert int(verdi.text) == 30000


def test_underskjema_ingen_transaksjon_etter_stiftelsesaar(eksempel_oppgave):
    """For inntektsår etter stiftelsesåret skal ingen transaksjon rapporteres (MTRA_004)."""
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    assert root.find(".//{*}AksjeAnskaffelsesverdi-datadef-17636") is None
    assert root.find(".//{*}AksjerErvervsdato-datadef-17746") is None


def test_underskjema_fjoraret_lik_antall_aksjer_etter_stiftelsesaar(eksempel_oppgave):
    """For inntektsår etter stiftelsesåret skal AksjerAntallFjoraret == antall_aksjer."""
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    fjoraret = root.find(".//{*}AksjerAntallFjoraret-datadef-29168")
    assert fjoraret is not None
    assert int(fjoraret.text) == aksjonaer.antall_aksjer


def test_underskjema_fjoraret_null_i_stiftelsesaar(oppgave_stiftelsesaar):
    """I stiftelsesåret skal AksjerAntallFjoraret være 0 (ingen beholdning foregående år)."""
    aksjonaer = oppgave_stiftelsesaar.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, oppgave_stiftelsesaar))
    fjoraret = root.find(".//{*}AksjerAntallFjoraret-datadef-29168")
    assert fjoraret is not None
    assert int(fjoraret.text) == 0


def test_underskjema_orgnummer(eksempel_oppgave):
    aksjonaer = eksempel_oppgave.aksjonaerer[0]
    root = _parse(generer_underskjema_xml(aksjonaer, eksempel_oppgave))
    orgnr = root.find(
        ".//SelskapsOgAksjonaropplysninger-grp-3987"
        "/Selskapsidentifikasjon-grp-3986"
        "/EnhetOrganisasjonsnummer-datadef-18"
    )
    assert orgnr is not None
    assert orgnr.text == "123456789"


# ---------------------------------------------------------------------------
# Validering
# ---------------------------------------------------------------------------


def test_valider_ok(eksempel_oppgave):
    assert valider(eksempel_oppgave) == []


def test_valider_ingen_aksjonaerer(eksempel_selskap):
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2024,
        aksjonaerer=[],
    )
    feil = valider(oppgave)
    assert any("aksjonær" in f.lower() for f in feil)


def test_valider_mangler_epost(eksempel_aksjonaer):
    selskap_uten_epost = Selskap(
        navn="Test AS",
        org_nummer="123456789",
        daglig_leder="Ola",
        styreleder="Ola",
        forretningsadresse="Testveien 1",
        stiftelsesaar=2020,
        aksjekapital=30000,
        kontakt_epost="",
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=selskap_uten_epost,
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    feil = valider(oppgave)
    assert any("epost" in f.lower() or "e-post" in f.lower() for f in feil)


def test_valider_stiftelsesaar_etter_regnskapsaar(eksempel_selskap, eksempel_aksjonaer):
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2019,
        aksjonaerer=[eksempel_aksjonaer],
    )
    feil = valider(oppgave)
    assert any("stiftelsesaar" in f.lower() for f in feil)


def test_valider_ugyldig_fnr(eksempel_selskap):
    aksjonaer = Aksjonaer(
        navn="Feil Person",
        fodselsnummer="1234",
        antall_aksjer=10,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=300,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2024,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert any("fødselsnummer" in f.lower() for f in feil)


def test_valider_fnr_riktig_lengde_men_feil_kontrollsifre(eksempel_selskap):
    # 11 siffer, men kontrollsifrene stemmer ikke (modulus-11).
    aksjonaer = Aksjonaer(
        navn="Typo Person",
        fodselsnummer="20916997380",  # siste siffer endret fra 9 til 0
        antall_aksjer=10,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=300,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2024,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert any("kontrollsifre" in f.lower() for f in feil)


def test_valider_stiftelse_i_inntektsaar_krever_innbetalt_kapital(eksempel_selskap):
    # Selskapet er stiftet i inntektsåret men aksjonær har 0 i innbetalt kapital.
    aksjonaer = Aksjonaer(
        navn="Stifter Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=0,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,  # stiftelsesaar=2020
        regnskapsaar=2020,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert any("innbetalt_kapital_per_aksje" in f for f in feil)


def test_valider_sum_innbetalt_matcher_aksjekapital_ved_nyemisjon(eksempel_selskap):
    # Selskap stiftet i regnskapsåret med aksjekapital 30000, men aksjonæren bidrar
    # bare 30 * 100 = 3000. Det skal trigge MAKH_053-sjekken.
    aksjonaer = Aksjonaer(
        navn="Underdekkende Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=30,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,  # aksjekapital=30000, stiftelsesaar=2020
        regnskapsaar=2020,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert any("Sum innbetalt kapital" in f for f in feil)


def test_valider_sum_innbetalt_lik_aksjekapital_ok(eksempel_selskap):
    # 100 aksjer * 300 = 30000, matcher selskapets aksjekapital.
    aksjonaer = Aksjonaer(
        navn="Korrekt Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=300,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2020,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert not any("Sum innbetalt kapital" in f for f in feil)


def test_valider_sum_innbetalt_ikke_sjekket_etter_stiftelsesaar(eksempel_selskap):
    # Mismatch er OK når selskapet ikke ble stiftet i inntektsåret —
    # da brukes ikke feltet i stiftelsestransaksjonen.
    aksjonaer = Aksjonaer(
        navn="Etablert Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=30,  # Mismatch, men ikke stiftelsesår
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,  # stiftelsesaar=2020
        regnskapsaar=2024,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert not any("Sum innbetalt kapital" in f for f in feil)


def test_valider_innbetalt_kapital_null_ok_etter_stiftelsesaar(eksempel_selskap):
    # Innbetalt kapital = 0 er OK når selskapet ikke ble stiftet i inntektsåret.
    aksjonaer = Aksjonaer(
        navn="Etablert Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=0,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,  # stiftelsesaar=2020
        regnskapsaar=2024,
        aksjonaerer=[aksjonaer],
    )
    feil = valider(oppgave)
    assert not any("innbetalt_kapital_per_aksje" in f for f in feil)


# ---------------------------------------------------------------------------
# valider_mot_brg
# ---------------------------------------------------------------------------


def _brg_mock(status_code: int = 200, json_data: dict | None = None):
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.is_success = 200 <= status_code < 300
    resp.json.return_value = json_data or {}
    return resp


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_samsvar_gir_ingen_advarsel(mock_get, eksempel_oppgave):
    mock_get.return_value = _brg_mock(json_data={"stiftelsesdato": "2020-06-15"})
    assert valider_mot_brg(eksempel_oppgave) == []


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_mismatch_gir_advarsel(mock_get, eksempel_oppgave):
    # BRG har 2018, config har 2020 → mismatch.
    mock_get.return_value = _brg_mock(json_data={"stiftelsesdato": "2018-12-11"})
    advarsler = valider_mot_brg(eksempel_oppgave)
    assert len(advarsler) == 1
    assert "MAKS_025" in advarsler[0]
    assert "2018" in advarsler[0]
    assert "2020" in advarsler[0]


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_404_gir_advarsel_om_ukjent_orgnr(mock_get, eksempel_oppgave):
    mock_get.return_value = _brg_mock(status_code=404)
    advarsler = valider_mot_brg(eksempel_oppgave)
    assert len(advarsler) == 1
    assert "ikke funnet" in advarsler[0].lower()


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_nettverksfeil_returnerer_tom_liste(mock_get, eksempel_oppgave):
    # Transient feil skal ikke blokkere innsending.
    mock_get.side_effect = httpx.ConnectError("Connection refused")
    assert valider_mot_brg(eksempel_oppgave) == []


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_5xx_returnerer_tom_liste(mock_get, eksempel_oppgave):
    mock_get.return_value = _brg_mock(status_code=503)
    assert valider_mot_brg(eksempel_oppgave) == []


@patch("wenche.brreg.httpx.get")
def test_valider_mot_brg_uten_stiftelsesdato_i_svar(mock_get, eksempel_oppgave):
    # BRG-svar uten stiftelsesdato (uvanlig, men håndteres trygt).
    mock_get.return_value = _brg_mock(json_data={"navn": "TEST AS"})
    assert valider_mot_brg(eksempel_oppgave) == []


# ---------------------------------------------------------------------------
# Stiftelsestidspunkt gjennom les_config
# ---------------------------------------------------------------------------
#
# `_stiftelsestidspunkt` har alltid kunnet bruke den eksakte datoen, men
# `les_config` bygget Selskap uten `stiftelsesdato`, så grenen var i praksis død og
# RF-1086 oppgav 1. januar for alle. Testene går derfor gjennom les_config, ikke
# direkte på Selskap: en test som konstruerer Selskap selv ville vært grønn hele veien.

_CFG_STIFTET_I_OKTOBER = {
    "selskap": {
        "navn": "Nystiftet Holding AS",
        "org_nummer": "123456789",
        "daglig_leder": "Ola Nordmann",
        "styreleder": "Ola Nordmann",
        "forretningsadresse": "Testveien 1, 0001 Oslo",
        "stiftelsesaar": 2025,
        "stiftelsesdato": "2025-10-24",
        "aksjekapital": 30000,
        "kontakt_epost": "ola@test.no",
    },
    "regnskapsaar": 2025,
    "aksjonaerer": [
        {
            "navn": "Ola Nordmann",
            "fodselsnummer": "20916997389",
            "antall_aksjer": 100,
            "aksjeklasse": "A",
            "utbytte_utbetalt": 0,
            "innbetalt_kapital_per_aksje": 300,
        }
    ],
}


def test_les_config_beholder_stiftelsesdato():
    from datetime import date

    from wenche.aksjonaerregister import les_config

    oppgave = les_config(dict(_CFG_STIFTET_I_OKTOBER))
    assert oppgave.selskap.stiftelsesdato == date(2025, 10, 24)


def test_hovedskjema_bruker_eksakt_stiftelsesdato():
    from wenche.aksjonaerregister import les_config

    oppgave = les_config(dict(_CFG_STIFTET_I_OKTOBER))
    root = _parse(generer_hovedskjema_xml(oppgave))
    tidspunkt = root.find(".//AksjerNyutstedteStiftelseMvTidspunkt-datadef-17671")
    assert tidspunkt is not None
    assert tidspunkt.text == "2025-10-24T00:00:00"


def test_hovedskjema_faller_tilbake_paa_1_januar_uten_dato():
    """Uten stiftelsesdato i configen er 1. januar fortsatt eneste tilgjengelige svar."""
    from wenche.aksjonaerregister import les_config

    cfg = {**_CFG_STIFTET_I_OKTOBER}
    cfg["selskap"] = {k: v for k, v in cfg["selskap"].items() if k != "stiftelsesdato"}
    oppgave = les_config(cfg)
    root = _parse(generer_hovedskjema_xml(oppgave))
    tidspunkt = root.find(".//AksjerNyutstedteStiftelseMvTidspunkt-datadef-17671")
    assert tidspunkt.text == "2025-01-01T00:00:00"


# ---------------------------------------------------------------------------
# Utbytte i post 8 (selskapet) og post 21 (aksjonæren), issue #177
# ---------------------------------------------------------------------------
#
# Wenche leste utbytte_utbetalt, men sendte begge postene tomme. Kravene under er
# Skatteetatens svar i SSV-6233: hendelsestype Y er påkrevd, beløp med punktum og inntil
# to desimaler, og tidspunktet må være identisk i post 8 og post 21.

_CFG_MED_UTBYTTE = {
    "selskap": {
        "navn": "Utbytte Holding AS",
        "org_nummer": "123456789",
        "daglig_leder": "Ola Nordmann",
        "styreleder": "Ola Nordmann",
        "forretningsadresse": "Testveien 1, 0001 Oslo",
        "stiftelsesaar": 2018,
        "aksjekapital": 30000,
        "kontakt_epost": "ola@test.no",
    },
    "regnskapsaar": 2025,
    "utbytte_vedtaksdato": "2025-05-20",
    "aksjonaerer": [
        {
            "navn": "Ola Nordmann",
            "fodselsnummer": "20916997389",
            "antall_aksjer": 200,
            "aksjeklasse": "ordinære",
            "utbytte_utbetalt": 60000,
            "innbetalt_kapital_per_aksje": 100,
        },
        {
            "navn": "Kari Nordmann",
            "fodselsnummer": "20916997389",
            "antall_aksjer": 100,
            "aksjeklasse": "ordinære",
            "utbytte_utbetalt": 30000,
            "innbetalt_kapital_per_aksje": 100,
        },
    ],
}


def _oppgave_med_utbytte(**overstyr):
    from wenche.aksjonaerregister import les_config

    return les_config({**_CFG_MED_UTBYTTE, **overstyr})


def test_les_config_leser_utbytte_vedtaksdato():
    from datetime import date

    assert _oppgave_med_utbytte().utbytte_vedtaksdato == date(2025, 5, 20)


def test_hovedskjema_post8_med_utbytte():
    root = _parse(generer_hovedskjema_xml(_oppgave_med_utbytte()))
    post8 = root.find(".//UtdeltSkatterettsligUtbytteILopetAvInntektsaret-grp-3451")
    assert post8.find("AksjeUtbytteISINAksjetype-datadef-17665").text == "90000"
    assert post8.find("AksjeUtbyttePerAksje-datadef-23946").text == "300"
    assert post8.find("AksjeUtbytteHendelsestype-datadef-36564").text == "Y"
    assert post8.find("AksjeUtbytteTidspunkt-datadef-17667").text == "2025-05-20T00:00:00"


def test_underskjema_post21_med_utbytte():
    oppgave = _oppgave_med_utbytte()
    root = _parse(generer_underskjema_xml(oppgave.aksjonaerer[1], oppgave))
    post21 = root.find(".//UtdeltUtbyttePerAksjonar-grp-3991")
    assert post21.find("Aksjeutbytte-datadef-29169").text == "30000"
    assert post21.find("AksjerUtbytteAntall-datadef-17742").text == "100"
    assert post21.find("AutomatiskMotregningOnskerIkke-datadef-37159").text == "0"


def test_tidspunkt_er_identisk_i_post8_og_post21():
    oppgave = _oppgave_med_utbytte()
    hoved = _parse(generer_hovedskjema_xml(oppgave))
    post8_tid = hoved.find(".//AksjeUtbytteTidspunkt-datadef-17667").text
    for a in oppgave.aksjonaerer:
        under = _parse(generer_underskjema_xml(a, oppgave))
        assert under.find(".//AksjerUtbytteTidspunkt-datadef-17769").text == post8_tid


def test_utbytte_med_oere_bruker_punktum_og_to_desimaler():
    cfg_aksjonaerer = [
        {**_CFG_MED_UTBYTTE["aksjonaerer"][0], "antall_aksjer": 1, "utbytte_utbetalt": 10000.5},
    ]
    oppgave = _oppgave_med_utbytte(aksjonaerer=cfg_aksjonaerer)
    hoved = _parse(generer_hovedskjema_xml(oppgave))
    under = _parse(generer_underskjema_xml(oppgave.aksjonaerer[0], oppgave))
    assert hoved.find(".//AksjeUtbytteISINAksjetype-datadef-17665").text == "10000.50"
    assert under.find(".//Aksjeutbytte-datadef-29169").text == "10000.50"


def test_uten_utbytte_er_post8_og_post21_tomme(eksempel_oppgave):
    hoved = _parse(generer_hovedskjema_xml(eksempel_oppgave))
    assert len(hoved.find(".//UtdeltSkatterettsligUtbytteILopetAvInntektsaret-grp-3451")) == 0
    under = _parse(generer_underskjema_xml(eksempel_oppgave.aksjonaerer[0], eksempel_oppgave))
    post21 = under.find(".//UtdeltUtbyttePerAksjonar-grp-3991")
    assert [e.tag for e in post21] == ["AutomatiskMotregningOnskerIkke-datadef-37159"]


def test_aksjonaer_uten_utbytte_faar_ikke_post21():
    """Bare aksjonærer med utbytte får beløp og tidspunkt i post 21."""
    aksjonaerer = [
        *_CFG_MED_UTBYTTE["aksjonaerer"],
        {**_CFG_MED_UTBYTTE["aksjonaerer"][1], "antall_aksjer": 0, "utbytte_utbetalt": 0},
    ]
    oppgave = _oppgave_med_utbytte(aksjonaerer=aksjonaerer)
    under = _parse(generer_underskjema_xml(oppgave.aksjonaerer[2], oppgave))
    assert under.find(".//Aksjeutbytte-datadef-29169") is None


def test_valider_utbytte_ok():
    assert valider(_oppgave_med_utbytte()) == []


def test_valider_utbytte_krever_vedtaksdato():
    cfg = {k: v for k, v in _CFG_MED_UTBYTTE.items() if k != "utbytte_vedtaksdato"}
    from wenche.aksjonaerregister import les_config

    feil = valider(les_config(cfg))
    assert any("Vedtaksdato for utbytte mangler" in f for f in feil)


def test_valider_vedtaksdato_maa_ligge_i_inntektsaaret():
    feil = valider(_oppgave_med_utbytte(utbytte_vedtaksdato="2024-12-15"))
    assert any("må ligge i inntektsåret (2025)" in f for f in feil)


def test_valider_utbytte_ulikt_per_aksje_avvises():
    aksjonaerer = [
        _CFG_MED_UTBYTTE["aksjonaerer"][0],
        {**_CFG_MED_UTBYTTE["aksjonaerer"][1], "utbytte_utbetalt": 50000},
    ]
    feil = valider(_oppgave_med_utbytte(aksjonaerer=aksjonaerer))
    assert any("like mye per aksje" in f for f in feil)


def test_valider_utbytte_tolererer_avrunding_til_hele_kroner():
    """1000 kr fordelt på 3 aksjer à 1 aksje blir 333 + 333 + 334, og det skal gå gjennom."""
    mal = _CFG_MED_UTBYTTE["aksjonaerer"][0]
    aksjonaerer = [
        {**mal, "antall_aksjer": 1, "utbytte_utbetalt": 333},
        {**mal, "antall_aksjer": 1, "utbytte_utbetalt": 333},
        {**mal, "antall_aksjer": 1, "utbytte_utbetalt": 334},
    ]
    assert valider(_oppgave_med_utbytte(aksjonaerer=aksjonaerer)) == []


def test_valider_negativt_utbytte_avvises():
    aksjonaerer = [{**_CFG_MED_UTBYTTE["aksjonaerer"][0], "utbytte_utbetalt": -1}]
    feil = valider(_oppgave_med_utbytte(aksjonaerer=aksjonaerer))
    assert any("kan ikke være negativt" in f for f in feil)


def test_vedtaksdato_uten_utbytte_ignoreres(eksempel_oppgave):
    """En vedtaksdato uten utbytte (f.eks. fra fjorårets config) skal ikke stoppe innsendingen."""
    from dataclasses import replace
    from datetime import date

    oppgave = replace(eksempel_oppgave, utbytte_vedtaksdato=date(2020, 1, 1))
    assert valider(oppgave) == []
    hoved = _parse(generer_hovedskjema_xml(oppgave))
    assert len(hoved.find(".//UtdeltSkatterettsligUtbytteILopetAvInntektsaret-grp-3451")) == 0


# ---------------------------------------------------------------------------
# Innbetalt overkurs (post for overkurs i aksjeklassen)
# ---------------------------------------------------------------------------


def _selskap_med_overkurs(eksempel_selskap, overkurs: float) -> Selskap:
    from dataclasses import replace

    return replace(eksempel_selskap, innbetalt_overkurs=overkurs)


def _overkurs(root: ET.Element) -> tuple[str | None, str | None]:
    fjor = root.find(".//AksjeOverkursISINAksjetypeFjoraret-datadef-17662")
    aaret = root.find(".//AksjeOverkursISINAksjetype-datadef-17661")
    assert fjor is not None and aaret is not None
    return fjor.text, aaret.text


def test_hovedskjema_overkurs_i_stiftelsesaaret(eksempel_selskap, eksempel_aksjonaer):
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2020,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _overkurs(_parse(generer_hovedskjema_xml(oppgave))) == ("0", "20000")


def _overkurs_per_aksje(root: ET.Element) -> str | None:
    el = root.find(".//AksjerNyutstedteStiftelseMvOverkurs-datadef-23948")
    return None if el is None else el.text


def test_hovedskjema_overkurs_per_aksje_i_stiftelsesaaret(eksempel_selskap, eksempel_aksjonaer):
    # Post 9 må ha overkurs per aksje, ellers avviser Skatteetaten (MAKH_053, MAKJ_040).
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2020,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _overkurs_per_aksje(_parse(generer_hovedskjema_xml(oppgave))) == "200"


def test_hovedskjema_overkurs_per_aksje_utelates_uten_overkurs(
    eksempel_selskap, eksempel_aksjonaer
):
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap, regnskapsaar=2020, aksjonaerer=[eksempel_aksjonaer]
    )
    assert _overkurs_per_aksje(_parse(generer_hovedskjema_xml(oppgave))) is None


def test_hovedskjema_overkurs_per_aksje_utelates_etter_stiftelsesaaret(
    eksempel_selskap, eksempel_aksjonaer
):
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _overkurs_per_aksje(_parse(generer_hovedskjema_xml(oppgave))) is None


def test_hovedskjema_overkurs_etter_stiftelsesaaret(eksempel_selskap, eksempel_aksjonaer):
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _overkurs(_parse(generer_hovedskjema_xml(oppgave))) == ("20000", "20000")


def test_hovedskjema_uten_overkurs_er_null(eksempel_oppgave):
    assert _overkurs(_parse(generer_hovedskjema_xml(eksempel_oppgave))) == ("0", "0")


def test_valider_sum_innbetalt_inkluderer_overkurs(eksempel_selskap):
    # Aksjekapital 30000 + overkurs 20000 = 50000 = 100 aksjer * 500.
    aksjonaer = Aksjonaer(
        navn="Ola Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=500,
    )
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2020,
        aksjonaerer=[aksjonaer],
    )
    assert not any("Sum innbetalt kapital" in f for f in valider(oppgave))


def test_valider_sum_innbetalt_uten_overkurs_avvises(eksempel_selskap, eksempel_aksjonaer):
    # Aksjonæren betalte bare aksjekapitalen (100 * 300), men selskapet har overkurs.
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 20000),
        regnskapsaar=2020,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert any("Sum innbetalt kapital" in f for f in valider(oppgave))


def test_valider_negativ_overkurs(eksempel_selskap, eksempel_aksjonaer):
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, -1),
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert any("overkurs" in f for f in valider(oppgave))


def test_les_config_innbetalt_overkurs():
    from wenche.aksjonaerregister import les_config

    assert les_config(dict(_CFG_STIFTET_I_OKTOBER)).selskap.innbetalt_overkurs == 0
    cfg = dict(_CFG_STIFTET_I_OKTOBER)
    cfg["selskap"] = {**cfg["selskap"], "innbetalt_overkurs": 20000}
    assert les_config(cfg).selskap.innbetalt_overkurs == 20000


def test_hovedskjema_overkurs_med_oere(eksempel_selskap, eksempel_aksjonaer):
    # Overkurs kan ha øre: inntil to desimaler, punktum som skilletegn.
    oppgave = Aksjonaerregisteroppgave(
        selskap=_selskap_med_overkurs(eksempel_selskap, 123.45),
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _overkurs(_parse(generer_hovedskjema_xml(oppgave))) == ("123.45", "123.45")


def test_les_config_overkurs_med_oere():
    from wenche.aksjonaerregister import les_config

    cfg = dict(_CFG_STIFTET_I_OKTOBER)
    cfg["selskap"] = {**cfg["selskap"], "innbetalt_overkurs": 123.45}
    assert les_config(cfg).selskap.innbetalt_overkurs == 123.45


# ---------------------------------------------------------------------------
# Innbetalt aksjekapital (post 5)
# ---------------------------------------------------------------------------


def _tekst(root: ET.Element, element: str) -> str | None:
    el = root.find(f".//{element}")
    assert el is not None, element
    return el.text


def _post_1_2_3_5(root: ET.Element) -> dict[str, tuple[str | None, str | None]]:
    par = {
        "post 1": ("AksjekapitalFjoraret-datadef-7129", "Aksjekapital-datadef-87"),
        "post 2": (
            "AksjekapitalISINAksjetypeFjoraret-datadef-17663",
            "AksjekapitalISINAksjetype-datadef-17664",
        ),
        "post 3": ("AksjeMvPalydendeFjoraret-datadef-23944", "AksjeMvPalydende-datadef-23945"),
        "post 5": (
            "AksjekapitalInnbetaltFjoraret-datadef-8020",
            "AksjekapitalInnbetalt-datadef-5867",
        ),
    }
    return {p: (_tekst(root, fjor), _tekst(root, aar)) for p, (fjor, aar) in par.items()}


def test_hovedskjema_innbetalt_aksjekapital_lik_aksjekapital_uten_feltet(eksempel_oppgave):
    # Uten feltet er post 5 lik aksjekapitalen, som før.
    poster = _post_1_2_3_5(_parse(generer_hovedskjema_xml(eksempel_oppgave)))
    assert poster["post 5"] == ("30000", "30000")
    assert poster["post 1"] == ("30000", "30000")


def test_hovedskjema_innbetalt_aksjekapital_lavere_enn_aksjekapital(eksempel_selskap):
    # Typisk etter fondsemisjon: aksjekapitalen (post 1-3) er høyere enn det som er innbetalt
    # (post 5). Post 1-3 skal fortsatt bygge på aksjekapitalen, bare post 5 endres.
    from dataclasses import replace

    selskap = replace(eksempel_selskap, aksjekapital=100000, innbetalt_aksjekapital=40000)
    aksjonaer = Aksjonaer(
        navn="Ola Nordmann",
        fodselsnummer="20916997389",
        antall_aksjer=100000,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=0.4,
    )
    oppgave = Aksjonaerregisteroppgave(selskap=selskap, regnskapsaar=2024, aksjonaerer=[aksjonaer])
    poster = _post_1_2_3_5(_parse(generer_hovedskjema_xml(oppgave)))
    assert poster["post 1"] == ("100000", "100000")
    assert poster["post 2"] == ("100000", "100000")
    assert poster["post 3"] == ("1", "1")
    assert poster["post 5"] == ("40000", "40000")
    assert valider(oppgave) == []


def test_hovedskjema_innbetalt_aksjekapital_i_stiftelsesaaret(eksempel_selskap, eksempel_aksjonaer):
    from dataclasses import replace

    oppgave = Aksjonaerregisteroppgave(
        selskap=replace(eksempel_selskap, innbetalt_aksjekapital=25000),
        regnskapsaar=2020,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert _post_1_2_3_5(_parse(generer_hovedskjema_xml(oppgave)))["post 5"] == ("0", "25000")


def test_valider_negativ_innbetalt_aksjekapital(eksempel_selskap, eksempel_aksjonaer):
    from dataclasses import replace

    oppgave = Aksjonaerregisteroppgave(
        selskap=replace(eksempel_selskap, innbetalt_aksjekapital=-1),
        regnskapsaar=2024,
        aksjonaerer=[eksempel_aksjonaer],
    )
    assert any("Innbetalt aksjekapital" in f for f in valider(oppgave))


def test_les_config_innbetalt_aksjekapital():
    from wenche.aksjonaerregister import les_config

    # Tomt eller utelatt er None (lik aksjekapitalen), ikke 0.
    assert les_config(dict(_CFG_STIFTET_I_OKTOBER)).selskap.innbetalt_aksjekapital is None
    cfg = dict(_CFG_STIFTET_I_OKTOBER)
    cfg["selskap"] = {**cfg["selskap"], "innbetalt_aksjekapital": ""}
    assert les_config(cfg).selskap.innbetalt_aksjekapital is None
    cfg["selskap"] = {**cfg["selskap"], "innbetalt_aksjekapital": 40000}
    assert les_config(cfg).selskap.innbetalt_aksjekapital == 40000


# ---------------------------------------------------------------------------
# Selskap som aksjonær (#237)
# ---------------------------------------------------------------------------


def _aksjonaer(**kw):
    felter = dict(
        navn="Eier AS",
        fodselsnummer="",
        antall_aksjer=50,
        aksjeklasse="A",
        utbytte_utbetalt=0,
        innbetalt_kapital_per_aksje=300,
    )
    return Aksjonaer(**{**felter, **kw})


def test_underskjema_selskap_som_aksjonaer(eksempel_selskap):
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap,
        regnskapsaar=2024,
        aksjonaerer=[
            _aksjonaer(organisasjonsnummer="312463938"),
            _aksjonaer(navn="Annen Eier AS", organisasjonsnummer="310 137 715"),
        ],
    )
    assert valider(oppgave) == []
    for aksjonaer, forventet in zip(oppgave.aksjonaerer, ["312463938", "310137715"], strict=True):
        root = _parse(generer_underskjema_xml(aksjonaer, oppgave))
        orgnr = root.find(".//{*}AksjonarOrganisasjonsnummer-datadef-7597")
        assert orgnr.text == forventet
        assert orgnr.attrib["orid"] == "7597"
        assert root.find(".//{*}AksjonarFodselsnummer-datadef-1156") is None


def test_underskjema_person_er_uendret(eksempel_oppgave):
    xml = generer_underskjema_xml(eksempel_oppgave.aksjonaerer[0], eksempel_oppgave).decode()
    assert (
        '        <NorskUtenlandskAksjonar-grp-3988 gruppeid="3988">\n'
        '            <AksjonarFodselsnummer-datadef-1156 orid="1156">20916997389'
        "</AksjonarFodselsnummer-datadef-1156>\n"
        '            <Adresse-grp-7722 gruppeid="7722"></Adresse-grp-7722>\n'
    ) in xml
    assert "7597" not in xml


def test_underskjema_fnr_med_mellomrom_sendes_uten(eksempel_oppgave):
    eksempel_oppgave.aksjonaerer[0].fodselsnummer = "209169 97389"
    assert valider(eksempel_oppgave) == []
    xml = generer_underskjema_xml(eksempel_oppgave.aksjonaerer[0], eksempel_oppgave)
    fnr = _parse(xml).find(".//{*}AksjonarFodselsnummer-datadef-1156")
    assert fnr.text == "20916997389"


@pytest.mark.parametrize(
    ("felter", "melding"),
    [
        ({"organisasjonsnummer": "12345"}, "må være 9 siffer"),
        ({"organisasjonsnummer": "312463939"}, "ugyldig kontrollsiffer"),
        (
            {"organisasjonsnummer": "312463938", "fodselsnummer": "20916997389"},
            "både fødselsnummer og organisasjonsnummer",
        ),
        ({}, "Ugyldig fødselsnummer"),
    ],
)
def test_valider_aksjonaer_id(eksempel_selskap, felter, melding):
    oppgave = Aksjonaerregisteroppgave(
        selskap=eksempel_selskap, regnskapsaar=2024, aksjonaerer=[_aksjonaer(**felter)]
    )
    feil = valider(oppgave)
    assert len(feil) == 1
    assert melding in feil[0]


def test_les_config_organisasjonsnummer():
    raa = {
        "aksjonaerer": [
            {
                "navn": "Eier AS",
                "organisasjonsnummer": 312463938,
                "antall_aksjer": 50,
                "aksjeklasse": "A",
            }
        ]
    }
    (a,) = konfig.les_aksjonaerer(raa)
    assert (a.fodselsnummer, a.organisasjonsnummer) == ("", "312463938")
