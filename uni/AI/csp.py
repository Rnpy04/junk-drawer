import copy
import random
import itertools

# =====================================================================
# ULTIMATE CSP SOLVER ENGINE
# Includes: K-Consistency (up to K=3), Step-by-Step AC-3, Forward Checking,
# MRV, LCV, Manual Ordering, Min-Conflicts, and Cutset Conditioning.
# =====================================================================

# Terminal Colors for Traceability
C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_CYAN = '\033[96m'
C_MAGENTA = '\033[95m'
C_RESET = '\033[0m'

class CSP:
    def __init__(self, variables, domains, neighbors, constraints):
        self.variables = variables
        self.domains = domains
        self.neighbors = neighbors
        self.constraints = constraints
        self.step_count = 0

# =====================================================================
# 1. CONSISTENCY CHECKERS (Up to K=3 / Path Consistency)
# =====================================================================

def check_k_consistency(csp, max_k=3):
    print("\n" + "="*60)
    print(f"--- K-CONSISTENCY ANALYSIS (Up to K={max_k}) ---")
    print("="*60)

    # --- 1-Consistency (Node Consistency) ---
    c1 = all(len(csp.domains[v]) > 0 for v in csp.variables)
    print(f"[*] 1-Consistency (Node Consistent): {C_GREEN}YES{C_RESET}" if c1 else f"[*] 1-Consistency: {C_RED}NO{C_RESET}")

    # --- 2-Consistency (Arc Consistency) ---
    c2 = True
    if max_k >= 2:
        for x in csp.variables:
            for y in csp.neighbors[x]:
                for val_x in csp.domains[x]:
                    if not any(csp.constraints(x, val_x, y, val_y) for val_y in csp.domains[y]):
                        c2 = False
        print(f"[*] 2-Consistency (Arc Consistent):  {C_GREEN}YES{C_RESET}" if c2 else f"[*] 2-Consistency:  {C_RED}NO{C_RESET}")

    # --- 3-Consistency (Path Consistency) ---
    c3 = True
    if max_k >= 3:
        for xi in csp.variables:
            for xj in csp.variables:
                if xi == xj: continue
                # For every consistent pair (xi=vi, xj=vj)
                for vi in csp.domains[xi]:
                    for vj in csp.domains[xj]:
                        if xi in csp.neighbors[xj] and not csp.constraints(xi, vi, xj, vj):
                            continue # Skip inherently inconsistent pairs

                        # It must be extendable to ANY third variable xk
                        for xk in csp.variables:
                            if xk == xi or xk == xj: continue

                            found_vk = False
                            for vk in csp.domains[xk]:
                                cond1 = csp.constraints(xi, vi, xk, vk) if xk in csp.neighbors[xi] else True
                                cond2 = csp.constraints(xj, vj, xk, vk) if xk in csp.neighbors[xj] else True
                                if cond1 and cond2:
                                    found_vk = True
                                    break

                            if not found_vk:
                                print(f"    {C_RED}[!] Path Inconsistency: {xi}={vi} & {xj}={vj} cannot be extended to {xk}{C_RESET}")
                                c3 = False

        print(f"[*] 3-Consistency (Path Consistent): {C_GREEN}YES{C_RESET}" if c3 else f"[*] 3-Consistency: {C_RED}NO{C_RESET}")

    # --- Strong K-Consistency ---
    print("-" * 60)
    if max_k == 3:
        is_strong_3 = c1 and c2 and c3
        print(f">> Strong 3-Consistency: {C_GREEN}YES (It is 1, 2, and 3 consistent){C_RESET}" if is_strong_3 else f">> Strong 3-Consistency: {C_RED}NO{C_RESET}")
    elif max_k == 2:
        is_strong_2 = c1 and c2
        print(f">> Strong 2-Consistency: {C_GREEN}YES (It is 1 and 2 consistent){C_RESET}" if is_strong_2 else f">> Strong 2-Consistency: {C_RED}NO{C_RESET}")

# =====================================================================
# 2. INFERENCE ALGORITHMS (FC & Step-by-Step AC-3)
# =====================================================================

def forward_checking(csp, var, value, assignment, domains_copy):
    for neighbor in csp.neighbors[var]:
        if neighbor not in assignment:
            for n_val in list(domains_copy[neighbor]):
                if not csp.constraints(var, value, neighbor, n_val):
                    domains_copy[neighbor].remove(n_val)
                    print(f"        {C_YELLOW}[FC] Removed '{n_val}' from D({neighbor}) due to {var}={value}{C_RESET}")
            if not domains_copy[neighbor]:
                print(f"        {C_RED}[FC] FATAL! D({neighbor}) became empty. Backtracking...{C_RESET}")
                return False
    return True

def revise(csp, xi, xj, domains_copy):
    revised = False
    removed_values = []
    for x in list(domains_copy[xi]):
        if not any(csp.constraints(xi, x, xj, y) for y in domains_copy[xj]):
            domains_copy[xi].remove(x)
            removed_values.append(x)
            revised = True
    if revised:
        print(f"        {C_YELLOW}[REVISE] Removed {removed_values} from D({xi}) | No support in D({xj})={domains_copy[xj]}{C_RESET}")
    return revised

def ac3(csp, domains_copy, queue=None):
    if queue is None:
        queue = [(xi, xj) for xi in csp.variables for xj in csp.neighbors[xi]]
        print(f"      [AC-3 INIT] Queue generated with {len(queue)} arcs.")

    ac3_step = 1
    while queue:
        (xi, xj) = queue.pop(0)
        print(f"      {C_CYAN}[AC-3 Step {ac3_step}]{C_RESET} Popped Arc: ({xi} -> {xj})")
        if revise(csp, xi, xj, domains_copy):
            if not domains_copy[xi]:
                print(f"        {C_RED}[FATAL] D({xi}) became empty! Arc Consistency failed.{C_RESET}")
                return False
            added_arcs = []
            for xk in csp.neighbors[xi]:
                if xk != xj:
                    queue.append((xk, xi))
                    added_arcs.append((xk, xi))
            if added_arcs:
                print(f"        {C_MAGENTA}[PROPAGATE] Added arcs {added_arcs} back to queue.{C_RESET}")
        ac3_step += 1
    return True

# =====================================================================
# 3. HEURISTICS (MRV & LCV)
# =====================================================================

def select_unassigned_variable(assignment, csp, domains_copy, use_mrv, manual_order):
    if manual_order:
        for var in manual_order:
            if var not in assignment:
                return var

    unassigned = [v for v in csp.variables if v not in assignment]
    if not use_mrv: return unassigned[0]

    # MRV + Degree Tie-breaker
    min_len = min(len(domains_copy[v]) for v in unassigned)
    mrv_vars = [v for v in unassigned if len(domains_copy[v]) == min_len]
    if len(mrv_vars) == 1: return mrv_vars[0]

    best_var = mrv_vars[0]
    max_degree = -1
    for v in mrv_vars:
        degree = sum(1 for neighbor in csp.neighbors[v] if neighbor not in assignment)
        if degree > max_degree:
            max_degree, best_var = degree, v
    return best_var

def order_domain_values(var, assignment, csp, domains_copy, use_lcv):
    if not use_lcv: return domains_copy[var]
    def count_conflicts(val):
        conflicts = 0
        for neighbor in csp.neighbors[var]:
            if neighbor not in assignment:
                conflicts += sum(1 for n_val in domains_copy[neighbor] if not csp.constraints(var, val, neighbor, n_val))
        return conflicts
    return sorted(domains_copy[var], key=count_conflicts)

# =====================================================================
# 4. BACKTRACKING SEARCH
# =====================================================================

def backtrack(assignment, csp, domains_copy, inference_type, use_mrv, use_lcv, manual_order):
    csp.step_count += 1
    step = csp.step_count

    print(f"\n{C_CYAN}================= STEP {step} ================={C_RESET}")
    print(f"Current Assignment: {assignment}")
    print(f"Current Domains State:")
    for v in csp.variables:
        if v in assignment:
            print(f"  {v}: {C_GREEN}[Assigned -> {assignment[v]}]{C_RESET}")
        else:
            print(f"  {v}: {domains_copy[v]}")

    if len(assignment) == len(csp.variables):
        print(f"\n{C_GREEN}>>> SUCCESS! Complete assignment found! <<<{C_RESET}")
        return assignment

    var = select_unassigned_variable(assignment, csp, domains_copy, use_mrv, manual_order)
    order_method = "Manual" if manual_order else ("MRV" if use_mrv else "Static")
    print(f"\n[*] Selected Variable: {var} (By: {order_method})")

    ordered_values = order_domain_values(var, assignment, csp, domains_copy, use_lcv)
    print(f"[*] Ordered Values to try: {ordered_values} (LCV: {use_lcv})")

    for value in ordered_values:
        print(f"\n  >> Trying assignment: {var} = {value}")
        is_consistent = all(csp.constraints(var, value, a_var, a_val) for a_var, a_val in assignment.items() if a_var in csp.neighbors[var])

        if is_consistent:
            assignment[var] = value
            local_domains = copy.deepcopy(domains_copy)
            local_domains[var] = [value]

            inferences_successful = True
            if inference_type == 'FC':
                print(f"      Running Forward Checking...")
                inferences_successful = forward_checking(csp, var, value, assignment, local_domains)
            elif inference_type == 'AC3':
                print(f"      Running Step-by-Step AC-3...")
                queue = [(neighbor, var) for neighbor in csp.neighbors[var] if neighbor not in assignment]
                inferences_successful = ac3(csp, local_domains, queue)

            if inferences_successful:
                result = backtrack(assignment, csp, local_domains, inference_type, use_mrv, use_lcv, manual_order)
                if result is not None: return result

            print(f"{C_RED}  << Backtracking: Removing {var} = {value}{C_RESET}")
            del assignment[var]
        else:
            print(f"    {C_RED}[X] Conflict: {var}={value} violates constraints.{C_RESET}")

    return None

def solve_backtracking(csp, inference_type='NONE', use_mrv=True, use_lcv=True, manual_order=None):
    print("\n" + "="*60)
    print(f" STARTING BACKTRACKING SEARCH | Inference: {inference_type}")
    if manual_order: print(f" Manual Variable Ordering: {' -> '.join(manual_order)}")
    print("="*60)

    csp.step_count = 0
    domains_copy = copy.deepcopy(csp.domains)

    if inference_type == 'AC3':
        print(f"[*] Running Initial Global AC-3 before search begins...")
        if not ac3(csp, domains_copy):
            print(f"{C_RED}Initial CSP is inconsistent! No solution possible.{C_RESET}")
            return None

    return backtrack({}, csp, domains_copy, inference_type, use_mrv, use_lcv, manual_order)

# =====================================================================
# 5. MIN-CONFLICTS (ITERATIVE LOCAL SEARCH)
# =====================================================================

def solve_min_conflicts(csp, max_steps=1000):
    print("\n" + "="*60)
    print(f" STARTING MIN-CONFLICTS (ITERATIVE LOCAL SEARCH)")
    print("="*60)

    current_assignment = {var: random.choice(csp.domains[var]) for var in csp.variables}

    def count_conflicts(var, val, assignment):
        return sum(1 for neighbor in csp.neighbors[var] if not csp.constraints(var, val, neighbor, assignment[neighbor]))

    for step in range(max_steps):
        conflicted_vars = [v for v in csp.variables if count_conflicts(v, current_assignment[v], current_assignment) > 0]
        print(f"[Step {step}] Assignment: {current_assignment} | Conflicts: {len(conflicted_vars)}")
        if not conflicted_vars:
            print(f"\n{C_GREEN}>>> SUCCESS! Solution found in {step} steps. <<<{C_RESET}")
            return current_assignment

        var = random.choice(conflicted_vars)
        best_val = min(csp.domains[var], key=lambda val: count_conflicts(var, val, current_assignment))
        current_assignment[var] = best_val

    print(f"\n{C_RED}[!] Failed to find a solution within {max_steps} steps.{C_RESET}")
    return None

# =====================================================================
# 6. CUTSET CONDITIONING
# =====================================================================

def solve_cutset_conditioning(csp, cutset_vars):
    print("\n" + "="*60)
    print(f" STARTING CUTSET CONDITIONING | Cutset: {cutset_vars}")
    print("="*60)

    cutset_domains = [csp.domains[v] for v in cutset_vars]
    all_combinations = list(itertools.product(*cutset_domains))

    for combo in all_combinations:
        assignment = dict(zip(cutset_vars, combo))
        print(f"\n{C_MAGENTA}>> Testing Cutset Assignment: {assignment}{C_RESET}")

        is_consistent = True
        for v1, val1 in assignment.items():
            for v2, val2 in assignment.items():
                if v1 != v2 and v1 in csp.neighbors[v2]:
                    if not csp.constraints(v1, val1, v2, val2):
                        is_consistent = False
                        break

        if not is_consistent:
            print(f"  {C_RED}[X] Cutset assignment is inconsistent. Skipping...{C_RESET}")
            continue

        print(f"  {C_GREEN}[+] Cutset is consistent. Solving the remaining tree...{C_RESET}")
        local_domains = copy.deepcopy(csp.domains)
        for var, val in assignment.items():
            local_domains[var] = [val]

        result = backtrack(assignment, csp, local_domains, inference_type='FC', use_mrv=True, use_lcv=False, manual_order=None)
        if result:
            print(f"\n{C_GREEN}>>> SUCCESS! Solved using Cutset Conditioning. <<<{C_RESET}")
            return result

    print(f"\n{C_RED}[!] No solution found across all cutset combinations.{C_RESET}")
    return None

# =====================================================================
# 7. EXECUTION & SETUP (Graph configuration goes here)
# =====================================================================

if __name__ == "__main__":

    # 1. Variables
    variables = ['X2','X1','X3','X5','X4','X6']

    # 2. Domains
    domains = {
        'X1': ['C'],
        'X2': ['A','C','D'],
        'X3': ['B','C'],
        'X4': ['A','C'],
        'X5': ['C','D'],
        'X6': ['B','C'],
    }

    # 3. Neighbors (Adjacency List)
    neighbors = {
        'X1': ['X2','X6'],
        'X2': ['X1','X6','X4','X3'],
        'X3': ['X2','X6','X4','X5'],
        'X4': ['X2','X3','X5'],
        'X5': ['X3','X4'],
        'X6': ['X2','X1','X3'],
    }

    # variables = ['A','B','C','D']

    # # 2. Domains
    # domains = {
    #     'A':['R'],
    #     'B':['R'],
    #     'C':['R'],
    #     'D':['R']
    # }

    # # 3. Neighbors (Adjacency List)
    # neighbors = {
    #     'A':['B','C'],
    #     'B':['A','C'],
    #     'C':['A','B'],
    #     'D':[]
    # }

    # 4. Constraints Function (Neighbors must differ)
    def map_coloring_constraint(var1, val1, var2, val2):
        if var1 in neighbors[var2]:
            return val1 != val2
        return True

    # 5. Initialize CSP
    csp = CSP(variables, domains, neighbors, map_coloring_constraint)

    # --- TASK 1: Check Consistency ---
    # Will check 1-Consistency, 2-Consistency, and Path Consistency (3-Consistency)
    check_k_consistency(csp, max_k=3)

    # --- TASK 2: Backtracking Search ---
    # Custom order as requested
    my_custom_order = ['X1','X6','X3','X4','X5','X2']

    solution = solve_backtracking(
        csp,
        inference_type='FC',          # Try changing this to 'AC3' to see the step-by-step queue
        use_mrv=False,                # Must be False to allow manual ordering
        use_lcv=False,
        # manual_order=my_custom_order
        manual_order=None

    )

    print("\n" + "="*60)
    if solution:
        print(f"{C_GREEN}FINAL SOLUTION:{C_RESET}")
        for var, val in solution.items():
            print(f"  {var} = {val}")
    else:
        print(f"{C_RED}NO SOLUTION EXISTS.{C_RESET}")
    print("="*60)


# اجرای الگوریتم Min-Conflicts با حداکثر 100 مرحله تلاش
solution_min = solve_min_conflicts(csp, max_steps=100)

if solution_min:
    print("Min-Conflicts Solution:", solution_min)


# مشخص کردن گره‌های مجموعه قطع (Cutset)
my_cutset = ['X2', 'X4']

solution_cutset = solve_cutset_conditioning(csp, cutset_vars=my_cutset)

if solution_cutset:
    print("Cutset Solution:", solution_cutset)




# print("\n\n" + "#"*40 + "\n 1. بررسی سازگاری گراف (K-Consistency) \n" + "#"*40)
# check_k_consistency(csp, max_k=3)

# print("\n\n" + "#"*40 + "\n 2. جستجوی عقب‌گرد با MRV و LCV روشن \n" + "#"*40)
#     # اینجا ترتیب دستی لغو شده تا الگوریتم خودش تصمیم بگیرد
# solve_backtracking(csp, inference_type='FC', use_mrv=True, use_lcv=True, manual_order=None)

# print("\n\n" + "#"*40 + "\n 3. جستجوی محلی (Min-Conflicts) \n" + "#"*40)
#     # این الگوریتم برای گراف‌های کوچک ممکنه تو همون گام 0 حل بشه
# solve_min_conflicts(csp, max_steps=50)

# print("\n\n" + "#"*40 + "\n 4. شرطی‌سازی مجموعه قطع (Cutset) \n" + "#"*40)
#     # فرض میکنیم با حذف X2 و X4 گراف تبدیل به درخت میشود
# solve_cutset_conditioning(csp, cutset_vars=['X2', 'X4'])
