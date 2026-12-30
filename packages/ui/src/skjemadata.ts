// Rene funksjoner over config-objektet: lese og skrive punkt-stier, normalisere før lagring,
// oppsummere til bekreft-modalen. Ingen React her, så de kan testes rett fram (vitest).
import {
  ALLE_INNSENDINGER,
  BALANSE_EIENDELER,
  BALANSE_EK_GJELD,
  SEKSJONER,
  gjelder,
  paakrevdeTallfelt,
  type Innsendingstype,
} from "./felter";
import type { Config } from "./typer";

export interface Aksjonaer {
  navn: string;
  fodselsnummer: string;
  // Bare for selskaper. Mangler helt på personer, så configen deres er som før.
  organisasjonsnummer?: string;
  // Tallfeltene kan stå tomme ("") under redigering, så brukeren slipper å slette en ledende 0.
  // Normaliseres til tall ved lagring (se normaliserForLagring).
  antall_aksjer: number | "";
  aksjeklasse: string;
  utbytte_utbetalt: number | "";
  innbetalt_kapital_per_aksje: number | "";
}

export const AKSJONAER_TALLFELT = [
  "antall_aksjer",
  "utbytte_utbetalt",
  "innbetalt_kapital_per_aksje",
] as const;

export function tomAksjonaer(): Aksjonaer {
  return {
    navn: "",
    fodselsnummer: "",
    antall_aksjer: "",
    aksjeklasse: "ordinære",
    utbytte_utbetalt: "",
    innbetalt_kapital_per_aksje: "",
  };
}

export type Aksjonaertype = "person" | "selskap";

// Typen utledes av hvilket nummer som er i bruk, så config.yaml trenger ikke et eget felt for den.
export function aksjonaertype(a: Aksjonaer): Aksjonaertype {
  if (a.organisasjonsnummer) return "selskap";
  return a.organisasjonsnummer === "" && !a.fodselsnummer ? "selskap" : "person";
}

// Bytter type og tømmer det andre nummeret: Skatteetaten avviser aksjonærer med begge.
export function medAksjonaertype(a: Aksjonaer, type: Aksjonaertype): Aksjonaer {
  if (type === aksjonaertype(a)) return a;
  if (type === "selskap") return { ...a, fodselsnummer: "", organisasjonsnummer: "" };
  const person = { ...a };
  delete person.organisasjonsnummer;
  return person;
}

export function hent(obj: Config | null | undefined, path: string): unknown {
  return path.split(".").reduce<unknown>((o, k) => (o == null ? undefined : (o as Config)[k]), obj);
}

export function sett(obj: Config, path: string, value: unknown): Config {
  const keys = path.split(".");
  const ny: Config = { ...obj };
  let cur: Config = ny;
  for (let i = 0; i < keys.length - 1; i++) {
    cur[keys[i]] = { ...(cur[keys[i]] ?? {}) };
    cur = cur[keys[i]];
  }
  cur[keys[keys.length - 1]] = value;
  return ny;
}

// Tomt tallfelt ("", null, NaN) → true. Valgfrie felt får stå tomme (kjernen tolererer dem),
// men påkrevde felt og aksjonær-tall må gjøres om til 0 før innsending.
export function erTomtTall(v: unknown): boolean {
  return v === "" || v == null || (typeof v === "number" && Number.isNaN(v));
}

// Gjør blanke påkrevde tallfelt om til 0 rett før lagring/innsending, slik at payloaden er
// identisk med den gamle (der feltene alltid var 0). Rører ikke valgfrie felt eller tekst, og
// heller ikke felt de valgte skjemaene ikke trenger: et skjult regnskap skal ikke bli nuller.
export function normaliserForLagring(
  config: Config,
  valgte: Innsendingstype[] = ALLE_INNSENDINGER,
): Config {
  let c = utenTommeSkjulteSeksjoner(config, valgte);
  for (const key of paakrevdeTallfelt(valgte)) if (erTomtTall(hent(c, key))) c = sett(c, key, 0);
  const aksjonaerer = ((config?.aksjonaerer ?? []) as Aksjonaer[]).map((a) => {
    const na: Aksjonaer = { ...a };
    for (const f of AKSJONAER_TALLFELT) if (erTomtTall(na[f])) na[f] = 0;
    return na;
  });
  return { ...c, aksjonaerer };
}

// Sann når alt under en verdi er blankt: tomme tall/tekst, false eller tomme objekter.
function heltBlank(v: unknown): boolean {
  if (v && typeof v === "object" && !Array.isArray(v)) return Object.values(v).every(heltBlank);
  return v === false || erTomtTall(v);
}

// En seksjon de valgte skjemaene ikke trenger, og som brukeren aldri har fylt inn (typisk
// resultat/balanse fra det tomme startskjemaet), tas ut av payloaden. Da lagrer ikke
// self-hosted tomme regnskapsfelt i config.yaml når bare aksjonærregisteret skal sendes.
// Seksjoner med innhold beholdes, så ingenting går tapt om brukeren krysser av igjen.
function utenTommeSkjulteSeksjoner(config: Config, valgte: Innsendingstype[]): Config {
  const c = { ...config };
  for (const s of SEKSJONER) {
    if (gjelder(s.skjema, valgte)) continue;
    const rot = s.felter[0].key.split(".")[0];
    if (rot in c && heltBlank(c[rot])) delete c[rot];
  }
  return c;
}

// Tomt skjema: tallfelt starter tomme ("") slik at brukeren slipper å slette en ledende 0.
// De normaliseres tilbake til tall ved lagring (normaliserForLagring).
export function grunnConfig(): Config {
  let c: Config = {};
  for (const s of SEKSJONER)
    for (const f of s.felter)
      if (!f.valgfri) c = sett(c, f.key, f.type === "checkbox" ? false : "");
  c.aksjonaerer = [tomAksjonaer()];
  return c;
}

// Tving org til det låste selskapet (hostet: org fra invitasjonen).
export function medLaastOrg(c: Config, laastOrg?: string): Config {
  return laastOrg ? { ...c, selskap: { ...(c?.selskap ?? {}), org_nummer: laastOrg } } : c;
}

// SAF-T mangler styringsdata (daglig leder, styreleder, stiftelsesår, aksjonærer). Behold
// det brukeren allerede har fylt inn (eller hentet fra Bodil) i stedet for å blanke det.
export function flettStyring(saft: Config, eks: Config | null | undefined): Config {
  const s = eks?.selskap ?? {};
  return {
    ...saft,
    selskap: {
      ...saft.selskap,
      daglig_leder: saft.selskap?.daglig_leder || s.daglig_leder || "",
      styreleder: saft.selskap?.styreleder || s.styreleder || "",
      stiftelsesaar: saft.selskap?.stiftelsesaar || s.stiftelsesaar || 0,
      kontakt_epost: saft.selskap?.kontakt_epost || s.kontakt_epost || "",
    },
    aksjonaerer: saft.aksjonaerer?.length ? saft.aksjonaerer : (eks?.aksjonaerer ?? []),
  };
}

export function kr(n: number): string {
  return (Number(n) || 0).toLocaleString("nb-NO") + " kr";
}

export interface Oppsummering {
  navn: string;
  org: string;
  aar: string | number;
  balanseDiff: number;
  balansererOk: boolean;
  antallAksjonaerer: number;
  // Tillegg etter org.nr. når innsendingen går for en annen org enn config-ens (testmodus).
  orgMerknad?: string;
}

export function sumBalanse(config: Config | null | undefined): { eiendeler: number; ekGjeld: number } {
  const eiendeler = BALANSE_EIENDELER.reduce((s, k) => s + (Number(hent(config, k)) || 0), 0);
  const ekGjeld = BALANSE_EK_GJELD.reduce((s, k) => s + (Number(hent(config, k)) || 0), 0);
  return { eiendeler, ekGjeld };
}

export function oppsummer(config: Config): Oppsummering {
  const { eiendeler, ekGjeld } = sumBalanse(config);
  return {
    navn: String(hent(config, "selskap.navn") || ""),
    org: String(hent(config, "selskap.org_nummer") || ""),
    aar: (hent(config, "regnskapsaar") as string | number) || "",
    balanseDiff: eiendeler - ekGjeld,
    balansererOk: Math.abs(eiendeler - ekGjeld) < 0.01,
    antallAksjonaerer: (config.aksjonaerer ?? []).length,
  };
}

// Sann når de grunnleggende selskapsopplysningene er fylt inn. Brukes til å gate «Gå videre»
// fra Tall-steget, så man ikke havner på en tom Dokumenter-/Send-side.
export function harMinimumsdata(
  config: Config | null | undefined,
  valgte: Innsendingstype[] = ALLE_INNSENDINGER,
): boolean {
  if (!config || valgte.length === 0) return false;
  const s = config.selskap ?? {};
  const utfylt = (k: string) => String(s[k] ?? "").trim() !== "";
  if (!utfylt("navn") || !utfylt("org_nummer")) return false;
  // Aksjonærregisteroppgaven alene trenger ingen signatar.
  if (!valgte.some((t) => t !== "aksjonaer")) return true;
  // Daglig leder ELLER styreleder. Passive holdingselskaper har ofte ingen daglig leder, og
  // da står styrelederen som bekreftende representant i årsregnskapet.
  return utfylt("daglig_leder") || utfylt("styreleder");
}

// Forhåndsvalgte skjema: alle tre, som før. Unntaket er en lastet config uten regnskapstall
// (typisk en config.yaml med bare selskap og aksjonærer): da er aksjonærregisteret det eneste
// som kan sendes.
export function standardValg(config: Config | null | undefined): Innsendingstype[] {
  if (config && config.resultatregnskap == null && config.balanse == null) return ["aksjonaer"];
  return [...ALLE_INNSENDINGER];
}
