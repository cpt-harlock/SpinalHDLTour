#!/bin/bash
# usage: run_scala_cli.sh /path/Main.scala /path/workdir
# Compila ed esegue Main.scala con scala-cli + SpinalHDL da Maven Central.
# Usato da build_lessons.py quando /opt/spinal/run.sh non esiste. Variabile: SPINAL_VERSION (default 1.15.0)
set -e
SRC=$(readlink -f "$1"); W="$2"; V=${SPINAL_VERSION:-1.15.0}
mkdir -p "$W/proj"; cp "$SRC" "$W/proj/Main.scala"
cat > "$W/proj/project.scala" <<EOT
//> using scala 2.12.18
//> using dep com.github.spinalhdl::spinalhdl-core:$V
//> using dep com.github.spinalhdl::spinalhdl-lib:$V
//> using plugin com.github.spinalhdl::spinalhdl-idsl-plugin:$V
//> using options -language:reflectiveCalls
EOT
cd "$W" && exec scala-cli run proj --main-class Main
