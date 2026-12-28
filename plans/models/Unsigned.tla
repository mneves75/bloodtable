---- MODULE Unsigned ----
EXTENDS Naturals
\* Four bits per limb. 8 first exceeds the signed range, 15 is the maximum.
Null == 16
VARIABLES cells, step, high, low, matched
Init == /\ cells \in [1..3 -> {0,2,7,8,15,Null}]
        /\ step = 1 /\ low = 0 /\ high = 0 /\ matched = {}
Scan == /\ step <= 3 /\ step' = step + 1 /\ UNCHANGED cells
        /\ IF cells[step] = Null
           THEN UNCHANGED <<low, high, matched>>
           ELSE LET added == low + cells[step] IN
                /\ low' = added % 16
                /\ high' = IF added >= 16 THEN high + 1 ELSE high
                /\ matched' = IF cells[step] > 2 THEN matched \cup {step} ELSE matched
Next == Scan \/ (step = 4 /\ UNCHANGED <<cells, step, high, low, matched>>)
GreaterThanTwo == step = 4 => matched = {i \in 1..3 : cells[i] \in {7,8,15}}
Value(i) == IF cells[i] = Null THEN 0 ELSE cells[i]
ExactTotal == step = 4 => high * 16 + low = Value(1) + Value(2) + Value(3)
====
