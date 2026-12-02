# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "neo4j",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # Custom DSL cells: querying Neo4j with Cypher

    Same idea as the word-math and draw-math examples -- `cypher` is a
    `CellDSL` instance, called directly, with no registration needed for
    execution or reactivity -- but here `execute` hands the cell's source
    straight to a real Neo4j backend, verbatim, exactly like `mo.sql(...)`
    hands raw SQL to the SQL engine untouched. The input widget is a
    syntax-highlighted Cypher editor instead of a plain text box.

    `CypherDSL` and `Neo4jBackend` live in `cypher_extension.py`, a plain
    sibling module imported below.

    Requires a reachable Neo4j instance. By default it connects to
    `neo4j://127.0.0.1:7687` with username `neo4j` / password `password`
    (override via the `NEO4J_URI` / `NEO4J_USERNAME` / `NEO4J_PASSWORD`
    environment variables). For a disposable local instance:

    ```
    docker run --rm -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:5
    ```
    """)


@app.cell
def _():
    from cypher_extension import CypherDSL, Neo4jBackend
    from marimo._ast.dsl_registry import register_dsl_widget

    cypher = register_dsl_widget("cypher", CypherDSL(Neo4jBackend()))
    return (cypher,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    First, seed a tiny sample graph -- a few actors and movies. Built with
    `MERGE` throughout, so re-running this cell is a no-op rather than
    inserting duplicates.
    """)


@app.cell
def _(cypher):
    cypher(r"""
    MERGE (keanu:Person {name: 'Keanu Reeves'})
    MERGE (carrie:Person {name: 'Carrie-Anne Moss'})
    MERGE (laurence:Person {name: 'Laurence Fishburne'})
    MERGE (matrix:Movie {title: 'The Matrix'})
    MERGE (speed:Movie {title: 'Speed'})
    MERGE (keanu)-[:ACTED_IN]->(matrix)
    MERGE (carrie)-[:ACTED_IN]->(matrix)
    MERGE (laurence)-[:ACTED_IN]->(matrix)
    MERGE (keanu)-[:ACTED_IN]->(speed)
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    Now query it. Edit the box below and watch the result react, live,
    exactly like any other marimo cell.
    """)


@app.cell
def _(cypher):
    cypher(r"""
    MATCH (p:Person)-[:ACTED_IN]->(m:Movie)
    RETURN p.name AS actor, m.title AS movie
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    Reactivity flows through an ordinary Python variable too -- edit
    `actor_name` below (e.g. to `"Carrie-Anne Moss"`) and the query cell
    after it reruns automatically.
    """)


@app.cell
def _():
    actor_name = "Keanu Reeves"
    return (actor_name,)


@app.cell
def _(actor_name: str, cypher):
    cypher(f"""
    MATCH (p:Person {{name: '{actor_name}'}})-[:ACTED_IN]->(m:Movie)
    RETURN m.title AS movie
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    **Caveats for this demo:**

    - Editing `cypher_extension.py` requires restarting the kernel (Python
      caches imports) -- don't live-edit it during the talk.
    - The cell's code must stay a bare `cypher(...)` call, with no variable
      assignment, for the widget to render instead of plain text -- a
      current limitation of the generic custom-DSL parser, unlike
      `mo.sql(...)` cells which do support `df = mo.sql(...)`.
    - The `actor_name` query cell uses an f-string, so it's vulnerable to
      Cypher injection -- fine for a demo with a hardcoded/trusted value,
      not a pattern to use with untrusted input.
    """)


if __name__ == "__main__":
    app.run()
