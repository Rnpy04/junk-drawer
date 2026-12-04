import itertools

# =====================================================================
# EXACT INFERENCE ENGINE FOR BAYESIAN NETWORKS
# Implements: Inference by Enumeration & Variable Elimination (VE)
# =====================================================================

C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_CYAN = '\033[96m'
C_MAGENTA = '\033[95m'
C_RESET = '\033[0m'

# =====================================================================
# 1. BAYES NODE AND FACTOR CLASSES
# =====================================================================

class BayesNode:
    def __init__(self, name, domain, parents, cpt):
        """
        name: Name of the variable
        domain: List of possible values (e.g., ['+b', '-b'])
        parents: List of parent variable names
        cpt: Dictionary mapping tuple of parent values to dictionary of node probabilities
             Example (No parents): {(): {'+b': 0.001, '-b': 0.999}}
        """
        self.name = name
        self.domain = domain
        self.parents = parents
        self.cpt = cpt

    def get_prob(self, val, parent_vals):
        """Returns P(Node=val | Parents=parent_vals)"""
        return self.cpt[tuple(parent_vals)][val]

    def to_factor(self):
        """Converts the CPT of this node into a generic Factor."""
        variables = self.parents + [self.name]
        table = {}
        for p_vals, out_probs in self.cpt.items():
            for val, prob in out_probs.items():
                row = tuple(p_vals) + (val,)
                table[row] = prob
        return Factor(variables, table, name=f"P({self.name}|{','.join(self.parents)})")


class Factor:
    def __init__(self, variables, table, name="Factor"):
        self.variables = variables  # List of variable names in order
        self.table = table          # Dict: tuple(values) -> float probability
        self.name = name

    def restrict(self, evidence):
        """Reduces the factor by fixing evidence variables and removing them from the domain."""
        new_vars = [v for v in self.variables if v not in evidence]
        new_table = {}

        for row, prob in self.table.items():
            match = True
            new_row = []
            for idx, v in enumerate(self.variables):
                if v in evidence:
                    if row[idx] != evidence[v]:
                        match = False
                        break
                else:
                    new_row.append(row[idx])

            if match:
                new_table[tuple(new_row)] = prob

        return Factor(new_vars, new_table, name=self.name)

    def join(self, other):
        """Multiplies this factor with another factor (Pointwise Product)."""
        new_vars = self.variables + [v for v in other.variables if v not in self.variables]
        new_table = {}

        for row1, prob1 in self.table.items():
            for row2, prob2 in other.table.items():
                match = True
                for v in self.variables:
                    if v in other.variables:
                        idx1 = self.variables.index(v)
                        idx2 = other.variables.index(v)
                        if row1[idx1] != row2[idx2]:
                            match = False
                            break
                if match:
                    new_row = list(row1)
                    for v in other.variables:
                        if v not in self.variables:
                            idx2 = other.variables.index(v)
                            new_row.append(row2[idx2])
                    new_table[tuple(new_row)] = prob1 * prob2

        new_name = f"Join({self.name}, {other.name})"
        return Factor(new_vars, new_table, name=new_name)

    def sum_out(self, var):
        """Marginalizes (sums out) a hidden variable from the factor."""
        if var not in self.variables:
            return self

        new_vars = [v for v in self.variables if v != var]
        var_idx = self.variables.index(var)
        new_table = {}

        for row, prob in self.table.items():
            new_row = tuple(row[i] for i in range(len(self.variables)) if i != var_idx)
            if new_row not in new_table:
                new_table[new_row] = 0.0
            new_table[new_row] += prob

        new_name = f"Sum_{var}({self.name})"
        return Factor(new_vars, new_table, name=new_name)

    def normalize(self):
        """Normalizes the factor so probabilities sum to 1."""
        total = sum(self.table.values())
        if total == 0:
            return self
        new_table = {row: (prob / total) for row, prob in self.table.items()}
        return Factor(self.variables, new_table, name=f"Norm({self.name})")

    def print_factor(self):
        print(f"    Factor Vars: {self.variables}")
        for row, prob in self.table.items():
            print(f"      {row} : {prob:.6f}")


# =====================================================================
# 2. INFERENCE ENGINE (ENUMERATION & VARIABLE ELIMINATION)
# =====================================================================

class ExactInference:
    def __init__(self, nodes):
        self.nodes = {n.name: n for n in nodes}
        self.topological_order = [n.name for n in nodes] # Assumes passed in correct order

    # -----------------------------------------------------------------
    # ALGORITHM 1: INFERENCE BY ENUMERATION
    # -----------------------------------------------------------------
    def inference_by_enumeration(self, query_var, evidence):
        print("\n" + "="*70)
        print(f" ALGORITHM: INFERENCE BY ENUMERATION")
        print(f" Query: P({query_var} | {evidence})")
        print("="*70)

        Q = {}
        for q_val in self.nodes[query_var].domain:
            e_extended = evidence.copy()
            e_extended[query_var] = q_val

            print(f"\n{C_MAGENTA}[*] Evaluating branch where {query_var} = {q_val}{C_RESET}")
            prob = self._enumerate_all(self.topological_order, e_extended, depth=0)
            Q[q_val] = prob

        # Normalize
        total = sum(Q.values())
        print(f"\n{C_CYAN}--- Final Normalization ---{C_RESET}")
        print(f"  Unnormalized probabilities: {Q}")
        print(f"  Sum (Alpha) = {total:.5f}")

        for k in Q:
            Q[k] = Q[k] / total
            print(f"  {C_GREEN}P({query_var}={k} | Evidence) = {Q[k]:.5f}{C_RESET}")

        return Q

    def _enumerate_all(self, vars_list, evidence, depth):
        indent = "  " * depth
        if not vars_list:
            print(f"{indent}{C_YELLOW}-> Reached leaf, returning 1.0{C_RESET}")
            return 1.0

        Y = vars_list[0]
        node = self.nodes[Y]

        if Y in evidence:
            y = evidence[Y]
            parent_vals = [evidence[p] for p in node.parents]
            prob = node.get_prob(y, parent_vals)
            print(f"{indent}- {Y} is observed as {y}. P({Y}={y}|Parents) = {prob:.4f}. Multiplying and continuing...")
            return prob * self._enumerate_all(vars_list[1:], evidence, depth+1)
        else:
            print(f"{indent}- {Y} is hidden. Summing over its domain {node.domain}...")
            total = 0.0
            for y in node.domain:
                e_new = evidence.copy()
                e_new[Y] = y
                parent_vals = [e_new[p] for p in node.parents]
                prob = node.get_prob(y, parent_vals)
                print(f"{indent}  > Branch {Y}={y} (Prob: {prob:.4f})")
                total += prob * self._enumerate_all(vars_list[1:], e_new, depth+1)
            print(f"{indent}  {C_CYAN}Sum for hidden var {Y} = {total:.6f}{C_RESET}")
            return total

    # -----------------------------------------------------------------
    # ALGORITHM 2: VARIABLE ELIMINATION
    # -----------------------------------------------------------------
    def variable_elimination(self, query_var, evidence, elimination_order=None):
        print("\n" + "="*70)
        print(f" ALGORITHM: VARIABLE ELIMINATION")
        print(f" Query: P({query_var} | {evidence})")
        print("="*70)

        if elimination_order is None:
            elimination_order = [v for v in self.topological_order if v != query_var and v not in evidence]

        print(f" Elimination Order: {elimination_order}\n")

        # 1. Initialize Factors
        print(f"{C_MAGENTA}[STEP 1] Initializing Factors and Restricting by Evidence{C_RESET}")
        factors = []
        for name, node in self.nodes.items():
            f = node.to_factor()
            f = f.restrict(evidence)
            factors.append(f)
            print(f"  Created Factor from P({node.name}|...) -> Remaining Vars: {f.variables}")

        # 2. Eliminate Hidden Variables
        for hidden_var in elimination_order:
            print(f"\n{C_YELLOW}--- Eliminating Variable: {hidden_var} ---{C_RESET}")

            # Find factors containing the hidden variable
            factors_to_join = [f for f in factors if hidden_var in f.variables]
            factors = [f for f in factors if hidden_var not in f.variables]

            if not factors_to_join:
                print(f"  No factors contain {hidden_var}. Skipping.")
                continue

            # Join them
            joined_factor = factors_to_join[0]
            print(f"  {C_CYAN}[JOIN]{C_RESET} Starting with: {joined_factor.name} {joined_factor.variables}")
            for f in factors_to_join[1:]:
                joined_factor = joined_factor.join(f)
                print(f"  {C_CYAN}[JOIN]{C_RESET} Multiplied by: {f.name} -> Resulting Vars: {joined_factor.variables}")

            # Sum out the hidden variable
            eliminated_factor = joined_factor.sum_out(hidden_var)
            print(f"  {C_RED}[SUM OUT]{C_RESET} Summing out {hidden_var} -> Resulting Vars: {eliminated_factor.variables}")

            factors.append(eliminated_factor)

        # 3. Join all remaining factors
        print(f"\n{C_MAGENTA}[STEP 3] Joining All Remaining Factors{C_RESET}")
        result_factor = factors[0]
        for f in factors[1:]:
            result_factor = result_factor.join(f)
            print(f"  {C_CYAN}[JOIN]{C_RESET} Resulting Vars: {result_factor.variables}")

        # 4. Normalize
        print(f"\n{C_GREEN}[STEP 4] Normalization{C_RESET}")
        result_factor = result_factor.normalize()
        result_factor.print_factor()

        return result_factor


# =====================================================================
# EXECUTION & SETUP: The Classic "Alarm" Network
# =====================================================================
if __name__ == "__main__":

    # Define Nodes (Topological Order)
    # 1. Burglary
    node_B = BayesNode("B", ["+b", "-b"], [], {
        (): {"+b": 0.001, "-b": 0.999}
    })

    # 2. Earthquake
    node_E = BayesNode("E", ["+e", "-e"], [], {
        (): {"+e": 0.002, "-e": 0.998}
    })

    # 3. Alarm (Parents: Burglary, Earthquake)
    node_A = BayesNode("A", ["+a", "-a"], ["B", "E"], {
        ("+b", "+e"): {"+a": 0.95,  "-a": 0.05},
        ("+b", "-e"): {"+a": 0.94,  "-a": 0.06},
        ("-b", "+e"): {"+a": 0.29,  "-a": 0.71},
        ("-b", "-e"): {"+a": 0.001, "-a": 0.999},
    })

    # 4. JohnCalls (Parent: Alarm)
    node_J = BayesNode("J", ["+j", "-j"], ["A"], {
        ("+a",): {"+j": 0.90, "-j": 0.10},
        ("-a",): {"+j": 0.05, "-j": 0.95},
    })

    # 5. MaryCalls (Parent: Alarm)
    node_M = BayesNode("M", ["+m", "-m"], ["A"], {
        ("+a",): {"+m": 0.70, "-m": 0.30},
        ("-a",): {"+m": 0.01, "-m": 0.99},
    })

    # Build Network
    nodes = [node_B, node_E, node_A, node_J, node_M]
    engine = ExactInference(nodes)

    # query_variable = "M"
    # evidence_variables = {'B':'+b','E':'+e'}

    query_variable = "A"
    evidence_variables = {'B':'+b','E':'+e','J':'+j','M':'+m'}

    # Run Algorithm 1: Enumeration
    engine.inference_by_enumeration(query_variable, evidence_variables)

    # Run Algorithm 2: Variable Elimination
    # Custom elimination order as typically asked in exams:
    # custom_order = ["J", "A"]
    engine.variable_elimination(query_variable, evidence_variables, elimination_order=None)
