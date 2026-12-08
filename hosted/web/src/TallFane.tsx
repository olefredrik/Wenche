// Tall: skjema + noter. Klienten er fasit (ingen disk); lagring setter App-config-en.
import { useState } from "react";
import {
  DataSkjema,
  Kort,
  NoterSeksjon,
  StegTittel,
  noterFraConfig,
  type Config,
  type Innsendingstype,
  type NoterData,
} from "@wenche/ui";
import { api } from "./api";

export function TallFane({
  config,
  env,
  org,
  onLagret,
  onUlagret,
  valgte,
  onValgte,
}: {
  config: Config | null;
  env?: string;
  org?: string | null;
  onLagret: (c: Config) => void;
  onUlagret: (ulagret: boolean) => void;
  valgte: Innsendingstype[];
  onValgte: (v: Innsendingstype[]) => void;
}) {
  const [noter, setNoter] = useState<NoterData>(() => noterFraConfig(config));
  const [lagret, setLagret] = useState(false);

  const lagre = async (formConfig: Config) => {
    onLagret({ ...formConfig, noter });
    setLagret(true);
  };

  return (
    <div className="space-y-6">
      <StegTittel tittel="Tall">
        Velg hva du skal sende inn, og fyll inn opplysningene de valgte skjemaene trenger.
        Trykk «Lagre data», så kan du se over dokumentene og sende inn.
      </StegTittel>
      <Kort>
        <DataSkjema
          onLagre={lagre}
          visEksempel={env === "test"}
          initial={config ?? undefined}
          laastOrg={org ?? undefined}
          stegEtikett="Steg 1 · Årets tall"
          importerSaft={api.importerSaft}
          prefillSelskap={api.selskap}
          beregnSkatt={api.skatteberegning}
          saftMerknad="SAF-T-filen behandles i minnet i EØS og lagres ikke."
          ekstraSeksjon={<NoterSeksjon noter={noter} setNoter={setNoter} />}
          onUlagret={onUlagret}
          valgte={valgte}
          onValgte={onValgte}
        />
      </Kort>
      {lagret && (
        <p role="status" className="text-sm text-spruce">
          ✓ Lagret. Gå videre til «Dokumenter» eller «Send».
        </p>
      )}
    </div>
  );
}
