# Team 07 — Autonomous Factory Digital Twin

A software-only manufacturing decision-support application and native Open Industry Project (OIP) factory model.

![Application dashboard](application/docs/screenshots/01_factory_3d_isometric_normal.png)

## Components

| Directory | Purpose |
| --- | --- |
| `application/` | FastAPI backend, browser HMI, terminal monitor, mathematical reference engine, command validation, SQLite persistence, dataset experiments and automated tests |
| `Team07_OIP/native/` | Four importable native OIP projects |
| `Team07_OIP/editable/` | Editable scenes, part definitions, virtual PLC programs and tests |
| `Team07_OIP/engineering/` | Layout, tag map, licensing, verification and native screenshots |

## Run the application on Windows

From `final-release/application/`, with Python installed:

```cmd
INSTALL.cmd
RUN-TESTS.cmd
START.cmd
```

Open http://127.0.0.1:8000/ if the browser does not open automatically. Use `STOP.cmd` to stop the server. Runtime files are excluded from Git.

## Run the native factory

Import `Team07_OIP/native/Team07-normal.oip` into Open Industry Project. The other native files provide high-demand, machine-fault and AGV commissioning scenarios. See [the native engineering guide](Team07_OIP/engineering/README.md).

![Native factory](Team07_OIP/engineering/evidence/01_overview_iso.png)

## Engineering scope

The reference model and native OIP scene are separate models. Live Link is optional and requires a local OIP service; it does not connect to physical equipment. The included verification documentation records the original test environment and results. Team 07 reported successful Windows operation on 13 December 2026. Detailed host logs for this particular release are not included.

## Attribution

See [dataset and dependency licenses](application/data/LICENSES.md), [dataset provenance](application/data/DATA_SOURCES.md), and [native asset attribution](Team07_OIP/engineering/ASSET_LICENSES.md). The original source, dataset provenance, native projects and engineering evidence are preserved.

## Integration snapshot

This member-folder snapshot imports the existing Team 07 final release for integration and review. It does not replace the original member prototypes or assign sole authorship of team work to Raed Shabana. The ten commits organize imported components; they do not represent historical development dates.
