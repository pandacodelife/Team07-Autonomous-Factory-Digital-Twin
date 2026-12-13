# Source Audit & Preservation Record

## Supplied Inputs Audited
1. `TEAM07_COMPLETE_HANDOFF.md` — Authoritative acceptance contract (R1–R8), Assignment 2 mathematical reference values, OIP Live Link v1 interface specification, and external dataset citations.
2. `FORGE_V15_Factory_Operations_Complete.zip` (`FORGE_Factory_Twin_V15/`) — Preserved untouched outside the final release; audited in full.

## Files Referenced in Prompt Not Supplied in Build Environment
The following archives/documents were not attached in this build environment and therefore could not be directly inspected:
- `Team07_Assignment1_Proposal (3).docx`
- `Team07_Assignment2_Analysis.docx`
- `Team07-Autonomous-Factory-Digital-Twin-main (3).zip`
- `Team07_V5_Aligned_Factory.zip`
- `TEAM07_OIP_ONLY_MASTER_PROMPT.md`

All academic requirements (R1–R8), reference math, team responsibilities, and OIP specifications were grounded directly in `TEAM07_COMPLETE_HANDOFF.md`.

## Root Defects Identified in `FORGE_V15_Factory_Operations_Complete.zip`
1. **Incompatible Canvas Context Reuse (`frontend/factory_scene.js`):** When `ForgeRenderer` called `canvas.getContext('webgl')` and subsequently failed (shader/driver error), `ForgeCanvasRenderer` attempted `canvas.getContext('2d')` on the same `<canvas>` node, which returns `null` per the HTML5 specification, leaving a permanent black viewport.
2. **Static / Held Viewport (`frontend/cinema.js` & `factory_scene.js`):** `prefers-reduced-motion` silently froze `scenePaused`, `cinema.js` had no backend Start/Pause/Reset controls, and `MODEL CLOCK HELD` remained stuck when backend started paused.
3. **Disconnected 3D Animation:** Conveyor boxes moved via a pure sinusoidal formula (`i*2.15 + slide`) with no job IDs, no FIFO buffer blocking, no AGV, and no tie to M1/M2 states.
4. **Missing Assignment 2 R1–R8 Academic Model:** `standalone/demo_server.py` ran a synthetic 6-station demo (`M1,M2,R1,M3,QC1,PK1`) instead of Team07's 480-min M1(4m)/M2(6m) reference model, R3 10-seed paired policy comparison, R6 >85% worker utilization rule, and OIP Live Link v1 client.
5. **UI Clutter & Legacy Accumulation:** 10+ overlapping `START_FORGE_V7..V15.cmd` launchers, 7 legacy slide decks, 6 fragmented HTML pages, and promotional AI-style banners (`FORGE / INDUSTRIAL INTELLIGENCE VERSION 13`, `Operational awareness, not just visualization`, etc.).
