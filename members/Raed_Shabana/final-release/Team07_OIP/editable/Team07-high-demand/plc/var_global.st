(* Team07 Scenario Configuration — Single parameter differentiates the three ready-to-run variants *)
(* 1 = Normal (6 min arrivals, no fault) *)
(* 2 = High Demand (4 min arrivals, no fault) *)
(* 3 = Machine Fault (6 min arrivals, M2 scheduled fault min 124..184) *)
VAR_GLOBAL CONSTANT
  CFG_SCENARIO_MODE : INT  := 2;
  CFG_SEC_PER_MIN   : REAL := 6.0;
  CFG_HORIZON_MIN   : REAL := 480.0;
END_VAR
