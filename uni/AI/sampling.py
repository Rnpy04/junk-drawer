import random

# =====================================================================
# BAYESIAN NETWORK SAMPLING SIMULATOR
# Implements: Prior Sampling, Rejection Sampling, Likelihood Weighting, Gibbs Sampling
# =====================================================================

C_GREEN = '\033[92m'
C_RED = '\033[91m'
C_YELLOW = '\033[93m'
C_CYAN = '\033[96m'
C_MAGENTA = '\033[95m'
C_RESET = '\033[0m'

class BayesNode:
    def __init__(self, name, parents, cpt):
        """
        name: String name of the variable
        parents: List of parent variable names
        cpt: Dictionary mapping a tuple of parent values to a dict of {node_value: probability}
             e.g., {('+c',): {'+s': 0.1, '-s': 0.9}}
        """
        self.name = name
        self.parents = parents
        self.cpt = cpt
        # Extract the domain (possible values) from the first entry of the CPT
        self.domain = list(next(iter(cpt.values())).keys())

    def get_prob(self, value, parent_values):
        """Returns P(X=value | Parents=parent_values)"""
        return self.cpt[tuple(parent_values)][value]

    def sample(self, parent_values):
        """Samples a value for this node given the values of its parents."""
        prob_dict = self.cpt[tuple(parent_values)]
        values = list(prob_dict.keys())
        probabilities = list(prob_dict.values())
        return random.choices(values, weights=probabilities, k=1)[0]


class BayesNetSampler:
    def __init__(self, nodes):
        """
        nodes: List of BayesNode objects MUST BE IN TOPOLOGICAL ORDER.
        """
        self.nodes = nodes
        self.node_dict = {n.name: n for n in nodes}

    def print_distribution(self, query_var, dist, method_name):
        print(f"\n{C_MAGENTA}--- {method_name} Result ---{C_RESET}")
        print(f"Query: P({query_var} | Evidence)")
        if not dist:
            print(f"{C_RED}  [!] No valid samples generated (Distribution is empty).{C_RESET}")
            return
        for val, prob in dist.items():
            print(f"  P({query_var} = {val}) = {C_GREEN}{prob:.4f}{C_RESET}")
        print("-" * 40)

    # =====================================================================
    # 1. PRIOR SAMPLING
    # =====================================================================
    def generate_prior_sample(self):
        """Generates a single sample from the joint distribution without any evidence."""
        sample = {}
        for node in self.nodes:
            parent_vals = [sample[p] for p in node.parents]
            sample[node.name] = node.sample(parent_vals)
        return sample

    def prior_sampling(self, num_samples):
        print(f"\n{C_CYAN}[*] Running PRIOR SAMPLING ({num_samples} samples)...{C_RESET}")
        print("  Generating 3 random samples to demonstrate:")
        for i in range(min(3, num_samples)):
            print(f"    Sample {i+1}: {self.generate_prior_sample()}")
        print("    ...")

    # =====================================================================
    # 2. REJECTION SAMPLING
    # =====================================================================
    def rejection_sampling(self, query_var, evidence, num_samples):
        print(f"\n{C_CYAN}[*] Running REJECTION SAMPLING ({num_samples} samples)...{C_RESET}")
        counts = {val: 0 for val in self.node_dict[query_var].domain}
        accepted_count = 0

        for _ in range(num_samples):
            sample = self.generate_prior_sample()

            # Check if sample is consistent with evidence
            match = True
            for ev_var, ev_val in evidence.items():
                if sample[ev_var] != ev_val:
                    match = False
                    break

            if match:
                counts[sample[query_var]] += 1
                accepted_count += 1

        print(f"  {C_YELLOW}Samples Generated: {num_samples} | Samples Accepted: {accepted_count}{C_RESET}")

        if accepted_count == 0:
            return None

        # Normalize
        dist = {k: v / accepted_count for k, v in counts.items()}
        self.print_distribution(query_var, dist, "Rejection Sampling")
        return dist

    # =====================================================================
    # 3. LIKELIHOOD WEIGHTING
    # =====================================================================
    def likelihood_weighting(self, query_var, evidence, num_samples):
        print(f"\n{C_CYAN}[*] Running LIKELIHOOD WEIGHTING ({num_samples} samples)...{C_RESET}")
        weights = {val: 0.0 for val in self.node_dict[query_var].domain}

        for _ in range(num_samples):
            sample = {}
            weight = 1.0

            for node in self.nodes:
                parent_vals = [sample[p] for p in node.parents]

                if node.name in evidence:
                    # If it's an evidence variable, force the value and multiply weight
                    ev_val = evidence[node.name]
                    sample[node.name] = ev_val
                    weight *= node.get_prob(ev_val, parent_vals)
                else:
                    # If not evidence, just sample based on parents
                    sample[node.name] = node.sample(parent_vals)

            weights[sample[query_var]] += weight

        total_weight = sum(weights.values())
        print(f"  {C_YELLOW}Total accumulated weight: {total_weight:.4f}{C_RESET}")

        if total_weight == 0:
            return None

        # Normalize
        dist = {k: v / total_weight for k, v in weights.items()}
        self.print_distribution(query_var, dist, "Likelihood Weighting")
        return dist

    # =====================================================================
    # 4. GIBBS SAMPLING
    # =====================================================================
    def gibbs_sampling(self, query_var, evidence, num_samples):
        print(f"\n{C_CYAN}[*] Running GIBBS SAMPLING ({num_samples} iterations)...{C_RESET}")

        # 1. Initialize all variables randomly, but keep evidence fixed
        sample = {}
        for node in self.nodes:
            if node.name in evidence:
                sample[node.name] = evidence[node.name]
            else:
                sample[node.name] = random.choice(node.domain)

        counts = {val: 0 for val in self.node_dict[query_var].domain}
        non_evidence_vars = [n.name for n in self.nodes if n.name not in evidence]

        # 2. Iterate and resample one variable at a time
        for _ in range(num_samples):
            for var_name in non_evidence_vars:
                node = self.node_dict[var_name]

                # Calculate P(var | Markov Blanket)
                # P(x | others) is proportional to P(x | parents) * PROD P(child | parents_of_child)
                dist = {}
                for val in node.domain:
                    sample[var_name] = val # Temporarily set the value

                    # Probability from the node's own CPT
                    p = node.get_prob(val, [sample[p] for p in node.parents])

                    # Probabilities from the children's CPTs
                    for child_node in self.nodes:
                        if var_name in child_node.parents:
                            child_val = sample[child_node.name]
                            child_parents_vals = [sample[p] for p in child_node.parents]
                            p *= child_node.get_prob(child_val, child_parents_vals)

                    dist[val] = p

                # Normalize the distribution and sample the new value for this variable
                total = sum(dist.values())
                if total == 0:
                    # Fallback in case of 0 probability paths (should be rare with valid CPTs)
                    new_val = random.choice(node.domain)
                else:
                    vals = list(dist.keys())
                    probs = [dist[v] / total for v in vals]
                    new_val = random.choices(vals, weights=probs, k=1)[0]

                sample[var_name] = new_val

            # Record the state of the query variable after a full pass
            counts[sample[query_var]] += 1

        total_counts = sum(counts.values())
        # Normalize
        dist = {k: v / total_counts for k, v in counts.items()}
        self.print_distribution(query_var, dist, "Gibbs Sampling")
        return dist


# =====================================================================
# EXECUTION & SETUP: The Classic "Cloudy-Sprinkler-Rain-WetGrass" Network
# =====================================================================
if __name__ == "__main__":

    # 1. Define nodes and CPTs
    # Format for CPT: { (Parent1_Val, Parent2_Val, ...): {'NodeVal1': Prob1, 'NodeVal2': Prob2} }
    # Note: Empty tuple () is used for root nodes (no parents)

    node_C = BayesNode("Cloudy", [], {
        (): {'+c': 0.5, '-c': 0.5}
    })

    node_S = BayesNode("Sprinkler", ["Cloudy"], {
        ('+c',): {'+s': 0.1, '-s': 0.9},
        ('-c',): {'+s': 0.5, '-s': 0.5}
    })

    node_R = BayesNode("Rain", ["Cloudy"], {
        ('+c',): {'+r': 0.8, '-r': 0.2},
        ('-c',): {'+r': 0.2, '-r': 0.8}
    })

    node_W = BayesNode("WetGrass", ["Sprinkler", "Rain"], {
        ('+s', '+r'): {'+w': 0.99, '-w': 0.01},
        ('+s', '-r'): {'+w': 0.90, '-w': 0.10},
        ('-s', '+r'): {'+w': 0.90, '-w': 0.10},
        ('-s', '-r'): {'+w': 0.00, '-w': 1.00} # 0.00 here means impossible
    })

    # 2. Build the Network
    # CRITICAL: Nodes must be passed in TOPOLOGICAL ORDER (Parents before Children)
    bayes_net = BayesNetSampler([node_C, node_S, node_R, node_W])

    # -----------------------------------------------------------------
    # TESTS
    # -----------------------------------------------------------------
    SAMPLES_COUNT = 10000

    # Let's query the probability of it being Cloudy given the Grass is Wet
    # Mathematical Query: P(Cloudy | WetGrass = +w)

    query = "Cloudy"
    evidence = {"WetGrass": "+w"}

    print("="*60)
    print(f" QUERY: P({query} | {evidence})")
    print(f" NUMBER OF SAMPLES: {SAMPLES_COUNT}")
    print("="*60)

    # Run Prior Sampling (Just to show raw samples)
    bayes_net.prior_sampling(num_samples=3)

    # Run Rejection Sampling
    # Notice how many samples are rejected because WetGrass != +w
    bayes_net.rejection_sampling(query, evidence, SAMPLES_COUNT)

    # Run Likelihood Weighting
    # No samples are rejected, but weights are updated based on P(WetGrass=+w | Parents)
    bayes_net.likelihood_weighting(query, evidence, SAMPLES_COUNT)

    # Run Gibbs Sampling
    # Randomly walks through states based on Markov Blanket
    bayes_net.gibbs_sampling(query, evidence, SAMPLES_COUNT)
