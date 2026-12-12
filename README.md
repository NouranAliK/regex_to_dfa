# Regex to Minimized DFA

A Python project for the **Theory of Computation** course. It converts a regular expression into an NFA, then a DFA, then a minimized DFA, draws each one, and tests strings against the result.

## Pipeline

```
Regex → Postfix → NFA → DFA → Minimized DFA → Simulation
```

## Features

- Regex to postfix conversion (Shunting Yard algorithm)
- NFA construction (Thompson's construction)
- NFA to DFA (subset construction)
- DFA minimization (partition refinement)
- Transition tables and Graphviz diagrams
- Input validation and string simulation

## Supported Syntax

| Symbol | Meaning |
|--------|---------|
| `a-z`, `0-9` | Literal characters |
| `\|` | Union (OR) |
| `*` | Kleene star |
| `( )` | Grouping |

## How to Run

The graphs are displayed inline, so use **Google Colab** or **Jupyter Notebook**.

```bash
pip install graphviz ipython
```

On a local machine, also install the [Graphviz software](https://graphviz.org/download/).

Then run this in a notebook cell:

```python
%run regex_to_dfa.py
```

## Example

Input: `(a|b)*c`

| State | a | b | c |
|-------|---|---|---|
| → M0 | M0 | M0 | M1 |
| \* M1 | - | - | - |

`abc` is accepted, `ab` is rejected.

