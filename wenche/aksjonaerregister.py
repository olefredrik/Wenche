"""
Innsending av aksjonærregisteroppgave (RF-1086) via SKDs REST-API.

Fristen er 31. januar året etter regnskapsåret.
Oppgaven rapporterer aksjonærer, beholdninger og eventuelle
utbytter og transaksjoner i løpet av året.

Innsendingsflyt (SKDs eget REST-API, ikke Altinn-instansflyt):
  1. POST Hovedskjema (RF-1086)    — selskapsopplysninger og aksjekapital
  2. POST Underskjema (RF-1086-U)  — ett per aksjonær med beholdning og transaksjoner
  3. POST bekreft                   — oppgaven klar til behandling hos SKD
"""

import logging
import os
from xml.sax.saxutils import escape

from wenche import brreg, konfig
from wenche.feil import ValideringsFeil
from wenche.models import Aksjonaer, Aksjonaerregisteroppgave, Selskap
from wenche.skd_client import SkdAksjonaerClient
from wenche.xml_hjelp import desimaltall


def _stiftelsestidspunkt(selskap: Selskap) -> str:
    """
    Stiftelsestidspunkt for RF-1086, som ISO-datetime.

    Bruker den eksakte stiftelsesdatoen når den er kjent (Enhetsregisteret har den), og faller
    ellers tilbake på 1. januar i stiftelsesåret. Fallbacket er en tilnærming: for et selskap
    stiftet sent på året oppgav Wenche før 1. januar selv om registeret hadde riktig dato.
    """
    if selskap.stiftelsesdato:
        return f"{selskap.stiftelsesdato.isoformat()}T00:00:00"
    return f"{selskap.stiftelsesaar}-01-01T00:00:00"


def _utbyttetidspunkt(oppgave: Aksjonaerregisteroppgave) -> str:
    """
    Tidspunktet for utbytteutdelingen, som ISO-datetime.

    Skatteetaten krever nøyaktig samme tidspunkt i post 8 (selskapet) og post 21 (hver
    aksjonær), ellers feiler oppgaven i kontrollene (SSV-6233). Én funksjon for begge steder
    holder dem like. Klokkeslett trengs bare for å skille flere utdelinger samme dag, og
    Wenche rapporterer én utdeling per år.
    """
    if oppgave.utbytte_vedtaksdato is None:
        raise ValueError("Vedtaksdato for utbytte mangler (valider() skal ha stoppet dette).")
    return f"{oppgave.utbytte_vedtaksdato.isoformat()}T00:00:00"


def _format_beloep(verdi: float) -> str:
    """
    Formater et utbyttebeløp for RF-1086-XMLen.

    Skatteetaten godtar et positivt tall med inntil to desimaler og punktum som skilletegn,
    uten mellomrom eller tusenskille (SSV-6233): hele kroner som "10000", ellers "10000.50".
    """
    return desimaltall(verdi, 2)


def _format_paalydende(verdi: float) -> str:
    """
    Formater pålydende per aksje for RF-1086-XMLen.

    RF-1086 tillater opptil 6 desimaler i pålydende-feltet (bekreftet av
    Skatteetaten i SSV-5278). Verdien rundes derfor til 6 desimaler for å
    fjerne flyttalls-støy fra divisjonen og overhold spec-grensen. Resultatet
    returneres som heltallstreng for hele kroner (f.eks. 300 → "300") og
    desimalstreng uten unødvendige etterstilte nuller ellers (f.eks. 0,10
    → "0.1", 0,123456 → "0.123456"), slik at selskaper med fri pålydende
    (lovlig siden 2013) representeres kompakt i skjemaet.
    """
    return desimaltall(verdi, 6, kompakt=True)


def les_config(config_fil: str | dict) -> Aksjonaerregisteroppgave:
    """Leser config (filsti eller alt parset dict) til en Aksjonaerregisteroppgave. Se wenche.konfig."""
    return konfig.les_aksjonaerregisteroppgave(konfig.les_raa(config_fil))


def innbetalt_aksjekapital(s: Selskap) -> float:
    """Innbetalt aksjekapital (RF-1086 post 5): det oppgitte beløpet, ellers aksjekapitalen."""
    return s.aksjekapital if s.innbetalt_aksjekapital is None else s.innbetalt_aksjekapital


def generer_hovedskjema_xml(oppgave: Aksjonaerregisteroppgave, innsending_org: str = "") -> bytes:
    """
    Genererer RF-1086 Hovedskjema XML for SKDs API.

    Inneholder selskapsopplysninger, aksjekapital og utstedelse ved stiftelse.
    Valideres mot: aksjonaerregisteroppgaveHovedskjema.xsd

    innsending_org overstyrer org.nr. i XML (brukes i SKDs testmiljø der syntetisk
    org fra Tenor er påkrevd — sett SKD_TEST_ORG_NUMMER i .env).
    """
    s = oppgave.selskap
    org = innsending_org or s.org_nummer
    aar = oppgave.regnskapsaar
    totalt_aksjer = oppgave.totalt_antall_aksjer
    paalydende = _format_paalydende(s.aksjekapital / totalt_aksjer) if totalt_aksjer > 0 else "0"
    stiftelsesdato = _stiftelsestidspunkt(s)

    # Fjorår-felter og stiftelsestransaksjon skal kun inkluderes i stiftelsesåret.
    # For påfølgende år er beholdningen uendret fra foregående år, og SKDs MTRA_004-regel
    # krever at transaksjonsdatoer er innenfor inntektsåret.
    er_stiftelsesaar = s.stiftelsesaar == aar
    fjoraret_aksjekapital = 0 if er_stiftelsesaar else round(s.aksjekapital)
    # Post 5. Innbetalt aksjekapital er som regel lik aksjekapitalen, men kan være lavere,
    # typisk etter en fondsemisjon. Tom betyr lik aksjekapitalen. Antas uendret fra i fjor,
    # som overkursen under. Hele kroner, samme format som Wenche alltid har sendt her.
    innbetalt_ak = round(innbetalt_aksjekapital(s))
    fjoraret_innbetalt_ak = 0 if er_stiftelsesaar else innbetalt_ak
    fjoraret_aksjer = 0 if er_stiftelsesaar else totalt_aksjer
    fjoraret_paalydende = "0" if er_stiftelsesaar else paalydende
    # Post 6. Wenche støtter verken emisjoner etter stiftelsen eller nedbetaling av
    # skattepliktig aksjonærlån (post 22), som begge endrer innbetalt overkurs. Beløpet
    # antas derfor uendret fra i fjor.
    # Beløpet kan ha øre (inntil to desimaler), samme format som utbytte.
    overkurs = _format_beloep(s.innbetalt_overkurs)
    fjoraret_overkurs = "0" if er_stiftelsesaar else overkurs
    if er_stiftelsesaar:
        # Post 9 må ha overkurs per aksje (orid 23948) når selskapet har overkurs, ellers
        # avviser Skatteetaten oppgaven med MAKH_053 og MAKJ_040 (verifisert i tt02). Uten
        # overkurs utelates elementet, slik at oppgaven er uendret for dem.
        overkurs_per_aksje = (
            f"""
            <AksjerNyutstedteStiftelseMvOverkurs-datadef-23948 orid="23948">{_format_paalydende(s.innbetalt_overkurs / totalt_aksjer)}</AksjerNyutstedteStiftelseMvOverkurs-datadef-23948>"""
            if s.innbetalt_overkurs > 0 and totalt_aksjer > 0
            else ""
        )
        stiftelse_innhold = f"""
            <AksjerNyutstedteStiftelseMvAntall-datadef-17668 orid="17668">{totalt_aksjer}</AksjerNyutstedteStiftelseMvAntall-datadef-17668>
            <AksjerStiftelseMvAntall-datadef-17669 orid="17669">{totalt_aksjer}</AksjerStiftelseMvAntall-datadef-17669>
            <AksjerNyutstedteStiftelseMvType-datadef-17670 orid="17670">N</AksjerNyutstedteStiftelseMvType-datadef-17670>
            <AksjerNyutstedteStiftelseMvTidspunkt-datadef-17671 orid="17671">{stiftelsesdato}</AksjerNyutstedteStiftelseMvTidspunkt-datadef-17671>
            <AksjerNyutstedteStiftelseMvPalydende-datadef-23947 orid="23947">{paalydende}</AksjerNyutstedteStiftelseMvPalydende-datadef-23947>{overkurs_per_aksje}"""
    else:
        stiftelse_innhold = ""

    # Post 8: utdelt utbytte for aksjeklassen, med hendelsestype Y (utbytte). Utelates når
    # ingen har fått utbytte. Summen er summen av aksjonærenes post 21, så de stemmer alltid.
    totalt_utbytte = oppgave.totalt_utbytte_utbetalt
    if totalt_utbytte > 0:
        utbytte_innhold = f"""
            <AksjeUtbytteISINAksjetype-datadef-17665 orid="17665">{_format_beloep(totalt_utbytte)}</AksjeUtbytteISINAksjetype-datadef-17665>
            <AksjeUtbyttePerAksje-datadef-23946 orid="23946">{_format_paalydende(totalt_utbytte / totalt_aksjer)}</AksjeUtbyttePerAksje-datadef-23946>
            <AksjeUtbytteHendelsestype-datadef-36564 orid="36564">Y</AksjeUtbytteHendelsestype-datadef-36564>
            <AksjeUtbytteTidspunkt-datadef-17667 orid="17667">{_utbyttetidspunkt(oppgave)}</AksjeUtbytteTidspunkt-datadef-17667>
        """
    else:
        utbytte_innhold = ""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Skjema skjemanummer="890" spesifikasjonsnummer="12144"
        blankettnummer="RF-1086" gruppeid="2586" etatid="974761076">
    <GenerellInformasjon-grp-2587 gruppeid="2587">
        <Selskap-grp-2588 gruppeid="2588">
            <EnhetOrganisasjonsnummer-datadef-18 orid="18">{escape(org)}</EnhetOrganisasjonsnummer-datadef-18>
            <EnhetNavn-datadef-1 orid="1">{escape(s.navn)}</EnhetNavn-datadef-1>
            <EnhetAdresse-datadef-15 orid="15">{escape(s.forretningsadresse)}</EnhetAdresse-datadef-15>
            <AksjeType-datadef-17659 orid="17659">01</AksjeType-datadef-17659>
            <Inntektsar-datadef-692 orid="692">{aar}</Inntektsar-datadef-692>
        </Selskap-grp-2588>
        <Kontaktperson-grp-3442 gruppeid="3442">
            <KontaktpersonSkjemaEPost-datadef-30533 orid="30533">{escape(s.kontakt_epost)}</KontaktpersonSkjemaEPost-datadef-30533>
        </Kontaktperson-grp-3442>
        <AnnenKontaktperson-grp-5384 gruppeid="5384"></AnnenKontaktperson-grp-5384>
    </GenerellInformasjon-grp-2587>
    <Selskapsopplysninger-grp-2589 gruppeid="2589">
        <AksjekapitalForHeleSelskapet-grp-3443 gruppeid="3443">
            <AksjekapitalFjoraret-datadef-7129 orid="7129">{fjoraret_aksjekapital}</AksjekapitalFjoraret-datadef-7129>
            <Aksjekapital-datadef-87 orid="87">{round(s.aksjekapital)}</Aksjekapital-datadef-87>
        </AksjekapitalForHeleSelskapet-grp-3443>
        <AksjekapitalIDenneAksjeklassen-grp-3444 gruppeid="3444">
            <AksjekapitalISINAksjetypeFjoraret-datadef-17663 orid="17663">{fjoraret_aksjekapital}</AksjekapitalISINAksjetypeFjoraret-datadef-17663>
            <AksjekapitalISINAksjetype-datadef-17664 orid="17664">{round(s.aksjekapital)}</AksjekapitalISINAksjetype-datadef-17664>
        </AksjekapitalIDenneAksjeklassen-grp-3444>
        <PalydendePerAksje-grp-3447 gruppeid="3447">
            <AksjeMvPalydendeFjoraret-datadef-23944 orid="23944">{fjoraret_paalydende}</AksjeMvPalydendeFjoraret-datadef-23944>
            <AksjeMvPalydende-datadef-23945 orid="23945">{paalydende}</AksjeMvPalydende-datadef-23945>
        </PalydendePerAksje-grp-3447>
        <AntallAksjerIDenneAksjeklassen-grp-3445 gruppeid="3445">
            <AksjerMvAntallFjoraret-datadef-29166 orid="29166">{fjoraret_aksjer}</AksjerMvAntallFjoraret-datadef-29166>
            <AksjerMvAntall-datadef-29167 orid="29167">{totalt_aksjer}</AksjerMvAntall-datadef-29167>
        </AntallAksjerIDenneAksjeklassen-grp-3445>
        <InnbetaltAksjekapitalIDenneAksjeklassen-grp-3446 gruppeid="3446">
            <AksjekapitalInnbetaltFjoraret-datadef-8020 orid="8020">{fjoraret_innbetalt_ak}</AksjekapitalInnbetaltFjoraret-datadef-8020>
            <AksjekapitalInnbetalt-datadef-5867 orid="5867">{innbetalt_ak}</AksjekapitalInnbetalt-datadef-5867>
        </InnbetaltAksjekapitalIDenneAksjeklassen-grp-3446>
        <InnbetaltOverkursIDenneAksjeklassen-grp-3448 gruppeid="3448">
            <AksjeOverkursISINAksjetypeFjoraret-datadef-17662 orid="17662">{fjoraret_overkurs}</AksjeOverkursISINAksjetypeFjoraret-datadef-17662>
            <AksjeOverkursISINAksjetype-datadef-17661 orid="17661">{overkurs}</AksjeOverkursISINAksjetype-datadef-17661>
        </InnbetaltOverkursIDenneAksjeklassen-grp-3448>
    </Selskapsopplysninger-grp-2589>
    <Utbytte-grp-3449 gruppeid="3449">
        <UtdeltSkatterettsligUtbytteILopetAvInntektsaret-grp-3451 gruppeid="3451">{utbytte_innhold}</UtdeltSkatterettsligUtbytteILopetAvInntektsaret-grp-3451>
    </Utbytte-grp-3449>
    <UtstedelseAvAksjerIfmStiftelseNyemisjonMv-grp-3452 gruppeid="3452">
        <AntallNyutstedteAksjer-grp-3453 gruppeid="3453">{stiftelse_innhold}
        </AntallNyutstedteAksjer-grp-3453>
    </UtstedelseAvAksjerIfmStiftelseNyemisjonMv-grp-3452>
    <UtstedelseAvAksjerIfmFondsemisjonSplittMv-grp-3454 gruppeid="3454">
        <NyutstedteAksjerOmfordeling-grp-3455 gruppeid="3455"></NyutstedteAksjerOmfordeling-grp-3455>
    </UtstedelseAvAksjerIfmFondsemisjonSplittMv-grp-3454>
    <SlettingAvAksjerIfmLikvidasjonPartiellLikvidasjonMv-grp-3456 gruppeid="3456">
        <SlettedeAksjerAvgang-grp-3457 gruppeid="3457"></SlettedeAksjerAvgang-grp-3457>
    </SlettingAvAksjerIfmLikvidasjonPartiellLikvidasjonMv-grp-3456>
    <SlettingAvAksjerIfmSpleisSkattefriFusjonFisjon-grp-3458 gruppeid="3458">
        <SlettedeAksjerOmfordeling-grp-3459 gruppeid="3459"></SlettedeAksjerOmfordeling-grp-3459>
    </SlettingAvAksjerIfmSpleisSkattefriFusjonFisjon-grp-3458>
    <EndringerIAksjekapitalOgOverkurs-grp-3460 gruppeid="3460">
        <NedsettelseAvInnbetaltOverkursMedTilbakebetalingTilAksjonarene-grp-3461 gruppeid="3461"></NedsettelseAvInnbetaltOverkursMedTilbakebetalingTilAksjonarene-grp-3461>
        <ForhoyelseAvAKVedOkningAvPalydende-grp-3462 gruppeid="3462"></ForhoyelseAvAKVedOkningAvPalydende-grp-3462>
        <ForhoyelseAvAKVedOkningAvPalydende-grp-3463 gruppeid="3463"></ForhoyelseAvAKVedOkningAvPalydende-grp-3463>
        <NedsettelseAvInnbetaltOgFondsemittertAK-grp-3464 gruppeid="3464"></NedsettelseAvInnbetaltOgFondsemittertAK-grp-3464>
        <NedsettelseAKVedReduksjonAvPalydende-grp-3465 gruppeid="3465"></NedsettelseAKVedReduksjonAvPalydende-grp-3465>
        <NedsettelseAvAKVedReduksjonUtfisjonering-grp-3466 gruppeid="3466"></NedsettelseAvAKVedReduksjonUtfisjonering-grp-3466>
    </EndringerIAksjekapitalOgOverkurs-grp-3460>
</Skjema>"""

    return xml.encode("UTF-8")


def _uten_mellomrom(nummer: str) -> str:
    """Fødsels- og organisasjonsnummer skrives ofte gruppert («922 020 523»); XSD-en vil ha rene siffer."""
    return "".join(nummer.split())


def _aksjonaer_id_xml(aksjonaer: Aksjonaer) -> str:
    """
    Aksjonæridentifikasjonen i post 19: fødselsnummer for personer, organisasjonsnummer for
    selskaper. Skatteetaten avviser underskjemaer med begge, og valider() krever nøyaktig ett.
    """
    orgnr = _uten_mellomrom(aksjonaer.organisasjonsnummer)
    if orgnr:
        return (
            '<AksjonarOrganisasjonsnummer-datadef-7597 orid="7597">'
            f"{escape(orgnr)}</AksjonarOrganisasjonsnummer-datadef-7597>"
        )
    return (
        '<AksjonarFodselsnummer-datadef-1156 orid="1156">'
        f"{escape(_uten_mellomrom(aksjonaer.fodselsnummer))}</AksjonarFodselsnummer-datadef-1156>"
    )


def generer_underskjema_xml(
    aksjonaer: Aksjonaer, oppgave: Aksjonaerregisteroppgave, innsending_org: str = ""
) -> bytes:
    """
    Genererer RF-1086-U Underskjema XML for én aksjonær.

    Inneholder aksjonæridentifikasjon, beholdning og ervervstransaksjon.
    Valideres mot: aksjonaerregisteroppgaveUnderskjema.xsd
    """
    s = oppgave.selskap
    org = innsending_org or s.org_nummer
    aar = oppgave.regnskapsaar
    anskaffelsesverdi = round(aksjonaer.innbetalt_kapital_per_aksje * aksjonaer.antall_aksjer)
    stiftelsesdato = _stiftelsestidspunkt(s)

    # Transaksjoner skal kun inkluderes hvis stiftelsesåret er inntektsåret.
    # For påfølgende år er det ingen transaksjon — aksjonæren hadde samme beholdning
    # foregående år, og SKDs MTRA_004-regel krever at transaksjonsdatoer er innenfor
    # inntektsåret.
    er_stiftelsesaar = s.stiftelsesaar == aar
    fjoraret_aksjer = 0 if er_stiftelsesaar else aksjonaer.antall_aksjer
    if er_stiftelsesaar:
        tilgang_innhold = f"""
                <AksjerKjopAntall-datadef-12153 orid="12153">{aksjonaer.antall_aksjer}</AksjerKjopAntall-datadef-12153>
                <AksjeErvervType-datadef-17745 orid="17745">N</AksjeErvervType-datadef-17745>
                <AksjerErvervsdato-datadef-17746 orid="17746">{stiftelsesdato}</AksjerErvervsdato-datadef-17746>
                <AksjeAnskaffelsesverdi-datadef-17636 orid="17636">{anskaffelsesverdi}</AksjeAnskaffelsesverdi-datadef-17636>"""
    else:
        tilgang_innhold = ""

    # Post 21: aksjonærens del av utdelingen i post 8, med samme tidspunkt. Antall aksjer er
    # aksjene utdelingen gjelder, her hele beholdningen, siden Wenche har én aksjeklasse.
    if aksjonaer.utbytte_utbetalt > 0:
        utbytte_innhold = f"""
            <Aksjeutbytte-datadef-29169 orid="29169">{_format_beloep(aksjonaer.utbytte_utbetalt)}</Aksjeutbytte-datadef-29169>
            <AksjerUtbytteAntall-datadef-17742 orid="17742">{aksjonaer.antall_aksjer}</AksjerUtbytteAntall-datadef-17742>
            <AksjerUtbytteTidspunkt-datadef-17769 orid="17769">{_utbyttetidspunkt(oppgave)}</AksjerUtbytteTidspunkt-datadef-17769>"""
    else:
        utbytte_innhold = ""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Skjema skjemanummer="923" spesifikasjonsnummer="12232"
        blankettnummer="RF-1086-U" tittel="Aksjonærregisteroppgaven - underskjema"
        gruppeid="3983" etatid="974761076">
    <SelskapsOgAksjonaropplysninger-grp-3987 gruppeid="3987">
        <Selskapsidentifikasjon-grp-3986 gruppeid="3986">
            <EnhetOrganisasjonsnummer-datadef-18 orid="18">{escape(org)}</EnhetOrganisasjonsnummer-datadef-18>
            <AksjeType-datadef-17659 orid="17659">01</AksjeType-datadef-17659>
            <Inntektsar-datadef-692 orid="692">{aar}</Inntektsar-datadef-692>
        </Selskapsidentifikasjon-grp-3986>
        <NorskUtenlandskAksjonar-grp-3988 gruppeid="3988">
            {_aksjonaer_id_xml(aksjonaer)}
            <Adresse-grp-7722 gruppeid="7722"></Adresse-grp-7722>
        </NorskUtenlandskAksjonar-grp-3988>
    </SelskapsOgAksjonaropplysninger-grp-3987>
    <AntallAksjerUtbytteOgTilbakebetalingAvTidligereInnbetaltKapit-grp-3990 gruppeid="3990">
        <AntallAksjerPerAksjonar-grp-3989 gruppeid="3989">
            <AksjerAntallFjoraret-datadef-29168 orid="29168">{fjoraret_aksjer}</AksjerAntallFjoraret-datadef-29168>
            <AksjonarAksjerAntall-datadef-17741 orid="17741">{aksjonaer.antall_aksjer}</AksjonarAksjerAntall-datadef-17741>
        </AntallAksjerPerAksjonar-grp-3989>
        <UtdeltUtbyttePerAksjonar-grp-3991 gruppeid="3991">{utbytte_innhold}
            <AutomatiskMotregningOnskerIkke-datadef-37159 orid="37159">0</AutomatiskMotregningOnskerIkke-datadef-37159>
        </UtdeltUtbyttePerAksjonar-grp-3991>
        <UtdeltUtbytteKildeskatt-grp-9347 gruppeid="9347"></UtdeltUtbytteKildeskatt-grp-9347>
        <TilbakebetalingAvTidligereInnbetaltKapital-grp-7633 gruppeid="7633">
            <TilbakebetalingAvTidligereInnbetaltKapital-grp-7865 gruppeid="7865"></TilbakebetalingAvTidligereInnbetaltKapital-grp-7865>
        </TilbakebetalingAvTidligereInnbetaltKapital-grp-7633>
    </AntallAksjerUtbytteOgTilbakebetalingAvTidligereInnbetaltKapit-grp-3990>
    <Transaksjoner-grp-3992 gruppeid="3992">
        <KjopArvGaveStiftelseNyemisjonMv-grp-3993 gruppeid="3993">
            <AntallAksjerITilgang-grp-3998 gruppeid="3998">{tilgang_innhold}
            </AntallAksjerITilgang-grp-3998>
        </KjopArvGaveStiftelseNyemisjonMv-grp-3993>
    </Transaksjoner-grp-3992>
    <FondsemisjonSplittSkattefriFusjonFisjonSammenslaingDelingAv-grp-3994 gruppeid="3994">
        <AntallAksjerITilgangIfmOmfordeling-grp-3999 gruppeid="3999"></AntallAksjerITilgangIfmOmfordeling-grp-3999>
    </FondsemisjonSplittSkattefriFusjonFisjonSammenslaingDelingAv-grp-3994>
    <SalgArvGaveLikvidasjonPartiellLikvidasjonMv-grp-3995 gruppeid="3995">
        <AksjerIAvgang-grp-4002 gruppeid="4002"></AksjerIAvgang-grp-4002>
    </SalgArvGaveLikvidasjonPartiellLikvidasjonMv-grp-3995>
    <SpleisSkattefriFusjonOgSkattefriFisjon-grp-3996 gruppeid="3996">
        <AntallAksjerIAvgangVedOmfordeling-grp-4003 gruppeid="4003"></AntallAksjerIAvgangVedOmfordeling-grp-4003>
    </SpleisSkattefriFusjonOgSkattefriFisjon-grp-3996>
    <EndringerIAksjekapitalOgOverkurs-grp-3997 gruppeid="3997">
        <TilbakebetaltInnbetaltOgFondsemittertAKVedReduksjonAvPalydende-grp-4000 gruppeid="4000"></TilbakebetaltInnbetaltOgFondsemittertAKVedReduksjonAvPalydende-grp-4000>
        <TilbakebetaltTidligereInnbetaltOverkursForAksjen-grp-4001 gruppeid="4001"></TilbakebetaltTidligereInnbetaltOverkursForAksjen-grp-4001>
        <ForhoyelseAvInnbetaltAksjekapitalVedOkning-grp-4987 gruppeid="4987"></ForhoyelseAvInnbetaltAksjekapitalVedOkning-grp-4987>
        <ReduksjonInnbetaltAksjekapital-grp-9857 gruppeid="9857"></ReduksjonInnbetaltAksjekapital-grp-9857>
    </EndringerIAksjekapitalOgOverkurs-grp-3997>
</Skjema>"""

    return xml.encode("UTF-8")


def _fnr_modulus11_ok(fnr: str) -> bool:
    """Sjekker modulus-11-kontrollsifrene i et 11-sifret norsk fødselsnummer.

    Returnerer False hvis kontrollsifrene ikke stemmer. Forutsetter at fnr
    allerede er 11 siffer (kallsiden sjekker det først).
    """
    vekter1 = [3, 7, 6, 1, 8, 9, 4, 5, 2]
    vekter2 = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    siffer = [int(c) for c in fnr]
    k1 = (11 - sum(v * d for v, d in zip(vekter1, siffer[:9], strict=True)) % 11) % 11
    k2 = (11 - sum(v * d for v, d in zip(vekter2, siffer[:10], strict=True)) % 11) % 11
    return k1 < 10 and k2 < 10 and k1 == siffer[9] and k2 == siffer[10]


def _orgnr_modulus11_ok(orgnr: str) -> bool:
    """Sjekker kontrollsifferet i et organisasjonsnummer. Forutsetter 9 siffer."""
    vekter = [3, 2, 7, 6, 5, 4, 3, 2]
    kontroll = (11 - sum(v * int(c) for v, c in zip(vekter, orgnr[:8], strict=True)) % 11) % 11
    return kontroll == int(orgnr[8])


def _valider_aksjonaer_id(a: Aksjonaer) -> list[str]:
    """Nøyaktig ett av fødselsnummer og organisasjonsnummer, med riktig lengde og kontrollsiffer."""
    fnr = _uten_mellomrom(a.fodselsnummer)
    orgnr = _uten_mellomrom(a.organisasjonsnummer)
    if fnr and orgnr:
        return [
            f"{a.navn} har både fødselsnummer og organisasjonsnummer. Fyll ut bare ett: "
            "fødselsnummer for en person, organisasjonsnummer for et selskap."
        ]
    if orgnr:
        if len(orgnr) != 9 or not (orgnr.isascii() and orgnr.isdigit()):
            return [f"Ugyldig organisasjonsnummer for {a.navn}: må være 9 siffer."]
        if not _orgnr_modulus11_ok(orgnr):
            return [
                f"Organisasjonsnummeret for {a.navn} har ugyldig kontrollsiffer. "
                "Dobbeltsjekk at sifrene er korrekt skrevet inn."
            ]
        return []
    if len(fnr) != 11 or not fnr.isdigit():
        return [
            f"Ugyldig fødselsnummer for {a.navn}: må være 11 siffer. Er aksjonæren et selskap, "
            "fyll ut organisasjonsnummer i stedet."
        ]
    if not _fnr_modulus11_ok(fnr):
        return [
            f"Fødselsnummeret for {a.navn} har ugyldige kontrollsifre. "
            "Dobbeltsjekk at sifrene er korrekt skrevet inn."
        ]
    return []


def valider(oppgave: Aksjonaerregisteroppgave) -> list[str]:
    feil = []

    if not oppgave.aksjonaerer:
        feil.append("Minst én aksjonær må være registrert.")

    if not oppgave.selskap.kontakt_epost:
        feil.append("kontakt_epost mangler i config.yaml under selskap. Påkrevd av SKDs API.")

    for a in oppgave.aksjonaerer:
        feil.extend(_valider_aksjonaer_id(a))

    total_aksjer = oppgave.totalt_antall_aksjer
    if total_aksjer <= 0:
        feil.append("Totalt antall aksjer må være større enn 0.")

    if oppgave.selskap.innbetalt_overkurs < 0:
        feil.append("Innbetalt overkurs kan ikke være negativ.")

    innbetalt_ak = oppgave.selskap.innbetalt_aksjekapital
    if innbetalt_ak is not None and innbetalt_ak < 0:
        feil.append("Innbetalt aksjekapital kan ikke være negativ.")

    if oppgave.selskap.stiftelsesaar > oppgave.regnskapsaar:
        feil.append(
            f"stiftelsesaar ({oppgave.selskap.stiftelsesaar}) kan ikke være etter "
            f"regnskapsåret ({oppgave.regnskapsaar})."
        )

    # Ved stiftelse i inntektsåret må innbetalt_kapital_per_aksje være > 0,
    # ellers blir AnskaffelsesverdiSamlet i stiftelsestransaksjonen 0 og SKD avviser.
    if oppgave.selskap.stiftelsesaar == oppgave.regnskapsaar:
        for a in oppgave.aksjonaerer:
            if a.innbetalt_kapital_per_aksje <= 0:
                feil.append(
                    f"innbetalt_kapital_per_aksje må være > 0 for {a.navn} "
                    f"når selskapet er stiftet i inntektsåret ({oppgave.regnskapsaar})."
                )

        # Sum av aksjonærenes innbetalte kapital må matche det selskapet fikk inn ved
        # nyemisjon, altså aksjekapital pluss overkurs. SKDs MAKH_053-regel: post 9
        # (selskap) = post 23 (aksjonærer).
        sum_innbetalt = sum(
            a.innbetalt_kapital_per_aksje * a.antall_aksjer for a in oppgave.aksjonaerer
        )
        innskutt = oppgave.selskap.aksjekapital + oppgave.selskap.innbetalt_overkurs
        if round(sum_innbetalt) != round(innskutt):
            feil.append(
                f"Sum innbetalt kapital fra aksjonærer ({round(sum_innbetalt):,} kr) "
                f"må matche selskapets aksjekapital pluss innbetalt overkurs "
                f"({round(innskutt):,} kr) ved nyemisjon. Juster antall_aksjer eller "
                "innbetalt_kapital_per_aksje per aksjonær slik at summen blir lik."
            )

    feil.extend(_valider_utbytte(oppgave))

    return feil


def _valider_utbytte(oppgave: Aksjonaerregisteroppgave) -> list[str]:
    """
    Sjekker at utbyttet kan rapporteres slik Skatteetaten krever det.

    Post 8 oppgir utbytte per aksje for hele aksjeklassen, og post 21 hver aksjonærs andel.
    Med én aksjeklasse må alle aksjonærer derfor ha fått likt per aksje, ellers går ikke
    postene opp mot hverandre og oppgaven avvises hos Skatteetaten.
    """
    feil = []
    aar = oppgave.regnskapsaar

    for a in oppgave.aksjonaerer:
        if a.utbytte_utbetalt < 0:
            feil.append(f"Utbytte utbetalt for {a.navn} kan ikke være negativt.")
    totalt_utbytte = oppgave.totalt_utbytte_utbetalt
    if totalt_utbytte <= 0 or feil:
        return feil

    dato = oppgave.utbytte_vedtaksdato
    if dato is None:
        feil.append(
            "Vedtaksdato for utbytte mangler. Skatteetaten krever datoen generalforsamlingen "
            "vedtok utbyttet når det er utbetalt utbytte (utbytte_vedtaksdato i config.yaml)."
        )
    elif dato.year != aar:
        feil.append(
            f"Vedtaksdatoen for utbytte ({dato.isoformat()}) må ligge i inntektsåret ({aar}). "
            "Aksjonærregisteroppgaven rapporterer utbytte vedtatt i løpet av året."
        )

    totalt_aksjer = oppgave.totalt_antall_aksjer
    if totalt_aksjer <= 0:
        return feil
    per_aksje = totalt_utbytte / totalt_aksjer
    for a in oppgave.aksjonaerer:
        forventet = per_aksje * a.antall_aksjer
        # Én krone slingringsmonn for avrunding til hele kroner per aksjonær.
        if abs(a.utbytte_utbetalt - forventet) > 1:
            feil.append(
                f"Utbyttet til {a.navn} ({a.utbytte_utbetalt:,.2f} kr) stemmer ikke med "
                f"aksjene. Med {per_aksje:,.6f} kr per aksje og {a.antall_aksjer} aksjer "
                f"skulle det vært {forventet:,.2f} kr. Wenche støtter én aksjeklasse, så "
                "alle aksjonærer må ha fått like mye per aksje."
            )
    return feil


def valider_mot_brg(oppgave: Aksjonaerregisteroppgave, *, timeout: float = 5.0) -> list[str]:
    """
    Sjekker stiftelsesår mot Brønnøysundregistrene som ekstra forhåndsvalidering.

    Returnerer liste med advarsler hvis stiftelsesåret i config ikke stemmer
    med BRGs registrering. Tom liste hvis alt stemmer eller hvis BRG ikke
    kan kontaktes (transient feil skal ikke blokkere innsending).

    Brukes kun mot reelle org.nr. — syntetiske Tenor-orger finnes ikke i BRG.
    """
    orgnr = oppgave.selskap.org_nummer
    status, data = brreg.hent_enhet_svar(orgnr, timeout=timeout)
    if status == 404:
        return [
            f"Org.nr. {orgnr} ble ikke funnet i Brønnøysundregistrene. Sjekk at org.nr. er korrekt."
        ]
    if status is None or not 200 <= status < 300 or not data:
        return []  # transient feil eller uventet svar skal ikke blokkere innsending

    brg_stiftelsesaar = brreg.parse_stiftelsesaar(data)
    if not brg_stiftelsesaar:
        return []

    if brg_stiftelsesaar != oppgave.selskap.stiftelsesaar:
        return [
            f"stiftelsesaar i config ({oppgave.selskap.stiftelsesaar}) stemmer "
            f"ikke med Brønnøysundregistrenes registrering ({brg_stiftelsesaar}). "
            "Dette er en vanlig årsak til avvikskode MAKS_025 fra Skatteetaten. "
            "Oppdater stiftelsesaar i config.yaml før innsending."
        ]

    return []


log = logging.getLogger(__name__)


def innsending_org_for_test() -> str:
    """
    Org.nr. som skal stå i XML-en i testmiljø: det syntetiske Tenor-orgnr-et i
    SKD_TEST_ORG_NUMMER. Tom streng i prod (selskapets eget org.nr. brukes).
    """
    if os.getenv("WENCHE_ENV", "prod") != "test":
        return ""
    return os.getenv("SKD_TEST_ORG_NUMMER", "")


def bygg_filer(oppgave: Aksjonaerregisteroppgave, innsending_org: str = "") -> dict[str, bytes]:
    """
    XML-dokumentene oppgaven består av, med filnavn: hovedskjema (RF-1086) og ett underskjema
    (RF-1086-U) per aksjonær. Ren bygging, uten validering, nettverk eller disk; brukes av
    dry-run i CLI-en og av dokument-nedlastingen i begge webgrensesnittene.
    """
    base = f"aksjonaerregister_{oppgave.regnskapsaar}_{oppgave.selskap.org_nummer}"
    filer = {f"{base}_hovedskjema.xml": generer_hovedskjema_xml(oppgave, innsending_org)}
    for i, aksjonaer in enumerate(oppgave.aksjonaerer, 1):
        filer[f"{base}_underskjema_{i}.xml"] = generer_underskjema_xml(
            aksjonaer, oppgave, innsending_org
        )
    return filer


def send_inn(oppgave: Aksjonaerregisteroppgave, klient: SkdAksjonaerClient) -> dict:
    """
    Sender inn aksjonærregisteroppgaven via SKDs REST-API.

    Returnerer svaret fra bekreft-endepunktet (forsendelse-ID og dialog-ID). Kaster
    ValideringsFeil ved blokkerende feil, før noe sendes.
    """
    feil = valider(oppgave)
    if feil:
        raise ValideringsFeil(feil)
    log.info("Validering OK.")

    innsending_org = innsending_org_for_test()
    if innsending_org:
        log.info(
            "Testmodus: bruker syntetisk org.nr. %s i XML (SKD_TEST_ORG_NUMMER).", innsending_org
        )

    hoved_xml = generer_hovedskjema_xml(oppgave, innsending_org)
    log.info("RF-1086 Hovedskjema generert (%s bytes).", f"{len(hoved_xml):,}")
    under_xmler = [generer_underskjema_xml(a, oppgave, innsending_org) for a in oppgave.aksjonaerer]
    log.info("RF-1086-U Underskjema generert (%d stk).", len(under_xmler))

    log.info("Sender RF-1086 Hovedskjema til SKD...")
    hovedskjemaid = klient.send_hovedskjema(oppgave.regnskapsaar, hoved_xml)
    log.info("Hovedskjema mottatt (ID: %s).", hovedskjemaid)

    for i, (aksjonaer, xml) in enumerate(zip(oppgave.aksjonaerer, under_xmler, strict=True), 1):
        log.info("Sender underskjema %d/%d (%s)...", i, len(under_xmler), aksjonaer.navn)
        klient.send_underskjema(oppgave.regnskapsaar, hovedskjemaid, xml)

    log.info("Bekrefter innsending...")
    svar = klient.bekreft(oppgave.regnskapsaar, hovedskjemaid, len(under_xmler))
    log.info("Aksjonærregisteroppgave sendt inn. Forsendelse-ID: %s", svar.get("forsendelseId"))
    return svar
