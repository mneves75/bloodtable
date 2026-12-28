---- MODULE Grid ----
EXTENDS Naturals
VARIABLES n, capacity, count, first, selected, filter, event
Min(a,b) == IF a < b THEN a ELSE b
Sub(a,b) == IF a < b THEN 0 ELSE a - b
Loaded == Min(capacity, Sub(count, first))
Init == /\ n \in {0,1,127,128,129,1000,1001} /\ capacity \in {1,128}
        /\ count = n /\ first = 0 /\ selected = 0 /\ filter = "all" /\ event = "grid"
EndKey == /\ event # "end" /\ event' = "end" /\ selected' = Sub(count,1)
          /\ first' = IF selected' >= first + Loaded
                       THEN Min(Sub(selected', capacity \div 4), Sub(count, capacity)) ELSE first
          /\ UNCHANGED <<n, capacity, count, filter>>
Apply == /\ event' = "filtered" /\ filter' \in {"last","none"}
         /\ count' = IF filter' = "last" /\ n >= 1001 THEN 1 ELSE 0
         /\ first' = 0 /\ selected' = 0 /\ UNCHANGED <<n, capacity>>
InvalidEdit == /\ event' = "error" /\ UNCHANGED <<n, capacity, count, first, selected, filter>>
Clear == /\ event' = "grid" /\ filter' = "all" /\ count' = n
         /\ first' = 0 /\ selected' = 0 /\ UNCHANGED <<n, capacity>>
Next == EndKey \/ Apply \/ InvalidEdit \/ Clear
EndReachesLast == (event = "end" /\ filter = "all" /\ n > 0) => selected = n - 1
FilterReachesLast == (filter = "last" /\ n = 1001) => count = 1 /\ Loaded = 1
SelectionSafe == IF count = 0 THEN selected = 0 /\ first = 0 /\ Loaded = 0
                 ELSE first <= selected /\ selected < first + Loaded /\ first + Loaded <= count
CommittedCount == CASE filter = "all" -> count = n
                    [] filter = "none" -> count = 0
                    [] OTHER -> count = (IF n = 1001 THEN 1 ELSE 0)
====
