.PHONY: lessons serve zip
lessons:        ## compila le lezioni e rigenera web/lessons.js (serve SpinalHDL; vedi README)
	python3 build_lessons.py
serve:          ## avvia il tour con il runner locale su http://127.0.0.1:8765
	python3 runner/tour_server.py
zip:            ## pacchetto distribuibile del runner
	rm -rf dist && mkdir -p dist/spinal-tour-runner && cp runner/tour_server.py runner/README.md dist/spinal-tour-runner/ && cp -r web dist/spinal-tour-runner/web && cd dist && zip -qr spinal-tour-runner.zip spinal-tour-runner
