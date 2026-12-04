import math

# =====================================================================
# SUPER-DETAILED ALPHA-BETA PRUNING TRACER
# Tracks Alpha & Beta at every step, explains updates, and explains cuts!
# =====================================================================

C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_CYAN = '\033[96m'
C_MAGENTA = '\033[95m'
C_RESET = '\033[0m'

class AlphaBetaTracer:
    def __init__(self, tree, leaves, node_roles):
        self.tree = tree
        self.leaves = leaves
        self.node_roles = node_roles
        self.computed_values = {}

    def is_terminal(self, node, depth):
        return node not in self.tree or not self.tree[node] or depth == 0

    def get_evaluation(self, node):
        return self.leaves.get(node, 0)

    def format_inf(self, val):
        if val == math.inf: return "+INF"
        if val == -math.inf: return "-INF"
        return str(val)

    # =====================================================================
    # ALPHA-BETA ALGORITHM WITH EXPLICIT TRACING
    # =====================================================================
    def alpha_beta(self, node, depth, alpha, beta):
        if self.is_terminal(node, depth):
            val = self.get_evaluation(node)
            self.computed_values[node] = val
            print(f"      {C_MAGENTA}[LEAF]{C_RESET} Node '{node}' -> Evaluated as {val}")
            return val, node

        role = self.node_roles[node]
        print(f"\n{C_CYAN}[{role} Turn]{C_RESET} ENTERING Node '{node}' | Current [\u03b1 (Alpha)={self.format_inf(alpha)}, \u03b2 (Beta)={self.format_inf(beta)}]")

        next_depth = depth - 1
        best_action = None

        if role == 'MAX':
            value = -math.inf
            for child in self.tree[node]:
                print(f"  -> '{node}' exploring child '{child}'...")
                child_val, _ = self.alpha_beta(child, next_depth, alpha, beta)

                # Update Best Value
                if child_val > value:
                    value = child_val
                    best_action = child

                # ---------------------------------------------------------
                # PRUNING CHECK (BETA-CUT)
                # ---------------------------------------------------------
                if value >= beta:
                    print(f"      {C_YELLOW}✂️  [BETA-CUT at '{node}'] PRUNING ACTIVATED!{C_RESET}")
                    print(f"         Reason: MAX found a value ({value}) that is >= current Beta ({self.format_inf(beta)}).")
                    print(f"         Explanation: The MIN ancestor will NEVER let the game reach here. Pruning remaining children!")
                    break

                # ---------------------------------------------------------
                # ALPHA UPDATE CHECK
                # ---------------------------------------------------------
                if value > alpha:
                    old_alpha = alpha
                    alpha = value
                    print(f"      {C_GREEN}[\u03b1 UPDATE at '{node}'] Alpha changed from {self.format_inf(old_alpha)} to {self.format_inf(alpha)}{C_RESET}")
                    print(f"         Reason: MAX node wants the highest value. It found {value} which is strictly better than {self.format_inf(old_alpha)}.")
                else:
                    print(f"      [NO UPDATE at '{node}'] Evaluated value ({value}) is NOT strictly > current Alpha ({self.format_inf(alpha)}).")

            self.computed_values[node] = value
            print(f"{C_GREEN}[MAX Returning]{C_RESET} Node '{node}' is done. Returning {value} upwards.")
            return value, best_action

        elif role == 'MIN':
            value = math.inf
            for child in self.tree[node]:
                print(f"  -> '{node}' exploring child '{child}'...")
                child_val, _ = self.alpha_beta(child, next_depth, alpha, beta)

                # Update Best Value
                if child_val < value:
                    value = child_val
                    best_action = child

                # ---------------------------------------------------------
                # PRUNING CHECK (ALPHA-CUT)
                # ---------------------------------------------------------
                if value <= alpha:
                    print(f"      {C_YELLOW}✂️  [ALPHA-CUT at '{node}'] PRUNING ACTIVATED!{C_RESET}")
                    print(f"         Reason: MIN found a value ({value}) that is <= current Alpha ({self.format_inf(alpha)}).")
                    print(f"         Explanation: The MAX ancestor already has a guaranteed better/equal option. Pruning remaining children!")
                    break

                # ---------------------------------------------------------
                # BETA UPDATE CHECK
                # ---------------------------------------------------------
                if value < beta:
                    old_beta = beta
                    beta = value
                    print(f"      {C_RED}[\u03b2 UPDATE at '{node}'] Beta changed from {self.format_inf(old_beta)} to {self.format_inf(beta)}{C_RESET}")
                    print(f"         Reason: MIN node wants the lowest value. It found {value} which is strictly better than {self.format_inf(old_beta)}.")
                else:
                    print(f"      [NO UPDATE at '{node}'] Evaluated value ({value}) is NOT strictly < current Beta ({self.format_inf(beta)}).")

            self.computed_values[node] = value
            print(f"{C_RED}[MIN Returning]{C_RESET} Node '{node}' is done. Returning {value} upwards.")
            return value, best_action

# =====================================================================
# EXECUTION WITH A CLASSIC PRUNING EXAMPLE
# =====================================================================

if __name__ == "__main__":

    # Tree Structure
    tree = {
        'A': ['B', 'C'],
        'B': ['D', 'E'],
        'C': ['F', 'G'],
        'D':['x1','x2'],
        'E':['x3'],
        'F':['x4'],
        'G':['x5','x6']
    }

    # Values for leaf nodes (or heuristic values if Depth Limit is reached)
    leaves = {
        'x1': 4,
        'x2': 5,
        'x3': 3,
        'x4': 6,
        'x5': 14,
        'x6': 20
    }

    # 2. تعیین صریح نقش تک‌تک گره‌ها (خواسته اصلی شما)
    # در اینجا می‌گوییم B یک MIN است، اما C یک CHANCE است.
    # همچنین F که فرزند C است دوباره یک MIN است!
    node_roles = {
        'A': 'MIN',
        'B': 'MAX',
        'C': 'MAX',
        'D': 'MIN',
        'E': 'MIN',
        'F': 'MIN',
        'G': 'MIN',
    }

    solver = AlphaBetaTracer(tree, leaves, node_roles)

    print("\n" + "="*80)
    print(" STARTING HIGH-DETAIL ALPHA-BETA TRACE")
    print("="*80)

    best_val, best_move = solver.alpha_beta('A', depth=3, alpha=-math.inf, beta=math.inf)

    print("\n" + "="*80)
    print(f"{C_GREEN}FINAL GAME RESULT: Root node 'A' chooses Move -> '{best_move}' with Final Value = {best_val}{C_RESET}")
    print("="*80)
