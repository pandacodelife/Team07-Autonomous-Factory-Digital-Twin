# A4 — FIFO vs SPT_PM comparison

## What I compared
FIFO (first in, first out, with reactive repair) against SPT_PM (shortest processing time first at M2, plus 18 minutes of planned maintenance at minute 100).

## Setup
- Seeds: 101 to 110 (10 paired seeds). Both policies get the same job stream for each seed.
- Shift: 480 minutes, mean arrival gap 5.5 minutes.
- Code: backend.reference_engine.run_stochastic_policy_trial (Raed's engine).
- My script: src/compare_policies.py.
- Stored settings and results: src/experiment_A4.json.

## Results
FIFO completed an average of 68.7 jobs, while SPT_PM completed 73.9 jobs. This means SPT_PM completed 5.2 more jobs on average.

SPT_PM was better in 7 seeds, the same in 2 seeds, and worse in 1 seed. The standard deviation of the gain was 4.98 jobs, and the results ranged from -1 to +11 jobs.

SPT_PM had an average M2 downtime of 22 minutes, compared with 36 minutes for FIFO (SPT_PM's downtime includes 18 planned minutes in every run). It also had a lower average waiting time: 20.74 minutes compared with 49.44 minutes for FIFO.

The mean gain is 5.2 jobs; a rough 95% interval from these 10 paired seeds is about +1.6 to +8.8 jobs (5.2 ± 2.262 × 4.98 / √10). This interval assumes the breakdown chances in the code are correct.

## Where the gain comes from
FIFO had a 60-minute M2 breakdown in 6 of the 10 seeds (102, 103, 104, 105, 106, 108). In those seeds, SPT_PM completed 3 to 11 more jobs. In the 4 seeds where FIFO had no breakdown (101, 107, 109, 110), the difference was only -1, +1, 0 and 0.

This suggests that most of the gain is linked to the different breakdown and maintenance assumptions, rather than the shortest-processing-time order alone. SPT_PM also had lower waiting time in some runs without a FIFO breakdown (seeds 101, 107 and 110), but this did not lead to many more completed jobs.

The comparison changes both the job order and the maintenance settings, so I cannot tell how much each change contributes on its own.

## Limitations
- The breakdown chances are fixed numbers in the code (70% for FIFO, 15% for SPT_PM), not measured data. The gain depends on these assumptions.
- The breakdown lasts 60 minutes under FIFO but only 40 minutes under SPT_PM. The code does not explain why.
- In the 4 seeds where FIFO had no breakdown, the gain in completed jobs is near zero, so the result is not robust without the breakdown assumption.
- The waiting-time average counts completed jobs only. SPT_PM can leave long jobs unfinished, which makes its waiting time look better than it really is.
- Only 10 paired seeds were tested. More runs would give a clearer result.
- The results come from a simulation and may be different in a real factory.

## How to recalculate
Run from the project folder:

    $env:PYTHONPATH = 'src;members/Alaa_Nassief/src;members/Raed_Shabana/src'
    .\.venv\Scripts\python.exe members/Alaa_Nassief/src/compare_policies.py

The last lines print "Same results as the stored file: True" if the results match experiment_A4.json.