# Endringslogg

Alle vesentlige endringer i Wenche dokumenteres her. Formatet bygger på
[Keep a Changelog](https://keepachangelog.com/no/), og prosjektet følger
[semantisk versjonering](https://semver.org/lang/no/).

## [1.20.0] - 2026-12-30

### Lagt til

- **Selskap som aksjonær i aksjonærregisteroppgaven.** En aksjonær kan nå være et norsk selskap,
  med organisasjonsnummer i stedet for fødselsnummer (`aksjonaerer[].organisasjonsnummer`, eller
  valget **Et selskap** i skjemaet). Før måtte alle aksjonærer ha fødselsnummer, så et selskap
  eid av andre selskaper kunne ikke levere. Oppgaven er uendret for aksjonærer som er personer.
  Utenlandske aksjonærer uten norsk fødselsnummer eller organisasjonsnummer støttes ikke.

### Rettet

- Et fødselsnummer skrevet med mellomrom besto kontrollen i Wenche, men ble sendt med mellomrommet
  og brøt formatet Skatteetaten krever. Mellomrom fjernes nå før innsending.

## [1.19.0] - 2026-12-11

### Lagt til

- **Innbetalt aksjekapital i aksjonærregisteroppgaven.** Nytt valgfritt felt
  `selskap.innbetalt_aksjekapital` (**Innbetalt aksjekapital** i skjemaet) fyller post 5 i RF-1086.
  Før sendte Wenche aksjekapitalen i både post 1, 2 og 5, så et selskap der innbetalt aksjekapital
  er lavere enn aksjekapitalen, for eksempel etter en fondsemisjon, fikk avvik på post 5 uansett
  hva som ble fylt inn. Tomt felt gir samme oppgave som før.

### Rettet

- Hjelpeteksten på **Aksjekapital** viser nå til post 1 og 2. I 1.18.2 viste den til post 5, noe
  som kunne få noen til å fylle inn innbetalt aksjekapital der, og da ble post 1 til 3 feil.

## [1.18.2] - 2026-12-11

### Endret

- Feltene for aksjekapital og innbetalt overkurs viser nå hvilken post i aksjonærregisteroppgaven
  de fyller (post 5 og post 6). Da er det lettere å finne riktig felt når en tilbakemelding fra
  Altinn viser til en post i skjemaet.

## [1.18.1] - 2026-12-11

### Rettet

- **Feltene i skjemaet står på linje igjen.** Hjelpeteksten til et felt sto før i parentes i
  etiketten, slik at lange etiketter brakk over flere linjer og dyttet feltet ned i forhold til
  feltet ved siden av. Hjelpeteksten står nå under feltet, og etikettene holder seg på én linje.
  Skjermlesere leser fortsatt opp hjelpeteksten som en beskrivelse av feltet. Det som sendes
  inn, er uendret.
- Regnskapsår og stiftelsesår vises nå uten tusenskille (2025, ikke 2 025). Verdien lagres
  fortsatt som et tall, akkurat som før.

## [1.18.0] - 2026-12-11

### Lagt til

- **Innbetalt overkurs i aksjonærregisteroppgaven.** Nytt valgfritt felt `selskap.innbetalt_overkurs`
  (**Innbetalt overkurs** i skjemaet) fyller overkursfeltene for aksjeklassen i RF-1086, med
  inntil to desimaler. Før ble de alltid sendt som 0. I stiftelsesåret er fjorårets overkurs 0.
  Senere år er den lik årets, siden Wenche verken støtter emisjoner eller nedbetaling av
  skattepliktig aksjonærlån. Feltet er ikke overkursfondet i balansen: fondet kan være
  redusert, for eksempel ved dekning av tap, mens RF-1086 spør etter det aksjonærene faktisk
  har betalt inn over pålydende.
  I stiftelsesåret sendes også overkurs per aksje i stiftelsestransaksjonen (post 9).

### Endret

- **Kontrollen av innbetalt kapital i stiftelsesåret regner med overkursen.** Summen av
  aksjonærenes `innbetalt_kapital_per_aksje` ganger antall aksjer må nå være lik aksjekapital
  pluss innbetalt overkurs (Skatteetatens MAKH_053). Uten overkurs er kontrollen som før.

## [1.17.2] - 2026-12-08

### Rettet

- **Innlogging med BankID i den hostede tjenesten stoppet når ID-porten ikke sendte med navn.**
  ID-porten leverer av og til innloggingen uten navnet på personen, og da stoppet Wenche med
  «Fikk ikke navnet ditt fra ID-porten». Navnet trengs ikke når selskapslisten hentes fra
  Altinn, fordi Altinn selv bekrefter hvilke selskap du kan representere. Du slipper nå inn og
  velger selskapet fra listen som vanlig. Bare den manuelle reserveveien med organisasjonsnummer
  trenger navnet, og den forklarer nå hvorfor den ikke kan brukes i stedet for å avvise
  innloggingen.
- En ny innlogging med BankID starter nå en helt ny økt. Før kunne navn, tilgangsnøkkel og
  tilkoblet selskap fra en tidligere innlogging i samme nettleser bli liggende igjen.

## [1.17.1] - 2026-12-08

### Rettet

- **Årsregnskap i testmodus ble avvist av Altinn når selskapsnavnet ikke var test-orgens.**
  `wenche dev` bytter ut org.nr. i config med test-orgen (`SKD_TEST_ORG_NUMMER`), men beholdt
  selskapsnavnet. Altinns skjema for årsregnskap sjekker navnet mot Enhetsregisteret og avviste
  innsendingen med HTTP 409 ved fullføring, typisk med eksempeldata. Den nye variabelen
  `SKD_TEST_ORG_NAVN` (også under «Oppsett» i testmodus) byttes inn sammen med org.nr. Mangler
  den, advarer kontrollen av årsregnskapet om at navnet må stemme. Produksjon er uendret.
- Oppsummeringen under «Send» i testmodus viser nå selskapet innsendingen faktisk går for:
  test-orgens navn og org.nr., merket «test-org».
- Ved bytte mellom stegene havner du alltid øverst på det nye steget. Rullingen ble før
  avbrutt når innholdet ble byttet ut, så man kunne bli stående langt nede på siden.

## [1.17.0] - 2026-12-08

### Lagt til

- **Velg hva du skal sende inn før du fyller inn tall.** Øverst i Tall-steget velger du ett
  eller flere av aksjonærregisteroppgave, skattemelding og årsregnskap. Skjemaet viser bare
  feltene de valgte skjemaene trenger, og Dokumenter og Send tilbyr bare de valgte. Skal du
  bare sende aksjonærregisteroppgaven, slipper du resultatregnskap, balanse, skattemelding,
  fjorårets tall og noter, og daglig leder eller styreleder er ikke påkrevd. Alle tre er valgt
  fra start, som før. Self-hosted forhåndsvelger bare aksjonærregisteret når `config.yaml`
  ikke har regnskapstall.

### Endret

- Tomme, skjulte regnskapsseksjoner lagres ikke lenger som nuller. Seksjoner du har fylt inn,
  beholdes selv om du fjerner krysset for skjemaet som bruker dem.

## [1.16.2] - 2026-11-11

### Endret

- **JWT-signering og -validering bruker `joserfc` i stedet for `authlib`.** Nyere authlib (1.9)
  melder at `authlib.jose` er utdatert, og advarselen sto på stderr ved hvert CLI-kall.
  Maskinporten-assertionen, ID-portens `private_key_jwt` og valideringen av `id_token` (RS256,
  utsteder, mottaker, utløp, nonce og nøkkelrotasjon) virker som før, og valideringen har fått
  egne tester. `authlib` er ikke lenger en avhengighet.

## [1.16.1] - 2026-11-11

### Endret

- **De tre lengste XML- og rapportfunksjonene er delt opp.** Underskjemaet til Brønnøysund,
  næringsspesifikasjonen og tekstrapporten for skattemeldingen bygges nå av én funksjon per
  seksjon, med felles hjelpere for linjer og forekomstgrupper. Innsendingene er uendret:
  XML-en og rapporten er identiske med 1.16.0 for alle eksempel- og testconfiger.
- Tankestreken er tatt ut av overskriften i skattemeldingsrapporten og av titlene i
  notevedlegget til årsregnskapet.

## [1.16.0] - 2026-11-11

### Lagt til

- **Ett skjema for `config.yaml`.** Datamodellen i Wenche er nå den ene kilden til feltnavn,
  typer, standardverdier og beskrivelser: `wenche skjema` skriver ut et JSON Schema generert
  fra den, referansetabellene i dokumentasjonen og TypeScript-typen i webgrensesnittene er
  generert fra samme modell, og varselet om ukjente felt dekker nå hele fila, også toppnivået.
  Skjemaet avviser felt Wenche ikke kjenner, og kan kobles til editoren for fullføring og
  feilmerking (se referansen). Verktøy som lager `config.yaml`, som Bodil, kan validere mot det.

## [1.15.0] - 2026-11-11

### Endret

- **Årsverk i årsregnskapet følger noten.** `antallAarsverk` i skjemaet til Brønnøysund var
  alltid 0, uansett hva note 2 sa om antall ansatte. Nå leses `noter` inn på årsregnskapet og
  årsverk settes lik `noter.antall_ansatte`, og dry-run advarer når tallet er over 0 (lønn,
  arbeidsgiveravgift, a-melding og pensjon er utenfor det Wenche sender inn). For selskaper
  uten ansatte er XML-en uendret.
- **Opprydding.** Valgene som følger av
  Wenches scope (aksjeselskap, små foretak, ingen regnskapsfører, null årsverk) står nå som
  navngitte `SCOPE_*`-konstanter øverst i `wenche/brg_xml.py` i stedet for spredt i XML-malen.
  XML-en som sendes inn er uendret.
- Fem funksjoner med æøå i navnet er omdøpt til samme translitterering som resten av koden
  (`opprett_forespoersel`, `hent_forespoersel_status`, `opprett_endringsforespoersel`,
  `hent_forhaandsutfylt_med_id`). Bruker du dem fra egen Python-kode, må kallene oppdateres.
- `wenche importer-saft` overskriver ikke lenger en `config.yaml` som alt finnes uten
  `--overskriv`, siden det er nettopp de manuelt utfylte feltene som ville gått tapt.
- Driftsskriptene i `hosted/`: `mint_invite.py` krever at `HOSTED_INVITE_SECRET` og
  `HOSTED_PUBLIC_URL` er satt i stedet for å falle stille tilbake til dev-verdiene, og
  `hent_forhandsutfylt.py` skriver bare ut hele svaret fra Skatteetaten ved feil eller med
  `--vis-svar`. Invite-tokens signeres ett sted (`lag_invite_token`), også fra skriptene.
- Død kode og utdaterte kommentarer fjernet: ubrukt `kontakt_tekst` i hostet-konfigurasjonen,
  en ulest query-parameter i ID-porten-callbacken, to like grener i notegenereringen, og
  henvisninger til det gamle NiceGUI-grensesnittet og en «in-memory-sesjon» som ikke finnes
  (økten ligger i en signert cookie). Deploy-kommentarene i `fly.toml`, `fly.demo.toml` og
  `hosted/README.md` sier nå det som faktisk gjøres (`--remote-only --ha=false`, manuelt).

## [1.14.0] - 2026-11-11

### Lagt til

- **Vakt mot å miste utfyllingen ved fanebytte.** Bytter du fane med ulagrede endringer i
  Tall, spør Wenche først («Forlate uten å lagre?»). Før forsvant endringene stille; bare
  lukking av siden ble varslet.
- Lagring som feiler vises i skjemaet («Kunne ikke lagre» med årsaken). I hostet gir også
  utlogging som feiler og en tjeneste som ikke svarer en melding, i stedet for en stille
  innloggingsskjerm.
- `npm test`: vitest med 37 tester av det delte designsystemet og appene, også i CI.

### Endret

- **Tilgjengelighet.** Dialogene (bekreft innsending, Bodil-import, SAF-T-import, ulagrede
  endringer) er ekte dialoger med tittel, Escape, fokusfelle og fokus tilbake dit du var.
  Feilmeldinger annonseres for skjermlesere, appene har én hovedoverskrift, og aksjonær- og
  lånerader har stabile nøkler så feltene ikke blandes når en rad midt i lista fjernes.
- Ventingen på BankID-godkjenning i hostet stopper etter 15 minutter og ber deg sjekke
  manuelt, i stedet for å spørre Altinn i det uendelige fra en glemt fane.
- React 19 (fra 18) i begge webgrensesnittene.
- Internt: typet API-lag (`req<T>` med svar-typer som speiler backendens), delt header,
  banner og steg-overskrifter, skjemaet delt opp i felter, import-dialoger og aksjonærliste,
  hostet `App.tsx` delt i én fil per skjerm, og felles `tsconfig.base.json`.

## [1.13.0] - 2026-11-11

### Endret

- **Én config-leser for alle tre innsendingene** (`wenche/konfig.py`). Årsregnskapet,
  skattemeldingen og aksjonærregisteroppgaven leste config-en hver for seg, med ulik tvang av
  tall og datoer. Nå leses alt likt: organisasjonsnummer som tekst, stiftelsesår og
  regnskapsår som heltall, tomme felt fra skjemaet som 0. En seksjon som mangler eller en
  verdi som ikke lar seg lese gir én lesbar melding med feltnavnet: «Feil: ...» og exit 1 i
  CLI-en, et rettbart punkt (`ok: false`) i dry-run-svaret, og 422 i webgrensesnittene. Før
  kunne det bli en traceback eller HTTP 500.
- **`.env` leses ved oppstart, ikke ved import.** CLI-en og den lokale webserveren laster
  `~/.wenche/.env` og `.env` i arbeidsmappen når de starter. Å importere `wenche` som
  bibliotek endrer ikke lenger prosessens miljøvariabler.
- Miljøtabellen `wenche/miljoer.py` samler alle base-URL-er, Maskinporten-utstedere og
  Altinn-app-ID-er for prod og test. En ukjent `WENCHE_ENV` gir en feil i stedet for å bli
  behandlet som prod i deler av koden.
- Klientene mot Altinn og Skatteetaten deler én base (`wenche/klient.py`), og XML-byggerne
  deler avrundings- og formateringshjelperne i `wenche/xml_hjelp.py`. XML-en som sendes inn
  er uendret (verifisert byte for byte mot forrige versjon).
- Stiftelsesårkontrollen mot Enhetsregisteret bruker samme oppslag som forhåndsfyllingen.

## [1.12.0] - 2026-11-11

### Sikkerhet

- **Størrelsesgrense på forespørsler i begge webgrensesnittene.** Kroppen leses og parses før
  vaktene kjører, så uten grense kunne hvem som helst (i hostet: uten invitasjon) få serveren
  til å parse vilkårlig store dokumenter. Nå avvises kropper over 2 MB (SAF-T-filer over 1 MB)
  med 413 før noe leses, også når de sendes uten `Content-Length`.

### Endret

- **Ett web-lag for hostet og self-hosted** (`wenche/web/felles`). Dokumentgenerering,
  SAF-T-import, innsending og feilhåndtering fantes i to kopier som hadde driftet fra
  hverandre. Nå bygges begge appenes ruter av de samme fabrikkene, som bare tar auth
  (invite-vakt og vendor-creds mot brukerens egen innlogging) og test-org-byttet som parametre.
- Svarene fra dokument- og innsendings-endepunktene har pydantic-modeller (`FilerSvar`,
  `SkatteberegningSvar`, `ValideringSvar`, `InnsendingSvar`) og ligger i OpenAPI-skjemaet.
  JSON-en er uendret.
- Hostet: invite-vakten er en FastAPI-avhengighet på ruterne i stedet for et kall i hver
  handler, så et nytt endepunkt ikke kan glemme den. Vendor- og ID-porten-nøkkelen leses én
  gang, ikke for hvert kall.

### Rettet

- **Self-hosted: et ufullstendig Tall-steg ga HTTP 500 ved dokumentgenerering** (manglende
  resultatregnskap eller balanse). Nå gir det 422 med en melding som peker til Tall-steget,
  som i hostet.
- Self-hosted: en uventet feiltype under innsending gir en kontrollert 500 med melding og
  traceback i loggen, i stedet for en rå serverfeil.

## [1.11.0] - 2026-11-10

### Lagt til

- **`--ut-mappe` for dry-run i CLI-en.** `send-aarsregnskap`, `send-aksjonaerregister` og
  `send-skattemelding` med `--dry-run` skriver XML-filene til mappen du oppgir (standard:
  mappen du står i). Filene får rettigheter 0600, siden aksjonærregisteroppgaven inneholder
  fødselsnummer, og filnavnet bygges bare av bokstaver, sifre, punktum, bindestrek og
  understrek.
- **Lesbare feil i CLI-en.** Manglende config-fil, manglende eller ugyldige felt, avvist
  innlogging og feil fra Altinn eller Skatteetaten gir én melding («Feil: ...») og
  avslutningskode 1 i stedet for en traceback. Blokkerende valideringsfeil listes under
  «Validering mislyktes:».

### Endret

- **Feil fra Altinn og Skatteetaten er strukturerte.** Klientene melder feil som
  `MyndighetsFeil` med tjeneste, steg, HTTP-status og feilkode (nytt `wenche/feil.py`), i
  stedet for tekst mottakerne måtte tolke. Meldingen til brukeren navngir steget som feilet
  (for eksempel «under opplasting av data til Altinn») og tar aldri med svarkroppen fra
  myndigheten; den logges bare.
- **Fremdrift og advarsler går via `logging`** (loggeren `wenche`) i stedet for `print` fra
  kjernen. CLI-en viser dem på stderr. Den hostede tjenesten setter opp logging på INFO-nivå,
  og svarkropper fra myndighetene logges bare på DEBUG.
- Domenelaget (`aarsregnskap.send_inn`, `aksjonaerregister.send_inn`) validerer, sender og
  returnerer resultatet, og verken skriver filer, printer eller avslutter prosessen.
  Dry-run-filene lages av `bygg_filer` og skrives av CLI-en. `send-skattemelding` og
  `valider-skattemelding` bruker samme byggesteg som webgrensesnittet
  (`wenche.innsending.bygg_skattemelding`), så partsnummer, skjønnsfastsetting og
  innsendingsformål avgjøres ett sted.
- Én token-funksjon, `wenche.auth.hent_tokens`, bak `login`, `get_altinn_token` og
  SKD-variantene. De eldre navnene virker som før.
- Altinns feilkode AUTH-00004 (selskapet har allerede en systembruker) forklares i meldingen,
  i CLI-en og i webgrensesnittene.
- Fjernet ubrukt kode: `AltinnClient.hent_status` og `neste_prosesssteg`,
  `SkdSkattemeldingClient.hent_forhåndsutfylt` og `bygg_og_valider_konvolutt`.

### Rettet

- **Self-hosted: en avvist Maskinporten-innlogging under innsending ga HTTP 500** («Feil
  (HTTP 500)» i webgrensesnittet). Token-hentingen ligger nå innenfor feilhåndteringen, så
  svaret er en lesbar 502 med årsaken. Feilmeldingene tar ikke lenger med deler av
  svarkroppen fra Altinn eller Skatteetaten.
- **Hostet: feil fra Altinn ved opprettelse av systembruker-forespørsel ga HTTP 500** for alt
  annet enn «allerede opprettet» (AUTH-00004). Nå blir de en lesbar 502 med steget som
  feilet.
- `wenche registrer-system` leser `MASKINPORTEN_CLIENT_ID_TEST` når `WENCHE_ENV=test`, slik
  de andre kommandoene gjør.

## [1.10.3] - 2026-11-10

### Sikkerhet

- **Den lokale serveren avviser nå kall fra andre nettsteder.** `wenche` lytter på 127.0.0.1
  uten innlogging, og et nettsted du besøkte mens den kjørte, kunne sende forespørsler til den:
  opprette systembruker-forespørsler, skrive over nøkkel og oppsett, og (med DNS-rebinding) lese
  config-fila med aksjonærenes fødselsnummer. Serveren krever nå at vertsnavnet er loopback,
  avviser forespørsler med fremmed opprinnelse, og krever en egen header på alle endringskall,
  som webgrensesnittet setter selv.
- **Rollesjekken i hostet Wenche godtar bare daglig leder og styreleder.** Navnematchen mot
  Enhetsregisteret godtok alle aktive roller, også styremedlemmer, varamedlemmer, revisor og
  regnskapsfører, mens tilkoblingen uten ny BankID forutsetter de to første.
- **Invite- og overføringslenker bærer tokenet i URL-fragmentet** (`#invite=`, `#handoff=`).
  Fragmentet sendes aldri til serveren, og access-loggen i den hostede tjenesten er skrudd av,
  så tokenene kan ikke havne i logger. Eldre lenker med `?invite=` virker fortsatt.
- **Hemmeligheter og personopplysninger skrives med 0600 fra første byte** og byttes inn
  atomisk (token-cache, privat nøkkel, config, systembruker-tilstand), i stedet for å stramme
  rettighetene etter at fila er skrevet.
- **ID-porten:** nøkkelsettet (JWKS) hentes på nytt når ID-porten roterer nøkler og fornyes
  daglig, bare RS256 godtas, utløpstiden er påkrevd, og en avvist token gir en melding til
  brukeren i stedet for en serverfeil. Callbacken sender en feilkode, ikke fritekst, så ingen
  kan lage en lenke som viser en vilkårlig melding i banneret.
- **Demo-appen (offentlig, mot tt02) får samme vern som prod:** den nekter å starte uten egne
  hemmeligheter, setter `Secure` på sesjonscookien, og tillater ingen fremmede CORS-origins.
  Kriteriet er om `HOSTED_PUBLIC_URL` peker utenfor loopback, ikke bare `WENCHE_ENV=prod`.
- `.dockerignore` holder `config.yaml` og `config.dev.yaml` utenfor byggekonteksten som sendes
  til Flys builder ved deploy.
- Svar fra Skatteetaten parses med defusedxml, slik SAF-T-filer alt ble.
- Den private nøkkelen tas ikke med i `repr` av credentials-objektet.

### Rettet

- **Selskapsnavn med `&`, `<` eller `>` ga ugyldig XML til Brønnøysundregistrene.** Navn,
  organisasjonsnummer og signatar i årsregnskapets hovedskjema escapes nå, som i de andre
  skjemaene.

## [1.10.2] - 2026-11-09

### Rettet

- **Felt Wenche ikke kjenner, ble ignorert uten varsel.** Et beløp i et feilstavet felt,
  eller i et felt fra en nyere Wenche-versjon, forsvant fra innsendingen mens valideringen
  sa OK. Nå advarer Wenche om ukjente felt under `selskap`, `resultatregnskap`, `balanse`,
  `foregaaende_aar`, `skattemelding` og `aksjonaerer`, med full sti til hvert felt. De
  gyldige feltene utledes fra datamodellen, så listen følger modellen automatisk.
  Advarselen vises i valideringen av alle tre innsendingene i webgrensesnittet og i alle
  CLI-kommandoene som leser config, og stopper ikke innsendingen. En test kontrollerer at
  hvert felt skjemaet kan skrive, er kjent.

## [1.10.1] - 2026-11-09

### Rettet

- **Uforklart endring i egenkapitalen ble sendt uten varsel.** Wenche kontrollerte at
  balansen går opp, men ikke at endringen i egenkapitalen henger sammen med
  resultatregnskapet. Det årsresultat, innskudd og utbytte ikke forklarer, ble sendt som
  «annen endring i egenkapital» i skattemeldingen, og Skatteetaten reagerte først etter
  innsending. Nå gir `valider-aarsregnskap` og webgrensesnittet en advarsel med beløpet og
  de vanligste årsakene. Den bruker samme regnestykke som egenkapitalavstemmingen i
  næringsspesifikasjonen. Et typisk tilfelle er en config med et felt denne
  Wenche-versjonen ikke kjenner: beløpet forsvinner fra resultatet, men står igjen i
  balansen. Advarselen stopper ikke innsendingen.
  ([#191](https://github.com/olefredrik/Wenche/issues/191))

## [1.10.0] - 2026-11-09

### Rettet

- **Forlenget første regnskapsår ga feil skattemelding.** Wenche godtok et første
  regnskapsår på inntil 18 måneder (regnskapsloven § 1-7 andre ledd) og sendte da én
  skattemelding for hele perioden. Skattemeldingen skal leveres for hvert kalenderår, så
  stiftelsesåret fikk ingen skattemelding, og den neste dekket for lang periode. Wenche
  bygger årsregnskap og skattemelding fra samme periode, og støtter derfor ikke lenger
  forlenget første regnskapsår. Et selskap stiftet i løpet av året bruker et kort første
  regnskapsår fra stiftelsesdatoen til 31. desember, som før. En periode over to kalenderår
  stoppes nå med en forklaring, både for årsregnskapet og skattemeldingen, i
  webgrensesnittet og i CLI-en. Skattemeldingen kjørte ikke periodekontrollen i det hele
  tatt, så det er også rettet. ([#193](https://github.com/olefredrik/Wenche/issues/193))

## [1.9.0] - 2026-10-22

### Lagt til

- **Innsending for selskaper som er skjønnsfastsatt.** Leverer ikke selskapet skattemeldingen
  innen fristen, kan Skatteetaten skjønnsfastsette den. Skatteetaten avviste da en senere
  innsending fra Wenche, så selskapet kunne ikke levere via Wenche. Nå oppdager Wenche
  skjønnsfastsettingen når den henter skattemeldingen, forklarer at innsendingen blir en
  klage og ber om en egen bekreftelse før noe sendes. Klagen sendes med selskapets egne tall,
  slik Skatteetaten ber om. Gjelder webgrensesnittet (hostet og self-hosted),
  `send-skattemelding` og `valider-skattemelding`. Innsending for selskaper som ikke er
  skjønnsfastsatt er uendret. ([#180](https://github.com/olefredrik/Wenche/issues/180))

### Rettet

- **Kvitteringen etter innsending av skattemelding sa at den var levert.** Skattemeldingen er
  ikke levert før den er signert med BankID i Altinn. Webgrensesnittet viser nå «Venter på
  signatur» med lenken «Signer i Altinn», slik det allerede gjorde for årsregnskapet, og
  CLI-en sier det samme. Lenken til Altinn-innboksen sto før som «Instans-ID», og det var
  ingen instans-ID. Kvitteringen for årsregnskapet har fått samme overskrift.

## [1.8.0] - 2026-10-21

### Lagt til

- **Nytt valgfritt felt `utbytte_fra_andre_aksjer`** for utbytte fra selskaper som verken er
  datterselskap eller tilknyttet selskap, typisk en eierandel under 20 %. Wenche hadde bare
  `utbytte_fra_datterselskap`, så alt mottatt utbytte ble sendt til Brønnøysund som
  «Inntekt på investering i datterselskap og tilknyttet selskap». Nå står utbytte fra andre
  aksjer på linjen «Inntekt på andre investeringer». I skattemeldingen skattlegges det som
  før: samme kode (8090) og samme permanente forskjeller, og utbytte fra andre aksjer får
  alltid 3 %-sjablonen, også når utbyttet fra datterselskapet er helt fritatt. Config uten
  feltet gir samme innsending som før. Feltet finnes også i skjemaet.
  ([#188](https://github.com/olefredrik/Wenche/issues/188))
- **Advarsel når utbytte fra datterselskap står uten aksjer i datterselskap**, verken i år
  eller i fjor. Det tyder på at utbyttet hører hjemme under utbytte fra andre aksjer. Er
  eierandelen for fritaksmetoden 20 % eller mer, er det et tilknyttet selskap, og da gis
  ingen advarsel: aksjene står under andre aksjer, men utbyttet står på riktig linje.

### Endret

- **Gevinst ved realisasjon av aksjer står på linjen for annen finansinntekt i
  årsregnskapet.** Den ble sendt sammen med andre finansinntekter som «Annen renteinntekt»,
  men en gevinst er ingen renteinntekt. Summen av finansinntekter og skatten er uendret.

## [1.7.2] - 2026-10-20

### Rettet

- **Hostet Wenche: en ny invite for et annet selskap koblet ikke fra det gamle.** En
  nettleser som var koblet til ett selskap, og som så åpnet en invite-lenke eller valgte et
  annet selskap via ID-porten, forble koblet til det første selskapet, og appen viste og
  sendte inn for det. Nå fjernes den gamle koblingen når økten bindes til et annet selskap.
  Åpnes en invite på nytt for samme selskap, beholdes koblingen som før.

## [1.7.1] - 2026-10-20

### Endret

- **Demoen bruker en ny testorganisasjon i Skatteetatens testmiljø.** Den gamle
  demo-orgen ble skjønnsfastsatt maskinelt for 2025 i testmiljøet fordi skattemeldingen
  aldri ble levert, og da avviste Skatteetaten alle innsendinger fra demoen. Eksempeldataene
  i skjemaet peker nå på den nye orgen, med navn, adresse, stiftelsesår og aksjekapital slik
  de står i testmiljøets Enhetsregister.

## [1.7.0] - 2026-10-19

### Rettet

- **Aksjonærregisteroppgaven (RF-1086) ble sendt uten utbytte.** Wenche leste
  `utbytte_utbetalt` for hver aksjonær, men sendte både post 8 (selskapet) og post 21
  (aksjonæren) tomme. Selskaper som har delt ut utbytte, har dermed rapportert oppgaven uten
  utbyttet, og aksjonærene har trolig ikke fått det forhåndsutfylt i skattemeldingen. Nå
  rapporteres totalt utbytte og utbytte per aksje i post 8 med hendelsestype utbytte, og
  hver aksjonærs andel i post 21, med samme vedtakstidspunkt begge steder slik Skatteetaten
  krever. ([#177](https://github.com/olefredrik/Wenche/issues/177))

### Lagt til

- **Nytt felt `utbytte_vedtaksdato`**: datoen generalforsamlingen vedtok utbyttet. Påkrevd
  når det er utbetalt utbytte, og må ligge i inntektsåret. I webgrensesnittet vises feltet
  under aksjonærene så snart én av dem har fått utbytte. Wenche stopper innsendingen hvis
  aksjonærene har fått ulikt utbytte per aksje, siden Wenche rapporterer én aksjeklasse og
  postene da ikke ville gått opp.

## [1.6.1] - 2026-10-11

### Rettet

- **Eierandel på nøyaktig 90 % ga fullt utbyttefritak.** Unntaket fra 3 %-sjablonen i
  fritaksmetoden gjelder bare når selskapet eier *mer enn* ni tideler av aksjene (sktl.
  § 2-38 sjette ledd, jf. § 10-4). Wenche regnet 90 % som fullt fritatt. Nå gir 90 % eller
  lavere sjablonregelen, og bare over 90 % gir fullt fritak. Eierandelen kan oppgis med
  desimaler (for eksempel 90,5), med komma eller punktum. Før ble den kuttet til heltall.
  En eierandel utenfor 0-100 gir nå en lesbar feilmelding i stedet for en stille beregning.
- **Tallfelt med desimaler byttet til punktum under redigering.** 90,5 ble vist som 90.5
  når du klikket i feltet. Nå beholdes desimalkommaet. Når «Foreslå skattekostnad» feiler,
  fjernes også et eldre forslag, så «Sett inn» ikke står igjen ved siden av feilen.
- **Dokumentasjonen blandet balanselinjen og skattegrensen.** `andre_aksjer` var beskrevet
  som aksjer der eierandelen er under 90 %. Skillet mellom datterselskap og andre aksjer
  følger kontroll (normalt over 50 % av stemmene, rskl. § 1-3), ikke 90 %-grensen i
  fritaksmetoden.

## [1.6.0] - 2026-10-11

### Lagt til

- **SAF-T-importen leser gevinst (8074) og tap (8174) ved realisasjon av aksjer til de nye
  feltene**, og advarer om at fritaksmetoden ikke gjelder rentefond og aksjer i lavskatteland
  utenfor EØS. Importen advarer også om verdiendringer og nedskrivninger på finansielle
  eiendeler (8080, 8100, 8115), som fortsatt skattlegges fullt i Wenche.

### Rettet

- **Fritaksmetoden gjaldt bare utbytte, ikke gevinst og tap ved salg av aksjer.** En
  aksjegevinst måtte føres som andre finansinntekter og ble skattlagt fullt, og et aksjetap
  ble trukket fra, selv om gevinsten er skattefri og tapet ikke fradragsberettiget for
  aksjer innenfor fritaksmetoden (sktl. § 2-38). Finansposter har nå to valgfrie felt,
  `gevinst_ved_realisasjon_av_aksjer` og `tap_ved_realisasjon_av_aksjer`. Med fritaksmetoden
  på holdes de utenfor skattegrunnlaget, og næringsspesifikasjonen fører dem som 8074 og
  8174 med permanente forskjeller som forklarer differansen. Sjablonregelen på 3 % gjelder
  bare utbytte, så hele gevinsten er fritatt uansett eierandel. Årsregnskapet til
  Brønnøysund er uendret: beløpene rapporteres der sammen med andre finansinntekter og andre
  finanskostnader, som før. Config uten feltene gir samme resultat som før.

## [1.5.4] - 2026-10-11

### Rettet

- **Næringsspesifikasjonen sendte sekkepostene på spesifikke grupperingskoder.** Andre
  driftskostnader ble sendt som 6700 (regnskapstjenester), andre finansinntekter som 8050
  (annen renteinntekt), andre finanskostnader som 8160 (tap ved kursendring på valuta) og
  kortsiktige fordringer som 1500 (kundefordringer). Beløpene havnet dermed på en post som
  beskriver noe mer spesifikt enn det de er. Skatteetatens kodeliste for
  næringsspesifikasjonen har egne restkoder for disse, og Wenche sender nå 7700 (andre
  kostnader), 8079 (andre finansinntekter), 8179 (andre finanskostnader) og 1570 (andre
  kortsiktige krav/fordringer). Summene og avstemmingen er uendret.
- **SAF-T-importen leste kontanter og skattetrekk inn i feil linje.** Kontanter (1900) havnet
  i kortsiktige fordringer, mens linjen i årsregnskapet er bankinnskudd, kontanter o.l.
  Skattetrekk og andre trekk (2600) havnet i annen kortsiktig gjeld og ble sendt som 2990,
  selv om 2600 er koden næringsspesifikasjonen bruker for skyldige offentlige avgifter.
  Importen leser nå 1900 som bankinnskudd og 2600 som skyldige offentlige avgifter.
- **SAF-T-importen advarer nå om flere poster uten egen linje.** Aksjer, fond, obligasjoner og
  andre finansielle instrumenter i omløpsmidlene (1800, 1810, 1830, 1840, 1880, 1895), utsatt
  skatt (2120) og egne aksjer (2010) har ingen egen linje i Wenche. De havnet i henholdsvis
  kortsiktige fordringer, andre langsiktige lån og annen egenkapital uten at importen sa fra.
  Beløpet blir fortsatt liggende der, men importen gir nå samme type advarsel som for
  investeringer uten egen linje, slik at du kan kontrollere og rette tallene selv.
- **SAF-T-importen mistet saldo på kontoer den ikke kunne plassere, uten å si fra.** En konto
  med en grupperingskategori importen ikke håndterer (for eksempel varekostnad), eller uten
  grupperingskode, havnet ingen steder, og tallene ble for lave uten advarsel. Importen gjør nå
  en sumkontroll og advarer med konto-ID-ene og summen av saldoene som ikke er med, slik at du
  kan rette tallene selv. Disponering av årsresultatet (`NA` og `resultatDisponeringForSAF-T`)
  gir fortsatt ingen linje og ingen advarsel, siden motposten står i egenkapitalen.
- **En SAF-T-fil helt uten grupperingskoder ga et nullregnskap.** Eldre filer (versjon 1.10 og
  1.20) har ofte bare `StandardAccountID`. Importen stopper nå med en forklaring om at Wenche
  trenger `GroupingCategory` og `GroupingCode`, i stedet for å fylle skjemaet med nuller.

### Lagt til

- **SAF-T-importen leser versjonen filen oppgir.** Versjon 1.10 til 1.40 leses som før. En
  ukjent versjon leses også, men gir en advarsel om å kontrollere tallene. SAF-T 1.40, som er
  påkrevd fra regnskapsår som starter 1. januar 2027, er testet med en fil som bruker de nye
  elementene i skjemaet.

## [1.5.3] - 2026-10-02

### Rettet

- **SAF-T-importen leste lån til konsernselskap som aksjer i datterselskap.** Grupperingskode
  1320 er lån til foretak i samme konsern, men importen la beløpet sammen med 1313 som
  investering i datterselskap. Lånet ble derfor sendt som 1313 i næringsspesifikasjonen og
  ført som investering i datterselskap i årsregnskapet. Hadde selskapet ingen
  datterselskapsaksjer i tillegg, ble det også merket som morselskap. Importen leser nå 1320
  som en langsiktig fordring, og beløpet sendes som 1390 (andre langsiktige fordringer).
- **SAF-T-importen advarer nå om investeringer uten egen linje.** Investeringer i tilknyttede
  selskap (1331, 1332), datter- og konsernselskap med deltakerfastsetting (1312) og
  obligasjoner (1360) har ingen egen linje i Wenche, og havnet i langsiktige fordringer uten
  at importen sa fra. Beløpet blir fortsatt liggende der, men importen gir nå samme advarsel
  som for immaterielle eiendeler og varige driftsmidler, slik at du kan kontrollere og rette
  tallene selv.

## [1.5.2] - 2026-10-02

### Rettet

- **SAF-T-importen leste utbytte, aksjer i datterselskap og overkurs fra feil koder.**
  Importen så etter grupperingskodene 8040, 1300 og 2030, mens Skatteetatens kodeliste for
  næringsspesifikasjonen bruker 8090 (utbytte), 1313 (investeringer i datter- og
  konsernselskap) og 2020 (overkurs). 8040 og 1300 finnes ikke i listen, og 2030 er annen
  innskutt egenkapital. Utbyttet havnet derfor i andre finansinntekter, der
  fritaksmetoden ikke virker, aksjene i langsiktige fordringer og overkursen i annen
  egenkapital. Importen bruker nå de samme kodene som næringsspesifikasjonen. Annen innskutt
  egenkapital (2030) følger fortsatt overkursen, siden den er innskutt og ikke opptjent. Har du
  importert en SAF-T-fil med utbytte tidligere, bør du sjekke at utbyttet står som utbytte fra
  datterselskap og ikke som andre finansinntekter.

## [1.5.1] - 2026-08-28

### Rettet

- **En utbetaling av fjorårets avsetning kunne stemple et egenkapitalfall som utbytte.**
  Skatteetaten har bekreftet at når utbyttet er avsatt i årsregnskapet for ett år og utbetalt
  det neste, skal avstemmingen for utbetalingsåret ikke inneholde noen utbyttepost: egenkapitalen
  falt i avsetningsåret, og utbetalingen gjør bare opp en gjeldspost. Omklassifiseringen så bare
  på utbetalt utbytte, så falt egenkapitalen i utbetalingsåret av en annen grunn, ble nedgangen
  rapportert som tilleggsutbytte opp til det utbetalte beløpet. Fjorårets balanse forteller nå
  hvor mye av utbetalingen som gjør opp en tidligere avsetning, og bare beløp utover den kan
  være en utdeling vedtatt i år. Tilfellet krevde både en utbetalt avsetning fra i fjor og et
  egenkapitalfall av en annen grunn i samme år; avsetter selskapet også i inneværende år, tar
  årets avsetning hele nedgangen først.

## [1.5.0] - 2026-08-28

### Lagt til

- **Avsatt utbytte kan nå oppgis, og rapporteres riktig.** Wenche hadde ingen post for avsatt
  utbytte, så et selskap som følger aksjelovens normalsti (styret foreslår utbyttet, forslaget
  avsettes i årets regnskap, og generalforsamlingen godkjenner regnskapet med avsetningen) måtte
  føre det som annen kortsiktig gjeld. Det nye, valgfrie feltet
  `balanse.egenkapital_og_gjeld.kortsiktig_gjeld.avsatt_utbytte` gir avsetningen sin egen plass:
  kode `2800` i næringsspesifikasjonen, og den egne utbyttelinjen i årsregnskapets underskjema.
  SAF-T-importen leser konto `2800` inn i feltet, der beløpet før havnet i annen kortsiktig gjeld.
  Tomt eller 0 gir samme innsending som før.

### Rettet

- **Et avsatt utbytte havnet i samleposten Skatteetaten har avvist.** Egenkapitalavstemmingen ga
  bare utbetalt utbytte en utbyttekode. For et selskap som avsetter utbyttet er utbetalingen null
  i avsetningsåret, mens egenkapitalen faller med det avsatte beløpet, så nedgangen ble stående i
  «andre negative endringer i egenkapital». Årets avsetning føres nå som
  `avsattEllerForventetUtbytte`, og går foran utbetalingen: et selskap som deler ut hvert år
  betaler fjorårets avsetning og avsetter årets i samme regnskapsår, og det er bare avsetningen
  som reduserer egenkapitalen. En utbetaling av en tidligere avsetning gjør opp en gjeldspost.
- **Advarselen om fri egenkapital var blind for avsetninger.** En avsetning er en utdeling etter
  aksjeloven § 8-1 og er allerede trukket fra annen egenkapital, så den kan gjøre fri egenkapital
  negativ helt alene. Den gikk stille gjennom fordi sjekken bare så på utbetalt utbytte.
- **Egenkapitalnoten trakk utbetalingen i stedet for avsetningen.** Er utbyttet avsatt, viser noten
  nå avsetningen, slik at den stemmer med balansen og ikke trekker samme beløp to ganger.

## [1.4.0] - 2026-08-28

### Lagt til

- **Et selskap stiftet ved tinginnskudd kan nå oppgi det.** Egenkapitalavstemmingen rapporterte
  hele økningen i innskutt egenkapital som kontantinnskudd i første regnskapsår. Det stemmer for
  et lite AS stiftet med penger, men ikke for et holdingselskap stiftet ved at aksjer i et annet
  selskap skytes inn, som er en vanlig måte å etablere en holdingstruktur på. Det nye, valgfrie
  feltet `selskap.tinginnskudd_ved_stiftelse` oppgir tingdelen i kroner, og kontantinnskuddet
  blir resten av økningen, slik at en stiftelse med både penger og ting kan rapporteres riktig.
  Tomt eller 0 gir samme innsending som før. Feltet gjelder bare første regnskapsår: bæres en
  konfigurasjon videre til senere år, gir det en advarsel om at det ignoreres, ikke en feil.
  Wenche stopper innsendingen hvis tinginnskuddet er negativt eller større enn økningen i
  innskutt egenkapital, siden det er en oppdeling av innskuddet og ikke et beløp i tillegg.

### Endret

- **Utbetalt utbytte får sin egen kode i egenkapitalavstemmingen.** Utbyttet havnet tidligere i
  samleposten «andre negative endringer i egenkapital», fordi Wenche ikke kunne vite hvilken
  utbyttekode som gjaldt. Skatteetaten har nå avklart begge deler: samleposten skal ikke brukes
  ved utdeling av utbytte, og koden følger grunnlaget for vedtaket. `tilleggsutbytte` er utdeling
  i løpet av året basert på sist godkjente årsregnskap, mens `ekstraordinaertUtbytte` forutsetter
  en mellombalanse. Det første er Wenches tilfelle, og regelen utledes av tall Wenche allerede
  har, uten at brukeren må klassifisere vedtaket juridisk. Bare den delen av
  egenkapitalnedgangen utbetalingen faktisk dekker blir omklassifisert: resten blir liggende i
  samleposten, og et utbytte større enn nedgangen gir ingen motpost. Summene i avstemmingen er
  uendret. Uten utbetalt utbytte er innsendingen uendret.

  Egenkapitalendringstypen inngår ikke i noen maskinell kontroll hos Skatteetaten, så verken
  den gamle eller den nye koden gir avvik ved validering. Kodene enumereres heller ikke i
  XSD-en, så lokal validering kan ikke fange en ugyldig kode. Kodelisten
  `2025_egenkapitalendringstype` er derfor sjekket inn som testfixtur, med krav om at hver kode
  Wenche kan sende finnes der, er gyldig for kombinasjonen Wenche sender, og ligger på riktig
  side av avstemmingen.

### Rettet

- **SAF-T-importen sa ikke fra når et anleggsmiddel ikke kunne rapporteres presist.**
  Immaterielle eiendeler (utvikling, konsesjoner, utsatt skattefordel, goodwill) og varige
  driftsmidler ble lagt inn under langsiktige fordringer og rapportert til Skatteetaten som
  «andre langsiktige fordringer», uten at brukeren kunne se det. Importen sier nå hvilke
  grupperingskoder det gjelder, hvor mye det er, og hvilken kode beløpet får, slik at tallene
  kan rettes. Beløpet blir liggende der det ligger, siden balansen må gå opp.

## [1.3.1] - 2026-08-20

### Rettet

- **En avvist grupperingskode sa ikke hvor koden kom fra.** Skatteetaten sjekker kodene i
  næringsspesifikasjonen mot kodeliste `2025_resultatregnskapOgBalanse`, og en ukjent kode gir
  et blokkerende avvik (`UgyldigKodelisteverdi`) som stopper innsendingen før noe er sendt.
  Wenche kan ikke fange det lokalt, siden XSD-en ikke lister opp gyldige kodeverdier. Feilen
  navnga koden, men ikke hvor den kom fra, og for en bruker som har fått konfigurasjonen fra
  regnskapssystemet sitt var det et tall uten opphav. Feilteksten forklarer nå at koden kommer
  fra `naeringsspesifikasjon.poster`, at kodelisten for rapportering er grovere enn en vanlig
  kontoplan, og at seksjonen kan fjernes for å bruke Wenches standardfordeling.
- **Den egne kodefordelingen var usynlig i skjemaet.** Listen har ingen egne skjemafelt, så den
  fulgte med en importert `config.yaml` uten at noen så den. Skjemaet viser den nå som en
  skrivebeskyttet merknad under Skattemelding, med antall poster og en knapp for å gå tilbake
  til Wenches standardkoder.

## [1.3.0] - 2026-08-20

### Lagt til

- **Regnskapssystemer kan nå bevare de eksakte grupperingskodene i næringsspesifikasjonen.**
  Wenches forenklede modell samler flere offisielle koder i én standardkode, så et system som
  allerede har fordelt saldoene riktig mistet fordelingen på vei til Skatteetaten. Aksjer i et
  tilknyttet selskap (`1320`) ble rapportert som aksjer i datterselskap (`1313`), overkursfond
  (`2030`) som `2020`, og lån til foretak i samme konsern (`1370`) som andre langsiktige
  fordringer (`1390`). Den nye, valgfrie seksjonen `naeringsspesifikasjon.poster` lar en
  integrasjon oppgi kodene selv. Feltet er en integrasjonsflate: det vises ikke i
  webgrensesnittet, og manuell bruk trenger det ikke. Se `docs/referanse.md`.

  Listen valideres fail-closed. Hver post må ha kjent kategori, firesifret kode, endelig
  numerisk beløp og unik kombinasjon av kategori og kode, og hver kategorisum må avstemme mot
  resultatregnskapet og balansen før XML-en bygges. En ufullstendig liste kan derfor ikke gi en
  stille delvis innsending, og listen kan aldri endre totalsummene. Verifisert mot
  Skatteetatens testmiljø i to varianter, begge `validertOK` uten nye avvik mot baseline.

  Uten seksjonen er innsendingen byte-identisk med før.

### Rettet

- **Skattemeldingen krevde både daglig leder og styreleder.** Det var strengere enn resten av
  Wenche, som allerede godtar at et passivt selskap mangler daglig leder, og strengere enn
  veiledningen i webskjemaet om å fylle inn minst én representant. Nå kreves minst én av dem,
  og mangler begge er det fortsatt en blokkerende og lesbar feil.

### Endret

- Kodefordelingen i næringsspesifikasjonen er samlet ett sted i stedet for å ligge spredt på
  16 steder inne i generatoren. Ingen endring i XML-en som sendes inn.

## [1.2.3] - 2026-08-15

### Rettet

- **Import av en `config.yaml` med regnskapsperiode brakk innsendingen.** YAML-leseren i
  skjemaet tolket en naken `2025-10-24` som et tidspunkt og gjorde den om til
  `2025-10-24T00:00:00.000Z`. Datofeltet i skjemaet avviser den formen og ble stående blankt,
  mens verdien lå igjen under panseret, så innsendingen stoppet med «`2025-10-24T00:00:00.000Z`
  er ikke en gyldig dato» om en dato brukeren aldri hadde skrevet. Datoer leses nå som ren
  tekst og kommer uendret gjennom hele veien, både fordi YAML-leseren er oppgradert og fordi
  Wenche nå ber om et minimalt skjema i stedet for å stole på bibliotekets standardvalg.
  Rammet `regnskapsstart`, `regnskapsslutt` og `selskap.stiftelsesdato`, altså feltene som kom
  i 1.2.0, ved import fra både Bodil og en tidligere Wenche-config. Self-hosted bruk via
  kommandolinjen var ikke rammet, siden den leser `config.yaml` direkte.
- Datofelt godtar nå også et tidspunkt (`2025-10-24T00:00:00.000Z`) og leser datodelen av det.
  Årsaken over er fjernet, men en config som allerede er lagret med den formen skal kunne
  sendes inn i stedet for å måtte rettes for hånd.

### Sikkerhet

- Oppdatert `js-yaml` (4.3.0 til 5.3.0), som leser `config.yaml` i nettleseren når du
  importerer fra Bodil. Den gamle versjonen kunne bruke svært lang tid på en fil med visse
  `!!omap`-strukturer (GHSA-5p4m-2wfm-xmqj), og rettelsen ble ikke gjort tilgjengelig for
  4.x-serien. Filen leses kun i nettleseren din, så en slik fil kunne ikke påvirke andre
  brukere eller den hostede tjenesten. Wenche leser i tillegg nå YAML med et minimalt
  skjema, så den aktuelle strukturen avvises i stedet for å tolkes.
- Oppdatert `nanoid`, som kun brukes når prosjektet bygges, ikke av ferdig installert Wenche.

## [1.2.2] - 2026-08-15

### Rettet

- **Aksjonærregisteroppgaven oppgav fortsatt 1. januar som stiftelsestidspunkt.** 1.2.0 sa at
  den eksakte datoen nå brukes, og halve veien stemte: Enhetsregister-oppslaget sluttet å
  kaste bort dag og måned, så datoen havnet riktig i konfigurasjonen. Men RF-1086 leser
  konfigurasjonen sin gjennom en egen vei som aldri plukket den opp igjen, så oppgaven
  rapporterte 1. januar i stiftelsesåret uansett. Et selskap stiftet 24. oktober oppgav altså
  feil stiftelsestidspunkt på de nyutstedte aksjene. Endringsloggen for 1.2.0 var på dette
  punktet mer optimistisk enn koden.

### Endret

- De tre config-leserne (årsregnskap, skattemelding og aksjonærregister) har nå en
  regresjonsvakt som sammenligner dem mot hverandre på en konfigurasjon der alle valgfrie felt
  er fylt ut. Testene sammenlignet før hver leser med seg selv, og fanget derfor ikke at et
  nytt felt bare ble lagt til i én av dem. Det er samme årsak som lå bak både denne rettelsen
  og periodefeilen i 1.2.1, og vakten feiler nå på begge.
- Definisjonen av «første regnskapsår» bor nå ett sted, som `Aarsregnskap.er_foerste_regnskapsaar`,
  i stedet for i to kopier. Ingen endring i XML-en som sendes inn.

## [1.2.1] - 2026-08-15

### Rettet

- **Egenkapitalavstemmingen la hele endringen i egenkapitalen på årets resultat.** Wenche
  regnet ut utgående minus inngående egenkapital og døpte hele nettobeløpet til «årets
  overskudd» eller «årets underskudd» etter fortegnet. Skatteetaten krysssjekker den posten
  mot årsresultatet i resultatregnskapet, og svarte med avviket «Det er avvik mellom
  årsresultat og årets overskudd eller årets underskudd i egenkapitalavstemmingen» for alle
  selskaper der de to ikke var like. I praksis gjaldt det alle som hadde betalt utbytte, alle
  med tomme fjorårstall, og alle nystiftede selskaper; bare et helt hvilende selskap slapp
  unna. For et selskap stiftet i året ble aksjekapitalen på 30 000 minus et underskudd på
  6 500 rapportert som et overskudd på 23 500, altså en uriktig opplysning og ikke bare et
  avvik. Avstemmingen bygges nå av separate poster: stiftelsesinnskudd, årets resultat, og en
  eventuell rest som modellen ikke kan klassifisere nærmere. Verifisert mot Skatteetatens
  testmiljø: de tre tilfellene over går nå gjennom uten merknader.

- **Regnskapsperioden nådde ikke skattemeldingen.** `regnskapsstart` og `regnskapsslutt` kom
  inn i 1.2.0, men skattemeldingen leser konfigurasjonen sin gjennom en egen vei som ikke ble
  oppdatert. Næringsspesifikasjonen oppgav derfor fortsatt 1. januar til 31. desember selv om
  perioden var fylt ut, mens årsregnskapet til Brønnøysund fikk den riktige. Et selskap
  stiftet i oktober rapporterte dermed en periode som startet ni måneder før det fantes.

Begge rapportert og rettet i [#156](https://github.com/olefredrik/Wenche/pull/156).

## [1.2.0] - 2026-08-05

### Rettet

- Årsregnskapet manglet **skattekostnad som egen linje** før årsresultatet, slik
  regnskapsloven § 6-1 krever. Modellen regnet resultat før skatt som årsresultat direkte,
  altså implisitt skattekostnad 0. Det gikk bra for et selskap uten skattepliktig inntekt,
  men et passivt holdingselskap med renteinntekt (eller 3 %-tillegget på fritatt utbytte) har
  en reell skattekostnad. Årsresultatet ble da rapportert for høyt til både Brønnøysund og
  Skatteetaten, og balansen hadde ingen riktig plass til skattegjelden.

- Næringsspesifikasjonen tilbakefører nå skattekostnaden som permanent forskjell
  (`positivSkattekostnad`). Skatteetaten utleder sitt eget skattemessige resultat fra
  årsresultatet pluss permanente forskjeller, så uten tilbakeføringen ville et selskap med
  skattekostnad fått «Ugyldig innsending» med avvik i næringsopplysningene. Verifisert mot
  Skatteetatens testmiljø.
- **Utbytte som er fritatt etter fritaksmetoden ble oppgitt som skattepliktig inntekt** i
  næringsspesifikasjonen. Skattegrunnlaget var dermed brutto utbytte, selv om bare
  3 %-sjablonen (eller ingenting, ved eierandel fra 90 %) faktisk er skattepliktig. Utbyttet
  tilbakeføres nå som permanent forskjell, og den skattepliktige delen legges til igjen, slik
  at skattegrunnlaget stemmer med skatteberegningen. Sammen med skattekostnad-linjen var dette
  en innsending som påsto et skattegrunnlag som ikke stemte med sin egen skattekostnad.
- Et selskap med regnskapsmessig overskudd men skattemessig underskudd (fritatt utbytte og
  fradragsberettigede kostnader) mistet underskuddet til fremføring, fordi underskuddet ble
  regnet av regnskapets resultat i stedet for det skattepliktige. Nå føres det riktig.
- Skattemessig resultat oppgis nå også når det er 0, så lenge det er poster i
  resultatregnskapet. Et holdingselskap med bare fritatt utbytte har legitimt 0 i
  skattepliktig inntekt, og Skatteetaten savnet påstanden. Helt hvilende selskap er uendret.

- **Regnskapsperioden var hardkodet til 1. januar til 31. desember.** Et selskap stiftet sent
  på året kan ha et forlenget første regnskapsår på inntil 18 måneder (regnskapsloven § 1-7
  andre ledd), og rapporterte da en periode som ikke var den faktiske, både til Brønnøysund og
  Skatteetaten. Tallene var riktige, men periodeangivelsen er en del av det signerte
  regnskapet. Perioden kan nå oppgis med `regnskapsstart` og `regnskapsslutt`; står de tomme,
  er den fortsatt hele kalenderåret. Skatteetaten godtar en periode over 12 måneder, verifisert
  mot testmiljøet.
- Aksjonærregisteroppgaven oppgav 1. januar som stiftelsesdato for alle selskap, fordi
  Enhetsregister-oppslaget kastet bort dag og måned. Den eksakte datoen brukes nå.

### Endret

- SAF-T-importen leser nå skattekostnaden (kontoserie 83xx) inn i den nye linjen. Den falt
  tidligere ut av importen, slik at balansen ikke gikk opp for et selskap med skattepliktig
  inntekt. Betalbar skatt (konto 2500 og 2510) havner nå på egen linje i balansen i stedet
  for i skyldige offentlige avgifter. Summen av kortsiktig gjeld er uendret.

### Lagt til

- Feltet `skattekostnad` under `resultatregnskap` og `betalbar_skatt` under
  `balanse.egenkapital_og_gjeld.kortsiktig_gjeld`. Begge er 0 som standard, så et regnskap
  uten skattepliktig inntekt gir nøyaktig samme innsending som før.
- Knappen «Foreslå skattekostnad» i Tall-steget regner ut 22 % av skattepliktig inntekt
  (etter fritaksmetoden og fremført underskudd) og viser den som forslag. Forslaget føres
  aldri automatisk: du fører selv tallet du signerer på.
- Sammendraget for skattemeldingen kontrollerer ført skattekostnad mot beregningen, og sier
  fra hvis skatten er beregnet men ikke ført, eller hvis de to spriker. Valideringen av
  årsregnskapet varsler også hvis en ført skattekostnad ikke har en motpost i balansen.

## [1.1.1] - 2026-07-29

### Sikkerhet

- Oppdatert `js-yaml` (4.2.0 til 4.3.0), som er bundlet i webgrensesnittet og leser
  `config.yaml` når du importerer fra Bodil. Den gamle versjonen kunne bruke svært lang tid på
  en fil med visse nøstede `<<`-referanser, slik at nettleserfanen ble hengende. Filen leses
  kun i nettleseren din, så en slik fil kunne ikke påvirke andre brukere eller den hostede
  tjenesten.
- Oppdatert `postcss` (8.5.15 til 8.5.24), som kun brukes når prosjektet bygges, ikke av
  ferdig installert Wenche.

### Lagt til

- Sikkerhetspolicy (`SECURITY.md`) som beskriver hvordan sårbarheter rapporteres privat, hva
  som er i og utenfor scope, og hvilke regler som gjelder for testing. README lenker til den.

### Rettet

- Lenkene til `LICENSE` og `hosted/README.md` i README var relative, og virket derfor bare på
  GitHub. På PyPI ga de 404. Nå er de absolutte.

## [1.1.0] - 2026-07-15

### Rettet

- Tallfeltene i skjemaet starter nå blanke i stedet for å være forhåndsutfylt med `0`, og du
  kan tømme et felt helt uten at nullen spretter tilbake. Lagrede verdier (også et bevisst `0`)
  vises som før. Ved innsending fylles blanke påkrevde felt til `0`, så payloaden til
  myndighetene er uendret.

### Endret

- Beløps- og tallfelt viser tusenskille (`1 000 000`) når feltet ikke er i fokus, så det er
  lettere å lese av at tallet er riktig. Formateringen er kun visning; SAF-T-/Bodil-import,
  skjembygging og innsending bruker samme rene tall som før.

## [1.0.3] - 2026-07-07

### Rettet

- Systembruker-tilkoblingen svarer nå med en lesbar melding hvis Altinn avviser med AUTH-00004
  («existing SystemUser tied to the given System-Id»), i stedet for en rå «HTTP 500». Selve
  årsaken til at feilen oppsto ble fjernet i 1.0.2 (paginering); dette er et ekstra sikkerhetsnett
  slik at en tilsvarende Altinn-avvisning fra en annen årsak gir brukeren en forståelig beskjed.

## [1.0.2] - 2026-07-07

### Rettet

- `hent_systembrukere` følger nå pagineringen fra Altinn (`links.next`) og henter alle
  sidene. Tidligere ble bare de første 50 systembrukerne hentet, så kunde nr. 51 og utover
  ble usynlig for gjenkjennings-sjekken ved ny tilkobling. Resultatet var at en kunde som
  allerede hadde godkjent Wenche med BankID fikk «HTTP 500» (AUTH-00004 fra Altinn) i stedet
  for å bli koblet til. Rammet både den hostede tjenesten og self-hosted-oppsettet.

## [1.0.1] - 2026-07-01

### Endret

- Den hostede tjenesten dvaler nå med `suspend` i stedet for `stop`. En maskin som har
  sovet våkner da på under et sekund i stedet for rundt to sekunders kaldstart, så en
  bruker som tar seg tid til å fylle ut skjemaet ikke merker pausen. Kostnadsprofilen er
  praktisk talt uendret.

### Fjernet

- Fjernet en keep-alive-heartbeat i den hostede webappen. Den kunne uansett ikke hindre
  Fly i å dvale og ga ingen reell effekt.

## [1.0.0] - 2026-06-26

Første stabile utgave. Wenche har sendt inn årsregnskap, skattemelding og
aksjonærregisteroppgave i produksjon for flere selskaper, og kjernen ansees stabil.
Tidligere 0.x-utgaver finnes i git-historikken og under [releases](https://github.com/olefredrik/Wenche/releases).

### Støttet

- **Aksjonærregisteroppgave** (RF-1086) til Skatteetaten.
- **Skattemelding for AS** med næringsspesifikasjon, for inntektsår 2025 og senere.
- **Årsregnskap** til Brønnøysundregistrene.
- Maskinporten-autentisering med selvgenerert RSA-nøkkelpar, uten virksomhetssertifikat.
- Self-hosted webgrensesnitt (kommandoen `wenche`) og en hostet variant på wenche.cloud.
- Forhåndsfyll av tall fra [Bodil](https://github.com/olefredrik/Bodil) eller via SAF-T-import.

### Målgruppe

Enkle aksjeselskaper uten ordinær drift: passive holdingselskaper og hvilende
småaksjeselskaper, det vil si selskaper uten ansatte, varelager, konsernregnskapsplikt
eller revisorkrav. Wenche er et innsendingsverktøy, ikke en regnskapsfører, og forutsetter
at tallene finnes fra før.
