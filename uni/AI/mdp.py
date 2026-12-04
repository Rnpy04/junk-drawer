# =====================================================================
# MARKOV DECISION PROCESS (MDP) SOLVER
# Features: Value Iteration, Policy Extraction, Detailed Step-by-Step Tracing
# =====================================================================

C_GREEN = '\033[92m'
C_CYAN = '\033[96m'
C_YELLOW = '\033[93m'
C_RESET = '\033[0m'

class GridWorldMDP:
    def __init__(self, width=4, height=3, living_reward=-0.04, noise=0.2):
        self.width = width
        self.height = height
        self.living_reward = living_reward
        self.noise = noise

        # Define obstacles (walls) and terminal states
        self.walls = [(1, 1)]
        self.terminal_states = {
            (3, 2): 1.0,   # Positive Goal
            (3, 1): -1.0   # Negative Goal (Pit)
        }
        self.actions = ['N', 'S', 'E', 'W']

    def get_states(self):
        states = []
        for x in range(self.width):
            for y in range(self.height):
                if (x, y) not in self.walls:
                    states.append((x, y))
        return states

    def get_actions(self, state):
        if state in self.terminal_states:
            return []
        return self.actions

    def is_terminal(self, state):
        return state in self.terminal_states

    def get_transitions(self, state, action):
        if self.is_terminal(state):
            return []

        success_prob = 1.0 - self.noise
        fail_prob = self.noise / 2.0

        directions = {
            'N': (0, 1), 'S': (0, -1),
            'E': (1, 0), 'W': (-1, 0)
        }

        perpendiculars = {
            'N': ['E', 'W'], 'S': ['E', 'W'],
            'E': ['N', 'S'], 'W': ['N', 'S']
        }

        transitions = []

        def get_next_state(s, act):
            dx, dy = directions[act]
            next_x, next_y = s[0] + dx, s[1] + dy
            # Stay in the same state if moving into a wall or out of bounds
            if next_x < 0 or next_x >= self.width or next_y < 0 or next_y >= self.height or (next_x, next_y) in self.walls:
                return s
            return (next_x, next_y)

        # 1. Successful move
        transitions.append((get_next_state(state, action), success_prob))

        # 2. Noisy moves (slipping to the sides)
        for perp_action in perpendiculars[action]:
            transitions.append((get_next_state(state, perp_action), fail_prob))

        # Aggregate probabilities for identical resulting states
        transition_dict = {}
        for next_s, prob in transitions:
            transition_dict[next_s] = transition_dict.get(next_s, 0) + prob

        return list(transition_dict.items())

    def get_reward(self, state, action, next_state):
        if next_state in self.terminal_states:
            return self.terminal_states[next_state]
        return self.living_reward

# =====================================================================
# VALUE ITERATION ALGORITHM (With detailed tracing)
# =====================================================================

def value_iteration(mdp, discount=0.9, iterations=3, verbose=True):
    print(f"\n--- RUNNING VALUE ITERATION FOR {iterations} ITERATIONS ---")
    states = mdp.get_states()
    V = {s: 0.0 for s in states} # V_0(s) = 0

    for i in range(iterations):
        if verbose:
            print(f"\n{C_CYAN}================= ITERATION {i+1} ================={C_RESET}")

        new_V = {}
        for s in states:
            if mdp.is_terminal(s):
                new_V[s] = mdp.terminal_states[s]
                if verbose:
                    print(f"  [State {s}] -> Terminal state. V = {new_V[s]}")
                continue

            if verbose:
                print(f"\n  {C_YELLOW}[State {s}]{C_RESET} Calculating Q-values for all available actions:")

            action_values = []
            for a in mdp.get_actions(s):
                q_value = 0
                calc_details = []

                for next_s, prob in mdp.get_transitions(s, a):
                    reward = mdp.get_reward(s, a, next_s)
                    val = prob * (reward + discount * V[next_s])
                    q_value += val

                    # Format for explicit printing
                    calc_details.append(f"{prob:.2f}*({reward} + {discount}*{V[next_s]:.2f})")

                if verbose:
                    print(f"    Action {a:5} -> Q(s,a) = " + " + ".join(calc_details) + f" = {q_value:.4f}")

                action_values.append(q_value)

            # V_{k+1}(s) = max_a Q_k(s, a)
            new_V[s] = max(action_values)

            if verbose:
                print(f"    {C_GREEN}=> Max value selected: New V({s}) = {new_V[s]:.4f}{C_RESET}")

        V = new_V

    return V

# =====================================================================
# POLICY EXTRACTION
# =====================================================================

def extract_policy(mdp, V, discount=0.9):
    policy = {}
    for s in mdp.get_states():
        if mdp.is_terminal(s):
            policy[s] = 'EXIT'
            continue

        best_action = None
        max_q = float('-inf')

        for a in mdp.get_actions(s):
            q_value = 0
            for next_s, prob in mdp.get_transitions(s, a):
                reward = mdp.get_reward(s, a, next_s)
                q_value += prob * (reward + discount * V[next_s])

            if q_value > max_q:
                max_q = q_value
                best_action = a

        policy[s] = best_action
    return policy

# =====================================================================
# VISUALIZATION HELPERS
# =====================================================================

def print_values(mdp, V):
    print(f"\n{C_CYAN}[ STATE VALUES - V(s) ]{C_RESET}")
    for y in range(mdp.height - 1, -1, -1):
        row = ""
        for x in range(mdp.width):
            if (x, y) in mdp.walls:
                row += "|  WALL  "
            else:
                row += f"| {V[(x, y)]:6.2f} "
        print(row + "|")
        print("-" * (mdp.width * 9 + 1))

def print_policy(mdp, policy):
    print(f"\n{C_CYAN}[ OPTIMAL POLICY - Pi*(s) ]{C_RESET}")
    arrows = {'N': '^', 'S': 'v', 'E': '>', 'W': '<', 'EXIT': 'E'}
    for y in range(mdp.height - 1, -1, -1):
        row = ""
        for x in range(mdp.width):
            if (x, y) in mdp.walls:
                row += "| WALL "
            else:
                row += f"|  {arrows[policy[(x, y)]]}   "
        print(row + "|")
        print("-" * (mdp.width * 7 + 1))

# =====================================================================
# EXECUTION
# =====================================================================

if __name__ == "__main__":
    # Setup GridWorld (4x3)
    grid_mdp = GridWorldMDP(living_reward=-0.04, noise=0.2)
    gamma = 0.9

    # 1. Run Value Iteration (Running 2 iterations for exam-style tracing)
    optimal_values = value_iteration(grid_mdp, discount=gamma, iterations=2, verbose=True)

    # 2. Print Final Values Grid
    print_values(grid_mdp, optimal_values)

    # 3. Extract and Print Optimal Policy
    optimal_policy = extract_policy(grid_mdp, optimal_values, discount=gamma)
    print_policy(grid_mdp, optimal_policy)
