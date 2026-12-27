# Health Takeout Cleaner

*A local tool that turns a Google Takeout (Fit / Google Health) or Fitbit
export into clean, human-readable, reusable data.*

[Presentazione in italiano](README.it.md) · [Summary sheet](SUMMARY.md) ·
[Istruzioni dettagliate](ISTRUZIONI.md)

## The problem

A health export is not really your data in a usable form. It is thousands
of JSON and CSV files with technical names, the same measurement recorded
by several sources at once (watch, phone, scale, manual entry), duplicated
steps, the same night of sleep in two pipelines, and values in raw units
nobody reads. The data is yours, but answering a simple question such as
"how did my weight, steps and sleep move over the last five years?" takes
an afternoon of archaeology.

## What it does

Everything runs locally, on your own computer. The original export is
never modified and nothing is sent anywhere.

- **Full inventory** of every file in the export, with size and area.
- **Per-metric CSV files**: weight, steps, distance, calories, heart rate,
  sleep, SpO2, temperature, body fat and whatever else your devices
  recorded, with ISO 8601 local timestamps, value, unit and source.
- **One row per day** in `riepilogo-giornaliero.csv`, designed as a bridge
  table: join it on the `data` key with a food diary, body measurements
  or a gym app export.
- **Sessions and sleep** with start and end times, for interval joins.
- **Deduplication with a log**: exact duplicates, repeated weigh-ins,
  double-counted steps from different sources and duplicated nights are
  removed from the outputs only, and every removal is listed with its
  reason in `registro-deduplicazioni.csv`.
- **Anomalies flagged, not hidden**: implausible values are reported in
  `anomalie.csv` and kept.
- **A readable report** (`rapporto.html` / `rapporto.md`) with coverage,
  metrics found and not found, gaps and charts, plus a data dictionary.

Units are human and metric throughout: kg, cm, metres and kilometres,
kcal, bpm, durations in seconds, readable ISO dates with a declared time
zone. No raw milliseconds, no imperial units.

## Metrics are discovered, not assumed

Google generates Takeout exports with standard structures, but the metrics
inside depend on your devices and account: one watch records SpO2 and skin
temperature, another does not. The tool discovers which metrics exist,
does not fail on the missing ones, and states in the report which were
found and which were not. Unknown folders stay in the inventory.

## Quick start

Requirements: Python 3, standard library only, no extra packages. Large CSV
files are read in streaming. Fitbit JSON arrays are loaded first, then each
record is released as it is processed; unusually large exports may still
need more memory.

Windows: put `riordina_salute.py` and `AVVIA-Riordino-Salute.bat` in a
folder, double-click the BAT, drag the Takeout ZIP (or the extracted
folder) into the window and press Enter. Then open
`salute-riordinata/rapporto.html`.

Command line, any platform:

```
python riordina_salute.py takeout.zip -o salute-riordinata --fuso Europe/Rome
python riordina_salute.py extracted-folder --fuso America/New_York
python riordina_salute.py takeout.zip --dettaglio completo
```

- `--fuso`: IANA time zone used for dates and days (default `Europe/Rome`).
- `--dettaglio completo`: also export every high-frequency sample (heart
  rate, temperature, SpO2 and similar). Very large files; by default these
  series are aggregated per day.

Detailed instructions, output description, deduplication rules and known
limits are in [ISTRUZIONI.md](ISTRUZIONI.md) (Italian, with an English
summary).

## Privacy

Your health data never leaves your computer: no network access, no
uploads, no telemetry. The CSV files produced contain personal health
data; treat them as such.

## Collaborating

This tool is published to be useful. If you try it on your own export,
proposals, criticism and offers to help are welcome: open an
[issue](https://github.com/TheOB-git/MyProjects-public/issues). Reports
from different devices, accounts and Fitbit export shapes are especially
useful, as are corrections to the deduplication rules. When you report a
problem, describe the structure of your export (folder names, file types,
devices) without attaching personal health data.

Rights are reserved and no reuse licence is granted: if you want to build
on this tool, let us agree on it first.
