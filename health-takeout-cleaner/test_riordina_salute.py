import unittest
from datetime import datetime, timedelta, timezone

import riordina_salute as cleaner


class DedupeSonnoTests(unittest.TestCase):
    def make_sleep(self, minute, source, origin):
        timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=minute)
        return {
            "_dt": timestamp,
            "inizio": timestamp.isoformat(),
            "minuti_sonno": 420,
            "fonte": source,
            "origine": origin,
        }

    def test_deduplicates_only_different_sources_inside_window(self):
        first = self.make_sleep(0, "Fit", "fit.json")
        same_source = self.make_sleep(10, "Fit", "fit-2.json")
        duplicate = self.make_sleep(20, "Health", "health.csv")
        at_boundary = self.make_sleep(30, "Health", "health-boundary.csv")
        outside_window = self.make_sleep(51, "Health", "health-2.csv")
        collector = type("Collector", (), {
            "sonno": [outside_window, at_boundary, duplicate, same_source, first],
            "dedupe": [],
        })()

        cleaner.dedupe_sonno(collector)

        self.assertEqual(collector.sonno, [first, same_source, outside_window])
        self.assertEqual(len(collector.dedupe), 2)
        self.assertIn("Fit", collector.dedupe[0][-1])


class PassStepPruningTests(unittest.TestCase):
    def test_pruning_is_amortized_and_expires_old_minutes(self):
        collector = cleaner.Raccoglitore(timezone.utc)
        collector.prossima_potatura_passi = 3

        class CountingDict(dict):
            items_calls = 0

            def items(self):
                CountingDict.items_calls += 1
                return super().items()

        CountingDict.items_calls = 0
        collector.minuti_passi = CountingDict()
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for minute in (0, 1, 2):
            timestamp = base + timedelta(minutes=minute)
            collector.aggiungi("passi", "passi", timestamp, minute, "Fit", "steps.csv")

        self.assertEqual(CountingDict.items_calls, 1)
        self.assertEqual(len(collector.minuti_passi), 3)
        self.assertEqual(collector.prossima_potatura_passi, 3 + cleaner.INTERVALLO_POTATURA_PASSI)

        collector.prossima_potatura_passi = 4
        collector.minuti_passi = CountingDict(collector.minuti_passi)
        collector.aggiungi("passi", "passi", base + timedelta(days=4), 4, "Fit", "steps.csv")
        self.assertEqual(CountingDict.items_calls, 2)
        self.assertEqual(len(collector.minuti_passi), 1)


class FitbitMemoryTests(unittest.TestCase):
    def test_processed_records_are_released_from_loaded_array(self):
        records = [
            {"dateTime": "2026-01-01T10:00:00Z", "value": {"bpm": 72}},
            {"dateTime": "2026-01-01T10:01:00Z", "value": {"bpm": 74}},
        ]

        class Source:
            def leggi_json(self, _name):
                return records

        collector = cleaner.Raccoglitore(timezone.utc)
        parsed = cleaner.parse_fitbit(Source(), collector, "heart_rate.json")

        self.assertTrue(parsed)
        self.assertEqual(records, [None, None])
        self.assertEqual(collector.aggregati["frequenza_cardiaca"]["2026-01-01"][1], 2)


if __name__ == "__main__":
    unittest.main()
