# LL(1) step-by-step parsing engine

EPSILON = 'ε'


def ll1_parse(table, productions, non_terminals, start_symbol, input_tokens):
    """
    Simulate LL(1) stack-based parsing.

    Args:
        table: dict { NT: { terminal: [body] } }
        productions: dict { NT: [ [sym, ...] ] }
        non_terminals: set
        start_symbol: str
        input_tokens: list of terminal strings (do NOT include '$')

    Returns:
        steps: list of dicts with keys:
            step: int
            stack: list (top is last element)
            remaining: list
            action: str description
            status: 'ongoing' | 'accepted' | 'rejected'
        tree_dict: D3-compatible parse tree dict (or None on rejection)
        accepted: bool
        error_message: str | None
    """
    from parser.parse_tree import TreeNode

    input_buf = list(input_tokens) + ['$']
    stack = ['$', start_symbol]  # top is last element
    steps = []
    step_num = 0
    accepted = False
    error_message = None

    # Build parse tree root
    root = TreeNode(start_symbol)
    # Map from (NT, depth) to TreeNode – use a stack parallel to parse stack
    node_stack = [None, root]  # mirrors stack; None for '$'

    def stack_str():
        return list(stack)  # copy

    def remaining_str():
        return list(input_buf)

    while True:
        top = stack[-1]
        current = input_buf[0]

        step_num += 1

        if top == '$' and current == '$':
            steps.append({
                "step": step_num,
                "stack": stack_str(),
                "remaining": remaining_str(),
                "action": "Accept",
                "status": "accepted"
            })
            accepted = True
            break

        elif top == '$':
            steps.append({
                "step": step_num,
                "stack": stack_str(),
                "remaining": remaining_str(),
                "action": f"Error: Input remaining but stack empty",
                "status": "rejected"
            })
            error_message = f"Stack exhausted but input '{current}' remains."
            break

        elif top not in non_terminals:
            # top is a terminal (or EPSILON)
            if top == current:
                action = f"Match '{top}'"
                steps.append({
                    "step": step_num,
                    "stack": stack_str(),
                    "remaining": remaining_str(),
                    "action": action,
                    "status": "ongoing"
                })
                stack.pop()
                node_stack.pop()
                input_buf.pop(0)
            elif top == EPSILON:
                action = f"Pop ε (epsilon)"
                steps.append({
                    "step": step_num,
                    "stack": stack_str(),
                    "remaining": remaining_str(),
                    "action": action,
                    "status": "ongoing"
                })
                stack.pop()
                node_node = node_stack.pop()
                if node_node:
                    node_node.add_child(TreeNode(EPSILON))
            else:
                steps.append({
                    "step": step_num,
                    "stack": stack_str(),
                    "remaining": remaining_str(),
                    "action": f"Error: Expected '{top}', found '{current}'",
                    "status": "rejected"
                })
                error_message = f"Expected terminal '{top}' but found '{current}'."
                break
        else:
            # top is a non-terminal
            if current in table.get(top, {}):
                bodies = table[top][current]
                body = bodies[0]  # take first (LL(1) has exactly one)
                prod_str = f"{top} → {' '.join(body)}"
                action = f"Output: {prod_str}"
                steps.append({
                    "step": step_num,
                    "stack": stack_str(),
                    "remaining": remaining_str(),
                    "action": action,
                    "status": "ongoing"
                })
                # Pop NT
                stack.pop()
                parent_node = node_stack.pop()
                # Push body in reverse
                child_nodes = []
                for sym in body:
                    child = TreeNode(sym)
                    if parent_node:
                        parent_node.add_child(child)
                    child_nodes.append(child)

                if body != [EPSILON]:
                    for sym, child in zip(reversed(body), reversed(child_nodes)):
                        stack.append(sym)
                        node_stack.append(child)
                else:
                    # ε production – push epsilon on stack so it gets matched
                    stack.append(EPSILON)
                    node_stack.append(child_nodes[0] if child_nodes else None)
            else:
                steps.append({
                    "step": step_num,
                    "stack": stack_str(),
                    "remaining": remaining_str(),
                    "action": f"Error: No rule for [{top}, {current}]",
                    "status": "rejected"
                })
                error_message = f"No parse table entry for [{top}, {current}]. String is rejected."
                break

    tree_dict = root.to_dict() if accepted else None
    return steps, tree_dict, accepted, error_message
