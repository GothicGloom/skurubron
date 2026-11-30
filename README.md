# Skurubron – så mycket rullar in

En sida som visar en löpande uppskattning av hur mycket pengar broavgiften på Skurubron i Nacka drar in, baserad på Transportstyrelsens publika statistik.

**Live:** https://gothicgloom.github.io/skurubron/

## Bakgrund

Sedan 1 oktober 2023 kostar det 4 kr att köra över nya Skurubron. Avgiften ska enligt avtalet mellan Trafikverket och Nacka kommun finansiera två tredjedelar av bron. Transportstyrelsen publicerar antalet passager per månad, men det finns ingen samlad, lättöverskådlig bild av vad avgiften faktiskt drar in. Den här sidan försöker ge en sådan bild.

## Vad sidan visar

- **Idag hittills.** En räknare som tickar upp i realtid utifrån den genomsnittliga trafiken.
- **Hittills denna månad, i år och sedan starten.** Publicerade månader räknas med sina verkliga värden. Tiden efter senaste publicerade månad uppskattas.
- **Passager idag.** En uppskattning av antalet avgiftspliktiga passager hittills under dagen.
- **Intäkt per månad.** Ett stapeldiagram över alla publicerade månader, med detaljer när man håller muspekaren över en stapel och en tabellvy.

## Så fungerar det

```
Transportstyrelsen (HTML-tabeller)
        │  scrape.py, körs av GitHub Actions den 20:e varje månad
        ▼
    data.json  (en rad per månad, committas automatiskt till repot)
        │  läses av index.html i webbläsaren
        ▼
GitHub Pages: räknare och diagram
```

1. **Datahämtning (`scrape.py`).** Skriptet läser Transportstyrelsens statistiksidor för Skurubron, en sida per år, och plockar ut totalt antal passager, avgiftspliktiga passager och belopp för avgiftsbesluten per månad. Det använder bara Pythons standardbibliotek.
2. **Schemaläggning (`.github/workflows/update.yml`).** GitHub Actions kör skriptet den 20:e varje månad. Transportstyrelsen fastställer avgiftsbesluten i mitten av månaden, så då finns föregående månads siffror. Om `data.json` har ändrats committas filen automatiskt.
3. **Visning (`index.html`).** En statisk sida i vanlig HTML, CSS och JavaScript, utan ramverk eller externa bibliotek. Den läser `data.json`, räknar fram takten och ritar diagrammet som SVG.

### Skydd mot fel

- Skriptet läser årtalet ur varje sidas rubrik i stället för att gissa, så det klarar årsskiftet när Transportstyrelsen flyttar om sina sidor.
- Om hämtningen hittar färre månader än vad som redan finns sparat skrivs `data.json` inte över, och körningen markeras som misslyckad. Sidan visar då de senast kända siffrorna.

## Beräkningsmetod

- **Intäkt per månad** = avgiftspliktiga passager × 4 kr. För de månader där Transportstyrelsen också publicerat beloppet för avgiftsbesluten skiljer det cirka 0,1 procent mellan de två måtten.
- **Takten** (kr per sekund) är snittet av de tre senast publicerade månaderna, räknat per dygn.
- **Räknaren tickar jämnt.** I verkligheten är trafiken ojämn över dygnet och året.

## Begränsningar

- Siffrorna är **uppskattningar** och ingen officiell realtidsdata.
- Det är **bruttointäkt**. En del av avgiften går till driften av avgiftssystemet, och resten till att betala bron. Hur stor del som är vilken framgår inte av den publika statistiken.
- Statistiken släpar ungefär en till en och en halv månad.

## Köra lokalt

```bash
python scrape.py              # hämtar senaste data till data.json
python -m http.server 8000    # startar en lokal webbserver
```

Öppna sedan http://localhost:8000. Sidan måste köras via en webbserver, eftersom webbläsare inte tillåter att `data.json` läses direkt från disk.

## Filer

| Fil | Innehåll |
|---|---|
| `index.html` | Sidan: räknare, kort och diagram |
| `data.json` | Månadsdata, uppdateras automatiskt |
| `scrape.py` | Hämtar och tolkar Transportstyrelsens statistik |
| `.github/workflows/update.yml` | Schemalägger den månatliga hämtningen |

## Källa

[Transportstyrelsen – Statistik broavgift Skurubron](https://www.transportstyrelsen.se/sv/om-oss/statistik-och-analys/statistik-inom-vagtrafik/infrastrukturavgift-statistik/skurubron/)

## Friskrivning

Det här är ett privat projekt och inte en officiell tjänst. Det har ingen koppling till Transportstyrelsen, Trafikverket eller Nacka kommun. Siffrorna är uppskattningar som bygger på publik statistik och kan avvika från de verkliga intäkterna.
