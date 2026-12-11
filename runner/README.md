# A Tour of SpinalHDL — local runner

This server serves the SpinalHDL tour from your computer and compiles the code in the
editor with the real SpinalHDL, so you see the Verilog (or the simulation output) of
*your* code, not just the precompiled output.

## Requirements

- Python 3.8 or later (standard library only)
- a JDK 17 or 21 (scala-cli can also download one by itself)
- [scala-cli](https://scala-cli.virtuslab.org/install), for example:
  - Linux/macOS: `curl -sSLf https://scala-cli.virtuslab.org/get | sh`
  - macOS with Homebrew: `brew install Virtuslab/scala-cli/scala-cli`
- for the simulation lessons: Verilator on the `PATH` (also part of oss-cad-suite)

## Starting it

```sh
python3 tour_server.py
# open http://127.0.0.1:8765
```

Options:

| Option | Default | Meaning |
|---|---|---|
| `--port` | 8765 | local port |
| `--spinal-version` | 1.15.0 (or `$SPINAL_VERSION`) | SpinalHDL version to fetch from Maven Central |
| `--timeout` | 600 | maximum seconds for one run |

The first run downloads Scala 2.12.18 and SpinalHDL from Maven Central and takes about
a minute; later ones take a few seconds, because scala-cli keeps a compilation server
(Bloop) running. If the requested version does not resolve, try `--spinal-version 1.14.2`
or the one you use in VexiiRiscv: the lessons only use stable APIs.

## How it works

- `GET /` serves the `web/` folder (the same page that is published);
- `POST /api/run` writes the code to `~/.cache/spinal-tour/src/Main.scala`, next to a
  `project.scala` with the scala-cli directives (Scala 2.12.18, `spinalhdl-core`,
  `spinalhdl-lib`, the `spinalhdl-idsl-plugin` compiler plugin), and runs `scala-cli run`
  with working directory `~/.cache/spinal-tour/out`; it returns the console output and
  the `.v` files.

Every lesson contains an `object Main extends App` that calls `SpinalVerilog(...)`
or `SimConfig...doSim`: it is an ordinary Scala program, so you can copy it into an sbt
or mill project (for example the SpinalTemplateSbt template) unchanged.

## Security

The server runs arbitrary Scala code, which is why it

- listens only on `127.0.0.1`;
- rejects requests whose `Host` is not `127.0.0.1`/`localhost` (DNS rebinding);
- rejects requests with an `Origin` other than its own or without the `X-Spinal-Tour`
  header, so other web pages open in your browser cannot use it.

Do not expose it on a network interface.

## Contents

- `tour_server.py`: the server
- `../web/`: the tour itself (31 lessons in English, Italian and Chinese, with output
  precompiled with SpinalHDL v1.15.0 and Verilator 5.020)
- `../web/vendor/`: CodeMirror 5.65.18 (MIT licence)
