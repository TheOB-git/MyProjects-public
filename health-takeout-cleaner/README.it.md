# Health Takeout Cleaner

*Un tool locale che trasforma un export Google Takeout (Fit / Google
Health) o Fitbit in dati puliti, leggibili e riutilizzabili.*

[English presentation](README.md) · [Scheda riassuntiva](SCHEDA.md) ·
[Istruzioni dettagliate](ISTRUZIONI.md)

## Il problema

Un export salute non è davvero i tuoi dati in forma usabile. Sono migliaia
di file JSON e CSV con nomi tecnici, la stessa misura registrata da più
sorgenti insieme (orologio, telefono, bilancia, inserimento manuale),
passi contati due volte, la stessa notte di sonno in due pipeline diverse
e valori in unità grezze che nessuno legge. I dati sono tuoi, ma per
rispondere a una domanda semplice come "come si sono mossi peso, passi e
sonno negli ultimi cinque anni?" serve un pomeriggio di archeologia.

## Cosa fa

Tutto gira in locale, sul tuo computer. L'export originale non viene mai
modificato e nulla viene inviato da nessuna parte.

- **Inventario completo** di ogni file dell'export, con dimensione e area.
- **CSV per metrica**: peso, passi, distanza, calorie, frequenza cardiaca,
  sonno, SpO2, temperatura, grasso corporeo e tutto ciò che i tuoi
  dispositivi hanno registrato, con timestamp locali ISO 8601, valore,
  unità e sorgente.
- **Una riga per giorno** in `riepilogo-giornaliero.csv`, pensata come
  tabella ponte: si incrocia con la chiave `data` con diario alimentare,
  misure corporee o export di un'app di palestra.
- **Sessioni e sonno** con inizio e fine, per incroci a intervallo.
- **Deduplicazione con registro**: duplicati esatti, pesate ripetute, passi
  contati due volte da sorgenti diverse e notti duplicate vengono rimossi
  solo dagli output, e ogni rimozione è elencata con il motivo in
  `registro-deduplicazioni.csv`.
- **Anomalie segnalate, non nascoste**: i valori implausibili sono
  riportati in `anomalie.csv` e conservati.
- **Un rapporto leggibile** (`rapporto.html` / `rapporto.md`) con copertura,
  metriche trovate e non trovate, buchi e grafici, più un dizionario dati.

Unità umane e metriche ovunque: kg, cm, metri e chilometri, kcal, bpm,
durate in secondi, date ISO leggibili con fuso dichiarato. Niente
millisecondi grezzi, niente unità imperiali.

## Le metriche si scoprono, non si assumono

Google genera i Takeout con strutture standard, ma le metriche dentro
dipendono da dispositivi e account: un orologio registra SpO2 e
temperatura della pelle, un altro no. Il tool scopre quali metriche
esistono, non fallisce su quelle assenti e nel rapporto dichiara quali ha
trovato e quali no. Le cartelle sconosciute restano nell'inventario.

## Uso rapido

Requisiti: Python 3, solo libreria standard, nessuna libreria aggiuntiva.
I CSV grandi sono letti in streaming. Gli array JSON Fitbit vengono caricati
prima, poi ogni record viene rilasciato durante l'elaborazione; export
eccezionalmente grandi possono richiedere più memoria.

Windows: metti `riordina_salute.py` e `AVVIA-Riordino-Salute.bat` in una
cartella, doppio clic sul BAT, trascina nella finestra lo ZIP del Takeout
(oppure la cartella già estratta) e premi Invio. Poi apri
`salute-riordinata/rapporto.html`.

Da riga di comando, su qualsiasi piattaforma:

```
python riordina_salute.py takeout.zip -o salute-riordinata --fuso Europe/Rome
python riordina_salute.py cartella-estratta --fuso America/New_York
python riordina_salute.py takeout.zip --dettaglio completo
```

- `--fuso`: fuso orario IANA usato per date e giorni (default `Europe/Rome`).
- `--dettaglio completo`: esporta anche ogni campione ad alta frequenza
  (frequenza cardiaca, temperatura, SpO2 e simili). File molto grandi; di
  norma queste serie sono aggregate per giorno.

Istruzioni dettagliate, descrizione degli output, regole di
deduplicazione e limiti noti sono in [ISTRUZIONI.md](ISTRUZIONI.md).

## Privacy

I tuoi dati sanitari non lasciano mai il tuo computer: nessuna connessione
di rete, nessun invio, nessuna telemetria. I CSV prodotti contengono dati
sanitari personali: trattali come tali.

## Collaborare

Questo tool è pubblicato per essere utile. Se lo provi sul tuo export,
proposte, critiche e offerte di aiuto sono benvenute: apri una
[issue](https://github.com/TheOB-git/MyProjects-public/issues). Sono
particolarmente utili segnalazioni da dispositivi, account e forme di
export Fitbit diversi, e correzioni alle regole di deduplicazione. Quando
segnali un problema, descrivi la struttura del tuo export (nomi di
cartelle, tipi di file, dispositivi) senza allegare dati sanitari
personali.

Diritti riservati, nessuna licenza di riuso: se vuoi costruire su questo
tool, accordiamoci prima.
