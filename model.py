"""TDS GA8 Q4 - The Formaliser's Gauntlet
Instance token: FG-8AFC1385BD
Solver: OR-Tools CP-SAT (cp_model)
Jobs: J1 J2 J3 J4 J5 J6 J7 J8 J9 J10 J11 J12 J13 J14 J15 J16 J17 J18
Lines: M1 M2 M3 M4 M5 M6  (tier = line number, lower = higher priority)

Reconciled brief rules encoded:
- A: capacity <= 4 jobs per line
- B: clearances (eligibility) per job
- C: separations J10/J13, J16/J17, J14/J15, J17/J5, J10/J15
- D: tier precedence (strictly lower tier number):
     J2 < J10, J14 < J10, J14 < J18, J14 < J4
- E: distractor, NOT encoded
- E2: M1 runs EXACTLY 3 jobs
- F/G: J16 barred from M6 is WAIVED; J16 cleared for M5 and M6
       (stale data block lists only M5 for J16 - brief governs)
Objective: minimise total running cost, target <= 28.
"""
import json
from ortools.sat.python import cp_model

JOBS = [f"J{i}" for i in range(1, 19)]
LINES = [f"M{i}" for i in range(1, 7)]

COST = {
    "J1":  {"M1":9,  "M2":2,  "M3":7,  "M4":8,  "M5":11, "M6":1},
    "J2":  {"M1":1,  "M2":7,  "M3":9,  "M4":12, "M5":9,  "M6":10},
    "J3":  {"M1":8,  "M2":7,  "M3":7,  "M4":12, "M5":9,  "M6":1},
    "J4":  {"M1":11, "M2":1,  "M3":9,  "M4":8,  "M5":13, "M6":10},
    "J5":  {"M1":9,  "M2":7,  "M3":9,  "M4":2,  "M5":11, "M6":9},
    "J6":  {"M1":9,  "M2":10, "M3":1,  "M4":8,  "M5":12, "M6":11},
    "J7":  {"M1":9,  "M2":11, "M3":2,  "M4":13, "M5":9,  "M6":10},
    "J8":  {"M1":12, "M2":9,  "M3":1,  "M4":12, "M5":10, "M6":13},
    "J9":  {"M1":13, "M2":12, "M3":11, "M4":9,  "M5":1,  "M6":8},
    "J10": {"M1":10, "M2":1,  "M3":10, "M4":8,  "M5":13, "M6":8},
    "J11": {"M1":11, "M2":12, "M3":13, "M4":2,  "M5":13, "M6":7},
    "J12": {"M1":2,  "M2":12, "M3":9,  "M4":10, "M5":9,  "M6":7},
    "J13": {"M1":12, "M2":7,  "M3":8,  "M4":7,  "M5":9,  "M6":1},
    "J14": {"M1":3,  "M2":11, "M3":12, "M4":10, "M5":8,  "M6":8},
    "J15": {"M1":11, "M2":9,  "M3":11, "M4":7,  "M5":2,  "M6":9},
    "J16": {"M1":13, "M2":12, "M3":13, "M4":8,  "M5":9,  "M6":1},
    "J17": {"M1":9,  "M2":10, "M3":10, "M4":10, "M5":3,  "M6":9},
    "J18": {"M1":8,  "M2":7,  "M3":8,  "M4":7,  "M5":9,  "M6":1},
}

# Section B clearances; J16 includes M6 per Section G waiver
ELIGIBLE = {
    "J1": ["M2", "M6"], "J2": ["M1", "M3"],
    "J3": ["M3", "M4", "M5", "M6"], "J4": ["M1", "M2"],
    "J5": ["M2", "M4", "M5", "M6"], "J6": ["M3", "M6"],
    "J7": ["M1", "M3", "M6"], "J8": ["M2", "M3", "M5", "M6"],
    "J9": ["M5", "M6"], "J10": ["M2", "M4"],
    "J11": ["M2", "M4", "M5", "M6"], "J12": ["M1", "M2", "M4"],
    "J13": ["M1", "M3", "M4", "M6"], "J14": ["M1", "M4", "M6"],
    "J15": ["M1", "M4", "M5"], "J16": ["M5", "M6"],
    "J17": ["M1", "M2", "M5", "M6"], "J18": ["M1", "M5", "M6"],
}

SEPARATIONS = [("J10", "J13"), ("J16", "J17"), ("J14", "J15"),
               ("J17", "J5"), ("J10", "J15")]
# (higher priority job, lower priority job): tier[a] < tier[b]
PRECEDENCE = [("J2", "J10"), ("J14", "J10"), ("J14", "J18"), ("J14", "J4")]


def solve():
    model = cp_model.CpModel()
    x = {(j, m): model.NewBoolVar(f"x_{j}_{m}")
         for j in JOBS for m in ELIGIBLE[j]}
    tier = {j: model.NewIntVar(1, 6, f"tier_{j}") for j in JOBS}

    for j in JOBS:  # exactly one line
        model.Add(sum(x[j, m] for m in ELIGIBLE[j]) == 1)
        model.Add(tier[j] == sum(int(m[1:]) * x[j, m] for m in ELIGIBLE[j]))
    for m in LINES:  # Section A capacity
        model.Add(sum(x[j, m] for j in JOBS if m in ELIGIBLE[j]) <= 4)
    # Section E2 exact count
    model.Add(sum(x[j, "M1"] for j in JOBS if "M1" in ELIGIBLE[j]) == 3)
    for a, b in SEPARATIONS:  # Section C
        for m in set(ELIGIBLE[a]) & set(ELIGIBLE[b]):
            model.Add(x[a, m] + x[b, m] <= 1)
    for a, b in PRECEDENCE:  # Section D
        model.Add(tier[a] < tier[b])

    model.Minimize(sum(COST[j][m] * x[j, m] for (j, m) in x))
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE), status
    assignment = {j: m for j in JOBS for m in ELIGIBLE[j]
                  if solver.Value(x[j, m])}
    objective = sum(COST[j][assignment[j]] for j in JOBS)
    return assignment, objective, solver.StatusName(status)


if __name__ == "__main__":
    assignment, objective, status = solve()
    print(status, "objective =", objective)
    print(json.dumps({"assignment": assignment, "objective": objective},
                     indent=2))
