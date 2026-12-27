# Health data, cleaned up

*Summary sheet for Health Takeout Cleaner: what it does, what it produces
and what it does not do. No personal data on this page: this describes the
tool, not any person.*

[Scheda in italiano](SCHEDA.md) · [Presentation](README.md) ·
[Detailed instructions](ISTRUZIONI.md)

## The problem

A health export downloaded from Google Takeout or Fitbit holds thousands of
JSON and CSV files with technical names. The same measurement can be
recorded by several sources at once, watch, phone, scale, manual entry:
steps counted twice, the same night of sleep in two pipelines, repeated
weigh-ins, values in raw units nobody reads. The data belongs to the user,
but in that form it can neither be read nor joined with other sources such
as a food diary, body measurements or a gym app export.

## What the tool does

It runs locally, on the user's computer, with Python 3 and the standard
library only. It reads the export without ever modifying it and produces a
folder of clean data:

- **Full inventory** of every file in the export, with size and area,
  including unrecognised folders.
- **One CSV per metric**: weight, steps, distance, calories, heart rate,
  sleep, SpO2, temperature, body fat and whatever else is present, with
  local ISO 8601 timestamp, date, time, value, unit, source and origin
  file.
- **Daily summary**, one row per day, designed as a bridge table: the
  `data` key joins it with a food diary, body measurements and gym apps.
- **Sessions and sleep** with start and end times, for interval joins.
- **Readable report** in HTML and Markdown: time coverage, metrics found
  and not found, gaps, charts, plus a data dictionary with the meaning and
  unit of every column.

## Supported inputs

- **Google Takeout, Fit and Google Health areas**, as a ZIP or an extracted
  folder. Google generates exports with standard structures, but the
  metrics inside depend on devices and account: one watch records SpO2 and
  skin temperature, another does not. The tool discovers which metrics
  exist, does not fail on the missing ones, and states in the report which
  were found and which were not.
- **Fitbit exports**: the common JSON files are recognised, steps,
  distance, calories, weight, heart rate, sleep. Different structures stay
  in the inventory.

## Human, metric units

No raw values to interpret: metric system throughout, kg, cm, metres and
kilometres, kcal, bpm, percentages and degrees Celsius. Durations are in
**seconds**, with any derived minute columns declared in the data
dictionary. Dates are readable ISO 8601 with a declared, configurable time
zone. No raw milliseconds or nanoseconds in the main columns, no imperial
units.

## Deduplication with a log

Redundancies are removed from the outputs only, never from the original,
and every removal is listed with its reason in
`registro-deduplicazioni.csv`:

- exact duplicates, same instant, value and source;
- the same weight repeated within a few minutes by the same source, for
  example a scale sending the same weigh-in several times;
- steps with the same minute and value from different sources, the classic
  watch-plus-phone double count;
- the same night of sleep present in both Fit and Google Health or Fitbit.

Implausible values are not hidden: they land in `anomalie.csv`, flagged but
kept, so the decision stays with the user.

## Privacy

Everything stays on the user's computer: no network access, no uploads, no
telemetry, original export never modified. The CSV files produced contain
personal health data and should be treated as such: this sheet and the tool
can be shared, the outputs cannot, unless the person concerned explicitly
chooses to.

## How to use it

Windows: put `riordina_salute.py` and `AVVIA-Riordino-Salute.bat` in a
folder, double-click the BAT, drag the Takeout ZIP or the extracted folder
into the window and press Enter. Then open `salute-riordinata/rapporto.html`.

Command line, any platform:

```
python riordina_salute.py takeout.zip -o salute-riordinata --fuso Europe/Rome
python riordina_salute.py extracted-folder --fuso America/New_York
python riordina_salute.py takeout.zip --dettaglio completo
```

- `--fuso`: IANA time zone used for dates and days, default `Europe/Rome`.
- `--dettaglio completo`: also export every high-frequency sample, heart
  rate, temperature, SpO2 and similar. Very large files; by default these
  series are aggregated per day.

Large CSV files are read in streaming. Fitbit JSON arrays are loaded first,
then records are released as they are processed; unusually large exports may
still need more memory.

## Known limits

- The huge raw files in `Fit/All Data`, per-second heart rate, position and
  similar samples, are inventoried; only light point metrics, weight,
  height, body fat, are expanded. High-frequency series come from the
  Google Health folders aggregated per day, unless `--dettaglio completo`
  is used.
- Activity TCX files are inventoried; sessions are read from the equivalent
  JSON files.
- Uncommon Fitbit structures stay in the inventory, without normalisation.
- `passi_fit` and `passi_health` are two different pipelines: do not add
  them together.
- Fit calories generally include basal metabolism, so they are not purely
  active calories.
- The tool does not correct values: it reports measurements, sources and
  anomalies. If a source recorded a wrong value, it stays visible as such.

## Collaborating

Reports from different devices, accounts and export shapes are especially
useful, as are corrections to the deduplication rules: open an
[issue](https://github.com/TheOB-git/MyProjects-public/issues) describing
the structure of your export, folder names, file types, devices, without
attaching personal health data.

Rights are reserved and no reuse licence is granted: if you want to build
on this tool, let us agree on it first.
