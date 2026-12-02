# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "anywidget",
#     "traitlets",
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
    # Querying Neo4j as an anywidget

    Same behavior as `examples/custom_dsl/cypher_dsl.py`'s `CypherDSL` (run a
    Cypher query against a real Neo4j backend, with a syntax-highlighted
    input box), reimplemented as an `anywidget.AnyWidget` instead of a
    `CellDSL`, for a side-by-side comparison.

    Note what's required here that the DSL version doesn't need: a
    `traitlets.Unicode` field explicitly `.tag(sync=True)`, `model.get`/`set`
    and `model.save_changes()` in the JS instead of plain
    `this.code`/`this.setCode()`, a `model.on("change:...")` listener to
    keep the textarea in sync with the trait, and an `mo.ui.anywidget(...)`
    wrapper. Running the query against Neo4j also can't live on the widget
    -- it's a separate cell below, reacting to `widget.code`.

    Requires a reachable Neo4j instance -- same connection logic as
    `cypher_dsl.py`, reused from `cypher_extension.py`. For a disposable
    local instance:

    ```
    docker run --rm -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:5
    ```
    """)


@app.cell
def _():
    import anywidget
    import traitlets

    from cypher_extension import Neo4jBackend

    _DEFAULT_QUERY = (
        "MATCH (p:Person)-[:ACTED_IN]->(m:Movie)\n"
        "RETURN p.name AS actor, m.title AS movie"
    )

    class CypherAnywidget(anywidget.AnyWidget):
        """anywidget counterpart to `CypherDSL` -- same syntax-highlighted
        editor UI, but state lives in a synced `traitlets` trait rather than
        the cell's own source text."""

        code = traitlets.Unicode(_DEFAULT_QUERY).tag(sync=True)

        _esm = r"""
        const KEYWORDS = [
          "DETACH DELETE", "ORDER BY", "MATCH", "WHERE", "RETURN", "CREATE",
          "MERGE", "DELETE", "SET", "WITH", "UNWIND", "LIMIT", "SKIP", "AND",
          "OR", "NOT", "AS",
        ];
        const KEYWORD_PATTERN = new RegExp(
          "\\b(" + KEYWORDS.slice().sort((a, b) => b.length - a.length).join("|") + ")\\b",
          "gi",
        );

        function escapeHtml(text) {
          return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
        }

        function highlight(code) {
          const escaped = escapeHtml(code);
          return escaped.replace(KEYWORD_PATTERN, (match) => `<span class="cypher-kw">${match}</span>`) + "\n";
        }

        const STYLE = `
          .cypher-anywidget {
            position: relative;
            border: 1px solid #0f0;
            border-radius: 2px;
            background: #000;
            box-shadow: 0 0 10px rgba(0, 255, 65, 0.35), inset 0 0 20px rgba(0, 255, 65, 0.05);
            font-family: "Courier New", Consolas, monospace;
            font-size: 13px;
            line-height: 1.4;
          }
          .cypher-anywidget .cypher-pre,
          .cypher-anywidget textarea {
            margin: 0;
            padding: 10px 12px;
            font: inherit;
            line-height: inherit;
            white-space: pre-wrap;
            word-break: break-word;
            box-sizing: border-box;
          }
          .cypher-anywidget .cypher-pre {
            position: absolute;
            inset: 0;
            color: #00ff41;
            text-shadow: 0 0 6px rgba(0, 255, 65, 0.8);
            overflow: auto;
            pointer-events: none;
          }
          .cypher-anywidget .cypher-pre .cypher-kw {
            color: #7fffd4;
            text-shadow: 0 0 8px rgba(127, 255, 212, 0.9);
            font-weight: 700;
          }
          .cypher-anywidget textarea {
            position: relative;
            display: block;
            width: 100%;
            min-height: 110px;
            resize: vertical;
            border: none;
            outline: none;
            background: transparent;
            color: transparent;
            caret-color: #00ff41;
            overflow: auto;
          }
        `;

        function render({ model, el }) {
          const style = document.createElement("style");
          style.textContent = STYLE;

          const container = document.createElement("div");
          container.className = "cypher-anywidget";

          const pre = document.createElement("pre");
          pre.className = "cypher-pre";

          const textarea = document.createElement("textarea");
          textarea.spellcheck = false;
          textarea.wrap = "soft";
          textarea.value = model.get("code") || "";

          const renderHighlight = () => {
            pre.innerHTML = highlight(textarea.value);
          };
          renderHighlight();

          textarea.addEventListener("input", () => {
            renderHighlight();
            model.set("code", textarea.value);
            model.save_changes();
          });
          textarea.addEventListener("scroll", () => {
            pre.scrollTop = textarea.scrollTop;
            pre.scrollLeft = textarea.scrollLeft;
          });

          // Keep the textarea in sync if `code` changes from the Python
          // side -- the DSL widget's `this.code`/`this.setCode()` contract
          // has no equivalent round-trip to guard against.
          model.on("change:code", () => {
            const next = model.get("code") || "";
            if (textarea.value !== next) {
              textarea.value = next;
              renderHighlight();
            }
          });

          container.append(pre, textarea);
          el.replaceChildren(style, container);
        }

        export default { render };
        """

    return CypherAnywidget, Neo4jBackend, anywidget, traitlets


@app.cell
def _(Neo4jBackend):
    backend = Neo4jBackend()
    return (backend,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    Seed a tiny sample graph (idempotent -- safe to re-run), same as
    `cypher_dsl.py`'s.
    """)


@app.cell
def _(backend):
    backend.run("""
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


@app.cell
def _(CypherAnywidget, mo):
    widget = mo.ui.anywidget(CypherAnywidget())
    widget
    return (widget,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    Edit the query above and watch the result below react -- `widget.code`
    is read in this separate cell, which runs the query against the real
    Neo4j backend. In `cypher_dsl.py`, `execute` *is* this step, co-located
    with the input.
    """)


@app.cell
def _(backend, widget):
    backend.run(widget.code) if widget.code.strip() else []


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    A second, independent widget instance with a different query -- each
    `CypherAnywidget()` owns its own `code` trait, so the two don't share
    state.
    """)


@app.cell
def _(CypherAnywidget, mo):
    widget2 = mo.ui.anywidget(
        CypherAnywidget(
            code="MATCH (m:Movie)<-[:ACTED_IN]-(p:Person)\n"
            "RETURN m.title AS movie, count(p) AS actor_count\n"
            "ORDER BY actor_count DESC"
        )
    )
    widget2
    return (widget2,)


@app.cell
def _(backend, widget2):
    backend.run(widget2.code) if widget2.code.strip() else []


if __name__ == "__main__":
    app.run()
