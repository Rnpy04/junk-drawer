# =====================================================================
# ULTIMATE BAYESIAN NETWORK EXAM TRACER
# Traces Prior, Rejection, Likelihood Weighting, and Gibbs Sampling
# exactly as expected in university exams.
# =====================================================================

C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_CYAN = '\033[96m'
C_MAGENTA = '\033[95m'
C_RESET = '\033[0m'

class BayesNode:
    def __init__(self, name, parents, cpt):
        self.name = name
        self.parents = parents
        self.cpt = cpt
        self.domain = list(next(iter(cpt.values())).keys())

    def get_prob(self, value, parent_values):
        return self.cpt[tuple(parent_values)][value]

class FullExamTracer:
    def __init__(self, nodes):
        self.nodes = {n.name: n for n in nodes}
        self.node_list = nodes

    # =====================================================================
    # 1. PRIOR SAMPLING TRACER
    # =====================================================================
    def trace_prior_sampling(self, query_var, samples):
        print("\n" + "="*80)
        print(f" ALGORITHM: 1. PRIOR SAMPLING TRACE")
        print(f" Query: P({query_var})  [No evidence in Prior Sampling]")
        print("="*80)

        counts = {}
        total = len(samples)

        for i, sample in enumerate(samples):
            q_val = sample[query_var]
            counts[q_val] = counts.get(q_val, 0) + 1
            sample_str = ", ".join([f"{k}:{v}" for k, v in sample.items()])
            print(f"  [Sample {i+1}] {sample_str} -> {query_var} is '{q_val}'")

        print("\n" + "-"*80)
        print(f" {C_MAGENTA}FINAL PRIOR SAMPLING RESULTS{C_RESET}")
        for val, count in counts.items():
            prob = count / total
            print(f"  P({query_var}={val}) = {count}/{total} = {C_GREEN}{prob:.4f}{C_RESET}")

    # =====================================================================
    # 2. REJECTION SAMPLING TRACER
    # =====================================================================
    def trace_rejection_sampling(self, query_var, evidence, samples):
        print("\n" + "="*80)
        print(f" ALGORITHM: 2. REJECTION SAMPLING TRACE")
        print(f" Query: P({query_var} | {evidence})")
        print("="*80)

        accepted_counts = {}
        total_accepted = 0

        for i, sample in enumerate(samples):
            sample_str = ", ".join([f"{k}:{v}" for k, v in sample.items()])
            print(f"\n{C_CYAN}[Sample {i+1}]{C_RESET} {sample_str}")

            rejected = False
            for e_var, e_val in evidence.items():
                if sample[e_var] != e_val:
                    rejected = True
                    print(f"  {C_RED}[X] REJECTED{C_RESET}: {e_var} is '{sample[e_var]}' (Needs '{e_val}')")
                    break

            if not rejected:
                q_val = sample[query_var]
                print(f"  {C_GREEN}[+] ACCEPTED{C_RESET}: Matches all evidence. {query_var}='{q_val}'")
                accepted_counts[q_val] = accepted_counts.get(q_val, 0) + 1
                total_accepted += 1

        print("\n" + "-"*80)
        print(f" {C_MAGENTA}FINAL REJECTION SAMPLING RESULTS{C_RESET}")
        if total_accepted == 0:
            print(f"  {C_RED}Result: Undefined (0 samples accepted){C_RESET}")
            return
        for val, count in accepted_counts.items():
            prob = count / total_accepted
            print(f"  P({query_var}={val} | Evidence) = {count}/{total_accepted} = {C_GREEN}{prob:.4f}{C_RESET}")

    # =====================================================================
    # 3. LIKELIHOOD WEIGHTING TRACER
    # =====================================================================
    def trace_likelihood_weighting(self, query_var, evidence, samples):
        print("\n" + "="*80)
        print(f" ALGORITHM: 3. LIKELIHOOD WEIGHTING TRACE")
        print(f" Query: P({query_var} | {evidence})")
        print("="*80)

        weights = {}
        total_weight = 0.0

        for i, sample in enumerate(samples):
            sample_str = ", ".join([f"{k}:{v}" for k, v in sample.items()])
            print(f"\n{C_CYAN}[Sample {i+1}]{C_RESET} {sample_str}")

            weight = 1.0
            calc_steps = []

            for e_var, e_val in evidence.items():
                node = self.nodes[e_var]
                parent_vals = [sample[p] for p in node.parents]
                prob = node.get_prob(e_val, parent_vals)
                weight *= prob

                p_str = ",".join(parent_vals) if parent_vals else "none"
                calc_steps.append(f"P({e_var}={e_val}|{p_str})={prob}")

            calc_str = " * ".join(calc_steps)
            print(f"  {C_MAGENTA}Weight Calculation:{C_RESET} W = {calc_str} = {C_YELLOW}{weight:.4f}{C_RESET}")

            q_val = sample[query_var]
            weights[q_val] = weights.get(q_val, 0.0) + weight
            total_weight += weight

        print("\n" + "-"*80)
        print(f" {C_MAGENTA}FINAL LIKELIHOOD WEIGHTING RESULTS{C_RESET}")
        if total_weight == 0:
            print(f"  {C_RED}Result: Undefined (Total weight is 0){C_RESET}")
            return
        for val, w in weights.items():
            prob = w / total_weight
            print(f"  P({query_var}={val} | Evidence) = {w:.4f} / {total_weight:.4f} = {C_GREEN}{prob:.4f}{C_RESET}")

    # =====================================================================
    # 4. GIBBS SAMPLING TRACER (Markov Blanket Evaluation)
    # =====================================================================
    def trace_gibbs_transition(self, target_var, current_state):
        """
        In exams, Gibbs sampling questions ask to calculate the new probability
        distribution of a single variable given the current state of all others.
        P(X | mb(X)) = alpha * P(X | Parents) * Product[ P(Child | Parents) ]
        """
        print("\n" + "="*80)
        print(f" ALGORITHM: 4. GIBBS SAMPLING TRACE (MARKOV BLANKET)")
        print(f" Task: Calculate sampling distribution for '{target_var}'")

        state_str = ", ".join([f"{k}:{v}" for k, v in current_state.items() if k != target_var])
        print(f" Current State of other variables: {state_str}")
        print("="*80)

        target_node = self.nodes[target_var]
        unnormalized_probs = {}

        for val in target_node.domain:
            print(f"\n{C_CYAN}[Evaluating {target_var} = {val}]{C_RESET}")
            temp_state = current_state.copy()
            temp_state[target_var] = val

            # 1. P(target | parents)
            parent_vals = [temp_state[p] for p in target_node.parents]
            p_self = target_node.get_prob(val, parent_vals)
            p_self_str = f"P({target_var}={val}|Parents) = {p_self}"
            print(f"  1. Node Probability: {p_self_str}")

            # 2. P(children | parents)
            children_prob = 1.0
            child_strs = []
            for child_name, child_node in self.nodes.items():
                if target_var in child_node.parents:
                    c_val = temp_state[child_name]
                    c_parent_vals = [temp_state[p] for p in child_node.parents]
                    p_c = child_node.get_prob(c_val, c_parent_vals)
                    children_prob *= p_c
                    child_strs.append(f"P({child_name}={c_val}|Parents)={p_c}")

            if child_strs:
                print(f"  2. Children Probabilities: {' * '.join(child_strs)} = {children_prob}")
            else:
                print(f"  2. Children Probabilities: None (Node has no children)")

            # 3. Combine
            raw_prob = p_self * children_prob
            unnormalized_probs[val] = raw_prob
            print(f"  {C_MAGENTA}Raw Prob (Alpha-term):{C_RESET} {p_self} * {children_prob} = {C_YELLOW}{raw_prob:.6f}{C_RESET}")

        # 4. Normalize
        print("\n" + "-"*80)
        print(f" {C_MAGENTA}FINAL GIBBS RESAMPLING DISTRIBUTION FOR '{target_var}'{C_RESET}")
        total = sum(unnormalized_probs.values())
        print(f" Normalization constant (Alpha) = {total:.6f}")

        for val, raw_p in unnormalized_probs.items():
            norm_p = raw_p / total
            print(f"  P({target_var}={val} | mb({target_var})) = {raw_p:.6f} / {total:.6f} = {C_GREEN}{norm_p:.4f}{C_RESET}")


# =====================================================================
# EXECUTION & EXAM EXAMPLES
# =====================================================================
if __name__ == "__main__":

    # Standard Exam Network: Cloudy -> (Sprinkler, Rain) -> WetGrass
    node_A = BayesNode("A", [], {(): {'+a': 0.75, '-a': 0.25}})
    node_B = BayesNode("B", ["A"], {('+a',): {'+b': 2/3, '-b': 1/3}, ('-a',): {'+b': 0.8, '-b': 0.2}})
    node_C = BayesNode("C", ["B"], {('+b',): {'+c': 0.5, '-c': 0.5}, ('-b',): {'+c': 0.75, '-c': 0.25}})
    node_D = BayesNode("D", ["C"], {('+c',): {'+d': 1/6, '-d': 5/6}, ('-c',): {'+d': 7/8, '-d': 1/8}})
    # node_D = BayesNode("W", ["S", "R"], {
    #     ('+s', '+r'): {'+w': 0.99, '-w': 0.01}, ('+s', '-r'): {'+w': 0.90, '-w': 0.10},
    #     ('-s', '+r'): {'+w': 0.90, '-w': 0.10}, ('-s', '-r'): {'+w': 0.00, '-w': 1.00}
    # })

    tracer = FullExamTracer([node_A, node_B, node_C, node_D])

    # ---------------------------------------------------------
    # TEST 1 & 2: Prior and Rejection Sampling
    # Query: P(Rain | Cloudy=False) using 4 provided samples
    # ---------------------------------------------------------
    exam_samples_1 = [
        {'A': '+a', 'B': '-b', 'C': '-c', 'D': '+d'},
        {'A': '-a', 'B': '+b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '+b', 'C': '-c', 'D': '+d'},
        {'A': '-a', 'B': '-b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '-b', 'C': '-c', 'D': '-d'},
        {'A': '+a', 'B': '-b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '-b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '-b', 'C': '+c', 'D': '-d'}

    ]
    tracer.trace_prior_sampling('C', exam_samples_1)
    tracer.trace_rejection_sampling('C',{'A':'-a','D':'-d'}, exam_samples_1)

    # ---------------------------------------------------------
    # TEST 3: Likelihood Weighting
    # Note: Valid LW samples must have Evidence fixed! (C=-c)
    # ---------------------------------------------------------
    exam_samples_lw = [
        {'A': '-a', 'B': '+b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '-b', 'C': '+c', 'D': '-d'},
        {'A': '-a', 'B': '+b', 'C': '-c', 'D': '-d'},
        {'A': '-a', 'B': '-b', 'C': '+c', 'D': '-d'},
    ]
    tracer.trace_likelihood_weighting("C", {"A": "-a",'D':'-d'}, exam_samples_lw)

    # ---------------------------------
    # ---------------------------------------------------------
    # TEST 4: Gibbs Sampling (Markov Blanket Step)
    # Exam Question: "Given current state (-c, +s, +r, +w),
    # calculate the probability distribution to resample 'Sprinkler' (S)"
    # ---------------------------------------------------------
    current_gibbs_state = {'A': '+a', 'B': '-b', 'C': '-c', 'D': '+d'}
    tracer.trace_gibbs_transition(target_var="A", current_state=current_gibbs_state)
    tracer.trace_gibbs_transition(target_var="C", current_state=current_gibbs_state)
    tracer.trace_gibbs_transition(target_var="D", current_state=current_gibbs_state)
