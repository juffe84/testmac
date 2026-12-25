# testmac – graafinen macOS-testiympäristö Linuxilta

GitHub Actions käynnistää kertakäyttöisen **macOS 15** -koneen. Yhdistät Linuxilta Remminalla tai TigerVNC:llä **Tailscale-verkon kautta**. Työpöydällä voit tehdä manuaalista macOS/Linux-yhteensopivuustestausta. Maciin ei tarvita paikallista virtualisointia Linuxilla.

```
Linux + Remmina → oma Tailscale-verkko, TCP 15900
                  → Macin Tailscale Serve → localhost:5900 → macOS-työpöytä
```

Työpöytä on tilapäinen: 30, 60, 120 tai 240 minuuttia. GitHub poistaa koneen ajon lopuksi. Tiedostot ja asennetut ohjelmat eivät säily seuraavaan ajoon. Tallenna tarvitsemasi testitulokset ennen lopetusta. Ajo käynnistetään käsin; push tai pull request ei avaa työpöytää. Yksi istunto kerrallaan.

## 1. Tailscale-asetukset kerran

1. Käytä samaa tailnetiä Linux-koneellasi ja Mac-runnerilla.
2. Yhdistä oman tailnet-policytiedostosi asetuksiin `docs/tailnet-policy.hujson`-esimerkin `tagOwners` ja `grants`. Korvaa sähköpostiosoite omallasi. Esimerkki sallii oman käyttäjäsi yhteyden tagiin `tag:testmac`, porttiin 15900. Aiemmat laajemmat säännöt jäävät voimaan; tarkista ne erikseen.
3. Luo Tailscalen hallinnassa **Settings → Trust credentials → Credential → OAuth**. Anna **Keys → Auth Keys: Write** -oikeus, rajattuna tagiin **`tag:testmac`**. Tähän ei tarvita koko tailnetin hallintaoikeuksia. Kirjaa Client ID ja Client Secret turvallisesti.
4. Jos tailnet käyttää hyväksyntää tai Tailnet Lockia, tee runnerin hyväksyntä/tagien ja avainten asetukset Tailscalen oman ohjeen mukaisesti. Tämä workflow käyttää OAuth-polkuja, ei esiallekirjoitettua Tailnet Lock -avainta.

Ohje: https://tailscale.com/docs/integrations/github/github-action

## 2. GitHub Secrets

Repositoriossa **Settings → Secrets and variables → Actions → New repository secret**:

| Nimi | Arvo |
| --- | --- |
| `TS_OAUTH_CLIENT_ID` | Tailscale OAuth Client ID |
| `TS_OAUTH_SECRET` | Tailscale OAuth Client Secret |
| `MACOS_PASSWORD` | Itse valitsemasi vähintään 16 merkin salasana Macin tilapäiselle käyttäjätilille |
| `VNC_PASSWORD` | Erillinen tasan **8 näkyvän ASCII-merkin** VNC-salasana, ei välilyöntejä |

Älä laita salaisuuksia workflow_dispatch-syötteisiin, lähdekoodiin, issueihin tai committeihin. Niitä ei tulosteta lokiin eikä kirjoiteta ladattaviin artefakteihin. Lyhyt VNC-salasana johtuu Applen legacy-VNC-yhteensopivuudesta; yhteys kulkee salatussa Tailscalessa ja sitä rajataan tailnet-policyllä. Macin varsinainen kirjautumissalasana on eri ja pidempi.

## 3. Käynnistä Mac

1. Avaa **Actions → macOS desktop over Tailscale → Run workflow**.
2. Valitse istunnon pituus, aluksi 30 minuuttia.
3. Odota vaiheeseen **Interactive test session** asti. Tailscalen asentaminen voi kestää useita minuutteja.
4. Avaa ajon **Summary**. Siellä näkyvät Macin Tailscale-IP, portti **15900** ja käyttäjätunnus. Salasanat ovat itse lisäämäsi Secrets-arvot, eivät Summaryssa.
5. Varmista ensimmäisellä yhteydellä sekä näkyvä työpöytä että hiiren/näppäimistön toiminta. RFB-porttitesti todentaa VNC-palvelun, mutta ei yksin ruudun tallennus- ja ohjausoikeuksia.

Jos workflow ei näy Actionsissa, tiedoston `.github/workflows/macos-desktop.yml` pitää olla repositorion oletushaarassa ja GitHub Actionsin sallittu repositorion asetuksissa.

## 4. Linuxin graafinen yhteys

Tailscalen on oltava kirjautunut samaan tailnetiin. Debian/Ubuntu-työpöydällä VNC-asiakkaan voi asentaa:

```bash
sudo apt install remmina remmina-plugin-vnc
```

Tarkista verkko ja avaa yhteys (korvaa IP Summaryn osoitteella):

```bash
tailscale status
nc -vz 100.100.100.100 15900
bash scripts/connect-linux.sh 100.100.100.100
```

Remminassa voit myös luoda yhteyden itse:

- Protokolla: **VNC**
- Palvelin: **Macin Tailscale-IP:15900**
- VNC-salasana: `VNC_PASSWORD`-secretin arvosi
- Jos Macin kirjautumisruutu avautuu: Summaryn käyttäjätunnus ja `MACOS_PASSWORD`-arvosi.

TigerVNC:n erillisen TCP-portin syntaksi on `vncviewer 100.100.100.100::15900` (kaksi kaksoispistettä).

Lopeta **Cancel workflow** -painikkeella tai anna ajan kulua loppuun. Workflow ei käynnistä itseään uudelleen. GitHubin omat käyttörajat ja mahdollinen macOS-minuuttien laskutus koskevat ajoa; enimmäiskesto on tässä rajattu, mutta tämä ei ole pysyvä Mac-palvelin.

## Toteutuksen rajat

- VNC:n natiivi portti 5900 suljetaan fyysisiltä verkkoliitännöiltä PF-säännöllä ennen palvelun avaamista. Tailscale Serve välittää vain tailnetin portin 15900 loopbackiin. **Funnelia tai julkista tunnelia ei käytetä.**
- Tailscalen virallinen action käyttää ephemeral-solmua ja kirjautuu ulos jälkikäsittelyssä. Mac poistuu joka tapauksessa GitHub-hosted-runnerin elinkaaren lopuksi.
- Tämä luo tilapäisen `testmac`-ylläpitäjän sovellusten graafiseen testaukseen ja muuttaa Applen ruudunjakoagenttien rajattuja TCC-oikeuksia. Tilin salasana ja ylläpitäjäjäsenyys tarkistetaan ennen ruudunjaon avaamista. Voit hyväksyä oman testisovelluksesi avaamisen kohdasta Privacy & Security → Open Anyway käyttäen `testmac`-tunnusta ja `MACOS_PASSWORD`-salasanaa. GitHubin `runner`-tilin salasanaa ei vaihdeta. Skripti kieltäytyy ajosta muualla kuin GitHub-hosted-macOS-koneessa. Se ei poista TCC:tä tai SIP:iä käytöstä.
- Apple ei tue nyky-macOS:n täyttä ruudunjaon käyttöönottoa pelkällä `kickstart`-komennolla. `configure-tcc.py` käyttää GitHubin CI-kuvan olemassa olevaa Full Disk Access -oikeutta ja TCC-tietokannan sisäistä rakennetta. Tämä on **CI-kuvasta riippuva toteutus**, ei Applen MDM-käyttöönoton korvike hallituissa tuotanto-Maceissa. Rakenne tarkistetaan, ja tuntematon tietokantarakenne pysäyttää asennuksen.
- Käytä vain lyhyeen, omaan ohjelmistojen/yhteensopivuuden testaukseen. Älä säilytä Macissa tuotannon tunnuksia. Työpöydän käyttö ei tarvitse GitHub-tokenin kirjoitusoikeuksia; checkout ei tallenna Git-tunnuksia.

## Vianhaku

**Tailscale-vaihe epäonnistuu:** tarkista OAuth-clientin tagi ja Auth Keys: Write -scope, molemmat TS-secrets sekä mahdollinen laitehyväksyntä/Tailnet Lock. Tarkista myös, että repo sallii tämän actionin suorittamisen.

**Portti 15900 ei vastaa:** varmista sama tailnet, oikea IP, käynnissä oleva Actions-istunto ja tailnetin grant/ACL. Pelkkä `ping` voi olla policyllä estetty, vaikka VNC-TCP olisi sallittu.

**VNC-salasana ei kelpaa:** käytä täsmälleen 8 ASCII-merkkiä. VNC:n salasana ja macOS:n kirjautumissalasana ovat eri asioita.

**Musta kuva tai hiiri ei toimi:** kyse voi olla macOS:n TCC-oikeuksista tai muuttuneesta runner-kuvasta. Tarkista **Start graphical desktop** -vaiheen tulos. Älä päättele portin aukeamisesta, että GUI on täysin toimiva. Raportoi runner-kuvan versio ja virheteksti, mutta älä salasanoja. Tuotantokäytön tuettu vaihtoehto on hallittu oma Mac, jolla ruudunjako hyväksytään asetuksista/MDM:llä.

**Työpöytä katoaa:** Actions-ajo päättyi, peruttiin tai saavutti aikarajan. Aloita uusi ajo. Vanhan Macin levy ei säily.

## Paikallinen tarkistus

```bash
python3 -m unittest discover -s tests -v
for script in scripts/*.sh; do bash -n "$script"; done
```

Nämä tarkistavat syötteet, salaisuuksien käsittelyn, session aikarajan ja TCC-kirjoituksen testitietokannalla. Linuxilla ne eivät todista Macin GUI-yhteyttä toimivaksi. Ensimmäinen oikea macOS-ajo ja VNC-yhteys on vielä tehtävä GitHub Secrets -asetusten jälkeen.

Lähteet: [Tailscale action](https://tailscale.com/docs/integrations/github/github-action), [Serve TCP](https://tailscale.com/docs/reference/tailscale-cli/serve), [GitHub runnerit](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [Apple Remote Management](https://support.apple.com/guide/remote-desktop/enable-remote-management-apd8b1c65bd/mac), [GitHubin macOS TCC-provisiointi](https://github.com/actions/runner-images/blob/main/images/macos/scripts/build/configure-tccdb-macos.sh).
