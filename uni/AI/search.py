import heapq
# --- کدهای رنگی برای ترمینال ---
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
CYAN = '\033[96m'
MAGENTA = '\033[95m'
RESET = '\033[0m' # برای برگرداندن رنگ به حالت عادی
# =====================================================================
# 1. HEURISTIC ANALYSIS: Consistency and Admissibility
# =====================================================================

def check_consistency(graph, h_dict):
    """
    Checks if the heuristic is consistent (monotonic).
    Formula: h(n) <= c(n, n') + h(n')
    """
    print("\n" + "="*60)
    print("--- HEURISTIC CONSISTENCY CHECK ---")
    print("="*60)

    is_consistent = True
    for node in graph:
        for neighbor, edge_cost in graph[node].items():
            h_n = h_dict.get(node, 0)
            h_neighbor = h_dict.get(neighbor, 0)

            condition_met = h_n <= (edge_cost + h_neighbor)

            print(f"Edge ({node} -> {neighbor}): cost = {edge_cost}")
            print(f"  Condition: h({node}) <= cost({node}, {neighbor}) + h({neighbor})")
            print(f"  Evaluation: {h_n} <= {edge_cost} + {h_neighbor} => {h_n} <= {edge_cost + h_neighbor}")

            if condition_met:
                print("  [OK] Consistent.")
            else:
                print(f"{RED}  [X] INCONSISTENT! Condition violated.{RESET}")
                is_consistent = False

    print("-" * 60)
    if is_consistent:
        print("RESULT: The heuristic is entirely CONSISTENT.")
    else:
        print("RESULT: The heuristic is INCONSISTENT.")

def get_true_optimal_cost(graph, start, goal):
    """ Helper function using UCS to find true optimal cost h*(n) """
    pq = [(0, start)]
    visited = set()
    while pq:
        cost, curr = heapq.heappop(pq)
        if curr == goal:
            return cost
        if curr in visited:
            continue
        visited.add(curr)
        for neighbor, edge_cost in graph.get(curr, {}).items():
            heapq.heappush(pq, (cost + edge_cost, neighbor))
    return float('inf')

def check_admissibility(graph, goal, h_dict):
    """
    Checks if the heuristic is admissible.
    Formula: h(n) <= h*(n)
    """
    print("\n" + "="*60)
    print("--- HEURISTIC ADMISSIBILITY CHECK ---")
    print("="*60)

    is_admissible = True
    for node in graph:
        true_cost = get_true_optimal_cost(graph, node, goal)
        if true_cost == float('inf'):
            print(f"Node '{node}': No valid path to goal. Skipping.")
            continue

        h_n = h_dict.get(node, 0)
        condition_met = h_n <= true_cost

        print(f"Node '{node}':")
        print(f"  Condition: h({node}) <= h*({node})")
        print(f"  Evaluation: {h_n} <= {true_cost}")

        if condition_met:
            print("  [OK] Admissible.")
        else:
            print(f"{RED}  [X] INADMISSIBLE! Overestimates the true cost.{RESET}")
            is_admissible = False

    print("-" * 60)
    if is_admissible:
        print("RESULT: The heuristic is entirely ADMISSIBLE.")
    else:
        print("RESULT: The heuristic is INADMISSIBLE.")


# =====================================================================
# 2. CORE SEARCH ENGINE (Handles BFS, DFS, UCS, Greedy, A*, DLS)
# =====================================================================

def general_search(graph, start, goal, h_dict, algo_name, search_type='GRAPH', depth_limit=None):
    """
    algo_name: 'BFS', 'DFS', 'UCS', 'GREEDY', 'A*', 'DLS'
    search_type: 'TREE', 'GRAPH'
    """
    print("\n" + "="*70)
    limit_str = f" (Depth Limit: {depth_limit})" if depth_limit is not None else ""
    print(f" EXECUTION: {algo_name} | Mode: {search_type} SEARCH {limit_str}")
    print("="*70)

    # Node Structure: {'node': name, 'path': [...], 'g': cost, 'h': heuristic, 'f': evaluation, 'depth': d}
    fringe = [{
        'node': start,
        'path': [start],
        'g': 0,
        'h': h_dict.get(start, 0),
        'f': h_dict.get(start, 0),
        'depth': 0
    }]

    closed_set = set() # Only used if search_type is 'GRAPH'
    expanded_history = [] # برای نگهداری ترتیب گره‌های بسط داده شده
    nodes_expanded = 0
    max_fringe_size = 1
    step = 1

    while fringe:
        # Update metrics
        if len(fringe) > max_fringe_size:
            max_fringe_size = len(fringe)

        print(f"\n--- STEP {step} ---")

        # Pop the front node
        current = fringe.pop(0)
        curr_node = current['node']

        print(f"{CYAN}>> Popped Node: '{curr_node}'{RESET}")
        print(f"{GREEN}   Current Path: {' -> '.join(current['path'])}{RESET}")
        print(f"   Costs: g={current['g']}, h={current['h']}, f={current['f']}, depth={current['depth']}")

        # نمایش تاریخچه بسط داده شده‌ها تا الان
        history_str = ' -> '.join(expanded_history) if expanded_history else "-(first step)"
        print(f"{MAGENTA}   [History] Expanded so far: {history_str}{RESET}")

        # Goal Test
        if curr_node == goal:
            expanded_history.append(curr_node)
            print("\n" + GREEN + "*"*50)
            print(">>> GOAL REACHED! <<<")
            print(f"Final Path: {' -> '.join(current['path'])}")
            print(f"Path Cost (g): {current['g']}")
            print(f"Total Nodes Expanded: {nodes_expanded}")
            print(f"Final Expansion Order: {' -> '.join(expanded_history)}")
            print("*"*50 + RESET + "\n")
            return current

        # Graph Search Validation (Explored Set)
        if search_type == 'GRAPH':
            if curr_node in closed_set:
                print(f"{RED}   [!] Node '{curr_node}' is already in Closed Set. Skipping expansion.{RESET}")
                step += 1
                continue
            closed_set.add(curr_node)
            expanded_history.append(curr_node)
            print(f"{GREEN}   [+] Added '{curr_node}' to Closed Set.{RESET}")
        else:
            # Tree Search Loop Prevention
            if curr_node in current['path'][:-1]:
                print(f"{RED}   [!] Loop detected! Node '{curr_node}' is already in current path. Skipping.{RESET}")
                step += 1
                continue
            expanded_history.append(curr_node)

        # Depth Limit Validation (For IDS/DLS)
        if depth_limit is not None and current['depth'] >= depth_limit:
            print(f"{YELLOW}   [!] Depth limit ({depth_limit}) reached. Cannot expand '{curr_node}'.{RESET}")
            step += 1
            continue

        # Expansion
        print(f"   [*] Expanding Node '{curr_node}':")
        nodes_expanded += 1
        children = []

        # Sorting neighbors alphabetically
        neighbors = sorted(graph.get(curr_node, {}).items())

        if not neighbors:
            print("       (No children available)")

        for neighbor, edge_cost in neighbors:
            # === بهبود درخواستی شما ===
            # جلوگیری از تولید فرزندی که قبلا بسط داده شده (برای گرافی)
            if search_type == 'GRAPH' and neighbor in closed_set:
                print(f"       -> {RED}Skipped: '{neighbor}' (Already in Closed Set){RESET}")
                continue

            # جلوگیری از ایجاد حلقه در مسیر فعلی (برای هر دو نوع جستجو) مثل A->B->A
            if neighbor in current['path']:
                print(f"       -> {RED}Skipped: '{neighbor}' (Would create loop in current path){RESET}")
                continue

            new_g = current['g'] + edge_cost
            new_h = h_dict.get(neighbor, 0)

            # f(n) calculation depends on the algorithm
            if algo_name == 'GREEDY':
                new_f = new_h
                formula_str = f"f = h({neighbor}) = {new_h}"
            elif algo_name == 'A*':
                new_f = new_g + new_h
                formula_str = f"f = g({new_g}) + h({new_h}) = {new_f}"
            else:
                new_f = new_g
                formula_str = f"f = g = {new_g}"

            child_node = {
                'node': neighbor,
                'path': current['path'] + [neighbor],
                'g': new_g,
                'h': new_h,
                'f': new_f,
                'depth': current['depth'] + 1
            }
            children.append(child_node)
            print(f"       -> Generated: '{neighbor}' | {formula_str} | edge_cost={edge_cost}")

        # Insert children into fringe based on algorithm strategy
        if algo_name in ['DFS', 'DLS']:
            fringe = children + fringe
            print("   [*] Strategy: DFS (LIFO) -> Children added to FRONT of fringe.")
        else:
            fringe = fringe + children
            print("   [*] Strategy: Added children to fringe.")

            # Apply sorting for priority-based algorithms
            if algo_name == 'UCS':
                fringe.sort(key=lambda x: x['g'])
                print("   [*] Strategy: UCS -> Sorted fringe by 'g' (Path Cost).")
            elif algo_name == 'GREEDY':
                fringe.sort(key=lambda x: x['h'])
                print("   [*] Strategy: GREEDY -> Sorted fringe by 'h' (Heuristic).")
            elif algo_name == 'A*':
                fringe.sort(key=lambda x: (x['f'], x['g']))
                print("   [*] Strategy: A* -> Sorted fringe by 'f' (Total Cost).")

        # Print Current Fringe State
        print(f"\n {YELLOW}  [ CURRENT FRINGE STATUS ]{RESET}")
        if not fringe:
            print(f"     (Fringe is empty)")

        for idx, item in enumerate(fringe):
            # === بهبود درخواستی شما ===
            # اگر حالت گرافی است و گره نهایی این مسیر قبلاً وارد Closed Set شده، آن را سوخته (#) در نظر بگیر
            is_redundant = False
            mark = ""
            row_color = YELLOW

            if search_type == 'GRAPH' and item['node'] in closed_set:
                is_redundant = True
                mark = " [# REDUNDANT]"
                row_color = RED # مسیرهای سوخته را قرمز چاپ می‌کند

            print(f"{row_color}     {idx+1}. Node: {item['node']:<2} | f={item['f']:<3} | g={item['g']:<3} | h={item['h']:<3} | Path: {'->'.join(item['path'])}{mark}{RESET}")

        step += 1

    print(f"\n{RED}[!] FAILURE: Fringe is empty. No path to goal found.{RESET}\n")
    return None

# =====================================================================
# 3. ITERATIVE DEEPENING SEARCH (IDS)
# =====================================================================

def iterative_deepening_search(graph, start, goal, h_dict, search_type='TREE', max_depth=10):
    print("\n" + "="*70)
    print(f" EXECUTION: ITERATIVE DEEPENING SEARCH (IDS) | Mode: {search_type}")
    print("="*70)

    for limit in range(max_depth + 1):
        print(f"\n>>>>> INITIATING DLS WITH DEPTH LIMIT = {limit} <<<<<")
        result = general_search(graph, start, goal, h_dict, algo_name='DLS', search_type=search_type, depth_limit=limit)

        if result:
            print(f"\n[SUCCESS] IDS found the goal at Depth Limit {limit}.")
            return result

    print(f"\n[FAILURE] IDS reached max allowed depth ({max_depth}) without finding the goal.")
    return None

# =====================================================================
# 4. MAIN EXECUTION / GRAPH DEFINITION
# =====================================================================

if __name__ == "__main__":

    # ---------------------------------------------------------
    # DEFINE YOUR GRAPH HERE (Adjacency list with edge costs)
    # Format: 'Node': {'Neighbor1': Cost, 'Neighbor2': Cost}
    # ---------------------------------------------------------
    graph = {
        'A': {'C': 4, 'B': 1},
        'B': {'A': 1, 'C': 1,'D':5},
        'C': {'A': 4,'B':1,'D':3},
        'D': {'C': 3,'B':5,'E':8,'G':9,'F':3},
        'E': {'D':8,'G':2},
        'F':{'D':3,'G':5},
        'G': {'E':2,'D':9,'F':5}
    }

    # ---------------------------------------------------------
    # DEFINE HEURISTICS HERE h(n)
    # ---------------------------------------------------------
    h = {
        'A': 9.5,
        'B': 9,
        'C': 8,
        'D': 7,
        'E': 1.5,
        'F':4,
        'G': 0
    }

    h1 = {
        'A': 10,
        'B': 12,
        'C': 10,
        'D': 8,
        'E': 1,
        'F':4.5,
        'G': 0
    }

    START_NODE = 'A'
    GOAL_NODE = 'G'

    # --- 1. RUN HEURISTIC CHECKS ---
    check_consistency(graph, h)
    check_admissibility(graph, GOAL_NODE, h)

    # --- 2. RUN UNINFORMED SEARCHES ---
    # Change 'GRAPH' to 'TREE' if you want Tree Search behavior
    # general_search(graph, START_NODE, GOAL_NODE, h, algo_name='BFS', search_type='GRAPH')
    # general_search(graph, START_NODE, GOAL_NODE, h, algo_name='DFS', search_type='GRAPH')
    # general_search(graph, START_NODE, GOAL_NODE, h, algo_name='UCS', search_type='GRAPH')

    # # IDS is generally run as TREE search to save memory, but you can change it to 'GRAPH'
    # iterative_deepening_search(graph, START_NODE, GOAL_NODE, h, search_type='TREE', max_depth=4)

    # # --- 3. RUN INFORMED SEARCHES ---
    # general_search(graph, START_NODE, GOAL_NODE, h, algo_name='GREEDY', search_type='GRAPH')
    # general_search(graph, START_NODE, GOAL_NODE, h, algo_name='A*', search_type='GRAPH')
