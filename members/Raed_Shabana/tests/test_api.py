import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from factory.api import create_app


class ApiTests(unittest.TestCase):
    def test_run_and_export(self):
        with tempfile.TemporaryDirectory() as temp:
            with TestClient(create_app(Path(temp) / 'runs.sqlite')) as client:
                self.assertEqual(client.get('/').status_code, 200)
                self.assertIn('Factory Digital Twin', client.get('/').text)
                self.assertEqual(client.get('/assets/app.js').status_code, 200)
                self.assertEqual(len(client.get('/scenarios').json()), 3)
                response = client.post('/runs', json={'scenario_id':'machine_fault','seed':42})
                self.assertEqual(response.status_code, 201)
                root = '/runs/' + response.json()['run_id']
                self.assertEqual(client.get(root+'/kpis').json()['summary']['completed'], 69)
                self.assertEqual(client.get(root+'/state').json()['time_min'], 480)
                self.assertTrue(client.get(root+'/events').json())
                self.assertIn('text/csv', client.get(root+'/export?format=csv').headers['content-type'])
                self.assertEqual(client.get(root+'/export').json()['summary']['completed'], 69)
                self.assertEqual(client.get(root+'/export?format=bad').status_code, 400)
                self.assertEqual(client.post('/runs',json={'scenario_id':'invalid'}).status_code,404)
                self.assertEqual(client.post('/runs',json={'scenario_id':'normal','seed':1.2}).status_code,422)
                self.assertEqual(client.get('/runs/missing').status_code,404)
                self.assertEqual(client.post(root+'/commands', json={}).status_code,404)
