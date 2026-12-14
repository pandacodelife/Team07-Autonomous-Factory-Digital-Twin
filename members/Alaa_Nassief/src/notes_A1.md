# A1 notes

## Terms

1. Job: A job is an order that needs to be made in the factory. For example, J0002 is one job that goes through two machines.

2. Event: An event is something that happens during the process, and it has a specific time. For example, at minute 4, J0001 finished working on M1.

3. Queue: A queue is where jobs wait until a machine is free to work on them.

4. Cycle time: Cycle time is how long a job takes from the moment it arrives until it is completely finished, including the time it spends waiting.

5. Waiting time: Waiting time is the total time a job spends waiting in the queues of both machines before it gets processed.

6. Throughput: Throughput is how many jobs the factory finishes in a certain time. In my machine-fault scenario, the factory finished 69 jobs in 480 minutes, which is about 8.6 jobs per hour.

## KPI cards

**Throughput**
- Plain meaning: how many jobs the factory finishes per hour
- Formula: jobs completed by minute 480 ÷ 480 × 60
- Unit: jobs per hour
- Unfinished jobs: not counted, reported separately

**Cycle time**
- Plain meaning: how long a job takes from the moment it arrives until it is completely finished, including waiting time.
- Formula: finish minute − arrival minute, then calculate the average over all completed jobs.
- Unit: minutes.
- Unfinished jobs: not counted because they don't have a finish minute.

**Waiting time**
- Plain meaning: the total time a job spends waiting in the queues of both machines before being processed.
- Formula: for each machine, operation_started minute − queue_entered minute. Add both waiting times, then calculate the average over completed jobs.
- Unit: minutes.
- Unfinished jobs: not in the average, reported separately.

**WIP (time-weighted average)**
- Plain meaning: the average number of jobs inside the factory during the whole shift.
- Formula: for every job, (finish minute, or 480 if unfinished) − arrival minute. Add all of these up, then divide by 480 minutes.
- Unit: jobs.
- Unfinished jobs: counted until minute 480, then reported separately.

**Machine utilization**
- Plain meaning: how much of the shift a machine spends working.
- Formula: busy minutes ÷ 480 × 100.
- Unit: percent (%).
- Unfinished jobs: a job still being worked on at minute 480 counts as busy until minute 480.
- Second version (agreed with Eymen, report both): busy minutes ÷ (480 − downtime minutes) × 100. It shows how heavily the machine was used while it was not broken.

Example (machine_fault run): M2 = 86.7% of total time, 99.0% of available time. Reason both are reported: 86.7% shows machine use across the full shift, while 99.0% shows how heavily the machine was used when it was not broken. Reporting both gives a clearer picture.

Example result (machine_fault run): M1 = 66.7%, M2 = 86.7%.
M2 is busier, so M2 is probably the bottleneck: jobs wait for it.

**Downtime**
- Plain meaning: how long a machine is not working because of a fault.
- Formula: fault end minute − fault start minute, added up per machine.
- Unit: minutes.
- Unfinished fault: if a fault is still going at minute 480, it counts until 480. Overlapping faults are not counted twice.

Example result (machine_fault run): M2 = 60 min, M1 = 0 min.

**Worker use**
- Plain meaning: the share of the shift that a worker spends working on jobs.
- Formula: worker busy minutes ÷ 480 × 100.
- Unit: percent (%).
- Review flag: above 85% means "review required".
- Assumption: there is one operator per machine, and they only work on their own machine.

Example result (machine_fault run): W1 = 66.7%, W2 = 86.7%, review flag on W2.

## Input schema

Every event has these fields: run_id, event_id, time_min, sequence, event_type, job_id, resource_id, state_version.
The run also gives: horizon_min (480), time unit = minute.

| KPI | Events it reads |
|---|---|
| Throughput | job_completed |
| Cycle time | job_arrived and job_completed |
| Waiting time | queue_entered and operation_started |
| WIP | job_arrived and job_completed |
| Machine utilization / Worker use | operation_started, operation_finished, operation_paused and operation_resumed |
| Downtime | fault_started and fault_ended |

## Reference case (hand calculated)

Shift length = 20 minutes. Events (minute, event, job, machine):
0 job_arrived J0001
0 queue_entered J0001 M1
0 operation_started J0001 M1
4 operation_finished J0001 M1
4 queue_entered J0001 M2
4 operation_started J0001 M2
6 job_arrived J0002
6 queue_entered J0002 M1
6 operation_started J0002 M1
10 operation_finished J0001 M2
10 operation_finished J0002 M1
10 job_completed J0001
10 queue_entered J0002 M2
10 operation_started J0002 M2
12 job_arrived J0003
12 queue_entered J0003 M1
12 operation_started J0003 M1
16 operation_finished J0002 M2
16 operation_finished J0003 M1
16 job_completed J0002
16 queue_entered J0003 M2
16 operation_started J0003 M2
18 job_arrived J0004
18 queue_entered J0004 M1
18 operation_started J0004 M1

### My hand calculation (shift = 20 minutes)

Completed jobs (have a job_completed line): 2 (J0001, J0002)
Unfinished jobs: 2 (J0003, J0004)

1. Throughput = completed jobs ÷ 20 × 60 = 6 jobs/hour

2. Cycle time:
   J0001 = 10 min
   J0002 = 10 min
   Mean = 10 min

3. Waiting time:
   J0001 = 0 min
   J0002 = 0 min
   Mean = 0 min

4. WIP:
   J0001 = 10 job-minutes
   J0002 = 10 job-minutes
   J0003 = 8 job-minutes
   J0004 = 2 job-minutes
   Total = 30
   ÷ 20 = 1.5 jobs

5. M1 busy periods: 0–4, 6–10, 12–16, 18–20
   Busy minutes = 14
   Utilization = 70%

6. M2 busy periods: 4–10, 10–16, 16–20
   Busy minutes = 16
   Utilization = 80%

7. Downtime = 0 min

## 2026-12-13 — A5 validator tests and A2 KPI calculator

- Date / task ID: 2026-12-13, A5 and A2
- Work and research: I found that the team already has a command validator (src/backend/command_validator.py). I tested it on valid, stale, fault, duplicate and physical commands, and also checked the audit log. I added a KPI calculator (members/Alaa_Nassief/src/kpis.py) that calculates the main factory numbers from events.
- Results / evidence: All 13 tests passed. The KPI calculator gives the same numbers as my hand calculation for the 20-minute case (throughput 6 jobs/hour, WIP 1.5 jobs, M1 70%, M2 80%).
- Problems: Some validator rules were hard to understand at first, especially old versions, duplicate commands, and the audit log.
- Next step: Test the KPI calculator with more cases, check its results, and make sure it works with the team's event data.
- Files / commit: members/Alaa_Nassief/tests/test_validator_basic.py, members/Alaa_Nassief/src/kpis.py, members/Alaa_Nassief/tests/test_kpis.py

## Definitions that decide the numbers

1. Busy minutes include partial work. If a job is still on a machine when
   the shift ends at minute 480, the minutes already worked count as busy.
   This is why M2 busy is 476 (normal) and 416 (machine fault), and why
   M2 is 16 in the 20-minute case.

2. Official worker review flag = busy minutes / full shift (480) x 100,
   flagged when strictly above 85%. This is the "V1" version and it matches
   Raed's engine (checked by running it). "Utilization of available time".
   (V2 = busy / (480 - downtime)) is shown only as an extra number.
   Machine fault example: V1 = 416/480 = 86.67% (flag ON),
   V2 = 416/420 = 99.05% (also ON).

3. Cycle time and waiting time count completed jobs only. In high demand,
   41 jobs are unfinished and are not in these two averages, so always
   show them next to "unfinished" and WIP.

