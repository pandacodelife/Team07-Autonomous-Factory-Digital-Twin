(* ============================================================================
   TEAM07 Autonomous Factory Digital Twin — IEC 61131-3 Structured Text PLC
   Target: Open Industry Project (OIP) Native Simulator
   Time scale: 6.0 OIP seconds = 1.0 source minute (M1=24s, M2=36s, Shift=2880s)
   Virtual-only academic simulation. Zero physical industrial control paths.
   ============================================================================ *)

PROGRAM TEAM07_Factory_Controller
VAR
    (* --- Operator / Live Link Virtual Commands (Allowlisted) --- *)
    Cmd_Start           : BOOL := FALSE;
    Cmd_Pause           : BOOL := FALSE;
    Cmd_Resume          : BOOL := FALSE;
    Cmd_Reset           : BOOL := FALSE;
    Cmd_FaultInject_M2  : BOOL := FALSE;
    Cmd_ScenarioId      : INT  := 1; (* 1=Normal, 2=HighDemand, 3=MachineFault *)

    (* --- Plant State Machine: 0=READY,1=RUNNING,2=PAUSED,3=STOPPED,4=BLOCKED,5=FAULTED,6=RECOVERING,7=COMPLETED --- *)
    Plant_State         : INT  := 0;
    SimWallSec          : REAL := 0.0;
    SimTimeMin          : REAL := 0.0;
    ScanDtSec           : REAL := 0.05;
    ShiftHorizonMin     : REAL := 480.0;

    (* --- Physical Sensors (Bound to Native OIP Photoeyes / Proximity Sensors) --- *)
    S_RCV_Present       : BOOL := FALSE;
    S_AGV_CargoLoaded   : BOOL := FALSE;
    S_AGV_MoveDone      : BOOL := TRUE;
    S_M1_Infeed         : BOOL := FALSE;
    S_M1_Clamped        : BOOL := FALSE;
    S_BUF_ZoneOcc       : ARRAY[1..6] OF BOOL;
    S_M2_Infeed         : BOOL := FALSE;
    S_M2_Clamped        : BOOL := FALSE;
    S_QC_PartPresent    : BOOL := FALSE;
    S_DSP_PalletPresent : BOOL := FALSE;

    (* --- Actuators & Handshakes --- *)
    Act_AGV_CmdMove     : BOOL := FALSE;
    Act_AGV_TargetDock  : INT  := 0; (* 0=Park, 1=RCV1, 2=M1_Infeed *)
    Act_AGV_ForkLift    : BOOL := FALSE;
    Act_M1_Clamp        : BOOL := FALSE;
    Act_M1_SpindleRun   : BOOL := FALSE;
    Act_M2_Clamp        : BOOL := FALSE;
    Act_M2_PressRun     : BOOL := FALSE;
    Act_Conv_FIFO_Run   : BOOL := FALSE;
    Act_QC_ScanEnable   : BOOL := FALSE;

    (* --- Internal Equipment Timers & Preserved Progress --- *)
    AGV_Step            : INT  := 0; (* 0=Parked,1=Approach,2=Lift,3=Transport,4=Drop,5=Return *)
    AGV_MoveAckLowSeen  : BOOL := FALSE;
    AGV_WatchdogSec     : REAL := 0.0;
    AGV_Deliveries      : DINT := 0;

    M1_Step             : INT  := 0; (* 0=Idle,1=Clamp,2=Process,3=Release *)
    M1_ElapsedSec       : REAL := 0.0;
    M1_TargetSec        : REAL := 24.0; (* 4.0 min * 6 s/min *)

    M2_Step             : INT  := 0; (* 0=Idle,1=Clamp,2=Press,3=Release *)
    M2_ElapsedSec       : REAL := 0.0; (* Preserved across fault window *)
    M2_TargetSec        : REAL := 36.0; (* 6.0 min * 6 s/min *)
    M2_DowntimeSec      : REAL := 0.0;
    M2_FaultActive      : BOOL := FALSE;

    (* --- Job Conservation & Counters (Latched for SSE Delta Safety) --- *)
    Orders_Released     : DINT := 0;
    Jobs_Completed      : DINT := 0;
    FIFO_Occupancy      : INT  := 0;
    Alarm_Watchdog      : BOOL := FALSE;
    i                   : INT  := 1;
END_VAR

(* 1. Reset Handling *)
IF Cmd_Reset THEN
    Plant_State := 0;
    SimWallSec := 0.0;
    SimTimeMin := 0.0;
    AGV_Step := 0;
    AGV_Deliveries := 0;
    M1_Step := 0;
    M1_ElapsedSec := 0.0;
    M2_Step := 0;
    M2_ElapsedSec := 0.0;
    M2_DowntimeSec := 0.0;
    M2_FaultActive := FALSE;
    Orders_Released := 0;
    Jobs_Completed := 0;
    Alarm_Watchdog := FALSE;
    Act_AGV_CmdMove := FALSE;
    Act_M1_SpindleRun := FALSE;
    Act_M2_PressRun := FALSE;
    Cmd_Reset := FALSE;
    RETURN;
END_IF;

(* 2. Plant State Transitions *)
IF Cmd_Start AND (Plant_State = 0 OR Plant_State = 3) THEN
    Plant_State := 1;
    Cmd_Start := FALSE;
END_IF;
IF Cmd_Pause AND Plant_State = 1 THEN
    Plant_State := 2;
    Cmd_Pause := FALSE;
END_IF;
IF Cmd_Resume AND Plant_State = 2 AND NOT M2_FaultActive THEN
    Plant_State := 1;
    Cmd_Resume := FALSE;
END_IF;

IF Plant_State <> 1 THEN
    Act_M1_SpindleRun := FALSE;
    Act_M2_PressRun := FALSE;
    Act_Conv_FIFO_Run := FALSE;
    RETURN;
END_IF;

(* 3. Advance Authoritative Native Clock *)
SimWallSec := SimWallSec + ScanDtSec;
SimTimeMin := SimWallSec / 6.0;
IF SimTimeMin >= ShiftHorizonMin THEN
    Plant_State := 7; (* COMPLETED *)
    Act_M1_SpindleRun := FALSE;
    Act_M2_PressRun := FALSE;
    Act_Conv_FIFO_Run := FALSE;
    RETURN;
END_IF;

(* 4. Count FIFO Buffer Occupancy *)
FIFO_Occupancy := 0;
FOR i := 1 TO 6 DO
    IF S_BUF_ZoneOcc[i] THEN
        FIFO_Occupancy := FIFO_Occupancy + 1;
    END_IF;
END_FOR;

(* 5. Scheduled or Manual M2 Fault (Scenario 3: 124.0..184.0 min) — Preserves M2_ElapsedSec *)
IF Cmd_FaultInject_M2 OR (Cmd_ScenarioId = 3 AND SimTimeMin >= 124.0 AND SimTimeMin < 184.0) THEN
    M2_FaultActive := TRUE;
    M2_DowntimeSec := M2_DowntimeSec + ScanDtSec;
    Act_M2_PressRun := FALSE;
ELSE
    M2_FaultActive := FALSE;
END_IF;

(* 6. Demand-Driven AGV1 State Machine (Zero Empty Loops; Done Low-Then-High Handshake) *)
CASE AGV_Step OF
    0: (* PARKED — wait for real cargo at RCV1 and free M1 infeed *)
        Act_AGV_CmdMove := FALSE;
        Act_AGV_ForkLift := FALSE;
        AGV_WatchdogSec := 0.0;
        IF S_RCV_Present AND NOT S_M1_Infeed THEN
            Act_AGV_TargetDock := 1;
            Act_AGV_CmdMove := TRUE;
            AGV_MoveAckLowSeen := FALSE;
            AGV_Step := 1;
        END_IF;
    1: (* APPROACH RCV1 *)
        AGV_WatchdogSec := AGV_WatchdogSec + ScanDtSec;
        IF NOT S_AGV_MoveDone THEN AGV_MoveAckLowSeen := TRUE; END_IF;
        IF AGV_MoveAckLowSeen AND S_AGV_MoveDone THEN
            Act_AGV_CmdMove := FALSE;
            Act_AGV_ForkLift := TRUE;
            AGV_Step := 2;
        ELSIF AGV_WatchdogSec > 30.0 THEN
            Alarm_Watchdog := TRUE;
        END_IF;
    2: (* CONFIRM PHYSICAL CARGO PICKUP *)
        IF S_AGV_CargoLoaded THEN
            Act_AGV_TargetDock := 2;
            Act_AGV_CmdMove := TRUE;
            AGV_MoveAckLowSeen := FALSE;
            AGV_WatchdogSec := 0.0;
            AGV_Step := 3;
        END_IF;
    3: (* TRANSPORT TO M1 DOCK *)
        AGV_WatchdogSec := AGV_WatchdogSec + ScanDtSec;
        IF NOT S_AGV_MoveDone THEN AGV_MoveAckLowSeen := TRUE; END_IF;
        IF AGV_MoveAckLowSeen AND S_AGV_MoveDone THEN
            Act_AGV_CmdMove := FALSE;
            Act_AGV_ForkLift := FALSE;
            AGV_Step := 4;
        END_IF;
    4: (* CONFIRM DELIVERY AT M1 *)
        IF S_M1_Infeed AND NOT S_AGV_CargoLoaded THEN
            AGV_Deliveries := AGV_Deliveries + 1;
            Orders_Released := Orders_Released + 1;
            Act_AGV_TargetDock := 0;
            Act_AGV_CmdMove := TRUE;
            AGV_MoveAckLowSeen := FALSE;
            AGV_Step := 5;
        END_IF;
    5: (* RETURN TO PARK *)
        IF NOT S_AGV_MoveDone THEN AGV_MoveAckLowSeen := TRUE; END_IF;
        IF AGV_MoveAckLowSeen AND S_AGV_MoveDone THEN
            Act_AGV_CmdMove := FALSE;
            AGV_Step := 0;
        END_IF;
END_CASE;

(* 7. M1 Preparation Cell *)
CASE M1_Step OF
    0: IF S_M1_Infeed THEN Act_M1_Clamp := TRUE; M1_ElapsedSec := 0.0; M1_Step := 1; END_IF;
    1: IF S_M1_Clamped THEN Act_M1_SpindleRun := TRUE; M1_Step := 2; END_IF;
    2: M1_ElapsedSec := M1_ElapsedSec + ScanDtSec;
       IF M1_ElapsedSec >= M1_TargetSec THEN
           Act_M1_SpindleRun := FALSE;
           Act_M1_Clamp := FALSE;
           M1_Step := 3;
       END_IF;
    3: IF NOT S_BUF_ZoneOcc[1] THEN (* Release only when Zone 1 is free *)
           Act_Conv_FIFO_Run := TRUE;
           IF NOT S_M1_Infeed THEN M1_Step := 0; END_IF;
       END_IF;
END_CASE;

(* 8. M2 Assembly Press Cell (Preserves M2_ElapsedSec during fault) *)
IF NOT M2_FaultActive THEN
    CASE M2_Step OF
        0: IF S_M2_Infeed THEN Act_M2_Clamp := TRUE; M2_ElapsedSec := 0.0; M2_Step := 1; END_IF;
        1: IF S_M2_Clamped THEN Act_M2_PressRun := TRUE; M2_Step := 2; END_IF;
        2: Act_M2_PressRun := TRUE;
           M2_ElapsedSec := M2_ElapsedSec + ScanDtSec;
           IF M2_ElapsedSec >= M2_TargetSec THEN
               Act_M2_PressRun := FALSE;
               Act_M2_Clamp := FALSE;
               M2_Step := 3;
           END_IF;
        3: IF NOT S_M2_Infeed THEN M2_Step := 0; END_IF;
    END_CASE;
END_IF;

(* 9. QC Optical Inspection & Single-Count Pallet Dispatch *)
Act_QC_ScanEnable := S_QC_PartPresent;
IF S_DSP_PalletPresent THEN
    Jobs_Completed := Jobs_Completed + 1;
END_IF;

END_PROGRAM
