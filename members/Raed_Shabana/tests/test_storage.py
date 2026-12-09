import csv
import io
import tempfile
import unittest
from pathlib import Path
from factory.scenarios import SCENARIOS
from factory.simulation import run_simulation
from factory.storage import RunStore, events_csv


class StorageTests(unittest.TestCase):
    def test_persistence_and_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'runs.sqlite'
            run = run_simulation(SCENARIOS['normal'])
            RunStore(path).save(run)
            self.assertEqual(RunStore(path).get(run['run_id']), run)
            self.assertIsNone(RunStore(path).get('missing'))
            rows = list(csv.DictReader(io.StringIO(events_csv(run))))
            self.assertEqual(len(rows), len(run['events']))
            self.assertEqual(rows[0]['run_id'], run['run_id'])
