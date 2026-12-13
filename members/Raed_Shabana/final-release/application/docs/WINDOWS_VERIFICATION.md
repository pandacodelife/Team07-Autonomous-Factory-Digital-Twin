# Windows verification

The initial release was verified in a Linux environment. Team 07 subsequently reported successful operation and testing on Windows on 13 December 2026. The Windows test logs for this specific OIP/application release, detailed hardware measurements, sustained-duration tests and full native Live Link integration results are not included in the supplied evidence.

## Reproduction

From the application directory on Windows, run `INSTALL.cmd`, `DOCTOR.cmd`, `RUN-TESTS.cmd` and `START.cmd`. For optional Live Link, configure the local OIP service and set `TEAM07_OIP_TOKEN` as an environment variable. Do not commit credentials or runtime database files. See the native OIP engineering verification report for native scenario test procedures.
