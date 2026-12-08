// Delt dokument-nedlasting (hostet + self-hosted). Generer dokumentene for gjennomgang før
// innsending; ingenting sendes inn her. Hver app injiserer sin `dokument`-binding.
import { useState } from "react";
import { feilmelding } from "./api";
import { ALLE_INNSENDINGER, type Innsendingstype } from "./felter";
import { Kort, Panel } from "./komponenter";
import { IngenDataPanel, StegTittel } from "./layout";
import { lastNed } from "./nedlasting";
import { monoLabel, btnOutlineLett } from "./styles";
import type { Config, FilerSvar } from "./typer";

export type DokumentFn = (type: string, config: Config) => Promise<FilerSvar>;

// `skjema` sier hvilken innsending dokumentet hører til (noter følger årsregnskapet).
const STANDARD_DOKUMENTER: { type: string; navn: string; beskrivelse: string; skjema: Innsendingstype }[] = [
  { type: "skattemelding", navn: "Skattemelding", beskrivelse: "Tekstsammendrag av skattemelding og næringsspesifikasjon.", skjema: "skattemelding" },
  { type: "aarsregnskap", navn: "Årsregnskap (XML)", beskrivelse: "Hoved- og underskjema slik de sendes til Brønnøysund.", skjema: "aarsregnskap" },
  { type: "aksjonaer", navn: "Aksjonærregister (XML)", beskrivelse: "RF-1086 hovedskjema + ett underskjema per aksjonær.", skjema: "aksjonaer" },
  { type: "noter", navn: "Noter", beskrivelse: "De obligatoriske notene til årsregnskapet (signeres av styret, sendes ikke inn).", skjema: "aarsregnskap" },
];

export function Dokumenter({
  config,
  dokument,
  dokumenter,
  valgte = ALLE_INNSENDINGER,
}: {
  config: Config | null;
  dokument: DokumentFn;
  dokumenter?: { type: string; navn: string; beskrivelse: string }[];
  // Skjemaene brukeren skal sende inn; standardlista filtreres på dem.
  valgte?: Innsendingstype[];
}) {
  const liste = dokumenter ?? STANDARD_DOKUMENTER.filter((d) => valgte.includes(d.skjema));
  const [feil, setFeil] = useState<string | null>(null);
  const [laster, setLaster] = useState<string | null>(null);

  const lastNedDok = async (type: string) => {
    if (!config) return;
    setFeil(null);
    setLaster(type);
    try {
      const r = await dokument(type, config);
      lastNed(r.filer);
    } catch (e) {
      setFeil(feilmelding(e));
    } finally {
      setLaster(null);
    }
  };

  if (!config) {
    return <IngenDataPanel>Fyll inn tallene under «Tall» før du genererer dokumenter.</IngenDataPanel>;
  }

  return (
    <div className="space-y-6">
      <StegTittel tittel="Dokumenter">
        Generer og last ned dokumentene for gjennomgang. Ingenting sendes inn her.
      </StegTittel>
      {feil && (
        <Panel tone="feil" tittel="Kunne ikke generere">
          {feil}
        </Panel>
      )}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {liste.map((d) => (
          <Kort key={d.type}>
            <p className={monoLabel}>Dokument</p>
            <h3 className="mt-2 font-display text-lg font-normal">{d.navn}</h3>
            <p className="mt-1 text-sm text-muted-foreground">{d.beskrivelse}</p>
            <button
              className={`${btnOutlineLett} mt-4`}
              onClick={() => lastNedDok(d.type)}
              disabled={laster !== null}
            >
              {laster === d.type ? "Genererer…" : "Last ned"}
            </button>
          </Kort>
        ))}
      </div>
    </div>
  );
}
