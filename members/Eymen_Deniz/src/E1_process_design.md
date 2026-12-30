# E1 — Factory Process Design

**Owner:** Eymen Deniz (IE) · **Consumers:** Raed (implementation), Alaa (analytics)
**Source of the factory definition:** Team07 Final Report (Sections 3.1, 5.4, 7.3). Items marked *[not specified]* are not given there and must be agreed by the team before anyone relies on them.

## 1. Product (fictional)
**TA-700 servo actuator housing assembly** (a representative product; the physical design is not modeled).

| Stage | State of the job |
|---|---|
| Receiving | Raw workpiece on a carrier, delivered by AGV-01 |
| After M1 | Machined (clamped, machined, carrier marked) |
| After M2 | Assembled (gantry places the cover, then it is pressed) |
| After QC | Accepted or rejected (rejects go to quarantine) |
| Dispatch | Accepted units moved by AGV-02 to dispatch |

- **One job = one housing assembly.** There is a single route and no product variants.
- A job is **completed only when an accepted unit is dispatched**. Rejected units do not count.
- Workpiece changes are discrete state changes (raw → machined → assembled); no geometry is simulated.
- A separate export cell (stretch-wrapper + rack) wraps/stores 4 pallets per shift. It is **excluded** from housing output and has its own inventory accounting.

## 2. Route and precedence
**Receiving → M1 → FIFO buffer (6 zones) → M2 → QC → Dispatch.** No skipping or reordering.

```mermaid
flowchart LR
    IN([Orders]) --> RC[Receiving / AGV-01]
    RC --> M1[M1 machining cell<br/>4 min - W1]
    M1 --> F[(FIFO buffer<br/>6 zones)]
    F --> M2[M2 assembly + press<br/>6 min - W2]
    M2 --> QC[QC inspection - W3]
    QC -->|pass| AG[AGV-02] --> DS([Dispatch = completed])
    QC -->|reject| QZ([Quarantine])
```

## 3. Machine, buffer and worker specification
| Element | Specification |
|---|---|
| M1 | 1 machine, **4 min/job**, capacity 60/4 = 15 jobs/h, operated by W1 |
| M2 | 1 machine, **6 min/job**, capacity 60/6 = 10 jobs/h, operated by W2 |
| M1→M2 buffer | **FIFO, 6 positions** in the native line; the reference model uses an unlimited logical queue |
| Release rule | Finite zones block release; high-demand backlog accumulates at **receiving** |
| W1 / W2 | Serve M1 / M2 only |
| W3 | Serves QC and handling: **2 min per completed job** |
| Worker availability | 480 min per worker per shift |
| M2 outage (fault case) | 60 min, from minute 124 to 184; an interrupted job **resumes with its remaining time** |
| Dispatch policy | FIFO |

## 4. Units, horizon, scenarios
- Time unit **minutes**; job unit = housing assembly; rate unit = jobs/hour.
- Horizon **480 min**, factory starts **empty**. Orders arrive at t = 0 and then at a fixed interval, strictly before 480.
- Nominal line capacity = min(15, 10) = **10 jobs/h**, so **M2 is the bottleneck**.

| | Normal | High demand | Machine fault |
|---|---|---|---|
| Arrival interval (min) | 6 | 4 | 6 |
| Orders in 480 min | 80 | 120 | 80 |
| M2 outage | none | none | [124, 184) |

## 5. Items the report does not specify
1. **QC time / reject rate:** in the reference model QC and handling are the 2 min per completed job carried by W3; no separate QC queue, 0 % rejects. Native OIP QC pass/reject logic is outside the reference model.
2. **AGV-01 / AGV-02 travel times:** native OIP only; not in the reference model; unspecified.
3. **Physical description of the TA-700:** only called "representative"; not needed for the model.

## 6. Reference vs native boundary
The reference (Python) model and the native OIP model use different boundaries (transport, finite buffers, inspection). Reference completions are 79/79/69; native are 78/78/68. Keep the two result sets separate everywhere.

*AI assistance: drafted with Claude from the Team07 report; checked by the author. Log in AI_LOG.md.*
