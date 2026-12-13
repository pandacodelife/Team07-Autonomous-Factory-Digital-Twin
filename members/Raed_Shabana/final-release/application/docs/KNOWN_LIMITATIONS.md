# Known Limitations & Honest Scope Boundaries

1. **Missing Upstream Archives in Build Session:** Only `FORGE_V15_Factory_Operations_Complete.zip` and `TEAM07_COMPLETE_HANDOFF.md` were attached in the build session; original `.docx` assignments and `Team07_V5_Aligned_Factory.zip` binary `.oip` bundles were not present to inspect directly.
2. **Native Windows & OIP Desktop Execution Pending:** Native OIP physics (Jolt), ST compilation inside OIP, AGV physical fork docking, RTX 3050 Ti GPU WebGL2 FPS, and the 30-minute Windows soak test are marked **NOT RUN** because this build environment is headless Linux.
3. **Representative Generic Workpiece:** The 3D viewport represents a generic fixture-mounted industrial component through M1 CNC preparation and M2 press assembly; it does not claim calibrated electric motor manufacturing.
4. **External Datasets Are Offline Research Benchmarks:** AI4I 2020 (synthetic), Beverage Bottling (real beverage line), and Workers Assembly (external appliance study) are strictly separated in `DATASET_EXPERIMENT` mode and are never presented as calibrated telemetry of Team07's virtual factory.
5. **Virtual-Only Academic Scope:** No physical PLC, fieldbus, or safety-certified industrial control is connected (R8).
