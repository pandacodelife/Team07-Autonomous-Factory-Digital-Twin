PROGRAM Main
VAR_INPUT
  ReqInbound      : BOOL := FALSE;
  ReqOutbound     : BOOL := FALSE;
  ClearInbound    : BOOL := FALSE;
  CmdPause        : BOOL := FALSE;
  CmdReset        : BOOL := FALSE;
  PE_Rec          : BOOL := FALSE;
  PE_In           : BOOL := FALSE;
  PE_InTake       : BOOL := FALSE;
  PE_Out          : BOOL := FALSE;
  PE_Disp_Landed  : BOOL := FALSE;
  RawSpawnedCount : DINT := 0;
  OutSpawnedCount : DINT := 0;
  DispatchCount   : INT := 0;
  AGV1_Done       : BOOL := TRUE;
  AGV2_Done       : BOOL := TRUE;
END_VAR
VAR_OUTPUT
  RawSpawnCmd     : BOOL := FALSE;
  OutSpawnCmd     : BOOL := FALSE;
  DispBlock       : BOOL := TRUE;
  ConvRec_Run     : BOOL := FALSE;
  ConvIn_Run      : BOOL := FALSE;
  ConvInTake_Run  : BOOL := FALSE;
  ConvOut_Run     : BOOL := FALSE;
  ConvDisp_Run    : BOOL := FALSE;
  AGV1_Cmd        : INT := 0;
  AGV1_Exec       : BOOL := FALSE;
  AGV1_Fork       : BOOL := FALSE;
  AGV2_Cmd        : INT := 0;
  AGV2_Exec       : BOOL := FALSE;
  AGV2_Fork       : BOOL := FALSE;
  AGV1Trips       : DINT := 0;
  AGV2Trips       : DINT := 0;
  AGV1State       : INT := 0;
  AGV2State       : INT := 0;
  AGV1Fault       : BOOL := FALSE;
  AGV2Fault       : BOOL := FALSE;
  AGV1Carrying    : BOOL := FALSE;
  AGV2Carrying    : BOOL := FALSE;
  AGV1AtHome      : BOOL := TRUE;
  AGV2AtHome      : BOOL := TRUE;
END_VAR
VAR
  fbAgv1          : FB_AgvMission;
  fbAgv2          : FB_AgvMission;
  rReqIn          : R_TRIG;
  rReqOut         : R_TRIG;
  InPending       : DINT := 0;
  OutPending      : DINT := 0;
  SpawnInActive   : BOOL := FALSE;
  SpawnOutActive  : BOOL := FALSE;
  DispActive      : BOOL := FALSE;
  DtSec           : REAL := 0.02;
END_VAR

rReqIn(CLK := ReqInbound);
IF rReqIn.Q THEN InPending := InPending + 1; END_IF;

rReqOut(CLK := ReqOutbound);
IF rReqOut.Q THEN OutPending := OutPending + 1; END_IF;

(* Spawn raw carrier onto Receiving Stand only when requested and stand is clear *)
IF InPending > 0 AND NOT PE_Rec AND NOT SpawnInActive AND NOT fbAgv1.Busy THEN
  RawSpawnCmd := TRUE;
  SpawnInActive := TRUE;
ELSIF PE_Rec THEN
  RawSpawnCmd := FALSE;
  IF SpawnInActive THEN
    SpawnInActive := FALSE;
    InPending := InPending - 1;
  END_IF;
ELSE
  RawSpawnCmd := FALSE;
END_IF;

(* Optional clear-out of Inbound Dock to test a second consecutive AGV-01 transaction *)
ConvRec_Run := FALSE;
IF ClearInbound AND fbAgv1.ClearOfDest AND NOT PE_InTake THEN
  ConvIn_Run := TRUE;
  ConvInTake_Run := TRUE;
ELSIF PE_InTake THEN
  ConvIn_Run := FALSE;
  ConvInTake_Run := FALSE;
ELSE
  ConvIn_Run := FALSE;
  ConvInTake_Run := FALSE;
END_IF;

fbAgv1(
  Enable      := TRUE,
  PauseHold   := CmdPause,
  ResetFault  := CmdReset,
  Request     := PE_Rec AND NOT PE_In,
  SourceReady := PE_Rec,
  DestFree    := NOT PE_In,
  DestPresent := PE_In,
  AgvDone     := AGV1_Done,
  SimDtSec    := DtSec
);
AGV1_Cmd     := fbAgv1.AgvCmd;
AGV1_Exec    := fbAgv1.AgvExec;
AGV1_Fork    := fbAgv1.AgvFork;
AGV1Trips    := fbAgv1.Trips;
AGV1State    := fbAgv1.State;
AGV1Fault    := fbAgv1.Fault;
AGV1Carrying := fbAgv1.CarryingLoad;
AGV1AtHome   := fbAgv1.AtHome;

(* Outbound commissioning: spawn finished workpiece on Outbound Dock on request *)
IF OutPending > 0 AND NOT PE_Out AND NOT SpawnOutActive AND NOT fbAgv2.Busy THEN
  OutSpawnCmd := TRUE;
  SpawnOutActive := TRUE;
ELSIF PE_Out THEN
  OutSpawnCmd := FALSE;
  IF SpawnOutActive THEN
    SpawnOutActive := FALSE;
    OutPending := OutPending - 1;
  END_IF;
ELSE
  OutSpawnCmd := FALSE;
END_IF;

ConvOut_Run := FALSE;
fbAgv2(
  Enable      := TRUE,
  PauseHold   := CmdPause,
  ResetFault  := CmdReset,
  Request     := PE_Out AND NOT PE_Disp_Landed AND NOT DispActive,
  SourceReady := PE_Out,
  DestFree    := NOT PE_Disp_Landed AND NOT DispActive,
  DestPresent := PE_Disp_Landed,
  AgvDone     := AGV2_Done,
  SimDtSec    := DtSec
);
AGV2_Cmd     := fbAgv2.AgvCmd;
AGV2_Exec    := fbAgv2.AgvExec;
AGV2_Fork    := fbAgv2.AgvFork;
AGV2Trips    := fbAgv2.Trips;
AGV2State    := fbAgv2.State;
AGV2Fault    := fbAgv2.Fault;
AGV2Carrying := fbAgv2.CarryingLoad;
AGV2AtHome   := fbAgv2.AtHome;

(* Dispatch dock advances load to verified shipping gate ONLY after AGV-02 has backed clear *)
IF fbAgv2.Delivered THEN
  DispActive := TRUE;
END_IF;
IF DispActive AND fbAgv2.ClearOfDest THEN
  ConvDisp_Run := TRUE;
  DispBlock := FALSE;
  IF NOT PE_Disp_Landed AND DispatchCount >= DINT_TO_INT(AGV2Trips) THEN
    DispActive := FALSE;
    ConvDisp_Run := FALSE;
    DispBlock := TRUE;
  END_IF;
ELSE
  ConvDisp_Run := FALSE;
  DispBlock := TRUE;
END_IF;

END_PROGRAM
