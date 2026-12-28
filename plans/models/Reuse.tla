---- MODULE Reuse ----
\* One fixed path and format. Tuple fields are file ID, ctime, mtime, length.
VARIABLES disk, key, stored, cached, reply, stage, hit
Original == <<1,1,1,1>>
Unknown == {<<0,1,1,1>>, <<1,0,1,1>>}
Changes == {<<2,1,1,1>>, <<1,2,1,1>>, <<1,1,2,1>>, <<1,1,1,2>>}
Usable(k) == k[1] # 0 /\ k[2] # 0
Init == /\ disk = 1 /\ key \in {Original} \cup Unknown /\ stored = key
        /\ cached = 0 /\ reply = 0 /\ stage = "cold" /\ hit = FALSE
Read == /\ stage \in {"cold","ready"}
        /\ hit' = (cached # 0 /\ Usable(key) /\ key = stored)
        /\ stored' = key /\ cached' = IF hit' THEN cached ELSE disk
        /\ reply' = cached'
        /\ stage' = IF stage = "cold" THEN "primed" ELSE "done"
        /\ UNCHANGED <<disk,key>>
Between == /\ stage = "primed" /\ stage' = "ready"
           /\ ((key' = key /\ disk' = 1) \/ (key' \in Changes \cup Unknown /\ disk' = 2))
           /\ UNCHANGED <<cached,stored,reply,hit>>
Next == Read \/ Between
        \/ (stage = "done" /\ UNCHANGED <<disk,key,stored,cached,reply,stage,hit>>)
FreshRead == stage = "done" => reply = disk
FirstRead == stage = "primed" => reply = disk
StableHit == (stage = "done" /\ disk = 1 /\ Usable(key)) => hit
====
