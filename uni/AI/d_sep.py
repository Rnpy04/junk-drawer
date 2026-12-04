# =====================================================================
# BAYESIAN NETWORK: D-SEPARATION AND PATH ACTIVATION CHECKER
# Evaluates conditional independence based on observed evidence.
# =====================================================================
GREEN = '\033[92m'
RESET = '\033[0m'
class BayesNet:
    def __init__(self, directed_edges):
        self.children = {}
        self.parents = {}
        self.nodes = set()

        for u, v in directed_edges:
            self.nodes.add(u)
            self.nodes.add(v)
            if u not in self.children: self.children[u] = []
            if u not in self.parents: self.parents[u] = []
            if v not in self.children: self.children[v] = []
            if v not in self.parents: self.parents[v] = []

            self.children[u].append(v)
            self.parents[v].append(u)

    def has_observed_descendant(self, node, evidence):
        """Checks if a node or any of its downstream descendants is in the evidence set."""
        if node in evidence:
            return True
        visited = set()
        queue = [node]
        while queue:
            curr = queue.pop(0)
            if curr in evidence:
                return True
            visited.add(curr)
            for child in self.children.get(curr, []):
                if child not in visited:
                    queue.append(child)
        return False

    def find_all_undirected_paths(self, start, end, visited=None, path=None):
        """Finds all paths between start and end treating edges as undirected."""
        if visited is None:
            visited = set()
        if path is None:
            path = [start]

        visited.add(start)
        paths = []

        if start == end:
            return [path]

        neighbors = set(self.children.get(start, []) + self.parents.get(start, []))
        for neighbor in neighbors:
            if neighbor not in visited:
                paths.extend(self.find_all_undirected_paths(neighbor, end, visited.copy(), path + [neighbor]))

        return paths

    def check_d_separation(self, start_node, end_node, evidence):
        """Checks all paths to see if start_node and end_node are d-separated."""
        print("="*70)
        print(f" D-SEPARATION ANALYSIS")
        print(f" Query: Are '{start_node}' and '{end_node}' independent given {evidence}?")
        print("="*70)

        paths = self.find_all_undirected_paths(start_node, end_node)

        if not paths:
            print(f" No paths found between '{start_node}' and '{end_node}'.")
            print("\n >>> CONCLUSION: INDEPENDENT (D-SEPARATED) <<<")
            return True

        active_paths = []

        for path_idx, path in enumerate(paths, 1):
            path_str = " - ".join(path)
            print(f"\n [PATH {path_idx}] {path_str}")

            is_path_active = True

            # Evaluate every triple (A - B - C) along the path
            for i in range(len(path) - 2):
                u, v, w = path[i], path[i+1], path[i+2]

                # Identify the topology of the triple
                if v in self.children.get(u, []) and w in self.children.get(v, []):
                    topology = f"Causal Chain ({u} -> {v} -> {w})"
                    is_triple_active = v not in evidence
                    block_reason = f"Middle node '{v}' is observed."

                elif u in self.children.get(v, []) and v in self.children.get(w, []):
                    topology = f"Causal Chain ({u} <- {v} <- {w})"
                    is_triple_active = v not in evidence
                    block_reason = f"Middle node '{v}' is observed."

                elif u in self.children.get(v, []) and w in self.children.get(v, []):
                    topology = f"Common Cause ({u} <- {v} -> {w})"
                    is_triple_active = v not in evidence
                    block_reason = f"Common cause '{v}' is observed."

                elif v in self.children.get(u, []) and v in self.children.get(w, []):
                    topology = f"Common Effect / V-Structure ({u} -> {v} <- {w})"
                    is_triple_active = self.has_observed_descendant(v, evidence)
                    block_reason = f"V-structure '{v}' and all its descendants are UNOBSERVED."
                else:
                    continue

                if not is_triple_active:
                    is_path_active = False
                    print(f"    [X] BLOCKED at '{v}' | Topology: {topology}")
                    print(f"        Reason: {block_reason}")
                    break

            if is_path_active:
                print(f"{GREEN}    [!] PATH IS ACTIVE!{RESET}")
                active_paths.append(path)
            else:
                print(f"    [ ] PATH IS INACTIVE.")

        print("\n" + "="*70)
        if active_paths:
            print(f" FINAL VERDICT: NOT INDEPENDENT (NOT D-SEPARATED)")
            print(f" Found {len(active_paths)} active path(s) connecting the nodes:")
            for p in active_paths:
                print(f" -> {' - '.join(p)}")
            return False
        else:
            print(f" FINAL VERDICT: INDEPENDENT (D-SEPARATED)")
            print(f" All paths are blocked by the given evidence.")
            return True


# =====================================================================
# EXECUTION & SETUP
# =====================================================================
if __name__ == "__main__":

    # Example Graph (From Standard AI Textbook: Burglary / Alarm / Earthquake)
    # Define directed edges as a list of tuples: (Parent, Child)
    edges = [
        ('a','b'),
        ('d','a'),
        ('b','e'),
        ('d','e'),
        ('f','e'),
        ('f','c'),
        ('g','d'),
        ('h','g'),
        ('h','i'),
        ('f','i')
    ]

    # 1. Initialize the Bayesian Network
    bn = BayesNet(edges)

    # 2. Define Query Variables and Evidence
    node_A = 'e'
    node_B = 'f'

    # Case 1: Empty evidence (No variables observed)
    evidence_1 = ['b','d']
    bn.check_d_separation(node_A, node_B, evidence_1)
