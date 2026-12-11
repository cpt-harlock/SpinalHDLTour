# Tour di SpinalHDL

An interactive tour of [SpinalHDL](https://github.com/SpinalHDL/SpinalHDL) in the style of *A Tour of Go*, in English (default), Italian and Chinese (language selector in the header; `?lang=it|en|zh` also works).

Un tour interattivo di SpinalHDL in stile *A Tour of Go* (italiano, inglese, cinese):
31 lezioni con teoria, esercizio, editor Scala e Verilog generato. Ogni codice di partenza e ogni soluzione
è stato compilato con SpinalHDL v1.15.0 (Scala 2.12.18) e, per le simulazioni, Verilator 5.020; gli output
mostrati sono quelli veri.

## Usare il tour

- **Solo lettura**: apri `web/index.html` (serve un server statico, ad esempio `python3 -m http.server -d web`).
  L'esecuzione mostra gli output precompilati del codice di partenza e della soluzione.
- **Con compilazione del tuo codice**: `python3 runner/tour_server.py` e apri http://127.0.0.1:8765.
  Servono Python 3, scala-cli e (per la simulazione) Verilator. Dettagli in `runner/README.md`.

## Struttura

| Percorso | Contenuto |
|---|---|
| `lessons/*.lessons` | sorgente delle lezioni in italiano (testo Markdown, task, starter, soluzione) |
| `i18n/en`, `i18n/zh` | traduzioni: stesso formato, con titolo, sezione, `@@theory`, `@@task` e `@@replace` (righe `testo italiano ::: traduzione` applicate al codice, per commenti e stringhe); `{{code:N}}` richiama l'N-esimo blocco di codice del testo italiano, `{{scheme:x}}` gli schemi SVG di `tools/gen_schemes.py` |
| `build_lessons.py` | compila starter e soluzioni, cattura Verilog e console, genera `web/lessons.js` |
| `web/` | la pagina (`index.html`, `lessons.js` generato, CodeMirror in `vendor/`) |
| `runner/` | server locale (`tour_server.py`) che compila il codice dell'editor |
| `tools/run_scala_cli.sh` | esecutore usato da `build_lessons.py` (scala-cli + Maven Central) |

## Aggiungere o modificare una lezione

Le lezioni sono in `lessons/NN-nome.lessons`, separate da `@@@@ lesson`, con intestazioni `@@ id/title/section/kind/docs/guide`
e blocchi `@@theory`, `@@task`, `@@starter`, `@@solution`. Dopo aver modificato una lezione italiana, aggiorna la stessa lezione (stesso `id`) in `i18n/en` e `i18n/zh`. Poi:

```sh
python3 build_lessons.py            # tutte (usa .cache/: ricompila solo il codice cambiato)
python3 build_lessons.py registri   # solo la lezione indicata
```

Ogni `starter`/`solution` deve essere un programma completo con `object Main extends App`.
`build_lessons.py` usa `$TOUR_RUN` se impostato, altrimenti `tools/run_scala_cli.sh`
(variabile `SPINAL_VERSION`, default 1.15.0). Per cambiare versione di SpinalHDL, ricompila
tutto e controlla le lezioni che falliscono: le API usate sono quelle stabili, ma conviene verificare.

## Note

- `web/lessons.js` è generato e va versionato: è ciò che pubblica la pagina.
- Questo repo non contiene SpinalHDL, che è LGPL3 (core) e MIT (lib); `web/vendor/` contiene CodeMirror 5.65.18 (MIT).
- Il tour è stato scritto a partire dalla guida *SpinalHDL: A Practical Guide* e dalla documentazione ufficiale.
- Nessuna licenza è stata scelta per il contenuto delle lezioni: aggiungi un `LICENSE` prima di pubblicare.
