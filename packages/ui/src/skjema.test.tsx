import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { dump } from "js-yaml";
import { describe, expect, it, vi } from "vitest";
import { EKSEMPEL } from "./eksempel";
import { DataSkjema } from "./skjema";
import type { Config } from "./typer";

// Velg bare årsregnskapet i skjemavelgeren.
function velgBareAarsregnskap() {
  fireEvent.click(screen.getByLabelText("Aksjonærregisteroppgave (RF-1086)"));
  fireEvent.click(screen.getByLabelText("Skattemelding"));
}

// Årets bankinnskudd (fjorårets felt har samme etikett og kommer etter).
function bankinnskudd(): string {
  return (screen.getAllByLabelText("Bankinnskudd")[0] as HTMLInputElement).value;
}

function erKrysset(label: string): boolean {
  return (screen.getByLabelText(label) as HTMLInputElement).checked;
}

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
  });

  it("låser org.nr. til invitasjonen, også når eksempeldata fylles inn", () => {
    render(<DataSkjema onLagre={async () => {}} visEksempel laastOrg="999999999" />);
    const org = screen.getByLabelText(/Organisasjonsnummer/) as HTMLInputElement;
    expect(org.value).toBe("999999999");
    expect(org.disabled).toBe(true);
    fireEvent.click(screen.getByText("Fyll inn eksempeldata (test)"));
    expect(org.value).toBe("999999999");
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

  it("Bodil-import med bare årsregnskap valgt: valget står, skjulte data beholdes ved lagring", async () => {
    const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
    const { container } = render(<DataSkjema onLagre={onLagre} />);
    velgBareAarsregnskap();

    const bodil = { ...structuredClone(EKSEMPEL), utbytte_vedtaksdato: "2025-06-15" };
    fireEvent.click(screen.getByText("Hent tall fra Bodil"));
    const fil = new File([dump(bodil)], "config.yaml", { type: "text/yaml" });
    fireEvent.change(container.ownerDocument.querySelector('input[type="file"]')!, { target: { files: [fil] } });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

    // Importen endrer ikke valget, og årsregnskapets felt er fylt inn.
    expect(erKrysset("Årsregnskap")).toBe(true);
    expect(erKrysset("Aksjonærregisteroppgave (RF-1086)")).toBe(false);
    expect(erKrysset("Skattemelding")).toBe(false);
    expect(bankinnskudd()).not.toBe("");
    expect(screen.queryByLabelText(/Formuesverdi aksjer/)).toBeNull();
    expect(screen.queryByLabelText(/Kontakt-e-post/)).toBeNull();

    fireEvent.click(screen.getByText("Lagre data"));
    await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(1));
    const lagret = onLagre.mock.calls[0][0];
    expect(lagret.balanse).toMatchObject(EKSEMPEL.balanse);
    expect(lagret.resultatregnskap).toMatchObject(EKSEMPEL.resultatregnskap);
    // Det de skjulte feltene bærer fra Bodil, går ikke tapt.
    expect(lagret.skattemelding).toEqual(EKSEMPEL.skattemelding);
    expect(lagret.selskap.kontakt_epost).toBe(EKSEMPEL.selskap.kontakt_epost);
    expect(lagret.utbytte_vedtaksdato).toBe("2025-06-15");
    expect(lagret.aksjonaerer).toHaveLength(EKSEMPEL.aksjonaerer.length);
  });

  it("SAF-T-import med bare årsregnskap valgt: valget står og tallene lagres", async () => {
    const onLagre = vi.fn<(c: Config) => Promise<void>>(async () => {});
    const importerSaft = vi.fn(async () => ({
      selskap: { navn: "Saft AS", org_nummer: "312463938" },
      regnskapsaar: 2025,
      resultatregnskap: EKSEMPEL.resultatregnskap,
      balanse: EKSEMPEL.balanse,
      _advarsler: [],
    }));
    const { container } = render(<DataSkjema onLagre={onLagre} importerSaft={importerSaft} />);
    velgBareAarsregnskap();

    fireEvent.click(screen.getByText("Importer fra SAF-T"));
    const fil = new File(["<AuditFile/>"], "saft.xml", { type: "text/xml" });
    fireEvent.change(container.ownerDocument.querySelectorAll('input[type="file"]')[0], { target: { files: [fil] } });
    await waitFor(() => expect(importerSaft).toHaveBeenCalledWith(fil, false));
    await waitFor(() => expect(bankinnskudd()).not.toBe(""));
    fireEvent.click(screen.getByText("Lukk"));

    expect(erKrysset("Årsregnskap")).toBe(true);
    expect(erKrysset("Aksjonærregisteroppgave (RF-1086)")).toBe(false);
    expect(erKrysset("Skattemelding")).toBe(false);

    fireEvent.click(screen.getByText("Lagre data"));
    await waitFor(() => expect(onLagre).toHaveBeenCalledTimes(1));
    const lagret = onLagre.mock.calls[0][0];
    expect(lagret.selskap.navn).toBe("Saft AS");
    expect(lagret.balanse).toMatchObject(EKSEMPEL.balanse);
    expect(lagret.resultatregnskap).toMatchObject(EKSEMPEL.resultatregnskap);
    // SAF-T har ingen skattemeldingsseksjon, og den skjulte, tomme seksjonen lagres ikke.
    expect(lagret.skattemelding).toBeUndefined();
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
});
