---- MODULE Requests ----
VARIABLES mode, flags, phase, returned
Init == /\ mode \in {"head", "query", "sql"}
        /\ flags \in SUBSET {"where", "sum", "table", "columns"}
        /\ phase = "parsed" /\ returned = {}
Dispatch == /\ phase = "parsed"
            /\ phase' = IF (mode = "head" /\ flags \cap {"where", "sum"} # {})
                          \/ (mode = "sql" /\ flags # {})
                        THEN "rejected" ELSE "accepted"
            /\ UNCHANGED <<mode, flags, returned>>
Execute == /\ phase = "accepted" /\ phase' = "done"
           /\ returned' = IF mode = "query" /\ "where" \in flags THEN {2} ELSE {1,2}
           /\ UNCHANGED <<mode, flags>>
Next == Dispatch \/ Execute
        \/ (phase \in {"done", "rejected"} /\ UNCHANGED <<mode, flags, phase, returned>>)
HeadHonorsFilter == (mode = "head" /\ ("where" \in flags \/ "sum" \in flags)) => phase \in {"parsed", "rejected"}
SqlHonorsFilter == (mode = "sql" /\ flags # {}) => phase \in {"parsed", "rejected"}
StructuredQuery == (mode = "query" /\ "where" \in flags /\ phase = "done") => returned = {2}
ValidRequests == phase = "rejected" =>
    /\ returned = {}
    /\ CASE mode = "head" -> "where" \in flags \/ "sum" \in flags
         [] mode = "sql" -> flags # {}
         [] OTHER -> FALSE
====
