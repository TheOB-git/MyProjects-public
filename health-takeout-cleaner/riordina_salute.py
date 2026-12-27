#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Riordina un export Google Takeout (Fit / Google Health) o Fitbit.

Legge uno ZIP o una cartella estratta, non modifica mai l'originale e produce:
  inventario.csv, metriche/*.csv, riepilogo-giornaliero.csv, sessioni.csv,
  sonno.csv, registro-deduplicazioni.csv, anomalie.csv, rapporto.md/.html

Solo libreria standard Python 3.9+. Pensato per computer modesti:
i CSV grandi vengono letti in streaming e le metriche ad alta frequenza
(frequenza cardiaca ecc.) sono aggregate per giorno, salvo --dettaglio completo.
"""
import argparse, csv, io, json, math, os, re, sys, zipfile
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

VERSIONE = "1.0"

# cartella Google Health -> (metrica, unita, fattore, modalita)
# modalita: punti | somma | media | ultimo  (somma/media/ultimo = aggregato giornaliero)
MAPPA_HEALTH = {
    "Weight": ("peso", "kg", 0.001, "punti"),
    "Height": ("altezza", "cm", 0.1, "punti"),
    "Body Fat": ("grasso_corporeo", "%", 1, "punti"),
    "Steps": ("passi", "passi", 1, "punti"),
    "Distance": ("distanza", "m", 1, "punti"),
    "Calories": ("calorie", "kcal", 1, "somma"),
    "Active Energy Burned": ("calorie_attive", "kcal", 1, "somma"),
    "Heart Rate": ("frequenza_cardiaca", "bpm", 1, "media"),
    "Daily Resting Heart Rate": ("fc_riposo", "bpm", 1, "punti"),
    "Heart Rate Variability": ("hrv_rmssd", "ms", 1, "media"),
    "Daily Heart Rate Variability": ("hrv_giornaliera", "ms", 1, "punti"),
    "Oxygen Saturation": ("spo2", "%", 1, "media"),
    "Daily Oxygen Saturation": ("spo2_giornaliera", "%", 1, "punti"),
    "Daily Respiratory Rate": ("frequenza_respiratoria", "respiri/min", 1, "punti"),
    "Body Temperature": ("temperatura_pelle", "°C", 1, "media"),
    "Core Body Temperature": ("temperatura_interna", "°C", 1, "punti"),
    "Floors": ("piani", "piani", 1, "somma"),
    "Active Zone Minutes": ("minuti_zona_attiva", "min", 1, "somma"),
    "Speed": ("velocita", "km/h", 1, "media"),
    "Demographic Vo2max": ("vo2max", "ml/kg/min", 1, "punti"),
    "Daily Readiness": ("readiness", "punteggio", 1, "punti"),
    "Cardio Load": ("carico_cardio", "carico", 1, "somma"),
    "Active Minutes": ("minuti_attivi_health", "min", 1, "somma"),
}
# colonne valore alternative per alcune cartelle
COLONNE = {
    "Daily Oxygen Saturation": "average percentage",
    "Daily Readiness": "score",
    "Heart Rate Variability": "root mean square of successive differences milliseconds",
    "Daily Heart Rate Variability": "average heart rate variability milliseconds",
    "Cardio Load": "total",
    "Active Zone Minutes": "total minutes",
}
# intervalli di plausibilita (fuori = anomalia segnalata, dato conservato)
PLAUSIBILE = {
    "peso": (25, 350), "altezza": (80, 250), "grasso_corporeo": (2, 70),
    "frequenza_cardiaca": (25, 230), "fc_riposo": (25, 150), "spo2": (50, 100),
    "spo2_giornaliera": (50, 100), "temperatura_pelle": (5, 45),
    "passi": (0, 100000), "velocita": (0, 120),
}
ALTA_FREQUENZA = {"frequenza_cardiaca", "temperatura_pelle", "spo2", "hrv_rmssd", "velocita"}
SOGLIA_POTATURA_PASSI = 300_000
INTERVALLO_POTATURA_PASSI = 100_000


def parse_ts(s):
    if not s:
        return None
    s = s.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


class Sorgente:
    """ZIP o cartella, stessa interfaccia."""
    def __init__(self, percorso):
        self.percorso = Path(percorso)
        self.zip = None
        self.voci = []  # (nome, dimensione)
        if self.percorso.is_file() and zipfile.is_zipfile(self.percorso):
            self.zip = zipfile.ZipFile(self.percorso)
            self.voci = [(i.filename, i.file_size) for i in self.zip.infolist()
                         if not i.is_dir()]
        elif self.percorso.is_dir():
            for root, _dirs, files in os.walk(self.percorso):
                for f in files:
                    p = Path(root) / f
                    self.voci.append((p.relative_to(self.percorso).as_posix(), p.stat().st_size))
        else:
            raise SystemExit(f"Input non riconosciuto (ZIP o cartella): {percorso}")

    def apri_testo(self, nome):
        if self.zip:
            raw = self.zip.open(nome)
        else:
            raw = open(self.percorso / nome, "rb")
        return io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="")

    def leggi_json(self, nome):
        with self.apri_testo(nome) as fh:
            return json.load(fh)


class Raccoglitore:
    def __init__(self, tz, dettaglio_completo=False):
        self.tz = tz
        self.dettaglio = dettaglio_completo
        self.punti = defaultdict(list)       # metrica -> dict
        self.aggregati = defaultdict(dict)   # metrica -> data -> [somma, n, min, max, sorgenti]
        self.sessioni = []
        self.sonno = []
        self.dedupe = []
        self.anomalie = []
        self.giorni_fit = {}                 # data -> dict da Daily activity metrics
        self.visti = set()
        self.fonti = Counter()
        self.out_dir = None
        self.writers = {}
        self.stream_stats = {}   # metrica -> [righe, data_min, data_max]
        self.minuti_passi = {}
        self.prossima_potatura_passi = SOGLIA_POTATURA_PASSI

    def _scrivi_punto(self, metrica, loc, valore, unita, sorgente, origine):
        if self.out_dir is None:
            return
        if metrica not in self.writers:
            percorso = self.out_dir / "metriche" / f"{metrica}.csv"
            percorso.parent.mkdir(parents=True, exist_ok=True)
            fh = open(percorso, "w", newline="", encoding="utf-8")
            w = csv.writer(fh)
            w.writerow(["timestamp_locale", "data", "ora", "valore", "unita", "sorgente", "origine"])
            self.writers[metrica] = (fh, w)
            self.stream_stats[metrica] = [0, loc.date().isoformat(), loc.date().isoformat()]
        fh, w = self.writers[metrica]
        w.writerow([loc.isoformat(), loc.date().isoformat(), loc.strftime("%H:%M:%S"),
                    round(valore, 4), unita, sorgente, origine])
        st = self.stream_stats[metrica]
        st[0] += 1; st[1] = min(st[1], loc.date().isoformat()); st[2] = max(st[2], loc.date().isoformat())

    def chiudi_writer(self):
        for fh, _w in self.writers.values():
            fh.close()
        self.writers = {}

    def locale(self, dt):
        return dt.astimezone(self.tz) if dt.tzinfo else dt.replace(tzinfo=timezone.utc).astimezone(self.tz)

    def aggiungi(self, metrica, unita, dt, valore, sorgente, origine, modalita="punti"):
        if dt is None or valore is None:
            return
        try:
            valore = float(valore)
        except (TypeError, ValueError):
            return
        if math.isnan(valore) or math.isinf(valore):
            return
        loc = self.locale(dt)
        if metrica in ("passi", "distanza"):
            # alta frequenza: scrittura in streaming + somma giornaliera,
            # niente accumulo in memoria (computer con poca RAM)
            if metrica == "passi":
                minuto = dt.replace(second=0, microsecond=0)
                k = (minuto, round(valore, 4))
                if k in self.minuti_passi and self.minuti_passi[k] != sorgente:
                    self.dedupe.append([metrica, loc.isoformat(), valore, sorgente, origine,
                                        f"stesso minuto e valore gia registrato da {self.minuti_passi[k]}"])
                    return
                self.minuti_passi.setdefault(k, sorgente)
                if len(self.minuti_passi) >= self.prossima_potatura_passi:
                    limite = minuto - timedelta(days=3)
                    self.minuti_passi = {kk: vv for kk, vv in self.minuti_passi.items()
                                         if kk[0] >= limite}
                    self.prossima_potatura_passi = (
                        len(self.minuti_passi) + INTERVALLO_POTATURA_PASSI)
            self._scrivi_punto(metrica, loc, valore, unita, sorgente, origine)
            giorno = loc.date().isoformat()
            a = self.aggregati[metrica].setdefault(giorno, [0.0, 0, valore, valore, Counter(), unita])
            a[0] += valore; a[1] += 1; a[4][sorgente] += 1
            self.fonti[sorgente] += 1
            return
        chiave = (metrica, dt.isoformat(), round(valore, 6), sorgente)
        if modalita == "punti" and chiave in self.visti:
            self.dedupe.append([metrica, loc.isoformat(), valore, sorgente, origine,
                                "duplicato esatto (stesso istante, valore e sorgente)"])
            return
        if metrica in ("peso", "altezza", "grasso_corporeo"):
            chiave2 = (metrica, dt.isoformat(), round(valore, 4))
            if chiave2 in self.visti:
                self.dedupe.append([metrica, loc.isoformat(), valore, sorgente, origine,
                                    "stesso istante e valore da altra sorgente (es. copia derivata)"])
                return
            self.visti.add(chiave2)
        if modalita == "punti":
            self.visti.add(chiave)
        lo_hi = PLAUSIBILE.get(metrica)
        if lo_hi and not (lo_hi[0] <= valore <= lo_hi[1]):
            self.anomalie.append([metrica, loc.isoformat(), valore, unita, sorgente, origine,
                                  f"fuori intervallo plausibile {lo_hi[0]}-{lo_hi[1]}"])
        self.fonti[sorgente] += 1
        if modalita in ("somma", "media") and not (self.dettaglio and metrica in ALTA_FREQUENZA):
            giorno = loc.date().isoformat()
            a = self.aggregati[metrica].setdefault(giorno, [0.0, 0, valore, valore, Counter(), unita])
            a[0] += valore; a[1] += 1
            a[2] = min(a[2], valore); a[3] = max(a[3], valore); a[4][sorgente] += 1
        else:
            self.punti[metrica].append({
                "timestamp": loc.isoformat(), "data": loc.date().isoformat(),
                "ora": loc.strftime("%H:%M:%S"), "valore": valore, "unita": unita,
                "sorgente": sorgente, "origine": origine, "_dt": dt})


def dedupe_ravvicinati(r, metrica, minuti=10):
    """Stesso valore ripetuto a pochi minuti dalla stessa sorgente (es. bilancia)."""
    pts = sorted(r.punti.get(metrica, []), key=lambda p: p["_dt"])
    tenuti, ultimo = [], {}
    for p in pts:
        k = (p["sorgente"], round(p["valore"], 4))
        if k in ultimo and (p["_dt"] - ultimo[k]).total_seconds() <= minuti * 60:
            r.dedupe.append([metrica, p["timestamp"], p["valore"], p["sorgente"], p["origine"],
                             f"stesso valore entro {minuti} minuti dalla stessa sorgente"])
            continue
        ultimo[k] = p["_dt"]
        tenuti.append(p)
    r.punti[metrica] = tenuti


def dedupe_passi_sovrapposti(r):
    """Passi: stesso minuto e stesso valore da sorgenti diverse = probabile doppio conteggio."""
    pts = sorted(r.punti.get("passi", []), key=lambda p: p["_dt"])
    tenuti, visti = [], {}
    for p in pts:
        minuto = p["_dt"].replace(second=0, microsecond=0)
        k = (minuto, p["valore"])
        if k in visti and visti[k] != p["sorgente"]:
            r.dedupe.append(["passi", p["timestamp"], p["valore"], p["sorgente"], p["origine"],
                             f"stesso minuto e valore gia registrato da {visti[k]}"])
            continue
        visti.setdefault(k, p["sorgente"])
        tenuti.append(p)
    r.punti["passi"] = tenuti


def dedupe_sonno(r, finestra_minuti=30):
    """Deduplica notti ordinate usando solo le sorgenti nella finestra attiva."""
    r.sonno.sort(key=lambda s: s["_dt"])
    tenute = []
    attive = deque()
    per_fonte = defaultdict(deque)
    finestra = timedelta(minutes=finestra_minuti)

    for sonno in r.sonno:
        limite = sonno["_dt"] - finestra
        while attive and attive[0]["_dt"] < limite:
            scaduto = attive.popleft()
            coda = per_fonte[scaduto["fonte"]]
            coda.popleft()
            if not coda:
                del per_fonte[scaduto["fonte"]]

        duplicato = min(
            (coda[0] for fonte, coda in per_fonte.items()
             if fonte != sonno["fonte"]),
            key=lambda s: s["_dt"],
            default=None,
        )
        if duplicato:
            r.dedupe.append(["sonno", sonno["inizio"], sonno.get("minuti_sonno"),
                             sonno["fonte"], sonno["origine"],
                             f"stessa notte gia presente da {duplicato['fonte']}"])
            continue

        tenute.append(sonno)
        attive.append(sonno)
        per_fonte[sonno["fonte"]].append(sonno)

    r.sonno = tenute


# ---------------------------------------------------------------- parser
def parse_daily_fit(src, r, nome):
    """Takeout/Fit/Daily activity metrics/AAAA-MM-GG.csv (intervalli 15 min)."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})\.csv$", nome)
    if not m:
        return
    data = m.group(1)
    tot = Counter(); hr = []; peso = []
    with src.apri_testo(nome) as fh:
        for row in csv.DictReader(fh):
            def num(col):
                v = (row.get(col) or "").strip()
                try:
                    return float(v)
                except ValueError:
                    return None
            for col, key in [("Step count", "passi"), ("Calories (kcal)", "calorie"),
                             ("Distance (m)", "distanza_m"), ("Move Minutes count", "minuti_movimento"),
                             ("Heart Points", "heart_points"), ("Heart Minutes", "heart_minutes")]:
                v = num(col)
                if v is not None:
                    tot[key] += v
            v = num("Average heart rate (bpm)")
            if v is not None:
                hr.append(v)
            v = num("Average weight (kg)")
            if v is not None:
                peso.append(v)
    if tot or hr or peso:
        r.giorni_fit[data] = {
            "passi_fit": tot.get("passi"), "calorie_fit": tot.get("calorie"),
            "distanza_km_fit": (tot["distanza_m"] / 1000) if "distanza_m" in tot else None,
            "minuti_movimento": tot.get("minuti_movimento"),
            "heart_points": tot.get("heart_points"),
            "fc_media_fit": (sum(hr) / len(hr)) if hr else None,
            "peso_medio_fit": (sum(peso) / len(peso)) if peso else None,
        }


def parse_sessione_fit(src, r, nome):
    try:
        d = src.leggi_json(nome)
    except Exception:
        return
    inizio, fine = parse_ts(d.get("startTime", "")), parse_ts(d.get("endTime", ""))
    if not inizio or not fine:
        return
    att = d.get("fitnessActivity", "")
    agg = {}
    for a in d.get("aggregate", []) or []:
        agg[a.get("metricName", "")] = a.get("floatValue", a.get("intValue"))
    durata_min = (fine - inizio).total_seconds() / 60
    riga = {
        "inizio": r.locale(inizio).isoformat(), "fine": r.locale(fine).isoformat(),
        "data": r.locale(inizio).date().isoformat(), "attivita": att,
        "durata_min": round(durata_min, 1),
        "calorie_kcal": agg.get("com.google.calories.expended"),
        "distanza_m": agg.get("com.google.distance.delta"),
        "passi": agg.get("com.google.step_count.delta"),
        "minuti_attivi": agg.get("com.google.active_minutes"),
        "app": (d.get("application") or {}).get("packageName", ""),
        "origine": nome, "_dt": inizio,
    }
    if att.startswith("sleep") and att != "sleep.awake":
        fasi = Counter()
        for s in d.get("segment", []) or []:
            si, sf = parse_ts(s.get("startTime", "")), parse_ts(s.get("endTime", ""))
            if si and sf:
                fasi[s.get("fitnessActivity", "")] += (sf - si).total_seconds() / 60
        r.sonno.append({**riga, "fonte": "Google Fit",
                        "minuti_sonno": round(sum(v for k, v in fasi.items()
                                                  if k != "sleep.awake"), 1) or round(durata_min, 1),
                        "minuti_sveglio": round(fasi.get("sleep.awake", 0), 1)})
    else:
        r.sessioni.append(riga)


def parse_health_csv(src, r, nome, cartella):
    metrica, unita, fattore, modalita = MAPPA_HEALTH[cartella]
    with src.apri_testo(nome) as fh:
        lettore = csv.DictReader(fh)
        if not lettore.fieldnames:
            return
        col_val = COLONNE.get(cartella)
        if col_val not in (lettore.fieldnames or []):
            candidati = [c for c in lettore.fieldnames
                         if c not in ("timestamp", "data source", "start time", "end time")]
            col_val = candidati[0] if candidati else None
        if not col_val:
            return
        for row in lettore:
            dt = parse_ts(row.get("timestamp") or row.get("start time") or "")
            if cartella == "Active Minutes":
                v = sum(_f(row.get(c)) or 0 for c in ("light", "moderate", "very"))
            else:
                v = _f(row.get(col_val))
            r.aggiungi(metrica, unita, dt, None if v is None else v * fattore,
                       (row.get("data source") or "Google Health").strip(), nome, modalita)


def _f(v):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def parse_sonno_health(src, r, nome):
    with src.apri_testo(nome) as fh:
        for row in csv.DictReader(fh):
            inizio, fine = parse_ts(row.get("sleep_start", "")), parse_ts(row.get("sleep_end", ""))
            if not inizio:
                continue
            r.sonno.append({
                "inizio": r.locale(inizio).isoformat(),
                "fine": r.locale(fine).isoformat() if fine else "",
                "data": r.locale(inizio).date().isoformat(), "attivita": "sleep",
                "durata_min": _f(row.get("minutes_in_sleep_period")),
                "minuti_sonno": _f(row.get("minutes_asleep")),
                "minuti_sveglio": _f(row.get("minutes_awake")),
                "calorie_kcal": None, "distanza_m": None, "passi": None,
                "minuti_attivi": None, "app": row.get("data_source", ""),
                "origine": nome, "fonte": "Google Health", "_dt": inizio})


def parse_all_data_piccoli(src, r, nome, dimensione):
    """Fit/All Data: solo metriche puntuali leggere (peso, grasso, altezza).
    I file enormi ad alta frequenza restano inventariati ma non espansi."""
    m = re.search(r"(?:derived|raw)_(com\.google\.[\w.]+?)_", nome)
    if not m or dimensione > 5_000_000:
        return
    mappa = {"com.google.weight": ("peso", "kg"), "com.google.height": ("altezza", "cm"),
             "com.google.body.fat.percentage": ("grasso_corporeo", "%")}
    if m.group(1) not in mappa:
        return
    metrica, unita = mappa[m.group(1)]
    try:
        d = src.leggi_json(nome)
    except Exception:
        return
    sorgente = d.get("Data Source", "Google Fit")
    for p in d.get("Data Points", []) or []:
        try:
            v = p["fitValue"][0]["value"]["fpVal"]
            dt = datetime.fromtimestamp(int(p["startTimeNanos"]) / 1e9, tz=timezone.utc)
        except Exception:
            continue
        if metrica == "altezza" and v < 3:  # metri -> cm
            v *= 100
        r.aggiungi(metrica, unita, dt, v, sorgente, nome)


def parse_fitbit(src, r, nome):
    """Export Fitbit (takeout Fitbit / account export): JSON con dateTime+value
    in cartelle tipo 'Physical Activity', 'Sleep', 'Heart Rate', 'Weight'."""
    basso = nome.lower()
    mappa = [("weight", "peso", "kg"), ("steps", "passi", "passi"),
             ("distance", "distanza", "km"), ("calories", "calorie", "kcal"),
             ("heart_rate", "frequenza_cardiaca", "bpm"), ("sleep", None, None)]
    scelta = next((x for x in mappa if x[0] in basso), None)
    if not scelta or not basso.endswith(".json"):
        return False
    try:
        dati = src.leggi_json(nome)
    except Exception:
        return False
    if not isinstance(dati, list):
        return False
    _k, metrica, unita = scelta
    for indice in range(len(dati)):
        rec = dati[indice]
        dati[indice] = None
        if not isinstance(rec, dict):
            continue
        dt = parse_ts(str(rec.get("dateTime") or rec.get("startTime") or ""))
        if metrica is None:  # sonno Fitbit
            if dt and rec.get("minutesAsleep") is not None:
                fine = parse_ts(str(rec.get("endTime") or ""))
                r.sonno.append({"inizio": r.locale(dt).isoformat(),
                                "fine": r.locale(fine).isoformat() if fine else "",
                                "data": r.locale(dt).date().isoformat(), "attivita": "sleep",
                                "durata_min": rec.get("timeInBed"),
                                "minuti_sonno": rec.get("minutesAsleep"),
                                "minuti_sveglio": rec.get("minutesAwake"),
                                "calorie_kcal": None, "distanza_m": None, "passi": None,
                                "minuti_attivi": None, "app": "Fitbit",
                                "origine": nome, "fonte": "Fitbit", "_dt": dt})
            continue
        v = rec.get("value")
        if isinstance(v, dict):
            v = v.get("bpm") or v.get("value")
        r.aggiungi(metrica, unita, dt, _f(v), "Fitbit", nome,
                   "media" if metrica == "frequenza_cardiaca" else "punti")
    return True


# ---------------------------------------------------------------- output
def scrivi_csv(percorso, intestazione, righe):
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with open(percorso, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(intestazione)
        w.writerows(righe)


def fmt(v, dec=2):
    if v is None or v == "":
        return ""
    if isinstance(v, float):
        return round(v, dec)
    return v


def riepilogo_giornaliero(r):
    giorni = defaultdict(dict)
    for data, d in r.giorni_fit.items():
        giorni[data].update({k: v for k, v in d.items() if v is not None})
    # passi/distanza da punti (Health) sommati per giorno
    for metrica, chiave, scala in [("passi", "passi_health", 1), ("distanza", "distanza_km_health", 0.001)]:
        for data, a in r.aggregati.get(metrica, {}).items():
            giorni[data][chiave] = a[0] * scala
    for metrica, chiave in [("calorie", "calorie_health"), ("calorie_attive", "calorie_attive"),
                            ("piani", "piani"), ("minuti_zona_attiva", "minuti_zona_attiva"), ("minuti_attivi_health", "minuti_attivi_health"),
                            ("carico_cardio", "carico_cardio")]:
        for data, a in r.aggregati.get(metrica, {}).items():
            giorni[data][chiave] = a[0]
    for metrica, chiave in [("frequenza_cardiaca", "fc_media"), ("spo2", "spo2_media"),
                            ("temperatura_pelle", "temperatura_pelle_media")]:
        for data, a in r.aggregati.get(metrica, {}).items():
            giorni[data][chiave] = a[0] / a[1] if a[1] else None
            if metrica == "frequenza_cardiaca":
                giorni[data]["fc_min"] = a[2]; giorni[data]["fc_max"] = a[3]
    for metrica, chiave in [("peso", "peso_kg"), ("fc_riposo", "fc_riposo"),
                            ("grasso_corporeo", "grasso_corporeo_pct"),
                            ("spo2_giornaliera", "spo2_giornaliera"),
                            ("frequenza_respiratoria", "frequenza_respiratoria"),
                            ("readiness", "readiness"), ("vo2max", "vo2max")]:
        per_giorno = defaultdict(list)
        for p in r.punti.get(metrica, []):
            per_giorno[p["data"]].append(p["valore"])
        for data, valori in per_giorno.items():
            giorni[data][chiave] = sum(valori) / len(valori)
    # sonno attribuito al giorno di risveglio (fine), sessioni per giorno
    for s in r.sonno:
        data = (s["fine"] or s["inizio"])[:10]
        g = giorni[data]
        if s.get("minuti_sonno"):
            g["sonno_min"] = g.get("sonno_min", 0) + s["minuti_sonno"]
    for s in r.sessioni:
        g = giorni[s["data"]]
        g["sessioni"] = g.get("sessioni", 0) + 1
        g["minuti_sessioni"] = g.get("minuti_sessioni", 0) + (s["durata_min"] or 0)
    colonne = ["data", "passi_fit", "passi_health", "distanza_km_fit", "distanza_km_health",
               "calorie_fit", "calorie_health", "calorie_attive", "minuti_movimento",
               "minuti_zona_attiva", "minuti_attivi_health", "heart_points", "piani", "fc_media", "fc_min", "fc_max",
               "fc_media_fit", "fc_riposo", "spo2_media", "spo2_giornaliera",
               "frequenza_respiratoria", "temperatura_pelle_media", "peso_kg", "peso_medio_fit",
               "grasso_corporeo_pct", "vo2max", "readiness", "carico_cardio",
               "sonno_min", "sessioni", "minuti_sessioni"]
    righe = [[data] + [fmt(giorni[data].get(c)) for c in colonne[1:]]
             for data in sorted(giorni)]
    return colonne, righe, giorni


def grafico_svg(serie, titolo, unita, colore="#2563eb", larghezza=900, altezza=220):
    """serie: lista (data, valore). SVG autonomo, nessun JavaScript."""
    punti = [(d, v) for d, v in serie if v is not None]
    if len(punti) < 2:
        return ""
    valori = [v for _d, v in punti]
    vmin, vmax = min(valori), max(valori)
    if vmax == vmin:
        vmax = vmin + 1
    marg = 46
    xs = lambda i: marg + i * (larghezza - marg - 10) / (len(punti) - 1)
    ys = lambda v: 24 + (vmax - v) * (altezza - 56) / (vmax - vmin)
    linea = " ".join(f"{xs(i):.1f},{ys(v):.1f}" for i, (_d, v) in enumerate(punti))
    return (f'<figure><figcaption>{titolo} ({unita}) — {punti[0][0]} → {punti[-1][0]}, '
            f'min {vmin:.1f}, max {vmax:.1f}</figcaption>'
            f'<svg viewBox="0 0 {larghezza} {altezza}" width="100%" role="img">'
            f'<polyline fill="none" stroke="{colore}" stroke-width="1.6" points="{linea}"/>'
            f'<text x="4" y="28" font-size="12">{vmax:.1f}</text>'
            f'<text x="4" y="{altezza-26}" font-size="12">{vmin:.1f}</text>'
            f'<text x="{marg}" y="{altezza-6}" font-size="12">{punti[0][0]}</text>'
            f'<text x="{larghezza-92}" y="{altezza-6}" font-size="12">{punti[-1][0]}</text>'
            f'</svg></figure>')


DIZIONARIO = """# Dizionario dati

Chiavi temporali: `data` = AAAA-MM-GG nel fuso scelto; `timestamp_locale`,
`inizio`, `fine` = ISO 8601 leggibili con offset UTC dichiarato.
Nomi colonna stabili tra versioni.
Unita: sistema metrico e umane (kg, cm, m/km, kcal, bpm, %, gradi C);
durate in secondi (`durata_s`, `sonno_s`) con colonne derivate in minuti
dichiarate (`durata_min`, `minuti_sonno`, `sonno_min`). Niente millisecondi,
nanosecondi o unita imperiali nelle colonne principali. Conversioni applicate:
peso Health grammi->kg, altezza millimetri->cm, distanza m->km nel riepilogo.

## riepilogo-giornaliero.csv (una riga per giorno, tabella ponte per join su `data`)
- passi_fit / passi_health: passi del giorno dalle due pipeline (non sommare)
- distanza_km_fit / distanza_km_health: km del giorno
- calorie_fit: kcal con metabolismo basale; calorie_health / calorie_attive: kcal
- minuti_movimento, minuti_zona_attiva, heart_points, piani
- fc_media/fc_min/fc_max: bpm dai campioni; fc_media_fit: bpm da Fit; fc_riposo: bpm
- spo2_media/spo2_giornaliera: %; frequenza_respiratoria: respiri/min
- temperatura_pelle_media: gradi C (pelle, non interna); peso_kg / peso_medio_fit: kg medi del giorno
- grasso_corporeo_pct: %; vo2max: ml/kg/min; readiness: punteggio; carico_cardio
- sonno_min: minuti di sonno attribuiti al giorno di risveglio
- sessioni / minuti_sessioni: attivita registrate quel giorno

## metriche/<metrica>.csv
timestamp_locale, data, ora, valore, unita, sorgente, origine (file sorgente).
Le metriche ad alta frequenza sono aggregate per giorno salvo dettaglio completo;
passi e distanza restano puntuali in streaming.

## sessioni.csv / sonno.csv
inizio, fine, data, attivita/durata e aggregati; sonno con minuti_sonno,
minuti_sveglio, fonte. Join per data o per intervallo [inizio, fine].

## registro-deduplicazioni.csv / anomalie.csv / inventario.csv
Ogni record rimosso o segnalato con motivo e file di origine: nessuna
aggregazione distruttiva senza traccia.
"""


def main():
    ap = argparse.ArgumentParser(description="Riordina un Takeout Fit/Health o export Fitbit.")
    ap.add_argument("input", help="ZIP del Takeout oppure cartella estratta")
    ap.add_argument("-o", "--output", default="salute-riordinata", help="cartella di output")
    ap.add_argument("--fuso", default="Europe/Rome", help="fuso orario IANA (default Europe/Rome)")
    ap.add_argument("--dettaglio", choices=["giornaliero", "completo"], default="giornaliero",
                    help="completo = anche ogni campione di FC/temperatura/SpO2 (file grandi)")
    args = ap.parse_args()
    tz = ZoneInfo(args.fuso) if ZoneInfo else timezone.utc
    src = Sorgente(args.input)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    r = Raccoglitore(tz, dettaglio_completo=args.dettaglio == "completo")
    r.out_dir = out

    # inventario
    inventario = []
    for nome, dim in sorted(src.voci):
        parti = nome.split("/")
        inventario.append([nome, dim, Path(nome).suffix.lower(),
                           "/".join(parti[:3]) if len(parti) > 2 else nome])
    scrivi_csv(out / "inventario.csv", ["percorso", "byte", "estensione", "area"], inventario)

    riconosciuti = Counter()
    for nome, dim in src.voci:
        basso = nome.lower()
        if "/daily activity metrics/" in basso and basso.endswith(".csv"):
            parse_daily_fit(src, r, nome); riconosciuti["Fit: metriche giornaliere"] += 1
        elif "/all sessions/" in basso and basso.endswith(".json"):
            parse_sessione_fit(src, r, nome); riconosciuti["Fit: sessioni"] += 1
        elif "/all data/" in basso and basso.endswith(".json"):
            parse_all_data_piccoli(src, r, nome, dim); riconosciuti["Fit: All Data (inventario + puntuali)"] += 1
        elif "physical activity" in basso and basso.endswith(".csv"):
            cartella = nome.split("/")[-2]
            if cartella in MAPPA_HEALTH:
                parse_health_csv(src, r, nome, cartella)
                riconosciuti[f"Health: {cartella}"] += 1
        elif "usersleeps_" in basso and basso.endswith(".csv"):
            parse_sonno_health(src, r, nome); riconosciuti["Health: sonno"] += 1
        elif parse_fitbit(src, r, nome):
            riconosciuti["Fitbit"] += 1

    dedupe_ravvicinati(r, "peso")
    r.chiudi_writer()
    # Sonno duplicato tra fonti: stessa notte, inizio entro 30 minuti.
    dedupe_sonno(r)
    r.sessioni.sort(key=lambda s: s["_dt"])

    # metriche puntuali
    riepilogo_metriche = []
    for metrica, (n, a, b) in sorted(r.stream_stats.items()):
        riepilogo_metriche.append((metrica, n, a, b))
    for metrica in sorted((set(r.punti) | set(r.aggregati)) - set(r.stream_stats)):
        righe = []
        for p in sorted(r.punti.get(metrica, []), key=lambda x: x["_dt"]):
            righe.append([p["timestamp"], p["data"], p["ora"], fmt(p["valore"], 4),
                          p["unita"], p["sorgente"], p["origine"]])
        for data in sorted(r.aggregati.get(metrica, {})):
            a = r.aggregati[metrica][data]
            valore = a[0] if metrica in ("calorie", "calorie_attive", "piani",
                                         "minuti_zona_attiva", "carico_cardio") else a[0] / a[1]
            righe.append([data, data, "", fmt(valore, 3), a[5],
                          "; ".join(f"{k} x{v}" for k, v in a[4].most_common()),
                          f"aggregato giornaliero di {a[1]} campioni (min {a[2]:.1f}, max {a[3]:.1f})"])
        if righe:
            scrivi_csv(out / "metriche" / f"{metrica}.csv",
                       ["timestamp_locale", "data", "ora", "valore", "unita", "sorgente", "origine"],
                       righe)
            date = [x[1] for x in righe]
            riepilogo_metriche.append((metrica, len(righe), min(date), max(date)))

    colonne, righe_giorni, giorni = riepilogo_giornaliero(r)
    scrivi_csv(out / "riepilogo-giornaliero.csv", colonne, righe_giorni)
    scrivi_csv(out / "sessioni.csv",
               ["inizio", "fine", "data", "attivita", "durata_s", "durata_min", "calorie_kcal",
                "distanza_m", "passi", "minuti_attivi", "app", "origine"],
               [[s["inizio"], s["fine"], s["data"], s["attivita"],
                 fmt((s["durata_min"] or 0) * 60, 0), s["durata_min"],
                 fmt(s["calorie_kcal"]), fmt(s["distanza_m"]), fmt(s["passi"], 0),
                 fmt(s["minuti_attivi"], 0), s["app"], s["origine"]] for s in r.sessioni])
    scrivi_csv(out / "sonno.csv",
               ["inizio", "fine", "data_inizio", "sonno_s", "minuti_sonno", "minuti_sveglio",
                "durata_periodo_min", "fonte", "origine"],
               [[s["inizio"], s["fine"], s["data"],
                 fmt((s.get("minuti_sonno") or 0) * 60, 0), fmt(s.get("minuti_sonno"), 0),
                 fmt(s.get("minuti_sveglio"), 0), fmt(s.get("durata_min"), 0),
                 s["fonte"], s["origine"]] for s in r.sonno])
    scrivi_csv(out / "registro-deduplicazioni.csv",
               ["metrica", "timestamp", "valore", "sorgente", "origine", "motivo"], r.dedupe)
    scrivi_csv(out / "anomalie.csv",
               ["metrica", "timestamp", "valore", "unita", "sorgente", "origine", "nota"], r.anomalie)

    # rapporto
    date_giorni = sorted(giorni)
    buchi = []
    if date_giorni:
        d0 = datetime.fromisoformat(date_giorni[0]).date()
        d1 = datetime.fromisoformat(date_giorni[-1]).date()
        presenti = set(date_giorni)
        mancanti, inizio_buco = 0, None
        d = d0
        while d <= d1:
            if d.isoformat() not in presenti:
                mancanti += 1
                inizio_buco = inizio_buco or d
            elif inizio_buco:
                buchi.append((inizio_buco.isoformat(), (d - timedelta(days=1)).isoformat(),
                              (d - inizio_buco).days))
                inizio_buco = None
            d += timedelta(days=1)
        if inizio_buco:
            buchi.append((inizio_buco.isoformat(), d1.isoformat(), (d1 - inizio_buco).days + 1))
    att = Counter(s["attivita"] for s in r.sessioni)
    righe_md = [
        "# Dati salute riordinati", "",
        f"Generato il {datetime.now(tz).strftime('%Y-%m-%d %H:%M')} ({args.fuso}) da `{args.input}`. "
        "L'originale non e stato modificato.", "",
        "## Inventario", "",
        f"- File totali: {len(src.voci)} ({sum(d for _n, d in src.voci)/1e9:.2f} GB non compressi)",
        f"- Aree riconosciute: {dict(riconosciuti)}",
        f"- Giorni con dati nel riepilogo: {len(date_giorni)}"
        + (f", dal {date_giorni[0]} al {date_giorni[-1]}" if date_giorni else ""),
        f"- Sessioni: {len(r.sessioni)} {dict(att.most_common())}",
        f"- Notti di sonno: {len(r.sonno)}",
        f"- Record deduplicati: {len(r.dedupe)} (dettaglio in registro-deduplicazioni.csv)",
        f"- Anomalie segnalate: {len(r.anomalie)} (dettaglio in anomalie.csv)", "",
        "## Metriche", "",
        "| metrica | righe | dal | al |", "|---|---|---|---|",
    ]
    righe_md += [f"| {m} | {n} | {a} | {b} |" for m, n, a, b in sorted(riepilogo_metriche)]
    attese = {v[0] for v in MAPPA_HEALTH.values()} | {"peso", "altezza", "grasso_corporeo"}
    trovate = {m for m, _n, _a, _b in riepilogo_metriche}
    righe_md += ["", "Metriche cercate e non trovate in questo export: "
                 + (", ".join(sorted(attese - trovate)) or "nessuna") + ".",
                 "Le metriche presenti variano per dispositivo e account: "
                 "l'assenza non e un errore."]
    righe_md += ["", "## Buchi nel riepilogo giornaliero (oltre 30 giorni)", ""]
    righe_md += [f"- {a} → {b} ({n} giorni)" for a, b, n in buchi if n > 30] or ["- nessuno"]
    righe_md += ["", "## Note di lettura", "",
                 "- `passi_fit` e `passi_health` possono differire: sono due pipeline diverse "
                 "(Fit aggregato a 15 minuti, Health campioni del dispositivo). Non sommarli.",
                 "- Le calorie Fit includono in genere il metabolismo basale; `calorie_attive` no.",
                 "- Il sonno e attribuito nel riepilogo al giorno di risveglio.",
                 "- Le metriche ad alta frequenza sono aggregate per giorno "
                 "(media, con min/max nell'origine), salvo --dettaglio completo.",
                 "- I duplicati rimossi sono elencati con motivo; nessun dato e stato cancellato "
                 "dall'originale.", "",
                 "## Incroci possibili con altre fonti", "",
                 "- `riepilogo-giornaliero.csv` e la tabella ponte: chiave `data` (AAAA-MM-GG, "
                 f"fuso {args.fuso}) per unire diario alimentare, misure corporee e allenamenti "
                 "di app di palestra aggregati per giorno.",
                 "- `sessioni.csv` e `sonno.csv` hanno inizio/fine ISO 8601 con offset: "
                 "join per intervallo con allenamenti registrati altrove.",
                 "- `metriche/peso.csv` si confronta con fogli misure per data; "
                 "passi/sonno/FC a riposo contro diario alimentare per giorno.",
                 "- Nomi colonna stabili e documentati in dizionario-dati.md."]
    (out / "dizionario-dati.md").write_text(DIZIONARIO, encoding="utf-8")
    (out / "rapporto.md").write_text("\n".join(righe_md) + "\n", encoding="utf-8")

    def serie(chiave):
        return [(d, giorni[d].get(chiave)) for d in date_giorni]
    grafici = "".join([
        grafico_svg(serie("peso_kg"), "Peso", "kg"),
        grafico_svg(serie("passi_fit"), "Passi giornalieri (Fit)", "passi", "#059669"),
        grafico_svg(serie("sonno_min"), "Sonno", "minuti", "#7c3aed"),
        grafico_svg(serie("fc_riposo"), "Frequenza cardiaca a riposo", "bpm", "#dc2626"),
    ])
    html = ("<!DOCTYPE html><html lang=\"it\"><head><meta charset=\"utf-8\">"
            "<title>Dati salute riordinati</title><style>body{font-family:system-ui,sans-serif;"
            "max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.5}"
            "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 10px}"
            "figure{margin:1.5rem 0}</style></head><body>"
            + "\n".join(f"<p>{x}</p>" if not x.startswith(("#", "|", "-")) else
                        (f"<h1>{x[2:]}</h1>" if x.startswith("# ") else
                         f"<h2>{x[3:]}</h2>" if x.startswith("## ") else
                         f"<li>{x[2:]}</li>" if x.startswith("- ") else x)
                        for x in righe_md if x)
            + grafici + "</body></html>")
    (out / "rapporto.html").write_text(html, encoding="utf-8")
    print(f"Fatto: {len(src.voci)} file, {len(date_giorni)} giorni, "
          f"{len(r.sessioni)} sessioni, {len(r.sonno)} notti, "
          f"{len(r.dedupe)} deduplicazioni, {len(r.anomalie)} anomalie.")
    print(f"Output in {out}/ (rapporto.html, riepilogo-giornaliero.csv, metriche/)")


if __name__ == "__main__":
    main()
