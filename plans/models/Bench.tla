---- MODULE Bench ----
EXTENDS Naturals
\* Two idle ticks represent the stop threshold. No wall clock assumptions.
VARIABLES rows, target, draws, populated, idle, phase
Init == /\ rows \in {0,1} /\ target \in {1,2} /\ draws = 0 /\ populated = 0
        /\ idle = 0 /\ phase = "start"
Start == /\ phase = "start" /\ phase' = IF rows = 0 THEN "error" ELSE "open"
         /\ UNCHANGED <<rows, target, draws, populated, idle>>
Tick == /\ phase = "open" /\ idle' = idle + 1
        /\ phase' = CASE draws >= target -> "success"
                      [] draws < target /\ idle' >= 2 -> "error"
                      [] OTHER -> "open"
        /\ UNCHANGED <<rows, target, draws, populated>>
Draw == /\ phase = "open" /\ draws < target
        /\ \E visible \in BOOLEAN :
             /\ populated' = IF visible /\ rows > 0 THEN populated + 1 ELSE populated
             /\ IF visible /\ rows > 0
                THEN draws' = draws + 1 /\ idle' = 0
                ELSE UNCHANGED <<draws, idle>>
        /\ UNCHANGED <<rows, target, phase>>
Next == Start \/ Tick \/ Draw
        \/ (phase \in {"success","error"} /\ UNCHANGED <<rows,target,draws,populated,idle,phase>>)
SuccessHasData == phase = "success" => populated >= target
SuccessHasDraw == phase = "success" => draws >= target
EmptyRejected == rows = 0 => phase \in {"start","error"}
====
