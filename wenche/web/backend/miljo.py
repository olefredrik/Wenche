"""
Miljø- og konfig-tilstand for det self-hostede webgrensesnittet.

Miljøet (prod/test) låses per kjøring (`wenche` mot prod, `wenche dev` mot tt02), og settes også i `WENCHE_ENV` slik at hele kjernen (auth, klienter, fristsjekk) peker mot
riktig miljø. Credentials og oppsett bor i `~/.wenche/.env` + `~/.wenche/maskinporten_privat.pem`.
"""

from __future__ import annotations

import os
from pathlib import Path

from wenche.filer import sikre_privat_mappe, skriv_privat

_WENCHE_DIR = Path.home() / ".wenche"
_BRUKER_ENV_FIL = _WENCHE_DIR / ".env"
_PRIVAT_NOKKEL_FIL = _WENCHE_DIR / "maskinporten_privat.pem"

# Aktivt miljø for hele kjøringen. Settes av sett_env() ved app-oppstart.
_AKTIV_ENV: str = "prod"


def sett_env(env: str) -> None:
    """Lås miljøet for kjøringen og speil det til WENCHE_ENV for hele kjernen."""
    global _AKTIV_ENV
    if env not in ("prod", "test"):
        raise ValueError(f"Ukjent miljø: {env!r}. Bruk 'prod' eller 'test'.")
    _AKTIV_ENV = env
    os.environ["WENCHE_ENV"] = env


def aktiv_env() -> str:
    return _AKTIV_ENV


def er_test() -> bool:
    return _AKTIV_ENV == "test"


def config_fil() -> Path:
    """Aktiv config-fil: `config.yaml` (prod) eller `config.dev.yaml` (test).

    Skiller test-data fra ekte selskapsinformasjon slik at Tenor-orgnumre ikke
    overskriver din virkelige config.
    """
    return Path("config.dev.yaml" if _AKTIV_ENV == "test" else "config.yaml")


def orgnr_var() -> str:
    """Navnet på env-variabelen som holder orgnr for aktivt miljø."""
    return "SKD_TEST_ORG_NUMMER" if _AKTIV_ENV == "test" else "ORG_NUMMER"


def aktiv_orgnr() -> str:
    return os.getenv(orgnr_var(), "").strip()


TEST_ORGNAVN_VAR = "SKD_TEST_ORG_NAVN"


def test_orgnavn() -> str:
    """Navnet testorganisasjonen har i Enhetsregisteret i tt02 (`SKD_TEST_ORG_NAVN`), eller tom."""
    return os.getenv(TEST_ORGNAVN_VAR, "").strip()


def med_test_org(config: dict) -> dict:
    """
    I testmiljø: bytt selskapets `org_nummer` til Tenor-test-orgnr-et du har systembruker for
    (`SKD_TEST_ORG_NUMMER`), uavhengig av hva som står i config. Det gjør at hele kjeden (XML,
    Altinn-instans, validering) bruker samme org som systembrukeren er godkjent for, så org-
    mismatch (403) ikke kan oppstå når man tørrtrener med eksempeldata. No-op i prod.

    Er `SKD_TEST_ORG_NAVN` satt, byttes også selskapsnavnet. Altinns årsregnskapsskjema avviser
    innsendingen (409 ved fullføring) når navnet ikke er orgens navn i Enhetsregisteret.
    """
    if not er_test():
        return config
    test_org = os.getenv("SKD_TEST_ORG_NUMMER", "").strip()
    if not test_org:
        return config
    selskap = {**(config.get("selskap") or {}), "org_nummer": test_org}
    if navn := test_orgnavn():
        selskap["navn"] = navn
    return {**config, "selskap": selskap}


def test_org_advarsler(skjema: str, config: dict) -> list[str]:
    """
    Advarsel i dry-run av årsregnskapet når testmodus bytter org.nr. men ikke kjenner navnet.
    `config` er brukerens config FØR med_test_org. Står testorgens org.nr. alt i config, regner
    vi med at navnet også er riktig, og sier ingenting.
    """
    if skjema != "aarsregnskap" or not er_test() or test_orgnavn():
        return []
    test_org = os.getenv("SKD_TEST_ORG_NUMMER", "").strip()
    config_org = str((config.get("selskap") or {}).get("org_nummer", "")).strip()
    if not test_org or config_org == test_org:
        return []
    # Navnet kan ikke slås opp (Tenor-orgene finnes ikke i det åpne Enhetsregisteret), så det
    # kan godt være riktig alt. Vis derfor navnet som sendes, så brukeren kan kontrollere det,
    # og pek på feltet (med dets egen etikett) som tar bort merknaden for godt.
    navn = str((config.get("selskap") or {}).get("navn", "")).strip()
    if not navn:
        sjekk = f"Sjekk selskapsnavnet: årsregnskapet sendes for test-orgen {test_org} uten navn."
    else:
        sjekk = (
            f"Sjekk selskapsnavnet: årsregnskapet sendes for test-orgen {test_org} med navnet "
            f"«{navn}» fra «Tall». Er ikke det navnet test-orgen har i Tenor, avviser Altinn "
            f"innsendingen."
        )
    return [
        f"{sjekk} Fyll inn test-orgens navn i feltet «Test-orgens navn (Enhetsregisteret)» på "
        f"«Oppsett»-siden, så brukes det automatisk og merknaden forsvinner. "
        f"(Bruker du .env direkte, sett {TEST_ORGNAVN_VAR}.)"
    ]


def les_konfig_for_milj(navn: str, env: str | None = None, default: str = "") -> str:
    """
    Les credential-verdi for gitt miljø.

    Prøver først miljø-spesifikk variant ({navn}_{TEST|PROD}). Hvis den er eksplisitt satt
    (selv som tom streng) er den autoritativ. Faller tilbake til generisk variabelnavn kun
    når miljø-spesifikk variabel ikke er definert i det hele tatt.
    """
    if env is None:
        env = _AKTIV_ENV
    env_key = f"{navn}_{env.upper()}"
    if env_key in os.environ:
        return os.environ[env_key] or default
    return os.getenv(navn) or default


def privat_nokkel_sti() -> str:
    return os.getenv("MASKINPORTEN_PRIVAT_NOKKEL", "maskinporten_privat.pem")


# --- Systembruker-tilstand persistert per miljø (request-id + sist mottatt godkjenningslenke) ---


def _request_id_fil(env: str) -> Path:
    return _WENCHE_DIR / f"systembruker_request_id_{env}.txt"


def _confirm_url_fil(env: str) -> Path:
    return _WENCHE_DIR / f"systembruker_confirm_url_{env}.txt"


def lagre_request_id(request_id: str, env: str | None = None) -> None:
    skriv_privat(_request_id_fil(env or _AKTIV_ENV), request_id)


def les_request_id(env: str | None = None) -> str:
    fil = _request_id_fil(env or _AKTIV_ENV)
    return fil.read_text(encoding="utf-8").strip() if fil.exists() else ""


def lagre_confirm_url(url: str, env: str | None = None) -> None:
    if not url:
        return
    skriv_privat(_confirm_url_fil(env or _AKTIV_ENV), url)


def les_confirm_url(env: str | None = None) -> str:
    fil = _confirm_url_fil(env or _AKTIV_ENV)
    return fil.read_text(encoding="utf-8").strip() if fil.exists() else ""


def sikre_bruker_env_fil() -> bool:
    """
    Sørg for at ~/.wenche/.env eksisterer og er trygt rettighetssatt. Migrerer en eventuell
    cwd/.env (oppsett fra eldre Wenche-versjoner) inn. Returnerer True hvis migrering skjedde.
    """
    sikre_privat_mappe(_WENCHE_DIR)
    if _BRUKER_ENV_FIL.exists():
        return False
    cwd_env = Path(".env")
    migrert = cwd_env.is_file()
    skriv_privat(_BRUKER_ENV_FIL, cwd_env.read_text(encoding="utf-8") if migrert else "")
    return migrert
