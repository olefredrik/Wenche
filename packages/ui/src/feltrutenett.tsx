// Generisk renderer for en liste felter (felter.ts) mot config-objektet.
import { useId } from "react";
import { TallInput } from "./komponenter";
import type { Felt } from "./felter";
import { hent } from "./skjemadata";
import { input } from "./styles";
import type { Config } from "./typer";

export function Feltrutenett({
  felter,
  config,
  oppdater,
  laasteFelter = [],
}: {
  felter: Felt[];
  config: Config;
  oppdater: (key: string, val: unknown) => void;
  laasteFelter?: string[];
}) {
  const id = useId();
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {felter.map((f) => {
        const laast = laasteFelter.includes(f.key);
        const verdi = hent(config, f.key);
        // Hjelpeteksten står under feltet, utenfor etiketten: da holder etikettene seg på én
        // linje, feltene i samme rad står på linje, og aria-describedby kobler den til feltet.
        const hjelpId = f.help ? `${id}-${f.key}-hjelp` : undefined;
        return f.type === "checkbox" ? (
          <label key={f.key} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="h-4 w-4 accent-[oklch(0.46_0.08_155)]"
              checked={!!verdi}
              onChange={(e) => oppdater(f.key, e.target.checked)}
            />
            {f.label}
          </label>
        ) : (
          <div key={f.key}>
            <label className="block">
              <span className="mb-1 block text-xs text-muted-foreground">{f.label}</span>
              {f.type === "number" ? (
                // Tallfelt: tusenskille i visningen, rent number i config (se TallInput).
                <TallInput
                  className={`${input} ${laast ? "cursor-not-allowed opacity-60" : ""}`}
                  value={(verdi as number | "" | undefined) ?? ""}
                  disabled={laast}
                  title={laast ? "Låst til selskapet i invitasjonen" : undefined}
                  describedBy={hjelpId}
                  aarstall={f.aarstall}
                  onChange={(v) => oppdater(f.key, v)}
                />
              ) : (
                <input
                  className={`${input} ${laast ? "cursor-not-allowed opacity-60" : ""}`}
                  type={f.type === "date" ? "date" : "text"}
                  value={(verdi as string | undefined) ?? ""}
                  disabled={laast}
                  title={laast ? "Låst til selskapet i invitasjonen" : undefined}
                  aria-describedby={hjelpId}
                  onChange={(e) => oppdater(f.key, e.target.value)}
                />
              )}
            </label>
            {f.help && (
              <p id={hjelpId} className="mt-1 text-xs text-muted-foreground">
                {f.help}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
