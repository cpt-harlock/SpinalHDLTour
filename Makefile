.PHONY: lessons serve zip
lessons:        ## compile the lessons and regenerate web/lessons.js (needs scala-cli or $TOUR_RUN; see README)
	python3 build_lessons.py
serve:          ## start the tour with the local runner on http://127.0.0.1:8765
	python3 runner/tour_server.py
zip:            ## distributable package of the runner
	rm -rf dist && mkdir -p dist/spinal-tour-runner && cp runner/tour_server.py runner/README.md dist/spinal-tour-runner/ && cp -r web dist/spinal-tour-runner/web && cd dist && zip -qr spinal-tour-runner.zip spinal-tour-runner
