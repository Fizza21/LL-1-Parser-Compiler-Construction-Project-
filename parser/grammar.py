# Grammar module: parse CFG text, compute FIRST and FOLLOW sets

EPSILON = 'ε'


def parse_grammar(text):
    """
    Parse grammar text into a dict of productions.
    Format: each line is   NonTerminal -> body1 | body2 | ...
    Symbols are space-separated within a body.
    Returns:
        productions: dict { NT: [ [sym, ...], ... ] }
        start_symbol: str (first NT encountered)
        terminals: set
        non_terminals: set
    Raises ValueError on bad format.
    """
    productions = {}
    start_symbol = None
    lines = [l.strip() for l in text.strip().splitlines() if l.strip() and not l.strip().startswith('#')]

    if not lines:
        raise ValueError("Grammar is empty.")

    for line in lines:
        if '->' not in line:
            raise ValueError(f"Invalid production (missing '->'): '{line}'")
        lhs, rhs = line.split('->', 1)
        lhs = lhs.strip()
        if not lhs:
            raise ValueError(f"Empty left-hand side in line: '{line}'")
        if start_symbol is None:
            start_symbol = lhs
        alternatives = [alt.strip() for alt in rhs.split('|')]
        bodies = []
        for alt in alternatives:
            symbols = alt.split()
            if not symbols:
                raise ValueError(f"Empty alternative in production for '{lhs}'.")
            # Normalize epsilon representations
            normalized = []
            for s in symbols:
                if s in ('ε', 'eps', 'epsilon', "''", '""'):
                    normalized.append(EPSILON)
                else:
                    normalized.append(s)
            bodies.append(normalized)
        if lhs in productions:
            productions[lhs].extend(bodies)
        else:
            productions[lhs] = bodies

    non_terminals = set(productions.keys())
    terminals = set()
    for bodies in productions.values():
        for body in bodies:
            for sym in body:
                if sym != EPSILON and sym not in non_terminals:
                    terminals.add(sym)

    return productions, start_symbol, terminals, non_terminals


def compute_first(productions, non_terminals):
    """
    Compute FIRST sets for all non-terminals.
    Returns dict { symbol: set of terminals/ε }
    """
    first = {nt: set() for nt in non_terminals}

    def first_of_sequence(seq):
        """FIRST of a sequence of symbols."""
        result = set()
        for sym in seq:
            if sym == EPSILON:
                result.add(EPSILON)
                break
            elif sym not in non_terminals:
                # terminal
                result.add(sym)
                break
            else:
                sym_first = first[sym] - {EPSILON}
                result |= sym_first
                if EPSILON not in first[sym]:
                    break
        else:
            result.add(EPSILON)
        return result

    changed = True
    while changed:
        changed = False
        for nt, bodies in productions.items():
            for body in bodies:
                new = first_of_sequence(body)
                before = len(first[nt])
                first[nt] |= new
                if len(first[nt]) != before:
                    changed = True

    return first


def compute_follow(productions, start_symbol, first, non_terminals):
    """
    Compute FOLLOW sets for all non-terminals.
    Returns dict { NT: set of terminals/'$' }
    """
    follow = {nt: set() for nt in non_terminals}
    follow[start_symbol].add('$')

    def first_of_sequence(seq):
        result = set()
        for sym in seq:
            if sym == EPSILON:
                result.add(EPSILON)
                break
            elif sym not in non_terminals:
                result.add(sym)
                break
            else:
                sym_first = first[sym] - {EPSILON}
                result |= sym_first
                if EPSILON not in first[sym]:
                    break
        else:
            result.add(EPSILON)
        return result

    changed = True
    while changed:
        changed = False
        for nt, bodies in productions.items():
            for body in bodies:
                for i, sym in enumerate(body):
                    if sym in non_terminals:
                        beta = body[i + 1:]
                        first_beta = first_of_sequence(beta) if beta else {EPSILON}
                        before = len(follow[sym])
                        follow[sym] |= (first_beta - {EPSILON})
                        if EPSILON in first_beta:
                            follow[sym] |= follow[nt]
                        if len(follow[sym]) != before:
                            changed = True

    return follow


def check_left_recursion(productions, non_terminals):
    """
    Detect direct or indirect left recursion.
    Returns list of NT names that are left-recursive.
    """
    offenders = []

    def has_direct(nt):
        for body in productions[nt]:
            if body and body[0] == nt:
                return True
        return False

    def reachable_first_nts(nt, visited=None):
        """NTs reachable as the leftmost symbol from nt (transitively)."""
        if visited is None:
            visited = set()
        if nt in visited:
            return set()
        visited.add(nt)
        result = set()
        for body in productions.get(nt, []):
            if body and body[0] in non_terminals:
                first_nt = body[0]
                result.add(first_nt)
                result |= reachable_first_nts(first_nt, visited)
        return result

    for nt in non_terminals:
        if has_direct(nt) or nt in reachable_first_nts(nt):
            offenders.append(nt)

    return offenders


def eliminate_left_recursion(productions, non_terminals):
    """
    Eliminates immediate left recursion from the grammar.
    Returns:
        new_productions: dict
        new_non_terminals: set
        eliminated_nts: list of non-terminals that had left recursion eliminated
    """
    new_productions = {}
    new_non_terminals = set(non_terminals)
    eliminated_nts = []

    for nt in sorted(list(productions.keys())):
        bodies = productions[nt]
        recursive = []
        non_recursive = []

        for body in bodies:
            if body and body[0] == nt:
                recursive.append(body[1:])
            else:
                non_recursive.append(body)

        if recursive:
            eliminated_nts.append(nt)
            new_nt = nt + "'"
            while new_nt in new_non_terminals or new_nt in productions:
                new_nt += "'"

            new_non_terminals.add(new_nt)

            # A -> beta A'
            new_bodies_nt = []
            for beta in non_recursive:
                if beta == [EPSILON]:
                    new_bodies_nt.append([new_nt])
                else:
                    new_bodies_nt.append(beta + [new_nt])

            if not new_bodies_nt:
                new_bodies_nt.append([new_nt])

            new_productions[nt] = new_bodies_nt

            # A' -> alpha A' | epsilon
            new_bodies_new_nt = []
            for alpha in recursive:
                new_bodies_new_nt.append(alpha + [new_nt])
            new_bodies_new_nt.append([EPSILON])

            new_productions[new_nt] = new_bodies_new_nt
        else:
            new_productions[nt] = bodies

    return new_productions, new_non_terminals, eliminated_nts

