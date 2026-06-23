# Compiler Construction (CS3510) - Semester Project Report
**Project Title:** Interactive LL(1) Parsing Analyzer and Visualizer  
**Selected Phase:** Top-Down Parser (LL(1) Parser)  
**Group Size:** 2 Students  

---

## 1. Problem Description
In compiler construction, the parser is responsible for taking a stream of tokens (produced by the lexical analyzer) and checking if they follow the grammatical rules defined by a Context-Free Grammar (CFG). 

A parser can be top-down or bottom-up. For this project, we implemented a top-down predictive LL(1) parser. The main challenges in implementing a manual parser are:
1. Parsing the text representations of grammars.
2. Correctly computing mathematical relations such as FIRST and FOLLOW sets.
3. Automatically constructing a parsing transition table.
4. Handling left-recursion: top-down parsers enter infinite loops when processing left-recursive rules. To solve this, we implemented an automated algorithm that checks for left recursion and automatically rewrites the rules to eliminate it.
5. Visualizing the parsing process step-by-step so that it is intuitive to learn and verify.

Our application addresses these challenges by offering an interactive web-based GUI where you can enter any CFG (even left-recursive ones). The app will automatically eliminate left-recursion if present, compute its sets, build its table, trace how strings are parsed step-by-step, and see the final parse tree.

---

## 2. Selected Compiler Phase: LL(1) Parser
We chose **Option A: Top-Down LL(1) Parser**. 

### What does LL(1) mean?
* **L (Left-to-right)**: The input string is scanned from left to right.
* **L (Leftmost derivation)**: The parser builds the derivation tree starting from the root and replacing the leftmost non-terminal symbol at each step.
* **1 (One token lookahead)**: The parser decides which rule to apply next by looking at only one terminal symbol from the input stream.

### Key Parsing Operations:
1. **FIRST Sets**: Tells us which terminal symbols can appear first when a non-terminal is expanded.
2. **FOLLOW Sets**: Tells us which terminal symbols can appear immediately after a non-terminal in any valid string derivation.
3. **Parse Table**: A 2D array where rows represent non-terminals, columns represent terminals, and cells contain the production rule to apply.
4. **Stack & Input buffer**: The stack holds the parsing state (starting with the start symbol and `$`), and the input buffer holds the string to be parsed (ended with `$`).

---

## 3. Design and Implementation Overview
The project is built using a clean separation between the backend parsing engine and the frontend graphical user interface.

### Backend Architecture (Python & Flask)
* **`parser/grammar.py`**: Handles parsing the input text into a logical dictionary of rules. It contains the core algorithms to calculate `FIRST` and `FOLLOW` sets recursively and checks if the grammar contains left-recursion.
* **`parser/parse_table.py`**: Takes the computed `FIRST` and `FOLLOW` sets and populates the 2D parser table. If a cell receives multiple rules, it flags a warning showing that the grammar is not LL(1).
* **`parser/ll1_parser.py`**: Runs the stack-based parsing loop. It records the exact state of the stack, input, and action at each iteration so it can be sent to the frontend for step-by-step viewing.
* **`app.py`**: A lightweight Flask server that serves the UI templates and provides API routes for analyzing the grammar and parsing the strings.

### Frontend Architecture (HTML, CSS, and D3.js)
* **`index.html` & `style.css`**: The interface layout is a modern, responsive single-page web app with a dark theme. It is split into an input panel (on the left) and a tabbed results panel (on the right).
* **`main.js`**: Handles user interactions, file uploading, and manages the playback (First, Prev, Next, Play/Pause) of the step-by-step parsing stack.
* **`tree.js`**: Uses D3.js (Data-Driven Documents) to dynamically draw the hierarchical parse tree node-by-node on a zoomable/draggable canvas.

---

## 4. Manual Working Example
To show how the parser works under the hood, let's look at the classic arithmetic grammar:

### Grammar:
1. $E \rightarrow T \ E'$
2. $E' \rightarrow + \ T \ E' \ | \ \epsilon$
3. $T \rightarrow F \ T'$
4. $T' \rightarrow * \ F \ T' \ | \ \epsilon$
5. $F \rightarrow ( \ E \ ) \ | \ \text{id}$

### Computed Sets:
* $\text{FIRST}(E) = \{ \ (, \text{id} \}$
* $\text{FIRST}(E') = \{ \ +, \epsilon \}$
* $\text{FIRST}(T) = \{ \ (, \text{id} \}$
* $\text{FIRST}(T') = \{ \ *, \epsilon \}$
* $\text{FIRST}(F) = \{ \ (, \text{id} \}$

* $\text{FOLLOW}(E) = \{ \ ), \$ \}$
* $\text{FOLLOW}(E') = \{ \ ), \$ \}$
* $\text{FOLLOW}(T) = \{ \ +, \ ), \$ \}$
* $\text{FOLLOW}(T') = \{ \ +, \ ), \$ \}$
* $\text{FOLLOW}(F) = \{ \ +, \ *, \ ), \$ \}$

### Parsing Table:
| Non-Terminal | id | + | * | ( | ) | $ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **E** | $E \rightarrow T \ E'$ | | | $E \rightarrow T \ E'$ | | |
| **E'** | | $E' \rightarrow + \ T \ E'$ | | | $E' \rightarrow \epsilon$ | $E' \rightarrow \epsilon$ |
| **T** | $T \rightarrow F \ T'$ | | | $T \rightarrow F \ T'$ | | |
| **T'** | | $T' \rightarrow \epsilon$ | $T' \rightarrow * \ F \ T'$ | | $T' \rightarrow \epsilon$ | $T' \rightarrow \epsilon$ |
| **F** | $F \rightarrow \text{id}$ | | | $F \rightarrow ( \ E \ )$ | | |

### Tracing String: `id + id * id`
| Step | Stack | Remaining Input | Action |
| :--- | :--- | :--- | :--- |
| 1 | `$` `E` | `id` `+` `id` `*` `id` `$` | Start, Pop E, Push $T \ E'$ |
| 2 | `$` `E'` `T` | `id` `+` `id` `*` `id` `$` | Pop T, Push $F \ T'$ |
| 3 | `$` `E'` `T'` `F` | `id` `+` `id` `*` `id` `$` | Pop F, Push $\text{id}$ |
| 4 | `$` `E'` `T'` `id` | `id` `+` `id` `*` `id` `$` | Match $\text{id}$ |
| 5 | `$` `E'` `T'` | `+` `id` `*` `id` `$` | Pop $T'$, Push $\epsilon$ |
| 6 | `$` `E'` | `+` `id` `*` `id` `$` | Pop $E'$, Push $+ \ T \ E'$ |
| 7 | `$` `E'` `T` `+` | `+` `id` `*` `id` `$` | Match $+$ |
| 8 | `$` `E'` `T` | `id` `*` `id` `$` | Pop T, Push $F \ T'$ |
| 9 | `$` `E'` `T'` `F` | `id` `*` `id` `$` | Pop F, Push $\text{id}$ |
| 10 | `$` `E'` `T'` `id` | `id` `*` `id` `$` | Match $\text{id}$ |
| 11 | `$` `E'` `T'` | `*` `id` `$` | Pop $T'$, Push $* \ F \ T'$ |
| 12 | `$` `E'` `T'` `F` `*` | `*` `id` `$` | Match $*$ |
| 13 | `$` `E'` `T'` `F` | `id` `$` | Pop F, Push $\text{id}$ |
| 14 | `$` `E'` `T'` `id` | `id` `$` | Match $\text{id}$ |
| 15 | `$` `E'` `T'` | `$` | Pop $T'$, Push $\epsilon$ |
| 16 | `$` `E'` | `$` | Pop $E'$, Push $\epsilon$ |
| 17 | `$` | `$` | **Accept String** |

---

## 5. Results and Screenshots
*(Note: Insert the screenshots from the GUI here to match the manual traces)*

### 5.1 FIRST and FOLLOW Sets View
*Insert a screenshot showing the FIRST/FOLLOW table computed by the GUI.*
> **How to take this screenshot:** Click the "FIRST / FOLLOW" tab after analyzing the Arithmetic grammar.

### 5.2 Parse Table View
*Insert a screenshot of the generated 2D parse table.*
> **How to take this screenshot:** Click the "Parse Table" tab. Notice the cells are labeled with the correct rule transitions.

### 5.3 Step-by-Step String Trace
*Insert a screenshot of the trace table mid-parse or completed parse.*
> **How to take this screenshot:** Click the "Step Trace" tab. It highlights the current active stack step.

### 5.4 Generated Parse Tree
*Insert a screenshot of the D3 parse tree graph.*
> **How to take this screenshot:** Click the "Parse Tree" tab to show the hierarchical structure.

---

## 6. Challenges and Observations
During the implementation, we ran into and resolved several key compiler-related issues:

1. **Left Recursion Elimination**: If we input a grammar with rules like $A \rightarrow A \alpha$, standard LL(1) parsers fall into infinite recursion. We implemented a detection loop and an automatic mathematical elimination process. If left-recursion is found, the system rewrites the productions to generate non-recursive alternative symbols (e.g. $A'$ deriving $\alpha A'$ and $\epsilon$) and processes this new grammar successfully.
2. **Ambiguity and Conflicting Entries**: Standard Grammars (like if-else dangling statements) are ambiguous. We wrote the table builder to detect if multiple rules fall in the same cell ($M[A, a]$). Rather than crashing, the UI displays these conflict entries clearly in red cells and warns the user.
3. **Epsilon handling ($\epsilon$)**: When computing follow sets, if a symbol derives $\epsilon$ (empty), we have to carry over the FOLLOW of the parent non-terminal. Tracking this dynamically required careful check loops to ensure the sets converge correctly.
4. **Tokenization Format**: We decided to require space-separated tokens in the input stream (e.g. `id + id` instead of `id+id`). This keeps the parser independent of a custom lexical analyzer and allows the user to parse any arbitrary token string representation.

---

## 7. Conclusion
The developed system successfully meets all semester project requirements. It provides a visual and hands-on environment for studying the top-down parsing phase, calculation of parse tables, and parsing derivation. The modular design of our backend allows for future additions, such as lexical analyzers or syntax directed translators.
