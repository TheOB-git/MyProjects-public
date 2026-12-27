# Dati salute riordinati

*Scheda riassuntiva di Health Takeout Cleaner: che cosa fa, che cosa produce
e che cosa non fa. Nessun dato personale in questa pagina: è la descrizione
del tool, non un rapporto su una persona.*

[English summary](SUMMARY.md) · [Presentazione](README.it.md) ·
[Istruzioni dettagliate](ISTRUZIONI.md)

## Il problema

Un export salute scaricato da Google Takeout o da Fitbit contiene migliaia
di file JSON e CSV con nomi tecnici. La stessa misura può essere registrata
da più sorgenti insieme, orologio, telefono, bilancia, inserimento manuale:
passi contati due volte, la stessa notte di sonno in due pipeline diverse,
pesate ripetute, valori in unità grezze che nessuno legge. I dati sono
dell'utente, ma in quella forma non si possono né leggere né incrociare con
altre fonti, come un diario alimentare, le misure corporee o l'export di
un'app di palestra.

## Che cosa fa il tool

Gira in locale, sul computer dell'utente, con Python 3 e sola libreria
standard. Legge l'export senza mai modificarlo e produce una cartella di
dati puliti:

- **Inventario completo** di ogni file dell'export, con dimensione e area,
  comprese le cartelle non riconosciute.
- **Un CSV per metrica**: peso, passi, distanza, calorie, frequenza
  cardiaca, sonno, SpO2, temperatura, grasso corporeo e le altre metriche
  presenti, con timestamp locale ISO 8601, data, ora, valore, unità,
  sorgente e file di origine.
- **Riepilogo giornaliero**, una riga per giorno, pensato come tabella
  ponte: la chiave `data` permette l'incrocio con diario alimentare,
  misure corporee e app di palestra.
- **Sessioni e sonno** con inizio e fine, per incroci a intervallo.
- **Rapporto leggibile** in HTML e Markdown: copertura temporale, metriche
  trovate e non trovate, buchi nei dati, grafici, più un dizionario dati
  con significato e unità di ogni colonna.

## Input supportati

- **Google Takeout, aree Fit e Google Health**, come ZIP o cartella già
  estratta. Google genera gli export con strutture standard, ma le
  metriche presenti dipendono da dispositivi e account: un orologio può
  registrare SpO2 e temperatura della pelle, un altro no. Il tool scopre
  quali metriche esistono, non fallisce su quelle assenti e nel rapporto
  dichiara quali ha trovato e quali no.
- **Export Fitbit**: riconosciuti i JSON comuni, passi, distanza, calorie,
  peso, frequenza cardiaca, sonno. Strutture diverse restano
  nell'inventario.

## Unità umane e metriche

Niente valori grezzi da interpretare: sistema metrico ovunque, kg, cm,
metri e chilometri, kcal, bpm, percentuali e gradi Celsius. Le durate sono
in **secondi**, con eventuali colonne derivate in minuti dichiarate nel
dizionario dati. Le date sono ISO 8601 leggibili, con fuso orario dichiarato
e configurabile. Niente millisecondi o nanosecondi grezzi nelle colonne
principali, niente unità imperiali.

## Deduplicazione con registro

Le ridondanze vengono rimosse solo dagli output, mai dall'originale, e ogni
rimozione è elencata con il motivo in `registro-deduplicazioni.csv`:

- duplicati esatti, stesso istante, valore e sorgente;
- stesso peso ripetuto entro pochi minuti dalla stessa sorgente, per
  esempio una bilancia che invia più volte la stessa pesata;
- passi con stesso minuto e valore da sorgenti diverse, il classico doppio
  conteggio tra orologio e telefono;
- stessa notte di sonno presente sia in Fit sia in Google Health o Fitbit.

I valori implausibili non vengono nascosti: finiscono in `anomalie.csv`,
segnalati ma conservati, così la decisione resta all'utente.

## Privacy

Tutto resta sul computer dell'utente: nessuna connessione di rete, nessun
invio, nessuna telemetria, export originale mai modificato. I CSV prodotti
contengono dati sanitari personali e vanno trattati come tali: questa
scheda e il tool possono essere condivisi, gli output no, salvo scelta
esplicita dell'interessato.

## Come usarlo

Windows: mettere `riordina_salute.py` e `AVVIA-Riordino-Salute.bat` in una
cartella, fare doppio clic sul BAT, trascinare nella finestra lo ZIP del
Takeout o la cartella estratta e premere Invio. Poi aprire
`salute-riordinata/rapporto.html`.

Da riga di comando, su qualsiasi piattaforma:

```
python riordina_salute.py takeout.zip -o salute-riordinata --fuso Europe/Rome
python riordina_salute.py cartella-estratta --fuso America/New_York
python riordina_salute.py takeout.zip --dettaglio completo
```

- `--fuso`: fuso orario IANA usato per date e giorni, default
  `Europe/Rome`.
- `--dettaglio completo`: esporta anche ogni campione ad alta frequenza,
  frequenza cardiaca, temperatura, SpO2 e simili. File molto grandi; di
  norma queste serie sono aggregate per giorno.

I CSV grandi sono letti in streaming. Gli array JSON Fitbit vengono caricati
prima, poi ogni record viene rilasciato durante l'elaborazione; export
eccezionalmente grandi possono richiedere più memoria.

## Limiti noti

- I file grezzi enormi di `Fit/All Data`, campioni al secondo di frequenza
  cardiaca, posizione e simili, sono inventariati; vengono espanse solo le
  metriche puntuali leggere, peso, altezza, grasso corporeo. Le serie ad
  alta frequenza arrivano dalle cartelle Google Health aggregate per giorno,
  salvo `--dettaglio completo`.
- I file TCX delle attività sono inventariati; le sessioni sono lette dai
  JSON equivalenti.
- Strutture Fitbit non comuni restano nell'inventario, senza
  normalizzazione.
- `passi_fit` e `passi_health` sono due pipeline diverse: non vanno
  sommati.
- Le calorie Fit includono in genere il metabolismo basale, quindi non
  sono calorie puramente attive.
- Il tool non corregge i valori: riporta misure, sorgenti e anomalie. Se
  una sorgente ha registrato un valore sbagliato, resta visibile come tale.

## Collaborare

Segnalazioni da dispositivi, account e forme di export diversi sono
particolarmente utili, come le correzioni alle regole di deduplicazione:
aprire una [issue](https://github.com/TheOB-git/MyProjects-public/issues)
descrivendo la struttura dell'export, nomi di cartelle, tipi di file,
dispositivi, senza allegare dati sanitari personali.

Diritti riservati, nessuna licenza di riuso: per costruire su questo tool,
accordarsi prima.
