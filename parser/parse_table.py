# Parse Table builder for LL(1) Parser

EPSILON = 'ε'


def build_parse_table(productions, terminals, non_terminals, first, follow):
    """
    Build the LL(1) parse table.

    Returns:
        table: dict { NT: { terminal: [production_body] } }
        conflicts: list of conflict descriptions (empty if grammar is LL(1))
        is_ll1: bool
    """
    # table[A][a] = list of bodies (should be exactly 1 for LL(1))
    table = {nt: {} for nt in non_terminals}
    conflicts = []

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
                f = first[sym] - {EPSILON}
                result |= f
                if EPSILON not in first[sym]:
                    break
        else:
            result.add(EPSILON)
        return result

    all_terminals = terminals | {'$'}

    for nt in non_terminals:
        for body in productions[nt]:
            first_alpha = first_of_sequence(body)

            for terminal in first_alpha - {EPSILON}:
                if terminal in table[nt]:
                    # Conflict!
                    existing = table[nt][terminal]
                    if body not in existing:
                        existing.append(body)
                        conflicts.append(
                            f"Conflict at [{nt}, {terminal}]: "
                            f"multiple productions {[' '.join(p) for p in existing]}"
                        )
                else:
                    table[nt][terminal] = [body]

            if EPSILON in first_alpha:
                for terminal in follow[nt]:
                    if terminal in table[nt]:
                        existing = table[nt][terminal]
                        if body not in existing:
                            existing.append(body)
                            conflicts.append(
                                f"Conflict at [{nt}, {terminal}]: "
                                f"multiple productions {[' '.join(p) for p in existing]}"
                            )
                    else:
                        table[nt][terminal] = [body]

    is_ll1 = len(conflicts) == 0
    return table, conflicts, is_ll1


def table_to_serializable(table, non_terminals, terminals):
    """
    Convert table to a JSON-friendly format:
    { nt: { terminal: "production string" | "CONFLICT" } }
    """
    result = {}
    all_terms = sorted(terminals) + ['$']
    for nt in non_terminals:
        result[nt] = {}
        for t in all_terms:
            if t in table[nt]:
                bodies = table[nt][t]
                if len(bodies) == 1:
                    result[nt][t] = f"{nt} → {' '.join(bodies[0])}"
                else:
                    result[nt][t] = "CONFLICT: " + " | ".join(' '.join(b) for b in bodies)
            else:
                result[nt][t] = None  # error entry
    return result
