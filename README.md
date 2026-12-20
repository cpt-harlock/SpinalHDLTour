# A Tour of SpinalHDL

An interactive tour of [SpinalHDL](https://github.com/SpinalHDL/SpinalHDL) in the style of [*A Tour of Go*](https://go.dev/tour/): 38 short lessons, each with the theory and an exercise on the left, a Scala editor on the right, and the **generated Verilog** and elaboration **console** below it.

- **Real output.** Every starter and every solution has been compiled with SpinalHDL v1.15.0 (Scala 2.12.18) and, for the simulation lessons, Verilator 5.020. What the page shows is the real output, not mocked up.
- **Three languages.** English (default), Italian and Chinese, selectable from the header (`?lang=en|it|zh` also works).
- **Your own code.** The static page shows the precompiled output of the starter code and of the solution. A small local runner compiles *your* edits with the real toolchain (see below).
- **Source of truth for the content:** the lessons are plain text files, so adding or fixing one is a text edit plus `python3 build_lessons.py`.

## Contents

| Section | Lessons |
|---|---|
| Getting started | components and ports, basic types, operators and widths, last-assignment-wins, `when`/`Mux`, `switch`, latches |
| Sequential logic | registers, clock domains, edges and delays, clock-domain crossing |
| Data structures | `Bundle`, `Vec`, memories/ROMs generated from Scala, enumerations |
| Hierarchy and generation | sub-components, parameters and configurations, Scala as a generator |
| Interfaces | `Flow`/`Stream`, pipelines/FIFOs/filters (`m2sPipe`, `s2mPipe`, `halfPipe`, skid buffer), `IMasterSlave` |
| Library | `Counter`/`Timeout`, state machines (UART TX), `BlackBox` |
| Towards a SoC | APB3 peripherals with `BusSlaveFactory`, an APB decoder, plugins and Fiber (the VexiiRiscv style) |
| Simulation | SpinalSim, testing a `Stream` with driver/monitor/scoreboard, where to go next |

## Using the tour

### Read-only (precompiled output)

Serve the `web/` folder with any static server and open it:

```sh
python3 -m http.server -d web 8000     # then open http://127.0.0.1:8000
```

*Run* shows the real Verilog/console of the starter code or of the solution. If you edit the code, the page tells you that a runner is needed.

### With the local runner (compile your own code)

```sh
python3 runner/tour_server.py          # then open http://127.0.0.1:8765
```

Requirements: Python 3.8+, a JDK 17 or 21 (scala-cli can fetch one), [scala-cli](https://scala-cli.virtuslab.org/install), and Verilator on the `PATH` for the simulation lessons. The first compilation downloads SpinalHDL from Maven Central and takes about a minute; later ones take a few seconds. Details, options and the security model are in [`runner/README.md`](runner/README.md).

## Repository layout

| Path | What it is |
|---|---|
| `lessons/*.lessons` | The lessons, in Italian (the original text): Markdown theory and task, starter code, solution |
| `i18n/en/`, `i18n/zh/` | Translations of the same lessons (same ids, same files) |
| `build_lessons.py` | Compiles every starter/solution, captures Verilog and console output, renders the Markdown and writes `web/lessons.js` |
| `tools/gen_schemes.py` | Generates the simplified SVG diagrams used in the pipeline lesson, in each language |
| `tools/run_scala_cli.sh` | The executor used by `build_lessons.py` (scala-cli + Maven Central) |
| `firmware/` | C sources, linker script and Makefile of the firmware used by the co-simulation lessons (needs `riscv64-unknown-elf-gcc`) |
| `web/` | The page: `index.html`, the generated `lessons.js`, and CodeMirror in `vendor/` |
| `runner/` | The local server that compiles the code from the editor |
| `Makefile` | Shortcuts: `make lessons`, `make serve`, `make zip` |

## Adding or changing a lesson

A lesson file contains lessons separated by `@@@@ lesson`. Each starts with headers and then blocks:

```text
@@@@ lesson
@@ id: my-lesson
@@ title: ...
@@ section: ...
@@ kind: esercizio            # or: esempio (a read-only example)
@@ docs: Label|https://...    # any number of reference links
@@ guide: §N ...              # pointer into the practical guide
@@theory
Markdown...
@@task
Markdown...
@@starter
Scala (a complete program with object Main extends App)
@@solution
Scala (omit it if the starter is already the full example)
```

Then rebuild:

```sh
python3 build_lessons.py              # all lessons (cached in .cache/: only changed code is recompiled)
python3 build_lessons.py registri     # just one lesson, as a check (does not rewrite web/lessons.js)
```

`build_lessons.py` uses `$TOUR_RUN` if set, otherwise `tools/run_scala_cli.sh` (variable `SPINAL_VERSION`, default 1.15.0). To move to a different SpinalHDL version, rebuild everything and check the lessons that fail: the APIs used are the stable ones, but it is worth verifying.

### Translations

Each translation file mirrors an Italian file and has one block per lesson, with the **same `id`**:

```text
@@@@ lesson
@@ id: my-lesson
@@ title: Translated title
@@ section: Translated section
@@replace
// commento originale ::: // translated comment
@@theory
Translated Markdown, with {{code:1}} and {{scheme:m2s}} placeholders
@@task
Translated Markdown
```

- `{{code:N}}` expands to the N-th fenced code block of the Italian text, so code is not duplicated.
- `{{scheme:x}}` expands to an SVG diagram from `tools/gen_schemes.py` (labels are localised there).
- `@@replace` holds `original ::: translated` lines applied to the code of the lesson (starter, solution and code blocks): this is how comments and the few strings printed by the simulation lessons are translated. If a replacement changes the code, the build compiles it separately.
- The build prints `WARN missing <lang> translation` for lessons without a translation (the Italian text is used as a fallback).

When you change an Italian lesson, update the same lesson in `i18n/en` and `i18n/zh`. Interface strings are in the `I18N` object at the top of the script in `web/index.html`.

## Notes

- `web/lessons.js` is generated and is committed on purpose: it is what the page serves.
- This repository does not contain SpinalHDL (LGPL-3.0 core, MIT lib). `web/vendor/` contains CodeMirror 5.65.18 (MIT).
- The tour was written from the guide *SpinalHDL: A Practical Guide* and the official documentation.
- No license has been chosen for the lesson content yet: add a `LICENSE` file before reusing or redistributing it.
