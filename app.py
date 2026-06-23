"""
Flask application for the LL(1) Parser GUI.
Routes:
  GET  /               → serve main page
  POST /api/analyze    → compute FIRST/FOLLOW/table given a grammar
  POST /api/parse      → parse an input string step-by-step
  POST /api/upload     → accept uploaded grammar file text
"""

import os
from flask import Flask, render_template, request, jsonify

from parser.grammar import parse_grammar, compute_first, compute_follow, check_left_recursion, eliminate_left_recursion
from parser.parse_table import build_parse_table, table_to_serializable
from parser.ll1_parser import ll1_parse

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 1 * 1024 * 1024  # 1 MB upload limit

SAMPLE_GRAMMARS_DIR = os.path.join(os.path.dirname(__file__), 'sample_grammars')


@app.route('/')
def index():
    samples = []
    if os.path.isdir(SAMPLE_GRAMMARS_DIR):
        for fname in sorted(os.listdir(SAMPLE_GRAMMARS_DIR)):
            if fname.endswith('.txt'):
                path = os.path.join(SAMPLE_GRAMMARS_DIR, fname)
                with open(path, 'r', encoding='utf-8') as f:
                    samples.append({'name': fname[:-4].replace('_', ' ').title(), 'content': f.read()})
    return render_template('index.html', samples=samples)


@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    grammar_text = data.get('grammar', '').strip()

    if not grammar_text:
        return jsonify({'error': 'Grammar is empty.'}), 400

    try:
        productions, start_symbol, terminals, non_terminals = parse_grammar(grammar_text)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    # Check and eliminate left recursion if present
    lr_offenders = check_left_recursion(productions, non_terminals)
    info_message = None
    if lr_offenders:
        productions, non_terminals, eliminated_nts = eliminate_left_recursion(productions, non_terminals)
        info_message = f"Immediate left recursion detected in: {', '.join(eliminated_nts)}. It was automatically eliminated! Working with the converted grammar."
        # Re-compute terminals
        from parser.grammar import EPSILON
        terminals = set()
        for bodies in productions.values():
            for body in bodies:
                for sym in body:
                    if sym != EPSILON and sym not in non_terminals:
                        terminals.add(sym)

    # Re-verify if any left recursion remains (should be none)
    warnings = []

    # Compute FIRST and FOLLOW
    first = compute_first(productions, non_terminals)
    follow = compute_follow(productions, start_symbol, first, non_terminals)

    # Build parse table
    table, conflicts, is_ll1 = build_parse_table(productions, terminals, non_terminals, first, follow)

    if conflicts:
        warnings.extend(conflicts)

    # Serialize
    first_ser = {k: sorted(list(v)) for k, v in first.items()}
    follow_ser = {k: sorted(list(v)) for k, v in follow.items()}
    table_ser = table_to_serializable(table, non_terminals, terminals)

    return jsonify({
        'start_symbol': start_symbol,
        'non_terminals': sorted(list(non_terminals)),
        'terminals': sorted(list(terminals)) + ['$'],
        'first': first_ser,
        'follow': follow_ser,
        'parse_table': table_ser,
        'is_ll1': is_ll1,
        'warnings': warnings,
        'info': info_message,
        'productions': {nt: [' '.join(b) for b in bodies] for nt, bodies in productions.items()}
    })


@app.route('/api/parse', methods=['POST'])
def parse():
    data = request.get_json()
    grammar_text = data.get('grammar', '').strip()
    input_string = data.get('input', '').strip()

    if not grammar_text:
        return jsonify({'error': 'Grammar is empty.'}), 400
    if not input_string:
        return jsonify({'error': 'Input string is empty.'}), 400

    try:
        productions, start_symbol, terminals, non_terminals = parse_grammar(grammar_text)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    # Auto-eliminate left recursion if present
    lr_offenders = check_left_recursion(productions, non_terminals)
    if lr_offenders:
        productions, non_terminals, _ = eliminate_left_recursion(productions, non_terminals)
        from parser.grammar import EPSILON
        terminals = set()
        for bodies in productions.values():
            for body in bodies:
                for sym in body:
                    if sym != EPSILON and sym not in non_terminals:
                        terminals.add(sym)

    first = compute_first(productions, non_terminals)
    follow = compute_follow(productions, start_symbol, first, non_terminals)
    table, conflicts, is_ll1 = build_parse_table(productions, terminals, non_terminals, first, follow)

    # Tokenize input (space-separated tokens)
    input_tokens = input_string.split()

    steps, tree_dict, accepted, error_message = ll1_parse(
        table, productions, non_terminals, start_symbol, input_tokens
    )

    return jsonify({
        'steps': steps,
        'tree': tree_dict,
        'accepted': accepted,
        'error_message': error_message
    })


@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded.'}), 400
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error': 'No file selected.'}), 400
    try:
        content = f.read().decode('utf-8')
    except Exception:
        return jsonify({'error': 'Could not read file (must be UTF-8 text).'}), 400
    return jsonify({'content': content})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
