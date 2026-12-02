"""A standalone, importable marimo custom-DSL extension.

`CypherDSL` implements `CellDSL` by handing a cell's source straight to a
real Neo4j backend -- no local parsing or translation, exactly like
`mo.sql(...)` hands raw SQL to the SQL engine untouched. Its input widget is
a syntax-highlighted Cypher editor (a transparent `<textarea>` stacked over a
highlighted `<pre>`), not plain-text editing.

Editing this file requires restarting the notebook's kernel to pick up
changes (Python caches imports) -- there's no reload mechanism wired up
here.
"""

from __future__ import annotations

import os
from typing import Any

from marimo._ast.dsl import CellDSL


class Neo4jBackend:
    """Lazily-connected wrapper around the official `neo4j` driver.

    The driver is only constructed on the first `run()` call, so creating a
    `Neo4jBackend` (and importing this module) never requires Neo4j to
    already be reachable -- only running a query does.
    """

    def __init__(
        self,
        uri: str | None = None,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        self._uri = uri or os.environ.get("NEO4J_URI", "neo4j://127.0.0.1:7687")
        self._username = username or os.environ.get("NEO4J_USERNAME", "neo4j")
        self._password = password or os.environ.get("NEO4J_PASSWORD", "password")
        self._driver = None

    def _get_driver(self):
        if self._driver is None:
            from neo4j import GraphDatabase

            self._driver = GraphDatabase.driver(
                self._uri, auth=(self._username, self._password)
            )
        return self._driver

    def run(self, query: str) -> list[dict[str, Any]]:
        records, _summary, _keys = self._get_driver().execute_query(query)
        return [record.data() for record in records]

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()
            self._driver = None


class CypherDSL(CellDSL):
    """Runs a Cypher query verbatim against a real Neo4j backend."""

    def __init__(self, backend: Neo4jBackend) -> None:
        self._backend = backend

    def execute(self, source: str) -> list[dict[str, Any]]:
        return self._backend.run(source)

    def input_widget_esm(self) -> str:
        return _CYPHER_WIDGET_ESM


_CYPHER_WIDGET_ESM = r"""
const KEYWORDS = [
  "DETACH DELETE", "ORDER BY", "MATCH", "WHERE", "RETURN", "CREATE", "MERGE",
  "DELETE", "SET", "WITH", "UNWIND", "LIMIT", "SKIP", "AND", "OR", "NOT", "AS",
];
// Longest-first so multi-word keywords (e.g. "ORDER BY") win over "OR".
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
  .cypher-widget {
    position: relative;
    border: 1px solid #0f0;
    border-radius: 2px;
    background: #000;
    box-shadow: 0 0 10px rgba(0, 255, 65, 0.35), inset 0 0 20px rgba(0, 255, 65, 0.05);
    font-family: "Courier New", Consolas, monospace;
    font-size: 13px;
    line-height: 1.4;
  }
  .cypher-widget .cypher-pre,
  .cypher-widget textarea {
    margin: 0;
    padding: 10px 12px;
    font: inherit;
    line-height: inherit;
    white-space: pre-wrap;
    word-break: break-word;
    box-sizing: border-box;
  }
  .cypher-widget .cypher-pre {
    position: absolute;
    inset: 0;
    color: #00ff41;
    text-shadow: 0 0 6px rgba(0, 255, 65, 0.8);
    overflow: auto;
    pointer-events: none;
  }
  .cypher-widget .cypher-pre .cypher-kw {
    color: #7fffd4;
    text-shadow: 0 0 8px rgba(127, 255, 212, 0.9);
    font-weight: 700;
  }
  .cypher-widget textarea {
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

class CypherWidget extends HTMLElement {
  connectedCallback() {
    const shadow = this.attachShadow({ mode: "open" });

    const style = document.createElement("style");
    style.textContent = STYLE;

    const container = document.createElement("div");
    container.className = "cypher-widget";

    const pre = document.createElement("pre");
    pre.className = "cypher-pre";

    const textarea = document.createElement("textarea");
    textarea.spellcheck = false;
    textarea.wrap = "soft";
    textarea.value = this.code || "";

    const render = () => {
      pre.innerHTML = highlight(textarea.value);
    };
    render();

    textarea.addEventListener("input", () => {
      render();
      this.setCode(textarea.value);
    });
    textarea.addEventListener("scroll", () => {
      pre.scrollTop = textarea.scrollTop;
      pre.scrollLeft = textarea.scrollLeft;
    });

    container.append(pre, textarea);
    shadow.replaceChildren(style, container);
  }
}

export default CypherWidget;
export const tagName = "cypher-widget";
"""
