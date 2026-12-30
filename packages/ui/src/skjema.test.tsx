import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { dump } from "js-yaml";
import { describe, expect, it, vi } from "vitest";
import { EKSEMPEL } from "./eksempel";
import { DataSkjema } from "./skjema";
import type { Config } from "./typer";

const SKJEMA_ETIKETT = {
  aksjonaer: "Aksjonærregisteroppgave (RF-1086)",
  skattemelding: "Skattemelding",
  aarsregnskap: "Årsregnskap",
} as const;
type Skjema = keyof typeof SKJEMA_ETIKETT;
const ALLE: Skjema[] = ["aksjonaer", "skattemelding", "aarsregnskap"];

// Alle sju ikke-tomme kombinasjoner av de tre skjemaene.
const KOMBINASJONER: Skjema[][] = [1, 2, 3, 4, 5, 6, 7].map((m) => ALLE.filter((_, i) => m & (1 << i)));

function erKrysset(t: Skjema): boolean {
  return (screen.getByLabelText(SKJEMA_ETIKETT[t]) as HTMLInputElement).checked;
}

// Sett skjemavelgeren til nøyaktig denne kombinasjonen (alle tre er krysset av fra start).
function velg(kombinasjon: Skjema[]) {
  for (const t of ALLE) if (erKrysset(t) !== kombinasjon.includes(t)) fireEvent.click(screen.getByLabelText(SKJEMA_ETIKETT[t]));
}

// Importen skal aldri endre valget, og bare feltene valget trenger skal vises.
function sjekkValgOgSynlighet(kombinasjon: Skjema[]) {
  for (const t of ALLE) expect(erKrysset(t)).toBe(kombinasjon.includes(t));
  const regnskap = kombinasjon.includes("skattemelding") || kombinasjon.includes("aarsregnskap");
  expect(screen.queryAllByLabelText("Bankinnskudd").length > 0).toBe(regnskap);
  expect(screen.queryByLabelText(/Formuesverdi aksjer/) !== null).toBe(kombinasjon.includes("skattemelding"));
  expect(screen.queryByLabelText(/Kontakt-e-post/) !== null).toBe(kombinasjon.includes("aksjonaer"));
  expect(screen.queryByText("Noter-seksjonen") !== null).toBe(kombinasjon.includes("aarsregnskap"));
}

async function lagreOgHent(onLagre: ReturnType<typeof vi.fn<(c: Config) => Promise<void>>>): Promise<Config> {
  fireEvent.click(screen.getByText("Lagre data"));
  await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(1));
  return onLagre.mock.calls[0][0];
}

const navn = (k: Skjema[]) => k.join(" + ");

describe("DataSkjema", () => {
  it("viser feilen når lagringen feiler, i stedet for å svelge den", async () => {
    render(<DataSkjema onLagre={async () => { throw new Error("Disken er full"); }} />);
    fireEvent.click(screen.getByText("Lagre data"));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Kunne ikke lagre");
    expect(alert.textContent).toContain("Disken er full");
  });

  it("melder ulagrede endringer, og nullstiller dem etter lagring", async () => {
    const onUlagret = vi.fn();
    const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
    render(<DataSkjema onLagre={onLagre} onUlagret={onUlagret} visEksempel />);
    expect(onUlagret).toHaveBeenLastCalledWith(false);
    fireEvent.click(screen.getByText("Fyll inn eksempeldata (test)"));
    expect(onUlagret).toHaveBeenLastCalledWith(true);
    fireEvent.click(screen.getByText("Lagre data"));
    await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(onUlagret).toHaveBeenLastCalledWith(false));
    // Lagret med eksempeldataene, normalisert til tall.
    const lagret = onLagre.mock.calls[0][0];
    expect(lagret.selskap.org_nummer).toBe("312463938");
    expect(lagret.regnskapsaar).toBe(2025);
    // Årstallene vises uten tusenskille, men lagres fortsatt som tall (over).
    expect((screen.getByLabelText("Regnskapsår") as HTMLInputElement).value).toBe("2025");
    expect((screen.getByLabelText("Stiftelsesår") as HTMLInputElement).value).toBe("2001");
    expect(lagret.selskap.stiftelsesaar).toBe(2001);
  });

  it("låser org.nr. til invitasjonen, også når eksempeldata fylles inn", () => {
    render(<DataSkjema onLagre={async () => {}} visEksempel laastOrg="999999999" />);
    const org = screen.getByLabelText(/Organisasjonsnummer/) as HTMLInputElement;
    expect(org.value).toBe("999999999");
    expect(org.disabled).toBe(true);
    fireEvent.click(screen.getByText("Fyll inn eksempeldata (test)"));
    expect(org.value).toBe("999999999");
  });

  it("holder hjelpeteksten utenfor etiketten og kobler den til feltet som beskrivelse", () => {
    render(<DataSkjema onLagre={async () => {}} />);
    // Eksakt etikett: hjelpeteksten står ikke lenger i den, så etikettene holder seg på én linje.
    const org = screen.getByLabelText("Organisasjonsnummer") as HTMLInputElement;
    const hjelpId = org.getAttribute("aria-describedby");
    expect(hjelpId).toBeTruthy();
    expect(document.getElementById(hjelpId!)?.textContent).toBe("9 siffer");
    // Tallfelt (TallInput) får samme kobling.
    const overkurs = screen.getByLabelText("Innbetalt overkurs (kr)");
    expect(document.getElementById(overkurs.getAttribute("aria-describedby")!)?.textContent).toMatch(/pålydende/);
    // Postnumrene i aksjonærregisteroppgaven, så feltene kan finnes ut fra Altinn-tilbakemeldingen.
    // Aksjekapitalen går til post 1 og 2; innbetalt aksjekapital (post 5) har eget felt.
    const aksjekapital = screen.getByLabelText("Aksjekapital (kr)");
    expect(document.getElementById(aksjekapital.getAttribute("aria-describedby")!)?.textContent).toMatch(/Post 1 og 2/);
    const innbetaltAk = screen.getByLabelText("Innbetalt aksjekapital (kr)");
    expect(document.getElementById(innbetaltAk.getAttribute("aria-describedby")!)?.textContent).toMatch(/^Post 5/);
    expect(document.getElementById(overkurs.getAttribute("aria-describedby")!)?.textContent).toMatch(/^Post 6/);
    // Felt uten hjelpetekst får ingen beskrivelse.
    expect(screen.getByLabelText("Selskapsnavn").getAttribute("aria-describedby")).toBeNull();
  });

  it("åpner Bodil-importen som en dialog og lukker den igjen", () => {
    render(<DataSkjema onLagre={async () => {}} />);
    fireEvent.click(screen.getByText("Hent tall fra Bodil"));
    expect(screen.getByRole("dialog", { name: /Fører du regnskapet i Bodil/ })).toBeTruthy();
    fireEvent.click(screen.getByText("Lukk"));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("viser bare feltene de valgte skjemaene trenger", () => {
    render(<DataSkjema onLagre={async () => {}} ekstraSeksjon={<p>Noter-seksjonen</p>} />);
    expect(screen.getByText("Resultatregnskap")).toBeTruthy();
    expect(screen.getByText("Noter-seksjonen")).toBeTruthy();
    expect(screen.queryByLabelText(/Kontakt-e-post/)).toBeTruthy();

    fireEvent.click(screen.getByLabelText("Skattemelding"));
    fireEvent.click(screen.getByLabelText("Årsregnskap"));

    expect(screen.queryByText("Resultatregnskap")).toBeNull();
    expect(screen.queryByText("Balanse")).toBeNull();
    expect(screen.queryByText("Fjorårets tall")).toBeNull();
    expect(screen.queryByText("Noter-seksjonen")).toBeNull();
    expect(screen.queryByLabelText(/Daglig leder/)).toBeNull();
    expect(screen.getByText("Aksjonærer")).toBeTruthy();
    expect(screen.getByLabelText(/Aksjekapital \(kr\)/)).toBeTruthy();
  });

  it("lagrer uten nullfylte regnskapstall når bare aksjonærregisteret er valgt", async () => {
    const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
    const onValgte = vi.fn();
    render(<DataSkjema onLagre={onLagre} onValgte={onValgte} />);
    fireEvent.click(screen.getByLabelText("Skattemelding"));
    fireEvent.click(screen.getByLabelText("Årsregnskap"));
    expect(onValgte).toHaveBeenLastCalledWith(["aksjonaer"]);
    fireEvent.click(screen.getByText("Lagre data"));
    await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(1));
    const lagret = onLagre.mock.calls[0][0];
    expect(lagret.resultatregnskap).toBeUndefined();
    expect(lagret.balanse).toBeUndefined();
  });

  it("deaktiverer lagring når ingen skjema er valgt", () => {
    render(<DataSkjema onLagre={async () => {}} valgte={[]} />);
    expect(screen.getByText("Ingen skjema valgt")).toBeTruthy();
    expect((screen.getByText("Lagre data") as HTMLButtonElement).disabled).toBe(true);
  });

  describe.each(KOMBINASJONER.map((k) => [navn(k), k] as const))("import med %s valgt", (_, kombinasjon) => {
    it("Bodil: valget står, og ingenting fra fila går tapt ved lagring, heller ikke skjulte felt", async () => {
      const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
      render(<DataSkjema onLagre={onLagre} ekstraSeksjon={<p>Noter-seksjonen</p>} />);
      velg(kombinasjon);

      const bodil = { ...structuredClone(EKSEMPEL), utbytte_vedtaksdato: "2025-06-15" };
      fireEvent.click(screen.getByText("Hent tall fra Bodil"));
      const fil = new File([dump(bodil)], "config.yaml", { type: "text/yaml" });
      fireEvent.change(document.querySelector('input[type="file"]')!, { target: { files: [fil] } });
      await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

      sjekkValgOgSynlighet(kombinasjon);

      const lagret = await lagreOgHent(onLagre);
      expect(lagret.selskap).toMatchObject(EKSEMPEL.selskap);
      expect(lagret.resultatregnskap).toMatchObject(EKSEMPEL.resultatregnskap);
      expect(lagret.balanse).toMatchObject(EKSEMPEL.balanse);
      expect(lagret.skattemelding).toEqual(EKSEMPEL.skattemelding);
      expect(lagret.utbytte_vedtaksdato).toBe("2025-06-15");
      expect(lagret.aksjonaerer).toEqual(EKSEMPEL.aksjonaerer);
    });

    it("SAF-T: valget står, og resultat og balanse lagres", async () => {
      const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
      const importerSaft = vi.fn(async () => ({
        selskap: { navn: "Saft AS", org_nummer: "312463938" },
        regnskapsaar: 2025,
        resultatregnskap: EKSEMPEL.resultatregnskap,
        balanse: EKSEMPEL.balanse,
        _advarsler: [],
      }));
      render(
        <DataSkjema onLagre={onLagre} importerSaft={importerSaft} ekstraSeksjon={<p>Noter-seksjonen</p>} />,
      );
      velg(kombinasjon);

      fireEvent.click(screen.getByText("Importer fra SAF-T"));
      const fil = new File(["<AuditFile/>"], "saft.xml", { type: "text/xml" });
      fireEvent.change(document.querySelectorAll('input[type="file"]')[0], { target: { files: [fil] } });
      await waitFor(() => expect(importerSaft).toHaveBeenCalledWith(fil, false));
      await screen.findByText(/Tall importert fra SAF-T/);
      fireEvent.click(screen.getByText("Lukk"));

      sjekkValgOgSynlighet(kombinasjon);

      const lagret = await lagreOgHent(onLagre);
      expect(lagret.selskap.navn).toBe("Saft AS");
      // Importerte tall beholdes også når regnskapsskjemaene ikke er valgt.
      expect(lagret.resultatregnskap).toMatchObject(EKSEMPEL.resultatregnskap);
      expect(lagret.balanse).toMatchObject(EKSEMPEL.balanse);
      // SAF-T har ingen skattemeldingsseksjon: den finnes bare når skattemeldingen er valgt
      // (da nullfylles de påkrevde tallene), ellers lagres ingen tom seksjon.
      if (kombinasjon.includes("skattemelding")) {
        expect(lagret.skattemelding).toMatchObject({ underskudd_til_fremfoering: 0, formuesverdi_aksjer: 0 });
      } else {
        expect(lagret.skattemelding).toBeUndefined();
      }
    });
  });

  it("legger til og fjerner aksjonærer med stabile rader", () => {
    render(<DataSkjema onLagre={async () => {}} />);
    fireEvent.click(screen.getByText("+ Legg til aksjonær"));
    const navn = screen.getAllByLabelText("Navn") as HTMLInputElement[];
    expect(navn).toHaveLength(2);
    fireEvent.change(navn[1], { target: { value: "Nummer to" } });
    fireEvent.click(screen.getAllByText("Fjern aksjonær")[0]);
    const igjen = screen.getAllByLabelText("Navn") as HTMLInputElement[];
    expect(igjen).toHaveLength(1);
    expect(igjen[0].value).toBe("Nummer to");
  });

  it("bytter en aksjonær til selskap og tilbake, uten at begge numrene blir med", async () => {
    const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
    render(<DataSkjema onLagre={onLagre} visEksempel />);
    fireEvent.click(screen.getByText("Fyll inn eksempeldata (test)"));
    const type = screen.getByLabelText("Aksjonæren er") as HTMLSelectElement;
    expect(type.value).toBe("person");
    fireEvent.change(type, { target: { value: "selskap" } });
    expect(screen.queryByLabelText("Fødselsnummer")).toBeNull();
    const [, orgnr] = screen.getAllByLabelText("Organisasjonsnummer"); // det første er selskapets eget
    fireEvent.change(orgnr, { target: { value: "123456785" } });
    fireEvent.change(orgnr, { target: { value: "" } });
    expect(type.value).toBe("selskap"); // et tomt felt under redigering bytter ikke type
    fireEvent.change(orgnr, { target: { value: "123456785" } });
    const lagret = await lagreOgHent(onLagre);
    expect(lagret.aksjonaerer[0]).toMatchObject({ fodselsnummer: "", organisasjonsnummer: "123456785" });

    fireEvent.change(type, { target: { value: "person" } });
    expect((screen.getByLabelText("Fødselsnummer") as HTMLInputElement).value).toBe("");
    fireEvent.click(screen.getByText("Lagre data"));
    await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(2));
    expect(onLagre.mock.calls[1][0].aksjonaerer[0]).not.toHaveProperty("organisasjonsnummer");
  });
});
