FUNCTION_BLOCK FB_AgvMission
VAR_INPUT
  Enable       : BOOL;
  PauseHold    : BOOL;
  ResetFault   : BOOL;
  Request      : BOOL;
  SourceReady  : BOOL;
  DestFree     : BOOL;
  DestPresent  : BOOL;
  AgvDone      : BOOL;
  SimDtSec     : REAL;
  IdleParkSec  : REAL := 1.5;
  MoveTimeoutS : REAL := 25.0;
END_VAR
VAR_OUTPUT
  AgvCmd       : INT := 0;
  AgvExec      : BOOL := FALSE;
  AgvFork      : BOOL := FALSE;
  Busy         : BOOL := FALSE;
  AtHome       : BOOL := TRUE;
  CarryingLoad : BOOL := FALSE;
  ClearOfDest  : BOOL := TRUE;
  Delivered    : BOOL := FALSE;
  Trips        : DINT := 0;
  State        : INT := 0;
  Fault        : BOOL := FALSE;
  FaultCode    : INT := 0;
END_VAR
VAR
  SubStep      : INT := 0;   (* 0=setup cmd, 1=pulse exec & wait busy, 2=wait done *)
  Tmr          : REAL := 0.0;
  IdleTmr      : REAL := 0.0;
  TargetWp     : INT := 0;
  MoveActive   : BOOL := FALSE;
  MoveDone     : BOOL := FALSE;
END_VAR

Delivered := FALSE;

IF ResetFault THEN
  Fault := FALSE;
  FaultCode := 0;
  IF State = 99 THEN
    State := 0;
    SubStep := 0;
    MoveActive := FALSE;
    AgvExec := FALSE;
  END_IF;
END_IF;

(* Helper state machine for a single edge-triggered waypoint move *)
IF MoveActive AND NOT Fault THEN
  Tmr := Tmr + SimDtSec;
  IF Tmr > MoveTimeoutS THEN
    Fault := TRUE;
    FaultCode := 100 + State;
    AgvExec := FALSE;
    MoveActive := FALSE;
    State := 99;
  ELSIF SubStep = 0 THEN
    AgvCmd := TargetWp;
    AgvExec := FALSE;
    SubStep := 1;
  ELSIF SubStep = 1 THEN
    IF AgvDone THEN
      AgvExec := TRUE;
    ELSE
      AgvExec := FALSE;
      SubStep := 2;
    END_IF;
  ELSIF SubStep = 2 THEN
    AgvExec := FALSE;
    IF AgvDone THEN
      MoveActive := FALSE;
      MoveDone := TRUE;
    END_IF;
  END_IF;
END_IF;

IF NOT Enable OR Fault THEN
  AgvExec := FALSE;
  Busy := (State <> 0) AND (State <> 99);
  RETURN;
END_IF;

(* PauseHold allows an in-flight move to finish cleanly without launching the next step *)
CASE State OF
  0: (* IDLE / PARKED *)
    Busy := FALSE;
    CarryingLoad := FALSE;
    ClearOfDest := TRUE;
    AgvFork := FALSE;
    IF NOT PauseHold AND Request AND SourceReady AND DestFree THEN
      IdleTmr := 0.0;
      AtHome := FALSE;
      Busy := TRUE;
      State := 10;
      TargetWp := 1; (* Pick Lineup *)
      MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
    ELSIF NOT PauseHold AND NOT AtHome THEN
      IdleTmr := IdleTmr + SimDtSec;
      IF IdleTmr >= IdleParkSec THEN
        IdleTmr := 0.0;
        State := 80;
        TargetWp := 0; (* Return to Home / Charge Bay *)
        MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
      END_IF;
    END_IF;

  10: (* Driving to Pick Lineup WP 1 *)
    Busy := TRUE;
    IF MoveDone AND NOT PauseHold THEN
      IF NOT SourceReady THEN
        Fault := TRUE; FaultCode := 11; State := 99;
      ELSE
        State := 12;
        TargetWp := 2; (* Pick Insert *)
        MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
      END_IF;
    END_IF;

  12: (* Inserting forks WP 2 *)
    Busy := TRUE;
    IF MoveDone AND NOT PauseHold THEN
      AgvFork := TRUE;
      Tmr := 0.0;
      State := 14;
    END_IF;

  14: (* Grip settle dwell *)
    Busy := TRUE;
    AgvFork := TRUE;
    Tmr := Tmr + SimDtSec;
    IF Tmr >= 0.25 AND NOT PauseHold THEN
      State := 16;
      TargetWp := 3; (* Pick Lift *)
      MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
    END_IF;

  16: (* Lifting load WP 3 *)
    Busy := TRUE;
    AgvFork := TRUE;
    IF MoveDone AND NOT PauseHold THEN
      CarryingLoad := TRUE;
      State := 18;
      TargetWp := 4; (* Pick Reverse Back-Out *)
      MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
    END_IF;

  18: (* Reversing clear of source WP 4 *)
    Busy := TRUE;
    AgvFork := TRUE;
    IF MoveDone AND NOT PauseHold THEN
      (* Verify source physically cleared! Prevents empty-loop failure *)
      IF SourceReady THEN
        Fault := TRUE; FaultCode := 18; State := 99;
      ELSE
        State := 20;
        TargetWp := 5; (* Destination Lineup *)
        MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
      END_IF;
    END_IF;

  20: (* Carrying to Destination Lineup WP 5 *)
    Busy := TRUE;
    AgvFork := TRUE;
    IF MoveDone AND NOT PauseHold THEN
      IF DestFree THEN
        ClearOfDest := FALSE;
        State := 22;
        TargetWp := 6; (* Destination Insert *)
        MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
      END_IF;
    END_IF;

  22: (* Entering Destination WP 6 *)
    Busy := TRUE;
    AgvFork := TRUE;
    ClearOfDest := FALSE;
    IF MoveDone AND NOT PauseHold THEN
      State := 24;
      TargetWp := 7; (* Lower onto deck *)
      MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
    END_IF;

  24: (* Lowering load onto deck WP 7 *)
    Busy := TRUE;
    AgvFork := TRUE;
    ClearOfDest := FALSE;
    IF MoveDone AND NOT PauseHold THEN
      AgvFork := FALSE;
      CarryingLoad := FALSE;
      Tmr := 0.0;
      State := 26;
    END_IF;

  26: (* Release settle dwell *)
    Busy := TRUE;
    AgvFork := FALSE;
    ClearOfDest := FALSE;
    Tmr := Tmr + SimDtSec;
    IF Tmr >= 0.30 AND NOT PauseHold THEN
      State := 28;
      TargetWp := 8; (* Destination Reverse Back-Out *)
      MoveActive := TRUE; MoveDone := FALSE; SubStep := 0; Tmr := 0.0;
    END_IF;

  28: (* Reversing clear of destination WP 8 *)
    Busy := TRUE;
    AgvFork := FALSE;
    IF MoveDone AND NOT PauseHold THEN
      ClearOfDest := TRUE;
      (* Independent sensor verification: cargo MUST remain on destination after withdrawal! *)
      IF NOT DestPresent THEN
        Fault := TRUE; FaultCode := 28; State := 99;
      ELSE
        Trips := Trips + 1;
        Delivered := TRUE;
        IdleTmr := 0.0;
        State := 0;
        Busy := FALSE;
      END_IF;
    END_IF;

  80: (* Returning to Home / Charge Bay WP 0 *)
    Busy := FALSE;
    AgvFork := FALSE;
    ClearOfDest := TRUE;
    IF MoveDone THEN
      AtHome := TRUE;
      State := 0;
    END_IF;

  99: (* FAULT LATCHED *)
    Busy := FALSE;
    AgvExec := FALSE;
END_CASE;
END_FUNCTION_BLOCK
