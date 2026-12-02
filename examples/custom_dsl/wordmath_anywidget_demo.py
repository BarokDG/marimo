# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "anywidget",
#     "traitlets",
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
    # Word-math as an anywidget

    Same behavior as `examples/custom_dsl/wordmath_dsl.py`'s `WordMathDSL`
    (sum whitespace-separated number-words, e.g. `"one two"` -> `"three"`),
    reimplemented as an `anywidget.AnyWidget` instead of a `CellDSL`, for a
    side-by-side comparison.

    Note what's required here that the DSL version doesn't need: a
    `traitlets.Unicode` field explicitly `.tag(sync=True)`, `model.get`/`set`
    and `model.save_changes()` in the JS instead of plain
    `this.code`/`this.setCode()`, a `model.on("change:...")` listener instead
    of the browser just owning its own DOM state, and an `mo.ui.anywidget(...)`
    wrapper. The sum itself also can't live on the widget -- it's computed in
    a separate cell below, reacting to `widget.words`.
    """)


@app.cell
def _():
    import anywidget
    import traitlets

    _WORD_TO_NUM = {
        "zero": 0,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
    }
    NUM_TO_WORD = {v: k for k, v in _WORD_TO_NUM.items()}
    WORD_TO_NUM = _WORD_TO_NUM

    class WordMathAnywidget(anywidget.AnyWidget):
        """anywidget counterpart to `WordMathDSL` -- same terminal-styled
        input UI, but state lives in a synced `traitlets` trait rather than
        the cell's own source text."""

        words = traitlets.Unicode("").tag(sync=True)

        _esm = """
        const STYLE = `
          .wordmath-text-widget {
            display: flex;
            flex-direction: column;
            gap: 8px;
            padding: 12px 14px;
            border: 1px solid #0f0;
            border-radius: 2px;
            background: #000;
            box-shadow: 0 0 10px rgba(0, 255, 65, 0.35), inset 0 0 20px rgba(0, 255, 65, 0.05);
            font-family: "Courier New", Consolas, monospace;
          }
          .wordmath-text-widget .wordmath-code {
            font-family: inherit;
            font-size: 13px;
            color: #00ff41;
            text-shadow: 0 0 6px rgba(0, 255, 65, 0.8);
            background: #000;
            border: 1px dashed rgba(0, 255, 65, 0.4);
            border-radius: 2px;
            padding: 6px 10px;
            min-height: 1.2em;
          }
          .wordmath-text-widget .wordmath-code::before {
            content: "> ";
            opacity: 0.7;
          }
          .wordmath-text-widget .wordmath-code.is-empty {
            color: rgba(0, 255, 65, 0.4);
            font-style: italic;
            text-shadow: none;
          }
          .wordmath-text-widget .wordmath-row {
            display: flex;
            gap: 6px;
          }
          .wordmath-text-widget input {
            flex: 1;
            min-width: 0;
            padding: 6px 10px;
            font-size: 13px;
            font-family: inherit;
            color: #00ff41;
            caret-color: #00ff41;
            background: #000;
            border: 1px solid #0f0;
            border-radius: 2px;
            outline: none;
          }
          .wordmath-text-widget input::placeholder {
            color: rgba(0, 255, 65, 0.35);
          }
          .wordmath-text-widget input:focus {
            box-shadow: 0 0 8px rgba(0, 255, 65, 0.9);
          }
          .wordmath-text-widget button {
            padding: 6px 14px;
            font-size: 13px;
            font-weight: 700;
            font-family: inherit;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            border-radius: 2px;
            cursor: pointer;
            border: 1px solid #0f0;
            background: #000;
            color: #00ff41;
            transition: background 0.1s, color 0.1s;
          }
          .wordmath-text-widget button:hover {
            background: #00ff41;
            color: #000;
            box-shadow: 0 0 10px rgba(0, 255, 65, 0.8);
          }
          .wordmath-text-widget button.wordmath-clear {
            border-color: rgba(0, 255, 65, 0.4);
            color: rgba(0, 255, 65, 0.6);
          }
        `;

        function render({ model, el }) {
          const style = document.createElement("style");
          style.textContent = STYLE;

          const container = document.createElement("div");
          container.className = "wordmath-text-widget";

          const list = document.createElement("div");
          list.className = "wordmath-code";

          const words = () =>
            (model.get("words") || "").trim().split(/\\s+/).filter(Boolean);

          const updateList = () => {
            const current = words();
            const hasWords = current.length > 0;
            list.textContent = hasWords ? current.join(" ") : "(empty)";
            list.classList.toggle("is-empty", !hasWords);
          };
          updateList();
          model.on("change:words", updateList);

          const row = document.createElement("div");
          row.className = "wordmath-row";

          const input = document.createElement("input");
          input.type = "text";
          input.placeholder = "type a number word, e.g. one";

          const addWord = () => {
            const value = input.value.trim();
            if (!value) return;
            const next = words();
            next.push(value);
            model.set("words", next.join(" "));
            model.save_changes();
            input.value = "";
          };

          input.addEventListener("keydown", (e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              addWord();
            }
          });

          const addButton = document.createElement("button");
          addButton.type = "button";
          addButton.textContent = "Add";
          addButton.onclick = addWord;

          const clearButton = document.createElement("button");
          clearButton.type = "button";
          clearButton.className = "wordmath-clear";
          clearButton.textContent = "Clear";
          clearButton.onclick = () => {
            model.set("words", "");
            model.save_changes();
          };

          row.append(input, addButton, clearButton);
          container.append(list, row);
          el.replaceChildren(style, container);
        }

        export default { render };
        """

    return NUM_TO_WORD, WORD_TO_NUM, WordMathAnywidget


@app.cell
def _(WordMathAnywidget, mo):
    widget = mo.ui.anywidget(WordMathAnywidget())
    widget
    return (widget,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    Type a number word and click **Add** (or press Enter), then watch the
    sum below react -- the widget only owns `words`; the DSL version's
    `execute` *is* this computation, co-located with the input.
    """)


@app.cell
def _(NUM_TO_WORD: dict[int], WORD_TO_NUM: dict[str, int], widget):
    _tokens = widget.words.strip().split()
    _total = sum(WORD_TO_NUM[token] for token in _tokens) if _tokens else 0
    NUM_TO_WORD.get(_total, _total)


@app.cell
def _(widget):
    widget


if __name__ == "__main__":
    app.run()
