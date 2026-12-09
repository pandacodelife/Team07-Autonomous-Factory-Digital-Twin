import csv
import io
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from factory.api import create_app


class HistoryTests(unittest.TestCase):
    def test_history_and_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'runs.sqlite'
            with TestClient(create_app(path)) as client:
                self.assertEqual(client.get('/runs').json(), [])
                for scenario in ('normal', 'high_demand'):
                    response = client.post('/runs', json={'scenario_id': scenario, 'arrival_jitter_min': 2, 'dedicated_workers': True})
                    self.assertEqual(response.status_code, 201)
                run_id = response.json()['run_id']
                root = '/runs/' + run_id
                self.assertEqual(client.get(root + '/state?minute=10').json()['time_min'], 10)
                self.assertEqual(client.get(root + '/state?minute=481').status_code, 422)
                self.assertEqual(client.post('/runs', json={'scenario_id':'normal','arrival_jitter_min':6}).status_code, 422)
            with TestClient(create_app(path)) as client:
                rows = client.get('/runs').json()
                self.assertEqual(len(rows), 2)
                self.assertEqual(rows[0]['run_id'], run_id)
                self.assertNotIn('events', rows[0])
                self.assertEqual(len(client.get('/runs?limit=1').json()), 1)
                self.assertEqual(client.get('/runs?limit=0').status_code, 422)
                row = next(csv.DictReader(io.StringIO(client.get(root+'/export?format=summary_csv').text)))
                self.assertEqual(row['run_id'], run_id)
                self.assertEqual(row['completed'], str(rows[0]['summary']['completed']))
