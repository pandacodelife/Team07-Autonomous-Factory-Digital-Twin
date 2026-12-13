FUNCTION_BLOCK FB_RefModel
VAR_INPUT
  Running        : BOOL;
  ScenarioMode   : INT;  (* 1=Normal 6m, 2=HighDemand 4m, 3=MachineFault 6m + M2 down 124..184m *)
  SimTimeMin     : REAL;
  DtMin          : REAL;
END_VAR
VAR_OUTPUT
  RefOrders      : DINT := 0;
  RefFinished    : DINT := 0;
  RefUnfinished  : DINT := 0;
  RefM2DownMin   : REAL := 0.0;
  RefMeanWaitMin : REAL := 0.0;
  RefAvgWip      : REAL := 0.0;
  RefThroughputH : REAL := 0.0;
END_VAR
VAR
  NextArrMin     : REAL := 0.0;
  M1Busy         : BOOL := FALSE;
  M1RemMin       : REAL := 0.0;
  M1JobArr       : REAL := 0.0;
  M2Busy         : BOOL := FALSE;
  M2RemMin       : REAL := 0.0;
  M2JobArr       : REAL := 0.0;
  Q1Head         : INT := 0;
  Q1Tail         : INT := 0;
  Q1Count        : INT := 0;
  Q1Arr          : ARRAY[0..199] OF REAL;
  Q2Head         : INT := 0;
  Q2Tail         : INT := 0;
  Q2Count        : INT := 0;
  Q2Arr          : ARRAY[0..199] OF REAL;
  TotalWaitMin   : REAL := 0.0;
  WipAreaMin     : REAL := 0.0;
  ArrIntMin      : REAL := 6.0;
  M2IsDown       : BOOL := FALSE;
  ActiveWip      : DINT := 0;
END_VAR

IF NOT Running THEN
  RETURN;
END_IF;

IF ScenarioMode = 2 THEN
  ArrIntMin := 4.0;
ELSE
  ArrIntMin := 6.0;
END_IF;

(* Bounded horizon: 480 model minutes *)
IF SimTimeMin <= 480.0 THEN
  (* 1. Deterministic order arrival starting at t = 0 *)
  IF (SimTimeMin + 0.0001 >= NextArrMin) AND (SimTimeMin < 480.0 - 0.0001) THEN
    IF Q1Count < 199 THEN
      Q1Arr[Q1Tail] := NextArrMin;
      Q1Tail := (Q1Tail + 1) MOD 200;
      Q1Count := Q1Count + 1;
      RefOrders := RefOrders + 1;
    END_IF;
    NextArrMin := NextArrMin + ArrIntMin;
  END_IF;

  (* 2. M1 service (4.0 model min) *)
  IF M1Busy THEN
    M1RemMin := M1RemMin - DtMin;
    IF M1RemMin <= 0.0001 THEN
      M1Busy := FALSE;
      IF Q2Count < 199 THEN
        Q2Arr[Q2Tail] := M1JobArr;
        Q2Tail := (Q2Tail + 1) MOD 200;
        Q2Count := Q2Count + 1;
      END_IF;
    END_IF;
  END_IF;
  IF NOT M1Busy AND Q1Count > 0 THEN
    M1JobArr := Q1Arr[Q1Head];
    Q1Head := (Q1Head + 1) MOD 200;
    Q1Count := Q1Count - 1;
    M1Busy := TRUE;
    M1RemMin := 4.0;
  END_IF;

  (* 3. M2 service (6.0 model min) + scheduled fault 124..184 min in Scenario 3 *)
  M2IsDown := (ScenarioMode = 3) AND (SimTimeMin >= 124.0) AND (SimTimeMin < 184.0);
  IF M2IsDown THEN
    RefM2DownMin := RefM2DownMin + DtMin;
  ELSE
    IF M2Busy THEN
      M2RemMin := M2RemMin - DtMin;
      IF M2RemMin <= 0.0001 THEN
        M2Busy := FALSE;
        RefFinished := RefFinished + 1;
        (* Wait time = Flow time - (M1 4 min + M2 6 min) *)
        TotalWaitMin := TotalWaitMin + (SimTimeMin - M2JobArr - 10.0);
      END_IF;
    END_IF;
    IF NOT M2Busy AND Q2Count > 0 THEN
      M2JobArr := Q2Arr[Q2Head];
      Q2Head := (Q2Head + 1) MOD 200;
      Q2Count := Q2Count - 1;
      M2Busy := TRUE;
      M2RemMin := 6.0;
    END_IF;
  END_IF;

  RefUnfinished := RefOrders - RefFinished;
  ActiveWip := RefUnfinished;
  WipAreaMin := WipAreaMin + DINT_TO_REAL(ActiveWip) * DtMin;
  IF SimTimeMin > 0.01 THEN
    RefAvgWip := WipAreaMin / SimTimeMin;
    RefThroughputH := (DINT_TO_REAL(RefFinished) / SimTimeMin) * 60.0;
  END_IF;
  IF RefFinished > 0 THEN
    RefMeanWaitMin := TotalWaitMin / DINT_TO_REAL(RefFinished);
  END_IF;
END_IF;
END_FUNCTION_BLOCK
