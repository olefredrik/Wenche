import { useEffect, useState } from "react";
import {
  IngenDataPanel,
  SeksjonsNav,
  SendSeksjon,
  StegTittel,
  oppsummer,
  type Config,
  type InnsendingFn,
  type Innsendingstype,
} from "@wenche/ui";
import { api } from "./api";

const SAMTYKKE = (
  <span>
    Jeg bekrefter at jeg har fullmakt til å sende på vegne av selskapet og at tallene er
    korrekte. Jeg sender på eget ansvar.
  </span>
);

export default function Send({
  config,
  env,
  valgte,
}: {
  config: Config | null;
  env: string;
  valgte: Innsendingstype[];
}) {
  // I testmodus sender serveren for test-orgen (SKD_TEST_ORG_NUMMER, og SKD_TEST_ORG_NAVN hvis
  // satt), ikke for selskapet under «Tall». Hent den, så oppsummeringen viser det som sendes.
  const [testOrg, setTestOrg] = useState<{ org: string; navn: string } | null>(null);
  useEffect(() => {
    if (env !== "test") return;
    api
      .oppsettStatus()
      .then((s) => {
        const { orgnr, orgnavn } = s.credentials;
        setTestOrg(orgnr ? { org: orgnr, navn: orgnavn } : null);
      })
      .catch(() => {});
  }, [env]);

  if (!config) {
    return <IngenDataPanel>Fyll inn og lagre tallene under «Tall» før du sender inn.</IngenDataPanel>;
  }

  const innsending: InnsendingFn = (type, dryRun, cfg, bekreftKlage) =>
    api.innsending(type, dryRun, cfg, bekreftKlage);
  const o = oppsummer(config);
  const sendesFor =
    testOrg && testOrg.org !== o.org
      ? { org: testOrg.org, navn: testOrg.navn || undefined, merknad: "test-org" }
      : undefined;

  return (
    <div className="space-y-6">
      <StegTittel tittel="Send inn">
        Wenche kontrollerer tallene (dry-run) og viser en oppsummering før noe sendes til
        myndighetene. Du bekrefter selv før innsending.
      </StegTittel>
      <SeksjonsNav lenker={[["#send", "Send"]]} top="top-0" />
      <SendSeksjon
        config={config}
        innsending={innsending}
        env={env}
        org={sendesFor?.org ?? o.org}
        samtykke={SAMTYKKE}
        valgte={valgte}
        sendesFor={sendesFor}
      />
    </div>
  );
}
