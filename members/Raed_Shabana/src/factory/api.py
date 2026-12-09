"""Local API for the virtual reference line. No physical control endpoints."""
import os
from pathlib import Path
from dataclasses import replace
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StrictInt, StrictBool
from .scenarios import SCENARIOS
from .simulation import run_simulation
from .storage import RunStore, events_csv, summary_csv
from .replay import snapshot


class RunRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario_id: str
    seed: StrictInt = 42
    arrival_jitter_min: StrictInt = 0
    dedicated_workers: StrictBool = False


def create_app(database):
    app = FastAPI(title='Team 07 | Virtual Factory')
    store = RunStore(database)
    web = Path(__file__).parent / 'web'
    app.mount('/assets', StaticFiles(directory=web), name='assets')

    def find(run_id):
        run = store.get(run_id)
        if run is None:
            raise HTTPException(404, 'Run not found')
        return run

    @app.get('/', include_in_schema=False)
    def home():
        return FileResponse(web / 'index.html')

    @app.get('/scenarios')
    def scenarios():
        return [s.to_dict() for s in SCENARIOS.values()]

    @app.get('/runs')
    def recent_runs(limit: int = Query(20, ge=1, le=100)):
        return store.recent(limit)

    @app.post('/runs', status_code=201)
    def create_run(request: RunRequest):
        if request.scenario_id not in SCENARIOS:
            raise HTTPException(404, 'Unknown scenario')
        try:
            scenario = replace(SCENARIOS[request.scenario_id], seed=request.seed,
                               arrival_jitter_min=request.arrival_jitter_min,
                               dedicated_workers=request.dedicated_workers)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        run = run_simulation(scenario)
        store.save(run)
        return {k: v for k, v in run.items() if k != 'events'}

    @app.get('/runs/{run_id}')
    def metadata(run_id: str):
        return {k: v for k, v in find(run_id).items() if k != 'events'}

    @app.get('/runs/{run_id}/state')
    def state(run_id: str, minute: int | None = None):
        run = find(run_id)
        if minute is None:
            return run['state']
        try:
            return snapshot(run, minute)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get('/runs/{run_id}/events')
    def events(run_id: str):
        return find(run_id)['events']

    @app.get('/runs/{run_id}/kpis')
    def kpis(run_id: str):
        return {'run_id': run_id, 'status': 'provisional_reference_summary', 'summary': find(run_id)['summary']}

    @app.get('/runs/{run_id}/export')
    def export(run_id: str, format: str = 'json'):
        run = find(run_id)
        if format == 'csv':
            return Response(events_csv(run), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename="events-{run_id}.csv"'})
        if format == 'summary_csv':
            return Response(summary_csv(run), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename="summary-{run_id}.csv"'})
        if format != 'json':
            raise HTTPException(400, 'Use json, csv or summary_csv')
        import json
        return Response(json.dumps(run, indent=2), media_type='application/json', headers={'Content-Disposition': f'attachment; filename="run-{run_id}.json"'})

    return app


def local_app():
    path = Path(os.environ.get('FACTORY_DB', str(Path.home() / '.team07-factory' / 'runs.sqlite')))
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_app(path)
