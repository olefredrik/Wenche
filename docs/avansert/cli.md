# Kommandolinje

!!! info "For utviklere og automatisering"
    Denne siden er for de som vil automatisere innsending fra terminalen, kjøre Wenche fra CI/CD, eller skripte oppgaver. Vanlig bruk dekkes av webgrensesnittet, se [Bruk](../bruk.md).

Wenche kan brukes fra kommandolinjen som alternativ til webgrensesnittet. Alle kommandoer leser konfigurasjon fra `~/.wenche/.env` og `config.yaml` (eller en sti oppgitt med `--config`).

---

## Miljøvariabel for CLI

| Variabel | Beskrivelse |
|---|---|
| `WENCHE_ENV` | `prod` (standard) eller `test`. Styrer hvilket miljø CLI-kommandoene bruker. Påvirker ikke `wenche`/`wenche dev`, de er låst til hvert sitt miljø. |

For testmiljø-bruk med CLI må test-credentials være satt i `~/.wenche/.env` med `_TEST`-suffix. Se [Testing mot tt02](testing.md) for detaljer.

---

## Feil og avslutningskoder

Kommandoene avslutter med kode 0 når alt gikk bra, og 1 ved feil. Blokkerende valideringsfeil listes under `Validering mislyktes:`. Andre feil Wenche selv oppdager (manglende config-fil eller felt, avvist innlogging, feil fra Altinn eller Skatteetaten) gis som én melding som begynner med `Feil:` og navngir steget som feilet, uten traceback. Advarsler og feilmeldinger skrives til stderr.

---

## `wenche login`

Autentiserer mot Maskinporten med RSA-nøkkel og lagrer Altinn-token lokalt.

```bash
wenche login
```

Tokenet lagres i `~/.wenche/token.json` og gjenbrukes automatisk av påfølgende kommandoer.

---

## `wenche logout`

Sletter lagret token.

```bash
wenche logout
```

---

## `wenche generer-skattemelding`

Genererer ferdig utfylt sammendrag av næringsspesifikasjonen og skattemeldingen.

```bash
wenche generer-skattemelding [--config FILSTI] [--ut FILSTI]
```

| Alternativ | Beskrivelse |
|---|---|
| `--config` | Sti til konfigurasjonsfil. Standard: `config.yaml` |
| `--ut` | Lagre sammendrag til fil i stedet for å skrive til skjermen |

---

## `wenche send-aarsregnskap`

Sender inn årsregnskap til Brønnøysundregistrene via Altinn.

```bash
wenche send-aarsregnskap [--config FILSTI] [--dry-run] [--ut-mappe MAPPE]
```

| Alternativ | Beskrivelse |
|---|---|
| `--config` | Sti til konfigurasjonsfil. Standard: `config.yaml` |
| `--dry-run` | Validerer og genererer XML-dokumentene lokalt uten å sende til Altinn |
| `--ut-mappe` | Mappe for filene `--dry-run` skriver. Standard: mappen du står i |

---

## `wenche send-aksjonaerregister`

Sender inn aksjonærregisteroppgave (RF-1086) til Skatteetaten via Altinn.

```bash
wenche send-aksjonaerregister [--config FILSTI] [--dry-run] [--ut-mappe MAPPE]
```

| Alternativ | Beskrivelse |
|---|---|
| `--config` | Sti til konfigurasjonsfil. Standard: `config.yaml` |
| `--dry-run` | Validerer og genererer XML lokalt uten å sende til Altinn |
| `--ut-mappe` | Mappe for filene `--dry-run` skriver. Standard: mappen du står i |

---

## `wenche send-skattemelding`

Sender inn skattemelding for AS til Skatteetaten via Altinn3.

```bash
wenche send-skattemelding [--config FILSTI] [--dry-run] [--ut-mappe MAPPE]
```

| Alternativ | Beskrivelse |
|---|---|
| `--config` | Sti til konfigurasjonsfil. Standard: `config.yaml` |
| `--dry-run` | Henter forhåndsutfylt og genererer XML lokalt (`skattemelding.xml` og `naeringsspesifikasjon.xml`) uten å validere eller sende |
| `--ut-mappe` | Mappe for filene `--dry-run` skriver. Standard: mappen du står i |

Validerer mot Skatteetaten som første steg og laster ikke opp noe hvis resultatet ikke er `validertOK`. Er skattemeldingen skjønnsfastsatt av Skatteetaten, blir innsendingen en klage på skjønnsfastsettingen. Wenche forklarer dette og spør om du vil sende som klage (`j/N`) før noe sendes. Etter opplasting skriver Wenche ut en lenke til Altinn-innboksen. Innsendingen fullføres først når en personlig bruker signerer med BankID i Altinn, det kan ikke gjøres maskinelt.

Krever at Maskinporten-klienten har fått scopet `skatteetaten:formueinntekt/skattemelding` innvilget. Se [steg 2g i oppsett](../oppsett.md#2g-sk-om-tilgang-til-skds-api-for-skattemelding).

---

## `wenche valider-skattemelding`

Validerer skattemeldingen mot Skatteetatens valideringstjeneste uten å sende inn, og skriver ut eventuelle avvik og merknader. Nyttig som forhåndskontroll før innsending.

```bash
wenche valider-skattemelding [--config FILSTI]
```

| Alternativ | Beskrivelse |
|---|---|
| `--config` | Sti til konfigurasjonsfil. Standard: `config.yaml` |

Validering lagrer ikke data hos Skatteetaten og er ikke en innsending. `send-skattemelding` (og webgrensesnittet) kjører den samme valideringen automatisk, så denne kommandoen er mest nyttig for å inspisere avvik og merknader uten å sende. Er skattemeldingen skjønnsfastsatt, validerer Wenche den som klage, slik den vil bli sendt. Bruker samme scope som `send-skattemelding`.

---

## `wenche registrer-system`

Registrerer Wenche i Altinns systemregister. Kjøres én gang per miljø.

```bash
wenche registrer-system
```

Kan kjøres på nytt uten skade, oppdaterer automatisk hvis systemet allerede finnes.

---

## `wenche opprett-systembruker`

Oppretter en systembrukerforespørsel og skriver ut en `confirmUrl`.

```bash
wenche opprett-systembruker [--org ORGNR]
```

| Alternativ | Beskrivelse |
|---|---|
| `--org` | Org.nr. for systembrukeren. Standard: `ORG_NUMMER` fra `.env`. I testmiljø skal dette være et syntetisk org.nr. fra Tenor |

Åpne lenken i nettleseren og godkjenn tilgangen med ID-porten (produksjon) eller TestID (testmiljø).

---

## `wenche importer-saft`

Importerer en SAF-T Financial XML-fil og genererer `config.yaml` automatisk.

```bash
wenche importer-saft SAF-T-FIL [--ut FILSTI] [--overskriv]
```

| Argument/alternativ | Beskrivelse |
|---|---|
| `SAF-T-FIL` | Sti til SAF-T Financial XML-filen eksportert fra regnskapssystemet (påkrevd) |
| `--ut` | Sti til `config.yaml` som skal skrives. Standard: `config.yaml` |
| `--overskriv` | Erstatt en fil som alt finnes. Uten flagget stopper kommandoen, så felt du har fylt inn for hånd ikke går tapt |

Importen leser SAF-T Financial versjon 1.10 til 1.40, og plasserer kontoene ut fra
grupperingskodene (`GroupingCategory` og `GroupingCode`) fra Skatteetatens kodeliste. En fil
uten grupperingskoder avvises. Har en konto saldo som ikke får noen linje i regnskapet, gir
importen en advarsel med konto-ID-ene og summen, så du kan rette tallene selv.

Etter import må følgende felt fylles inn manuelt i `config.yaml`:

- `selskap.daglig_leder`
- `selskap.styreleder`
- `selskap.stiftelsesaar`
- `aksjonaerer` (navn, fødselsnummer eller organisasjonsnummer, antall aksjer, utbytte)
- `foregaaende_aar.resultatregnskap` (er ikke tilgjengelig i SAF-T)

Følgende felt fylles inn automatisk så langt det lar seg gjøre fra SAF-T, men bør verifiseres:

- `selskap.kontakt_epost` hentes fra `Company/Contact/Email` hvis SAF-T-fila inneholder det
- `noter.laan_til_naerstaaende` får en stub-oppføring med saldo og retning satt hvis konto 2250 (gjeld til eier) har saldo. Motpart, rentesats og sikkerhet må fortsatt fylles inn manuelt
- `skattemelding.underskudd_til_fremfoering` estimeres fra åpningssaldoen på konto 2080 (udekket tap). Verdien er regnskapsmessig og kan avvike fra det skattemessige fremførbare underskuddet; verifiser mot fjorårets skattemelding hvis selskapet har ikke-fradragsberettigede kostnader

!!! tip "I webgrensesnittet"
    Denne kommandoen er for skripting og avansert bruk. I `wenche`-webgrensesnittet (fanen **Tall**) finner du **Importer fra SAF-T**, som gjør det samme uten kommandolinjen, og i tillegg lar deg laste opp en egen SAF-T for fjoråret for å fylle inn sammenligningstallene.

## `wenche skjema`

Skriver ut et [JSON Schema](https://json-schema.org/) for `config.yaml`, generert fra Wenches datamodell. Skjemaet avviser felt Wenche ikke kjenner, så det fanger feilstavinger før innsendingen, og det gir fullføring og feilmerking i editorer som forstår JSON Schema for YAML.

```bash
wenche skjema [--ut FIL]
```

| Alternativ | Beskrivelse |
|---|---|
| `--ut` | Skriv skjemaet til fil i stedet for til skjermen |

Se [Referanse](../referanse.md#json-schema) for hvordan du kobler skjemaet til `config.yaml` i editoren.
