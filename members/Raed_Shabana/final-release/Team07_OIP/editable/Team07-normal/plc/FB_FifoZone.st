FUNCTION_BLOCK FB_FifoZone
VAR_INPUT
  Enable          : BOOL;
  PauseHold       : BOOL;
  ResetFault      : BOOL;
  ZoneSensor      : BOOL;
  UpstreamReq     : BOOL;
  UpstreamJobId   : DINT;
  DownstreamReady : BOOL;
  DownstreamAck   : BOOL;
  SimDtSec        : REAL;
  TransferTimeout : REAL := 12.0;
END_VAR
VAR_OUTPUT
  RunMotor        : BOOL := FALSE;
  AcceptReady     : BOOL := TRUE;
  ArrivedAck      : BOOL := FALSE;
  RequestDown     : BOOL := FALSE;
  Occupied        : BOOL := FALSE;
  JobId           : DINT := 0;
  State           : INT := 0; (* 0=EMPTY, 1=RECEIVING, 2=OCCUPIED, 3=RELEASING, 99=FAULT *)
  Fault           : BOOL := FALSE;
END_VAR
VAR
  Tmr             : REAL := 0.0;
END_VAR

ArrivedAck := FALSE;

IF ResetFault THEN
  Fault := FALSE;
  IF State = 99 THEN
    IF ZoneSensor THEN
      State := 2;
    ELSE
      State := 0;
      JobId := 0;
    END_IF;
    Tmr := 0.0;
  END_IF;
END_IF;

IF NOT Enable OR Fault THEN
  RunMotor := FALSE;
  AcceptReady := FALSE;
  RequestDown := FALSE;
  Occupied := (State = 2) OR (State = 3);
  RETURN;
END_IF;

IF PauseHold THEN
  RunMotor := FALSE;
  AcceptReady := FALSE;
  RequestDown := FALSE;
  Occupied := (State = 2) OR (State = 3);
  RETURN;
END_IF;

CASE State OF
  0: (* EMPTY *)
    RunMotor := FALSE;
    Occupied := FALSE;
    RequestDown := FALSE;
    IF ZoneSensor THEN
      (* Unexpected physical cargo already present -> latch occupied *)
      State := 2;
      AcceptReady := FALSE;
      Tmr := 0.0;
    ELSIF UpstreamReq THEN
      JobId := UpstreamJobId;
      AcceptReady := TRUE;
      RunMotor := TRUE;
      State := 1;
      Tmr := 0.0;
    ELSE
      AcceptReady := TRUE;
    END_IF;

  1: (* RESERVED / RECEIVING from upstream *)
    AcceptReady := TRUE;
    RunMotor := TRUE;
    Occupied := FALSE;
    RequestDown := FALSE;
    Tmr := Tmr + SimDtSec;
    IF ZoneSensor THEN
      RunMotor := FALSE;
      AcceptReady := FALSE;
      ArrivedAck := TRUE;
      Occupied := TRUE;
      State := 2;
      Tmr := 0.0;
    ELSIF Tmr >= TransferTimeout THEN
      RunMotor := FALSE;
      AcceptReady := FALSE;
      Fault := TRUE;
      State := 99;
    END_IF;

  2: (* OCCUPIED & HOLDING *)
    RunMotor := FALSE;
    AcceptReady := FALSE;
    Occupied := TRUE;
    RequestDown := TRUE;
    IF NOT ZoneSensor THEN
      (* Cargo cleared unexpectedly without release -> fault *)
      Fault := TRUE;
      State := 99;
    ELSIF DownstreamReady THEN
      RunMotor := TRUE;
      State := 3;
      Tmr := 0.0;
    END_IF;

  3: (* RELEASING to downstream *)
    RunMotor := TRUE;
    AcceptReady := FALSE;
    Occupied := TRUE;
    RequestDown := TRUE;
    Tmr := Tmr + SimDtSec;
    IF DownstreamAck THEN
      RunMotor := FALSE;
      RequestDown := FALSE;
      Occupied := FALSE;
      JobId := 0;
      State := 0;
      Tmr := 0.0;
    ELSIF Tmr >= TransferTimeout THEN
      RunMotor := FALSE;
      Fault := TRUE;
      State := 99;
    END_IF;

  99: (* FAULT *)
    RunMotor := FALSE;
    AcceptReady := FALSE;
    RequestDown := FALSE;
END_CASE;
END_FUNCTION_BLOCK
