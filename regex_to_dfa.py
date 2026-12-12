"""Regex -> NFA (Thompson) -> DFA (subset construction) -> Minimized DFA.

Supported: letters/digits, |, *, parentheses.
Run in Jupyter or Colab (needed to display the graphs).
"""

import graphviz
from IPython.display import display


# ---------- 1. NFA ----------

class State:
    def __init__(self, name):
        self.name = name
        self.transitions = {}          # {char: [states]}
        self.epsilon_transitions = []


class NFA:
    def __init__(self, start_state, end_state):
        self.start_state = start_state
        self.end_state = end_state

    def visualize(self, title="NFA"):
        dot = graphviz.Digraph(title, format="svg", graph_attr={"rankdir": "LR"})
        visited = set()

        def add_nodes(state):
            if state in visited:
                return
            visited.add(state)

            shape = "doublecircle" if state is self.end_state else "circle"
            dot.node(str(id(state)), label=state.name, shape=shape)

            for char, states in state.transitions.items():
                for s in states:
                    dot.edge(str(id(state)), str(id(s)), label=char)
                    add_nodes(s)

            for s in state.epsilon_transitions:
                dot.edge(str(id(state)), str(id(s)), label="ε")
                add_nodes(s)

        add_nodes(self.start_state)
        return dot


# ---------- 2. Regex -> Postfix ----------

def validate_regex(regex):
    if not all(c.isalnum() or c in "|*()" for c in regex):
        raise ValueError("Unsupported symbol (only | * ( ) are allowed)")

    depth = 0
    for c in regex:
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth < 0:
                break
    if depth != 0:
        raise ValueError("Unbalanced parentheses")

    if regex.startswith(("|", "*")) or regex.endswith("|"):
        raise ValueError("Operator is missing an operand")
    if any(bad in regex for bad in ("()", "(|", "|)", "||", "(*", "|*")):
        raise ValueError("Operator is missing an operand")


def add_concat_operator(regex):
    """Insert the explicit concatenation operator '.'"""
    result = ""
    for i, c1 in enumerate(regex):
        result += c1
        if i + 1 < len(regex):
            c2 = regex[i + 1]
            if (c1.isalnum() or c1 in "*)") and (c2.isalnum() or c2 == "("):
                result += "."
    return result


def regex_to_postfix(regex):
    """Shunting Yard algorithm."""
    precedence = {"*": 3, ".": 2, "|": 1}
    output = ""
    stack = []

    for char in add_concat_operator(regex):
        if char.isalnum():
            output += char
        elif char == "(":
            stack.append(char)
        elif char == ")":
            while stack[-1] != "(":
                output += stack.pop()
            stack.pop()
        else:
            while stack and precedence.get(stack[-1], 0) >= precedence[char]:
                output += stack.pop()
            stack.append(char)

    while stack:
        output += stack.pop()

    return output


# ---------- 3. Thompson construction ----------

class ThompsonBuilder:
    def __init__(self):
        self.state_count = 0

    def new_state(self):
        state = State(f"q{self.state_count}")
        self.state_count += 1
        return state

    def build(self, postfix):
        stack = []

        for char in postfix:
            if char.isalnum():                       # symbol
                start, end = self.new_state(), self.new_state()
                start.transitions[char] = [end]
                stack.append(NFA(start, end))

            elif char == ".":                        # concatenation
                n2, n1 = stack.pop(), stack.pop()
                n1.end_state.epsilon_transitions.append(n2.start_state)
                stack.append(NFA(n1.start_state, n2.end_state))

            elif char == "|":                        # union
                n2, n1 = stack.pop(), stack.pop()
                start, end = self.new_state(), self.new_state()
                start.epsilon_transitions = [n1.start_state, n2.start_state]
                n1.end_state.epsilon_transitions.append(end)
                n2.end_state.epsilon_transitions.append(end)
                stack.append(NFA(start, end))

            elif char == "*":                        # Kleene star
                n = stack.pop()
                start, end = self.new_state(), self.new_state()
                start.epsilon_transitions = [n.start_state, end]
                n.end_state.epsilon_transitions.extend([n.start_state, end])
                stack.append(NFA(start, end))

        return stack.pop()


# ---------- 4. DFA ----------

class DFAState:
    def __init__(self, name, is_accepting=False):
        self.name = name
        self.is_accepting = is_accepting
        self.transitions = {}          # {char: DFAState}


class DFA:
    def __init__(self, start_state):
        self.start_state = start_state
        self.all_states = [start_state]

    def visualize(self, title="DFA"):
        dot = graphviz.Digraph(title, format="svg", graph_attr={"rankdir": "LR"})

        for state in self.all_states:
            shape = "doublecircle" if state.is_accepting else "circle"
            dot.node(state.name, shape=shape)

        dot.node("start", label="", shape="none")
        dot.edge("start", self.start_state.name)

        for state in self.all_states:
            for char, next_state in state.transitions.items():
                dot.edge(state.name, next_state.name, label=char)

        return dot

    def simulate(self, input_string):
        current = self.start_state
        for char in input_string:
            if char not in current.transitions:
                return False
            current = current.transitions[char]
        return current.is_accepting


# ---------- 5. NFA -> DFA ----------

def epsilon_closure(states):
    closure = set(states)
    stack = list(states)
    while stack:
        s = stack.pop()
        for t in s.epsilon_transitions:
            if t not in closure:
                closure.add(t)
                stack.append(t)
    return frozenset(closure)


def move(states, symbol):
    result = set()
    for s in states:
        result.update(s.transitions.get(symbol, []))
    return frozenset(result)


def collect_alphabet(nfa):
    alphabet = set()
    visited = set()
    stack = [nfa.start_state]

    while stack:
        s = stack.pop()
        if s in visited:
            continue
        visited.add(s)

        for char, states in s.transitions.items():
            alphabet.add(char)
            stack.extend(states)
        stack.extend(s.epsilon_transitions)

    return sorted(alphabet)


def nfa_to_dfa(nfa, alphabet):
    start_set = epsilon_closure([nfa.start_state])
    dfa = DFA(DFAState("D0", nfa.end_state in start_set))

    state_map = {start_set: dfa.start_state}
    queue = [start_set]

    while queue:
        current_set = queue.pop(0)

        for symbol in alphabet:
            moved = move(current_set, symbol)
            if not moved:
                continue

            next_set = epsilon_closure(moved)
            if next_set not in state_map:
                new_state = DFAState(f"D{len(state_map)}", nfa.end_state in next_set)
                state_map[next_set] = new_state
                dfa.all_states.append(new_state)
                queue.append(next_set)

            state_map[current_set].transitions[symbol] = state_map[next_set]

    return dfa


# ---------- 6. Minimization ----------

def partition_states(dfa, alphabet):
    accepting = [s for s in dfa.all_states if s.is_accepting]
    others = [s for s in dfa.all_states if not s.is_accepting]
    partitions = [p for p in (accepting, others) if p]

    while True:
        group_of = {s: i for i, group in enumerate(partitions) for s in group}
        new_partitions = []

        for group in partitions:
            split = {}
            for state in group:
                key = tuple(group_of.get(state.transitions.get(c), -1) for c in alphabet)
                split.setdefault(key, []).append(state)
            new_partitions.extend(split.values())

        if len(new_partitions) == len(partitions):
            return partitions
        partitions = new_partitions


def minimize_dfa(dfa, alphabet):
    partitions = partition_states(dfa, alphabet)
    # keep the start group first, so it is always M0
    partitions.sort(key=lambda g: min(dfa.all_states.index(s) for s in g))

    group_of = {s: i for i, group in enumerate(partitions) for s in group}
    states = [DFAState(f"M{i}", g[0].is_accepting) for i, g in enumerate(partitions)]

    for i, group in enumerate(partitions):
        for char, target in group[0].transitions.items():
            states[i].transitions[char] = states[group_of[target]]

    min_dfa = DFA(states[0])
    min_dfa.all_states = states
    return min_dfa


# ---------- 7. Utilities ----------

def print_dfa_table(dfa, alphabet):
    header = f"{'State':<12}" + "".join(f"{c:<10}" for c in alphabet)
    print(header)
    print("-" * len(header))

    for state in dfa.all_states:
        start = "->" if state is dfa.start_state else "  "
        accept = "*" if state.is_accepting else " "
        row = f"{start}{accept} {state.name:<8}"
        for c in alphabet:
            target = state.transitions.get(c)
            row += f"{target.name if target else '-':<10}"
        print(row)


# ---------- 8. Main ----------

def main():
    default_regex = "(a|b)*c"
    regex = input(f"Enter regex (default: {default_regex}): ").strip() or default_regex
    validate_regex(regex)

    postfix = regex_to_postfix(regex)
    nfa = ThompsonBuilder().build(postfix)
    print(f"Regex: {regex}")
    print(f"Postfix: {postfix}")

    print("\n--- NFA ---")
    display(nfa.visualize())

    alphabet = collect_alphabet(nfa)
    dfa = nfa_to_dfa(nfa, alphabet)
    print("\n--- DFA ---")
    print_dfa_table(dfa, alphabet)
    display(dfa.visualize())

    min_dfa = minimize_dfa(dfa, alphabet)
    print("\n--- Minimized DFA ---")
    print_dfa_table(min_dfa, alphabet)
    display(min_dfa.visualize("Minimized DFA"))

    print("\n--- Simulation ---")
    test_strings = ["c", "abc", "aabbc", "ab"]
    user_test = input("Enter a string to test (or press Enter to skip): ")
    if user_test:
        test_strings.append(user_test)

    for word in test_strings:
        result = "Accepted" if min_dfa.simulate(word) else "Rejected"
        print(f"String '{word}': {result}")


if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        print(f"Invalid input: {e}")