PROGRAM Main
VAR_INPUT
  (* External & test command inputs — preserved compatible tag names *)
  CmdStart          : BOOL := FALSE;
  CmdPause          : BOOL := FALSE;
  CmdStop           : BOOL := FALSE;
  CmdReset          : BOOL := FALSE;
  CmdFaultInject    : BOOL := FALSE;
  NoDemandMode      : BOOL := FALSE;

  (* Physical operator push-button & safety gate inputs *)
  PB_Start          : BOOL := FALSE;
  PB_Pause          : BOOL := FALSE;
  PB_EStopOK        : BOOL := TRUE;
  PB_FaultInject    : BOOL := FALSE;
  SafetyGateOpen    : BOOL := FALSE;

  (* Discrete photoeye & counter feedback from field devices *)
  PE_Rec            : BOOL := FALSE;
  PE_In             : BOOL := FALSE;
  PE_B1             : BOOL := FALSE;
  PE_B2             : BOOL := FALSE;
  PE_B3             : BOOL := FALSE;
  PE_B4             : BOOL := FALSE;
  PE_B5             : BOOL := FALSE;
  PE_B6             : BOOL := FALSE;
  PE_Out            : BOOL := FALSE;
  PE_Disp_Landed    : BOOL := FALSE;
  PE_Quarantine     : BOOL := FALSE;

  RawSpawnedCount   : DINT := 0;
  DispatchCount     : INT  := 0;
  AGV1_Done         : BOOL := TRUE;
  AGV2_Done         : BOOL := TRUE;

  (* M1 CNC Machining Cell feedback *)
  M1_PartPresent    : BOOL := FALSE;
  M1_IsRaw          : BOOL := FALSE;
  M1_IsMachined     : BOOL := FALSE;
  M1_Clamped        : BOOL := FALSE;
  M1_HeadDown       : BOOL := FALSE;
  M1_Busy           : BOOL := FALSE;
  M1_CycleDone      : BOOL := FALSE;
  M1_Progress       : REAL := 0.0;
  M1_Fault          : BOOL := FALSE;

  (* M2 Cover Magazine, Gantry & Assembly Press feedback *)
  Mag_CoverReady    : BOOL := FALSE;
  Mag_Busy          : BOOL := FALSE;
  Mag_DispensedCount: DINT := 0;

  Gantry_Done       : BOOL := TRUE;
  Gantry_Holding    : BOOL := FALSE;
  Gantry_ActualY    : REAL := 0.0;
  Gantry_ActualZ    : REAL := 0.0;

  M2_PartPresent    : BOOL := FALSE;
  M2_HasM1          : BOOL := FALSE;
  M2_HasCover       : BOOL := FALSE;
  M2_HasM2          : BOOL := FALSE;
  M2_Clamped        : BOOL := FALSE;
  M2_RamDown        : BOOL := FALSE;
  M2_RamUp          : BOOL := TRUE;
  M2_Busy           : BOOL := FALSE;
  M2_PressDone      : BOOL := FALSE;
  M2_Progress       : REAL := 0.0;

  (* QC Optical Verification Tunnel feedback *)
  QC_Present        : BOOL := FALSE;
  QC_HasM1          : BOOL := FALSE;
  QC_HasCover       : BOOL := FALSE;
  QC_HasM2          : BOOL := FALSE;
  QC_ValidProduct   : BOOL := FALSE;
  QC_PusherHome     : BOOL := TRUE;
  QC_PusherOut      : BOOL := FALSE;

  (* Barcode Scanners, Light Curtains, 6-Axis Robots, Stretch-Wrapper & AGV-03 feedback *)
  LC_In_Clear       : BOOL := TRUE;
  LC_Out_Clear      : BOOL := TRUE;
  RecScanRead       : BOOL := FALSE;
  RecScanCount      : DINT := 0;
  QCScanRead        : BOOL := FALSE;
  QCScanCount       : DINT := 0;
  DispScanRead      : BOOL := FALSE;
  DispScanCount     : DINT := 0;

  Robot1_Done       : BOOL := TRUE;
  Robot1_Ready      : BOOL := TRUE;
  Robot1_Busy       : BOOL := FALSE;
  Robot1_Fault      : BOOL := FALSE;
  Robot2_Done       : BOOL := TRUE;
  Robot2_Ready      : BOOL := TRUE;
  Robot2_Busy       : BOOL := FALSE;
  Robot2_Fault      : BOOL := FALSE;

  PE_Pack_In        : BOOL := FALSE;
  PE_Rack_Pick      : BOOL := FALSE;
  PackSpawnedCount  : DINT := 0;
  Wrap_InPos        : BOOL := FALSE;
  Wrap_Busy         : BOOL := FALSE;
  Wrap_Done         : BOOL := FALSE;
  AGV3_Done         : BOOL := TRUE;
END_VAR

VAR_OUTPUT
  (* Actuator outputs to field devices *)
  LineEnable        : BOOL := TRUE;
  LinePause         : BOOL := FALSE;
  M2_Enable         : BOOL := TRUE;
  M2_HoldOrFault    : BOOL := FALSE;

  RawSpawnCmd       : BOOL := FALSE;
  DispBlock         : BOOL := TRUE;

  ConvRec_Run       : BOOL := FALSE;
  ConvIn_Run        : BOOL := FALSE;
  ConvM1_Run        : BOOL := FALSE;
  ConvB1_Run        : BOOL := FALSE;
  ConvB2_Run        : BOOL := FALSE;
  ConvB3_Run        : BOOL := FALSE;
  ConvB4_Run        : BOOL := FALSE;
  ConvB5_Run        : BOOL := FALSE;
  ConvB6_Run        : BOOL := FALSE;
  ConvM2_Run        : BOOL := FALSE;
  ConvQC_Run        : BOOL := FALSE;
  ConvRej_Run       : BOOL := FALSE;
  ConvOut_Run       : BOOL := FALSE;
  ConvDisp_Run      : BOOL := FALSE;
  ConvWrap_Run      : BOOL := FALSE;

  PackSpawnCmd      : BOOL := FALSE;
  Wrap_Start        : BOOL := FALSE;

  AGV1_Cmd          : INT  := 0;
  AGV1_Exec         : BOOL := FALSE;
  AGV1_Fork         : BOOL := FALSE;
  AGV2_Cmd          : INT  := 0;
  AGV2_Exec         : BOOL := FALSE;
  AGV2_Fork         : BOOL := FALSE;
  AGV3_Cmd          : INT  := 0;
  AGV3_Exec         : BOOL := FALSE;
  AGV3_Fork         : BOOL := FALSE;

  Robot1_Enable     : BOOL := TRUE;
  Robot1_Cmd        : INT  := 0;
  Robot1_Exec       : BOOL := FALSE;
  Robot1_Grip       : BOOL := FALSE;
  Robot2_Enable     : BOOL := TRUE;
  Robot2_Cmd        : INT  := 0;
  Robot2_Exec       : BOOL := FALSE;
  Robot2_Grip       : BOOL := FALSE;

  M1_StopCmd        : BOOL := TRUE;
  M1_ClampCmd       : BOOL := FALSE;
  M1_CycleCmd       : BOOL := FALSE;

  Mag_Dispense      : BOOL := FALSE;
  Gantry_Cmd        : INT  := 0;
  Gantry_Exec       : BOOL := FALSE;
  Gantry_Grip       : BOOL := FALSE;

  M2_StopCmd        : BOOL := TRUE;
  M2_ClampCmd       : BOOL := FALSE;
  M2_PressCmd       : BOOL := FALSE;

  QC_StopCmd        : BOOL := TRUE;
  QC_ApprovePass    : BOOL := FALSE;
  QC_RejectPush     : BOOL := FALSE;

  (* Operator lamps & stack light *)
  LampRunning       : BOOL := FALSE;
  LampPaused        : BOOL := FALSE;
  MasterStackBits   : INT  := 1;
  AnyFault          : BOOL := FALSE;
  FactoryState      : INT  := 0; (* 0=STANDBY,1=RUNNING,2=PAUSED,3=M2_FAULT,4=STOPPED,5=SHIFT_DONE *)

  (* Preserved compatible KPI & telemetry tags *)
  ScenarioMode      : INT  := 1;
  SimTimeSec        : REAL := 0.0;
  SimTimeMin        : REAL := 0.0;
  Arrived           : DINT := 0;
  Spawned           : DINT := 0;
  DemandBacklog     : DINT := 0;
  M1Processed       : DINT := 0;
  M2Processed       : DINT := 0;
  QCPassed          : DINT := 0;
  QCRejected        : DINT := 0;
  Completed         : DINT := 0;
  WipCount          : DINT := 0;
  BufferCount       : DINT := 0;
  UnfinishedOrders  : DINT := 0;
  AGV1Trips         : DINT := 0;
  AGV2Trips         : DINT := 0;
  AGV3Trips         : DINT := 0;
  WrappedCount      : DINT := 0;
  RackPutawayCount  : DINT := 0;
  M2Fault           : BOOL := FALSE;
  M2DowntimeSec     : REAL := 0.0;
  M2DowntimeMin     : REAL := 0.0;
  ThroughputPerHr   : REAL := 0.0;

  (* Job ID traceability & state telemetry *)
  LastM1JobId       : DINT := 0;
  LastM2JobId       : DINT := 0;
  LastQCJobId       : DINT := 0;
  M1State           : INT  := 0;
  M2State           : INT  := 0;
  QCState           : INT  := 0;
  AGV1State         : INT  := 0;
  AGV2State         : INT  := 0;
  Agv3State         : INT  := 0;
  AGV1Fault         : BOOL := FALSE;
  AGV2Fault         : BOOL := FALSE;
  AGV3Fault         : BOOL := FALSE;
  BufferFault       : BOOL := FALSE;
  FifoOrderViolated : BOOL := FALSE;

  (* Independent mathematical reference comparator outputs (never drive physical equipment) *)
  RefOrders         : DINT := 0;
  RefFinished       : DINT := 0;
  RefUnfinished     : DINT := 0;
  RefM2DownMin      : REAL := 0.0;
  RefMeanWaitMin    : REAL := 0.0;
  RefAvgWip         : REAL := 0.0;
END_VAR

VAR
  DtSec             : REAL := 0.02; (* Matches project stScanMs = 20 ms *)
  Running           : BOOL := TRUE; (* Auto-starts cleanly on Play; CmdStop/PB_Stop halts *)
  PausedLatch       : BOOL := FALSE;
  ManualFaultLatch  : BOOL := FALSE;
  ShiftDone         : BOOL := FALSE;

  NextOrderSec      : REAL := 0.0;
  OrderIntSec       : REAL := 36.0;
  MaxOrders         : DINT := 80;
  NextJobId         : DINT := 0;

  (* Admission & Inbound Dock tracking *)
  SpawnPending      : BOOL := FALSE;
  RecJobId          : DINT := 0;
  InDockOccupied    : BOOL := FALSE;
  InDockJobId       : DINT := 0;

  (* M1 tracking *)
  M1JobId           : DINT := 0;
  M1SettleTmr       : REAL := 0.0;
  M1Counted         : BOOL := FALSE;

  (* M2 + Gantry tracking *)
  M2JobId           : DINT := 0;
  M2SettleTmr       : REAL := 0.0;
  M2DwellTmr        : REAL := 0.0;
  M2Counted         : BOOL := FALSE;
  M2ArrivedAck      : BOOL := FALSE;
  GantrySub         : INT  := 0;
  GantryTgt         : INT  := 0;
  GantryMoving      : BOOL := FALSE;
  GantryMoveDone    : BOOL := FALSE;
  GantryTmr         : REAL := 0.0;

  (* QC & Outbound tracking *)
  QCJobId           : DINT := 0;
  QCSettleTmr       : REAL := 0.0;
  QCArrivedAck      : BOOL := FALSE;
  QCCounted         : BOOL := FALSE;
  OutDockOccupied   : BOOL := FALSE;
  OutJobId          : DINT := 0;
  DispActive        : BOOL := FALSE;

  (* Synchronized 6-axis Robots, Stretch-Wrapper & SE Rack AGV-03 tracking *)
  Robot1Step        : INT  := 0;
  Robot1Tmr         : REAL := 0.0;
  Robot2Step        : INT  := 0;
  Robot2Tmr         : REAL := 0.0;

  PackState         : INT  := 0;
  PackTmr           : REAL := 0.0;
  PackPrevSpawn     : DINT := 0;
  WrapStarted       : BOOL := FALSE;
  WrapPickReady     : BOOL := FALSE;
  rWrapDone         : R_TRIG;

  Agv3Sub           : INT  := 0;
  Agv3Slot          : INT  := 0;
  Agv3TargetRow     : INT  := 0;
  Agv3Tmr           : REAL := 0.0;

  (* Edge detectors *)
  rStart            : R_TRIG;
  rPause            : R_TRIG;
  rStop             : R_TRIG;
  rReset            : R_TRIG;
  rFaultInj         : R_TRIG;

  (* Reusable Function Block instances *)
  fbAgv1            : FB_AgvMission;
  fbAgv2            : FB_AgvMission;
  fbB1              : FB_FifoZone;
  fbB2              : FB_FifoZone;
  fbB3              : FB_FifoZone;
  fbB4              : FB_FifoZone;
  fbB5              : FB_FifoZone;
  fbB6              : FB_FifoZone;
  fbRef             : FB_RefModel;

  SchedFault        : BOOL := FALSE;
  M2PrevJobId       : DINT := 0;
END_VAR

(* ============================================================================
   1. SCENARIO CONFIGURATION & OPERATOR CONTROLS
   ============================================================================ *)
ScenarioMode := CFG_SCENARIO_MODE;
IF ScenarioMode = 2 THEN
  OrderIntSec := 24.0; (* 4 model min * 6 s/min *)
  MaxOrders := 120;
ELSE
  OrderIntSec := 36.0; (* 6 model min * 6 s/min *)
  MaxOrders := 80;
END_IF;

rStart(CLK := CmdStart OR PB_Start);
rPause(CLK := PB_Pause);
rStop(CLK := CmdStop);
rReset(CLK := CmdReset);
rFaultInj(CLK := PB_FaultInject);

IF rStop.Q OR NOT PB_EStopOK THEN
  Running := FALSE;
END_IF;
IF rStart.Q AND PB_EStopOK THEN
  Running := TRUE;
  PausedLatch := FALSE;
END_IF;
IF rPause.Q THEN
  PausedLatch := NOT PausedLatch;
END_IF;
IF rFaultInj.Q THEN
  ManualFaultLatch := NOT ManualFaultLatch;
END_IF;
IF rReset.Q THEN
  ManualFaultLatch := FALSE;
END_IF;

LineEnable := Running AND NOT SafetyGateOpen;
LinePause  := PausedLatch OR CmdPause OR SafetyGateOpen;

(* ============================================================================
   2. SIMULATION CLOCK, SCHEDULED M2 FAULT & ORDER DEMAND GENERATION
   ============================================================================ *)
IF LineEnable AND NOT LinePause THEN
  SimTimeSec := SimTimeSec + DtSec;
  SimTimeMin := SimTimeSec / CFG_SEC_PER_MIN;
END_IF;

IF SimTimeMin >= CFG_HORIZON_MIN THEN
  ShiftDone := TRUE;
END_IF;

(* Scheduled M2 breakdown in Scenario 3: minute 124.0 .. 184.0 (60 model min = 360 s) *)
SchedFault := (ScenarioMode = 3) AND (SimTimeMin >= 124.0) AND (SimTimeMin < 184.0);
M2Fault := SchedFault OR ManualFaultLatch OR CmdFaultInject;
IF M2Fault AND LineEnable AND NOT LinePause THEN
  M2DowntimeSec := M2DowntimeSec + DtSec;
  M2DowntimeMin := M2DowntimeSec / CFG_SEC_PER_MIN;
END_IF;

M2_Enable := LineEnable;
M2_HoldOrFault := LinePause OR M2Fault;

(* Independent mathematical reference comparator *)
fbRef(
  Running      := LineEnable AND NOT LinePause AND NOT NoDemandMode,
  ScenarioMode := ScenarioMode,
  SimTimeMin   := SimTimeMin,
  DtMin        := DtSec / CFG_SEC_PER_MIN
);
RefOrders      := fbRef.RefOrders;
RefFinished    := fbRef.RefFinished;
RefUnfinished  := fbRef.RefUnfinished;
RefM2DownMin   := fbRef.RefM2DownMin;
RefMeanWaitMin := fbRef.RefMeanWaitMin;
RefAvgWip      := fbRef.RefAvgWip;

(* Deterministic order arrivals starting at t = 0 while within 480-min shift *)
IF LineEnable AND NOT LinePause AND NOT NoDemandMode AND NOT ShiftDone THEN
  IF (SimTimeSec + 0.001 >= NextOrderSec) AND (Arrived < MaxOrders) THEN
    Arrived := Arrived + 1;
    DemandBacklog := DemandBacklog + 1;
    NextOrderSec := NextOrderSec + OrderIntSec;
  END_IF;
END_IF;

(* ============================================================================
   3. RAW MATERIAL ADMISSION & INBOUND AGV-01 LOGISTICS
   ============================================================================ *)
ConvRec_Run := FALSE;
IF LineEnable AND NOT LinePause AND (DemandBacklog > 0) AND NOT PE_Rec AND NOT SpawnPending AND NOT fbAgv1.Busy THEN
  RawSpawnCmd := TRUE;
  SpawnPending := TRUE;
  NextJobId := NextJobId + 1;
  RecJobId := NextJobId;
ELSIF PE_Rec THEN
  RawSpawnCmd := FALSE;
  IF SpawnPending THEN
    SpawnPending := FALSE;
    Spawned := Spawned + 1;
    DemandBacklog := DemandBacklog - 1;
  END_IF;
ELSE
  RawSpawnCmd := FALSE;
END_IF;

fbAgv1(
  Enable      := LineEnable,
  PauseHold   := LinePause,
  ResetFault  := rReset.Q,
  Request     := PE_Rec AND NOT InDockOccupied AND NOT PE_In,
  SourceReady := PE_Rec,
  DestFree    := NOT InDockOccupied AND NOT PE_In,
  DestPresent := PE_In,
  AgvDone     := AGV1_Done,
  SimDtSec    := DtSec
);
AGV1_Cmd  := fbAgv1.AgvCmd;
AGV1_Exec := fbAgv1.AgvExec;
AGV1_Fork := fbAgv1.AgvFork;
AGV1Trips := fbAgv1.Trips;
AGV1State := fbAgv1.State;
AGV1Fault := fbAgv1.Fault;

IF fbAgv1.Delivered THEN
  InDockOccupied := TRUE;
  InDockJobId := RecJobId;
  RecJobId := 0;
END_IF;

(* ============================================================================
   4. M1 CNC MACHINING CELL (4 MODEL MIN = 24 s NOMINAL)
   ============================================================================ *)
ConvIn_Run := FALSE;
ConvM1_Run := FALSE;

IF LineEnable AND NOT LinePause THEN
  CASE M1State OF
    0: (* READY — stop blade raised to register incoming carrier *)
      M1_StopCmd := TRUE;
      M1_ClampCmd := FALSE;
      M1_CycleCmd := FALSE;
      M1Counted := FALSE;
      IF InDockOccupied AND fbAgv1.ClearOfDest AND NOT M1_PartPresent THEN
        M1JobId := InDockJobId;
        M1SettleTmr := 0.0;
        M1State := 1;
      ELSIF M1_PartPresent AND NOT M1_IsMachined THEN
        (* Recover / process raw part already seated in M1 *)
        M1SettleTmr := 0.4;
        M1State := 1;
      END_IF;

    1: (* RECEIVING from Inbound Dock onto M1 datum *)
      M1_StopCmd := TRUE;
      ConvIn_Run := TRUE;
      ConvM1_Run := TRUE;
      IF M1_PartPresent THEN
        M1SettleTmr := M1SettleTmr + DtSec;
        IF M1SettleTmr >= 0.40 THEN
          ConvIn_Run := FALSE;
          ConvM1_Run := FALSE;
          InDockOccupied := FALSE;
          InDockJobId := 0;
          M1State := 2;
        END_IF;
      END_IF;

    2: (* CLAMPING fixture *)
      M1_StopCmd := TRUE;
      M1_ClampCmd := TRUE;
      IF M1_Clamped THEN
        M1State := 3;
      END_IF;

    3: (* MACHINING — spindle plunge, traverse, mark + become workpiece-machined *)
      M1_StopCmd := TRUE;
      M1_ClampCmd := TRUE;
      M1_CycleCmd := TRUE;
      IF M1_CycleDone AND M1_IsMachined THEN
        IF NOT M1Counted THEN
          M1Processed := M1Processed + 1;
          LastM1JobId := M1JobId;
          M1Counted := TRUE;
        END_IF;
        M1_CycleCmd := FALSE;
        M1_ClampCmd := FALSE;
        M1State := 4;
      END_IF;

    4: (* UNCLAMP & RESERVE FIFO ZONE 1 *)
      M1_StopCmd := TRUE;
      M1_ClampCmd := FALSE;
      M1_CycleCmd := FALSE;
      IF NOT M1_Clamped AND fbB1.AcceptReady THEN
        M1_StopCmd := FALSE;
        M1SettleTmr := 0.0;
        M1State := 5;
      END_IF;

    5: (* UNLOADING into FIFO Zone 1 *)
      M1_StopCmd := FALSE;
      M1SettleTmr := M1SettleTmr + DtSec;
      IF M1SettleTmr >= 0.15 THEN
        ConvM1_Run := TRUE;
      END_IF;
      IF fbB1.ArrivedAck THEN
        ConvM1_Run := FALSE;
        M1_StopCmd := TRUE;
        M1JobId := 0;
        M1State := 0;
      END_IF;
  END_CASE;
END_IF;

(* ============================================================================
   5. SIX-ZONE ZERO-PRESSURE ACCUMULATION FIFO BUFFER (B1..B6)
   ============================================================================ *)
fbB6(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B6,
  UpstreamReq     := fbB5.RequestDown,
  UpstreamJobId   := fbB5.JobId,
  DownstreamReady := (M2State = 0) AND NOT M2Fault AND NOT M2_PartPresent,
  DownstreamAck   := M2ArrivedAck,
  SimDtSec        := DtSec
);
fbB5(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B5,
  UpstreamReq     := fbB4.RequestDown,
  UpstreamJobId   := fbB4.JobId,
  DownstreamReady := fbB6.AcceptReady,
  DownstreamAck   := fbB6.ArrivedAck,
  SimDtSec        := DtSec
);
fbB4(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B4,
  UpstreamReq     := fbB3.RequestDown,
  UpstreamJobId   := fbB3.JobId,
  DownstreamReady := fbB5.AcceptReady,
  DownstreamAck   := fbB5.ArrivedAck,
  SimDtSec        := DtSec
);
fbB3(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B3,
  UpstreamReq     := fbB2.RequestDown,
  UpstreamJobId   := fbB2.JobId,
  DownstreamReady := fbB4.AcceptReady,
  DownstreamAck   := fbB4.ArrivedAck,
  SimDtSec        := DtSec
);
fbB2(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B2,
  UpstreamReq     := fbB1.RequestDown,
  UpstreamJobId   := fbB1.JobId,
  DownstreamReady := fbB3.AcceptReady,
  DownstreamAck   := fbB3.ArrivedAck,
  SimDtSec        := DtSec
);
fbB1(
  Enable          := LineEnable,
  PauseHold       := LinePause,
  ResetFault      := rReset.Q,
  ZoneSensor      := PE_B1,
  UpstreamReq     := (M1State = 5),
  UpstreamJobId   := M1JobId,
  DownstreamReady := fbB2.AcceptReady,
  DownstreamAck   := fbB2.ArrivedAck,
  SimDtSec        := DtSec
);

ConvB1_Run := fbB1.RunMotor;
ConvB2_Run := fbB2.RunMotor;
ConvB3_Run := fbB3.RunMotor;
ConvB4_Run := fbB4.RunMotor;
ConvB5_Run := fbB5.RunMotor;
ConvB6_Run := fbB6.RunMotor;

BufferCount := BOOL_TO_DINT(fbB1.Occupied) + BOOL_TO_DINT(fbB2.Occupied) + BOOL_TO_DINT(fbB3.Occupied)
             + BOOL_TO_DINT(fbB4.Occupied) + BOOL_TO_DINT(fbB5.Occupied) + BOOL_TO_DINT(fbB6.Occupied);
BufferFault := fbB1.Fault OR fbB2.Fault OR fbB3.Fault OR fbB4.Fault OR fbB5.Fault OR fbB6.Fault;

(* ============================================================================
   6. M2 COMPONENT ASSEMBLY & HYDRAULIC PRESS CELL (6 MODEL MIN = 36 s NOMINAL)
   ============================================================================ *)
(* Helper handshake for M2 Gantry waypoint commands *)
IF GantryMoving AND LineEnable AND NOT LinePause AND NOT M2Fault THEN
  GantryTmr := GantryTmr + DtSec;
  IF GantrySub = 0 THEN
    Gantry_Cmd := GantryTgt;
    Gantry_Exec := FALSE;
    GantrySub := 1;
  ELSIF GantrySub = 1 THEN
    IF Gantry_Done THEN
      Gantry_Exec := TRUE;
    ELSE
      Gantry_Exec := FALSE;
      GantrySub := 2;
    END_IF;
  ELSIF GantrySub = 2 THEN
    Gantry_Exec := FALSE;
    IF Gantry_Done THEN
      GantryMoving := FALSE;
      GantryMoveDone := TRUE;
    END_IF;
  END_IF;
ELSE
  Gantry_Exec := FALSE;
END_IF;

M2ArrivedAck := FALSE;
ConvM2_Run := FALSE;
Mag_Dispense := FALSE;

IF LineEnable AND NOT LinePause AND NOT M2Fault THEN
  CASE M2State OF
    0: (* READY — stop blade raised, gantry parked clear *)
      M2_StopCmd := TRUE;
      M2_ClampCmd := FALSE;
      M2_PressCmd := FALSE;
      Gantry_Grip := FALSE;
      M2Counted := FALSE;
      IF fbB6.RequestDown AND NOT M2_PartPresent THEN
        M2JobId := fbB6.JobId;
        (* Verify strict monotonic FIFO order at M2! *)
        IF (M2JobId > 0) AND (M2JobId < M2PrevJobId) THEN
          FifoOrderViolated := TRUE;
        END_IF;
        IF M2JobId > 0 THEN
          M2PrevJobId := M2JobId;
        END_IF;
        M2SettleTmr := 0.0;
        M2State := 1;
      ELSIF M2_PartPresent AND NOT M2_HasM2 THEN
        M2SettleTmr := 0.40;
        M2State := 1;
      END_IF;

    1: (* RECEIVING machined housing from FIFO B6 *)
      M2_StopCmd := TRUE;
      ConvM2_Run := TRUE;
      IF M2_PartPresent THEN
        M2SettleTmr := M2SettleTmr + DtSec;
        IF M2SettleTmr >= 0.40 THEN
          ConvM2_Run := FALSE;
          M2ArrivedAck := TRUE;
          M2State := 10;
        END_IF;
      END_IF;

    10: (* CLAMP & DISPENSE COVER IF NEEDED *)
      M2_StopCmd := TRUE;
      M2_ClampCmd := TRUE;
      IF NOT Mag_CoverReady AND NOT Mag_Busy THEN
        Mag_Dispense := TRUE;
      END_IF;
      IF M2_Clamped AND M2_HasM1 AND Mag_CoverReady AND M2_RamUp THEN
        (* Move gantry to WP 1: Above Pick Nest *)
        GantryTgt := 1; GantryMoving := TRUE; GantryMoveDone := FALSE; GantrySub := 0; GantryTmr := 0.0;
        M2State := 12;
      END_IF;

    12: (* GANTRY ABOVE PICK -> LOWER TO PICK WP 2 *)
      IF GantryMoveDone THEN
        GantryTgt := 2; GantryMoving := TRUE; GantryMoveDone := FALSE; GantrySub := 0; GantryTmr := 0.0;
        M2State := 14;
      END_IF;

    14: (* CLOSE TYPED COVER GRIPPER & VERIFY PHYSICAL POSSESSION *)
      IF GantryMoveDone THEN
        Gantry_Grip := TRUE;
        M2DwellTmr := 0.0;
        M2State := 15;
      END_IF;

    15: (* CONFIRM Gantry_Holding = TRUE (real ctx.measured.grips feedback!) *)
      Gantry_Grip := TRUE;
      M2DwellTmr := M2DwellTmr + DtSec;
      IF Gantry_Holding AND (M2DwellTmr >= 0.20) THEN
        GantryTgt := 3; GantryMoving := TRUE; GantryMoveDone := FALSE; GantrySub := 0; GantryTmr := 0.0;
        M2State := 16;
      END_IF;

    16: (* GANTRY CARRYING COVER OVER M2 -> LOWER TO ASSEMBLY SLOT WP 4 *)
      Gantry_Grip := TRUE;
      IF GantryMoveDone AND M2_RamUp THEN
        GantryTgt := 4; GantryMoving := TRUE; GantryMoveDone := FALSE; GantrySub := 0; GantryTmr := 0.0;
        M2State := 17;
      END_IF;

    17: (* RELEASE COVER INTO NATIVE ASSEMBLY SLOT *)
      IF GantryMoveDone THEN
        Gantry_Grip := FALSE;
        M2DwellTmr := 0.0;
        M2State := 18;
      END_IF;

    18: (* WAIT SNAP CONFIRMATION & PARK GANTRY CLEAR OVER MAGAZINE WP 0 *)
      Gantry_Grip := FALSE;
      M2DwellTmr := M2DwellTmr + DtSec;
      IF M2_HasCover AND (M2DwellTmr >= 0.20) THEN
        GantryTgt := 0; GantryMoving := TRUE; GantryMoveDone := FALSE; GantrySub := 0; GantryTmr := 0.0;
        M2State := 19;
      END_IF;

    19: (* WAIT GANTRY CLEAR AT PARK WP 0 *)
      IF GantryMoveDone THEN
        M2State := 20;
      END_IF;

    20: (* HYDRAULIC ASSEMBLY PRESS STROKE, DWELL & M2 MARKING *)
      M2_StopCmd := TRUE;
      M2_ClampCmd := TRUE;
      M2_PressCmd := TRUE;
      IF M2_PressDone AND M2_HasM2 THEN
        IF NOT M2Counted THEN
          M2Processed := M2Processed + 1;
          LastM2JobId := M2JobId;
          M2Counted := TRUE;
        END_IF;
        M2_PressCmd := FALSE;
        M2_ClampCmd := FALSE;
        M2State := 22;
      END_IF;

    22: (* UNCLAMP & WAIT QC RESERVATION *)
      M2_StopCmd := TRUE;
      M2_ClampCmd := FALSE;
      M2_PressCmd := FALSE;
      IF NOT M2_Clamped AND (QCState = 0) AND NOT QC_Present THEN
        M2_StopCmd := FALSE;
        M2SettleTmr := 0.0;
        M2State := 24;
      END_IF;

    24: (* UNLOADING ASSEMBLED PRODUCT INTO QC TUNNEL *)
      M2_StopCmd := FALSE;
      M2SettleTmr := M2SettleTmr + DtSec;
      IF M2SettleTmr >= 0.15 THEN
        ConvM2_Run := TRUE;
      END_IF;
      IF QCArrivedAck THEN
        ConvM2_Run := FALSE;
        M2_StopCmd := TRUE;
        M2JobId := 0;
        M2State := 0;
      END_IF;
  END_CASE;
END_IF;

(* ============================================================================
   7. QC OPTICAL VERIFICATION TUNNEL & QUARANTINE REJECT SPUR
   ============================================================================ *)
QCArrivedAck := FALSE;
ConvQC_Run := FALSE;
ConvOut_Run := FALSE;
ConvRej_Run := FALSE;

IF LineEnable AND NOT LinePause THEN
  CASE QCState OF
    0: (* READY *)
      QC_StopCmd := TRUE;
      QC_ApprovePass := FALSE;
      QC_RejectPush := FALSE;
      QCCounted := FALSE;
      IF M2State = 24 THEN
        QCJobId := M2JobId;
        QCSettleTmr := 0.0;
        QCState := 1;
      ELSIF QC_Present THEN
        (* Direct/test-injected carrier detected in QC tunnel *)
        QCSettleTmr := 0.0;
        QCState := 2;
      END_IF;

    1: (* RECEIVING from M2 *)
      QC_StopCmd := TRUE;
      ConvQC_Run := TRUE;
      IF QC_Present THEN
        QCSettleTmr := QCSettleTmr + DtSec;
        IF QCSettleTmr >= 0.35 THEN
          ConvQC_Run := FALSE;
          QCArrivedAck := TRUE;
          QCSettleTmr := 0.0;
          QCState := 2;
        END_IF;
      END_IF;

    2: (* OPTICAL & PROCESS EVIDENCE VERIFICATION *)
      QC_StopCmd := TRUE;
      QCSettleTmr := QCSettleTmr + DtSec;
      IF QCSettleTmr >= 0.50 THEN
        IF QC_ValidProduct THEN
          QC_ApprovePass := TRUE;
          IF NOT QCCounted THEN
            QCPassed := QCPassed + 1;
            LastQCJobId := QCJobId;
            QCCounted := TRUE;
          END_IF;
          QCState := 3;
        ELSE
          IF NOT QCCounted THEN
            QCRejected := QCRejected + 1;
            QCCounted := TRUE;
          END_IF;
          QCState := 10;
        END_IF;
      END_IF;

    3: (* WAIT OUTBOUND AGV DOCK FREE *)
      QC_StopCmd := TRUE;
      QC_ApprovePass := TRUE;
      IF NOT OutDockOccupied AND NOT PE_Out AND fbAgv2.ClearOfDest THEN
        QC_StopCmd := FALSE;
        OutJobId := QCJobId;
        QCSettleTmr := 0.0;
        QCState := 4;
      END_IF;

    4: (* TRANSFERRING PASSED PRODUCT TO OUTBOUND AGV DOCK *)
      QC_StopCmd := FALSE;
      QC_ApprovePass := FALSE;
      QCSettleTmr := QCSettleTmr + DtSec;
      IF QCSettleTmr >= 0.15 THEN
        ConvQC_Run := TRUE;
        ConvOut_Run := TRUE;
      END_IF;
      IF PE_Out THEN
        ConvQC_Run := FALSE;
        ConvOut_Run := FALSE;
        QC_StopCmd := TRUE;
        OutDockOccupied := TRUE;
        QCJobId := 0;
        QCState := 0;
      END_IF;

    10: (* QUARANTINE REJECT — push invalid workpiece onto South Quarantine Spur *)
      QC_StopCmd := TRUE;
      QC_RejectPush := TRUE;
      ConvRej_Run := NOT PE_Quarantine;
      IF QC_PusherOut THEN
        QC_RejectPush := FALSE;
        QCState := 11;
      END_IF;

    11: (* RETRACT REJECT PUSHER *)
      QC_StopCmd := TRUE;
      QC_RejectPush := FALSE;
      ConvRej_Run := NOT PE_Quarantine;
      IF QC_PusherHome AND NOT QC_Present THEN
        ConvRej_Run := FALSE;
        QCJobId := 0;
        QCState := 0;
      END_IF;
  END_CASE;
END_IF;

(* ============================================================================
   8. OUTBOUND AGV-02 LOGISTICS & VERIFIED SHIPPING DISPATCH BOUNDARY
   ============================================================================ *)
fbAgv2(
  Enable      := LineEnable,
  PauseHold   := LinePause,
  ResetFault  := rReset.Q,
  Request     := OutDockOccupied AND PE_Out AND NOT PE_Disp_Landed AND NOT DispActive,
  SourceReady := PE_Out,
  DestFree    := NOT PE_Disp_Landed AND NOT DispActive,
  DestPresent := PE_Disp_Landed,
  AgvDone     := AGV2_Done,
  SimDtSec    := DtSec
);
AGV2_Cmd  := fbAgv2.AgvCmd;
AGV2_Exec := fbAgv2.AgvExec;
AGV2_Fork := fbAgv2.AgvFork;
AGV2Trips := fbAgv2.Trips;
AGV2State := fbAgv2.State;
AGV2Fault := fbAgv2.Fault;

(* Release Outbound Dock reservation once AGV-02 has physically lifted load off conv_out *)
IF OutDockOccupied AND (fbAgv2.State = 20) AND NOT PE_Out THEN
  OutDockOccupied := FALSE;
  OutJobId := 0;
END_IF;

IF fbAgv2.Delivered THEN
  DispActive := TRUE;
END_IF;

IF DispActive AND fbAgv2.ClearOfDest AND LineEnable AND NOT LinePause THEN
  ConvDisp_Run := TRUE;
  DispBlock := FALSE;
  IF NOT PE_Disp_Landed AND (INT_TO_DINT(DispatchCount) >= AGV2Trips) THEN
    DispActive := FALSE;
    ConvDisp_Run := FALSE;
    DispBlock := TRUE;
  END_IF;
ELSE
  ConvDisp_Run := FALSE;
  DispBlock := TRUE;
END_IF;

(* ============================================================================
   8B. PLC-SYNCHRONIZED 6-AXIS ROBOTS (M1 FIXTURE ASSIST & M2 PRESS ASSIST)
   ============================================================================ *)
Robot1_Enable := LineEnable AND NOT LinePause;
Robot2_Enable := LineEnable AND NOT LinePause;
Robot1_Grip := FALSE;
Robot2_Grip := FALSE;

IF Robot1_Enable THEN
  CASE Robot1Step OF
    0: (* PARKED AT HOME (0) UNTIL M1 CLAMPING / MACHINING *)
      Robot1_Cmd := 0;
      Robot1_Exec := FALSE;
      IF ((M1State = 2) OR (M1State = 3)) AND Robot1_Ready THEN
        Robot1_Cmd := 1;
        Robot1_Exec := TRUE;
        Robot1Tmr := 0.0;
        Robot1Step := 1;
      END_IF;
    1: (* APPROACH M1 FIXTURE (WAYPOINT 1 -> 2) *)
      Robot1Tmr := Robot1Tmr + DtSec;
      IF Robot1Tmr >= 0.06 THEN Robot1_Exec := FALSE; END_IF;
      IF (Robot1Tmr >= 0.55) AND Robot1_Done THEN
        Robot1_Cmd := 2;
        Robot1_Exec := TRUE;
        Robot1Tmr := 0.0;
        Robot1Step := 2;
      END_IF;
    2: (* EXECUTE PROCESS POSE (2) UNTIL M1 CYCLE COMPLETES *)
      Robot1Tmr := Robot1Tmr + DtSec;
      IF Robot1Tmr >= 0.06 THEN Robot1_Exec := FALSE; END_IF;
      IF (M1State <> 2) AND (M1State <> 3) AND (Robot1Tmr >= 0.55) AND Robot1_Done THEN
        Robot1_Cmd := 0;
        Robot1_Exec := TRUE;
        Robot1Tmr := 0.0;
        Robot1Step := 3;
      END_IF;
    3: (* RETRACT CLEAR TO HOME (0) *)
      Robot1Tmr := Robot1Tmr + DtSec;
      IF Robot1Tmr >= 0.06 THEN Robot1_Exec := FALSE; END_IF;
      IF (Robot1Tmr >= 0.55) AND Robot1_Done THEN
        Robot1Step := 0;
      END_IF;
  END_CASE;
ELSE
  Robot1_Exec := FALSE;
END_IF;

IF Robot2_Enable THEN
  CASE Robot2Step OF
    0: (* PARKED AT HOME (0) UNTIL M2 HYDRAULIC PRESS STROKE *)
      Robot2_Cmd := 0;
      Robot2_Exec := FALSE;
      IF (M2State = 20) AND Robot2_Ready THEN
        Robot2_Cmd := 1;
        Robot2_Exec := TRUE;
        Robot2Tmr := 0.0;
        Robot2Step := 1;
      END_IF;
    1: (* APPROACH M2 PRESS (WAYPOINT 1 -> 2) *)
      Robot2Tmr := Robot2Tmr + DtSec;
      IF Robot2Tmr >= 0.06 THEN Robot2_Exec := FALSE; END_IF;
      IF (Robot2Tmr >= 0.55) AND Robot2_Done THEN
        Robot2_Cmd := 2;
        Robot2_Exec := TRUE;
        Robot2Tmr := 0.0;
        Robot2Step := 2;
      END_IF;
    2: (* ASSIST PRESS ALIGNMENT UNTIL PRESS COMPLETES *)
      Robot2Tmr := Robot2Tmr + DtSec;
      IF Robot2Tmr >= 0.06 THEN Robot2_Exec := FALSE; END_IF;
      IF (M2State <> 20) AND (Robot2Tmr >= 0.55) AND Robot2_Done THEN
        Robot2_Cmd := 0;
        Robot2_Exec := TRUE;
        Robot2Tmr := 0.0;
        Robot2Step := 3;
      END_IF;
    3: (* RETRACT CLEAR TO HOME (0) *)
      Robot2Tmr := Robot2Tmr + DtSec;
      IF Robot2Tmr >= 0.06 THEN Robot2_Exec := FALSE; END_IF;
      IF (Robot2Tmr >= 0.55) AND Robot2_Done THEN
        Robot2Step := 0;
      END_IF;
  END_CASE;
ELSE
  Robot2_Exec := FALSE;
END_IF;

(* ============================================================================
   8C. SOUTH-EAST ROTARY STRETCH-WRAPPER & AGV-03 ACTIVE MULTI-LEVEL RACK PUT-AWAY
   ============================================================================ *)
rWrapDone(CLK := Wrap_Done);

IF LineEnable AND NOT LinePause THEN
  CASE PackState OF
    0: (* IDLE / ADMIT SHIPPING PALLET WHEN SLOT AVAILABLE *)
      PackSpawnCmd := FALSE;
      ConvWrap_Run := FALSE;
      Wrap_Start := FALSE;
      WrapStarted := FALSE;
      IF NOT NoDemandMode AND NOT ShiftDone AND NOT WrapPickReady AND (PackSpawnedCount < 4) AND (Agv3Slot < 4) AND NOT PE_Pack_In AND NOT PE_Rack_Pick AND NOT Wrap_InPos THEN
        PackPrevSpawn := PackSpawnedCount;
        PackSpawnCmd := TRUE;
        PackTmr := 0.0;
        PackState := 1;
      END_IF;

    1: (* CONVEY SHIPPING PALLET INTO STRETCH-WRAPPER CENTER *)
      PackSpawnCmd := (PackSpawnedCount = PackPrevSpawn);
      ConvWrap_Run := NOT Wrap_InPos;
      Wrap_Start := FALSE;
      IF Wrap_InPos THEN
        PackSpawnCmd := FALSE;
        ConvWrap_Run := FALSE;
        PackTmr := 0.0;
        WrapStarted := FALSE;
        PackState := 2;
      END_IF;

    2: (* SETTLE & EXECUTE ROTARY ARM STRETCH-WRAP CYCLE *)
      PackSpawnCmd := FALSE;
      ConvWrap_Run := FALSE;
      PackTmr := PackTmr + DtSec;
      IF (PackTmr >= 0.25) AND NOT WrapStarted AND NOT Wrap_Busy THEN
        Wrap_Start := TRUE;
        WrapStarted := TRUE;
      ELSIF PackTmr >= 0.35 THEN
        Wrap_Start := FALSE;
      END_IF;
      IF WrapStarted AND (PackTmr >= 1.0) AND (rWrapDone.Q OR (NOT Wrap_Busy AND Wrap_Done)) THEN
        Wrap_Start := FALSE;
        WrapStarted := FALSE;
        WrappedCount := WrappedCount + 1;
        PackState := 3;
      END_IF;

    3: (* ADVANCE STRETCH-WRAPPED PALLET TO AGV-03 PICK POSITION *)
      PackSpawnCmd := FALSE;
      Wrap_Start := FALSE;
      ConvWrap_Run := NOT PE_Rack_Pick;
      IF PE_Rack_Pick THEN
        ConvWrap_Run := FALSE;
        WrapPickReady := TRUE;
        PackState := 4;
      END_IF;

    4: (* HOLD UNTIL AGV-03 HAS LIFTED & CLEARED CONVEYOR *)
      PackSpawnCmd := FALSE;
      Wrap_Start := FALSE;
      ConvWrap_Run := FALSE;
      IF NOT WrapPickReady AND NOT PE_Rack_Pick AND ((Agv3State = 0) OR (Agv3State >= 7)) THEN
        PackState := 0;
      END_IF;
  END_CASE;
ELSE
  PackSpawnCmd := FALSE;
  ConvWrap_Run := FALSE;
  Wrap_Start := FALSE;
END_IF;

(* Sequential AGV-03 Multi-Level Rack Put-Away Controller (Slots 0..3 -> L1 & L2) *)
IF rReset.Q THEN
  AGV3Fault := FALSE;
END_IF;

IF LineEnable AND NOT LinePause THEN
  IF Agv3State = 0 THEN
    AGV3_Exec := FALSE;
    AGV3_Fork := FALSE;
    Agv3Sub := 0;
    IF WrapPickReady AND PE_Rack_Pick AND (Agv3Slot < 4) THEN
      Agv3State := 1;
      Agv3Sub := 0;
    END_IF;
  ELSIF Agv3State = 5 THEN
    (* Hold stationary at 0.819 m inside pockets while grip latches TRUE *)
    AGV3_Exec := FALSE;
    AGV3_Fork := TRUE;
    Agv3Tmr := Agv3Tmr + DtSec;
    IF Agv3Tmr >= 0.15 THEN
      Agv3State := 6;
      Agv3Sub := 0;
    END_IF;
  ELSIF Agv3State = 12 THEN
    (* Hold stationary on shelf slab while grip releases FALSE *)
    AGV3_Exec := FALSE;
    AGV3_Fork := FALSE;
    Agv3Tmr := Agv3Tmr + DtSec;
    IF Agv3Tmr >= 0.20 THEN
      Agv3State := 13;
      Agv3Sub := 0;
    END_IF;
  ELSE
    (* Execute waypoint row command handshake *)
    IF Agv3Sub = 0 THEN
      CASE Agv3State OF
        1:  Agv3TargetRow := 1;
        2:  Agv3TargetRow := 2;
        3:  Agv3TargetRow := 3;
        4:  Agv3TargetRow := 4;
        6:  Agv3TargetRow := 5;
        7:  Agv3TargetRow := 6;
        8:  Agv3TargetRow := 7;
        9:  Agv3TargetRow := 8  + (Agv3Slot * 4);
        10: Agv3TargetRow := 9  + (Agv3Slot * 4);
        11: Agv3TargetRow := 10 + (Agv3Slot * 4);
        13: Agv3TargetRow := 11 + (Agv3Slot * 4);
        14: Agv3TargetRow := 0;
      END_CASE;
      AGV3_Cmd := Agv3TargetRow;
      AGV3_Exec := TRUE;
      Agv3Tmr := 0.0;
      Agv3Sub := 1;
    ELSE
      Agv3Tmr := Agv3Tmr + DtSec;
      IF Agv3Tmr >= 0.06 THEN AGV3_Exec := FALSE; END_IF;
      IF Agv3Tmr >= 45.0 THEN
        AGV3Fault := TRUE;
      END_IF;
      IF (Agv3Tmr >= 0.60) AND AGV3_Done THEN
        Agv3Sub := 0;
        Agv3Tmr := 0.0;
        CASE Agv3State OF
          1:  Agv3State := 2;
          2:  Agv3State := 3;
          3:  Agv3State := 4;
          4:  Agv3State := 5;
          6:  WrapPickReady := FALSE; Agv3State := 7;
          7:  Agv3State := 8;
          8:  Agv3State := 9;
          9:  Agv3State := 10;
          10: Agv3State := 11;
          11: Agv3State := 12;
          13:
            RackPutawayCount := RackPutawayCount + 1;
            AGV3Trips := AGV3Trips + 1;
            Agv3Slot := Agv3Slot + 1;
            IF (Agv3Slot < 4) AND WrapPickReady AND PE_Rack_Pick THEN
              Agv3State := 1;
            ELSE
              Agv3State := 14;
            END_IF;
          14: Agv3State := 0;
        END_CASE;
      END_IF;
    END_IF;
  END_IF;
ELSE
  AGV3_Exec := FALSE;
END_IF;

(* ============================================================================
   9. OPERATIONAL TRUTH KPIs, STATUS LAMPS & HMI STATE
   ============================================================================ *)
Completed := INT_TO_DINT(DispatchCount);
IF Spawned >= (Completed + QCRejected) THEN
  WipCount := Spawned - Completed - QCRejected;
ELSE
  WipCount := 0;
END_IF;
IF Arrived >= (Completed + QCRejected) THEN
  UnfinishedOrders := Arrived - Completed - QCRejected;
ELSE
  UnfinishedOrders := 0;
END_IF;
IF SimTimeMin > 0.1 THEN
  ThroughputPerHr := (DINT_TO_REAL(Completed) / SimTimeMin) * 60.0;
END_IF;

AnyFault := M2Fault OR M1_Fault OR AGV1Fault OR AGV2Fault OR AGV3Fault OR Robot1_Fault OR Robot2_Fault OR BufferFault OR FifoOrderViolated OR SafetyGateOpen;

IF NOT Running THEN
  FactoryState := 4; (* STOPPED *)
  MasterStackBits := 4; (* Red *)
ELSIF AnyFault THEN
  FactoryState := 3; (* FAULT *)
  MasterStackBits := 4; (* Red *)
ELSIF LinePause THEN
  FactoryState := 2; (* PAUSED *)
  MasterStackBits := 2; (* Amber *)
ELSIF ShiftDone THEN
  FactoryState := 5; (* SHIFT DONE *)
  MasterStackBits := 1; (* Green *)
ELSE
  FactoryState := 1; (* RUNNING *)
  MasterStackBits := 1; (* Green *)
END_IF;

LampRunning := (FactoryState = 1);
LampPaused  := (FactoryState = 2);

END_PROGRAM
