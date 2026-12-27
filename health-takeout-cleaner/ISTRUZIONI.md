# Riordino export salute — istruzioni

Tool locale per rendere leggibile e riutilizzabile un export **Google Takeout
(Fit / Google Health)** o **Fitbit**: inventario completo, metriche normalizzate
in CSV, deduplicazione con registro dei motivi, riepilogo giornaliero, sessioni,
sonno, rapporto con grafici. L'originale non viene mai modificato.

## Uso rapido (Windows)

1. Installa Python 3 da python.org, spuntando "Add python.exe to PATH".
   Nessuna libreria aggiuntiva: solo libreria standard. Gira anche su PC con
   I CSV grandi sono letti in streaming; gli array JSON Fitbit vengono
   caricati prima e poi rilasciati record per record. Export eccezionalmente
   grandi possono comunque richiedere più memoria.
2. Metti `riordina_salute.py` e `AVVIA-Riordino-Salute.bat` in una cartella.
3. Doppio clic sul BAT, trascina nella finestra lo ZIP del Takeout
   (oppure la cartella già estratta) e premi Invio.
4. Apri `salute-riordinata/rapporto.html`.

Da riga di comando:

```
python riordina_salute.py takeout.zip -o salute-riordinata --fuso Europe/Rome
python riordina_salute.py cartella-estratta --fuso America/New_York
python riordina_salute.py takeout.zip --dettaglio completo
```

- `--fuso`: fuso orario IANA usato per date e giorni (default `Europe/Rome`).
- `--dettaglio completo`: esporta anche ogni campione di frequenza cardiaca,
  temperatura, SpO2 ecc. File molto grandi; di norma sono aggregati per giorno.

## Cosa produce

- `inventario.csv` — tutti i file dell'export, con dimensione e area.
- `metriche/<metrica>.csv` — peso, passi, distanza, calorie, frequenza
  cardiaca, sonno derivato, SpO2, temperatura, grasso corporeo e le altre
  metriche presenti: timestamp locale ISO 8601, data, ora, valore, unità,
  sorgente, file di origine.
- `riepilogo-giornaliero.csv` — una riga per giorno; è la tabella ponte per
  incrociare i dati con diario alimentare, misure corporee o app di palestra
  usando la chiave `data`.
- `sessioni.csv`, `sonno.csv` — attività e notti con inizio/fine ISO 8601.
- `registro-deduplicazioni.csv` — ogni record rimosso, con motivo.
- `anomalie.csv` — valori fuori intervallo plausibile, segnalati ma conservati.
- `rapporto.md`, `rapporto.html` — copertura, metriche trovate e non trovate,
  buchi, grafici.
- `dizionario-dati.md` — significato e unità di ogni colonna.

## Metriche variabili

Google genera il Takeout con strutture standard, ma le metriche presenti
dipendono da dispositivo e account: un orologio può registrare SpO2 e
temperatura, un altro no. Il tool scopre quali metriche esistono, non fallisce
su quelle assenti e nel rapporto dichiara quali ha trovato e quali no.
Cartelle sconosciute restano nell'inventario.

## Deduplicazione

- duplicati esatti (stesso istante, valore e sorgente);
- stesso peso ripetuto entro 10 minuti dalla stessa sorgente (bilancia);
- passi: stesso minuto e valore da sorgenti diverse (doppio conteggio);
- sonno: stessa notte presente sia in Fit sia in Google Health/Fitbit.

Nessuna cancellazione dall'originale: ogni rimozione è solo negli output ed è
elencata nel registro.

## Limiti noti

- I file grezzi enormi di `Fit/All Data` (campioni al secondo di FC, posizione
  ecc.) sono inventariati; vengono espanse solo le metriche puntuali leggere
  (peso, altezza, grasso corporeo). Le serie ad alta frequenza arrivano dalle
  cartelle Google Health aggregate per giorno.
- I file TCX delle attività sono inventariati; le sessioni sono lette dai JSON
  equivalenti di `All Sessions`.
- Export Fitbit: riconosciuti i JSON comuni (passi, distanza, calorie, peso,
  frequenza cardiaca, sonno). Strutture Fitbit diverse restano nell'inventario.
- `passi_fit` e `passi_health` sono due pipeline diverse: non sommarli.
- Le calorie Fit includono in genere il metabolismo basale.

## Privacy

Tutto resta sul tuo computer: nessuna connessione di rete, nessun invio di
dati. I CSV prodotti contengono dati sanitari personali: trattali come tali.

---

## English summary

Local tool that turns a Google Takeout (Fit / Google Health) or Fitbit export
into clean, reusable data: full inventory, per-metric CSV files, deduplication
log, one-row-per-day summary (join key: `data`), sessions, sleep, and an HTML
report with charts. Python 3 standard library only. Large CSVs are read in
streaming; Fitbit JSON arrays are loaded first, then records are released as
they are processed, so unusually large exports may still need more memory.
The tool never modifies the original export and uses no network access.
Metrics are discovered from the export itself, so accounts with different
devices or missing metrics are handled gracefully.

Usage: `python riordina_salute.py takeout.zip -o output --fuso Europe/Rome`
