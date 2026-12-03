# Tour di SpinalHDL — runner locale

Questo pacchetto serve il Tour di SpinalHDL dal tuo computer e compila il codice
dell'editor con SpinalHDL vero, così vedi il Verilog (o l'output della simulazione)
del *tuo* codice, non solo quello precompilato.

## Requisiti

- Python 3.8 o successivo (solo libreria standard)
- un JDK 17 o 21 (scala-cli può anche scaricarne uno da solo)
- [scala-cli](https://scala-cli.virtuslab.org/install), ad esempio:
  - Linux/macOS: `curl -sSLf https://scala-cli.virtuslab.org/get | sh`
  - macOS con Homebrew: `brew install Virtuslab/scala-cli/scala-cli`
- per le lezioni di simulazione: Verilator nel `PATH` (lo trovi anche in oss-cad-suite)

## Avvio

```sh
python3 tour_server.py
# apri http://127.0.0.1:8765
```

Opzioni:

| Opzione | Default | Significato |
|---|---|---|
| `--port` | 8765 | porta locale |
| `--spinal-version` | 1.15.0 (o `$SPINAL_VERSION`) | versione di SpinalHDL da Maven Central |
| `--timeout` | 600 | secondi massimi per un'esecuzione |

La prima esecuzione scarica Scala 2.12.18 e SpinalHDL da Maven Central e richiede
circa un minuto; le successive qualche secondo, perché scala-cli tiene acceso un
server di compilazione (Bloop). Se la versione indicata non si risolve, prova con
`--spinal-version 1.14.2` o con quella che usi in VexiiRiscv: le lezioni usano solo
API stabili.

## Come funziona

- `GET /` serve la cartella `web/` (la stessa pagina pubblicata);
- `POST /api/run` scrive il codice in `~/.cache/spinal-tour/src/Main.scala`, accanto a
  un `project.scala` con le direttive di scala-cli (Scala 2.12.18, `spinalhdl-core`,
  `spinalhdl-lib`, plugin `spinalhdl-idsl-plugin`), ed esegue `scala-cli run` con
  directory di lavoro `~/.cache/spinal-tour/out`; restituisce console e file `.v`.

Ogni lezione contiene un `object Main extends App` che chiama `SpinalVerilog(...)`
o `SimConfig...doSim`: è un normale programma Scala, puoi copiarlo in un progetto sbt
o mill (per esempio il template SpinalTemplateSbt) senza modifiche.

## Sicurezza

Il server esegue codice Scala arbitrario: è il motivo per cui

- ascolta solo su `127.0.0.1`;
- rifiuta richieste con `Host` diverso da `127.0.0.1`/`localhost` (DNS rebinding);
- rifiuta richieste con un `Origin` diverso dal proprio e senza l'intestazione
  `X-Spinal-Tour`, quindi altre pagine web aperte nel browser non possono usarlo.

Non esporlo su un'interfaccia di rete.

## Contenuto

- `tour_server.py` — il server
- `web/index.html`, `web/lessons.js` — il tour (30 lezioni, output precompilati
  con SpinalHDL v1.15.0 e Verilator 5.020)
- `web/vendor/` — CodeMirror 5.65.18 (licenza MIT, vedi `CODEMIRROR-LICENSE.txt`)
