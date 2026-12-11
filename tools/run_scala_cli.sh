#!/bin/bash
# usage: run_scala_cli.sh /path/Main.scala /path/workdir
# Compiles and runs Main.scala with scala-cli + SpinalHDL from Maven Central.
# Used by build_lessons.py when $TOUR_RUN is not set. Variable: SPINAL_VERSION (default 1.15.0)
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
