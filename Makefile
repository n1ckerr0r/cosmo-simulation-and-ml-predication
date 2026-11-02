GOCACHE ?= $(CURDIR)/.cache/go-build

.PHONY: test simulate train train-fast browser unity-clean

test:
	cd modulation && GOCACHE=$(GOCACHE) go test ./...

simulate:
	cd modulation && GOCACHE=$(GOCACHE) go run ./cmd/simulator/main.go

train:
	python3 ml-prediction/src/train_trajectory.py

train-fast:
	python3 ml-prediction/src/train_trajectory.py --max-rows-per-dataset 8000 --max-visualization-points 2400

browser:
	cd browser-visualization && npm run dev

unity-clean:
	rm -rf vizualization/Library vizualization/Temp vizualization/Obj vizualization/Logs vizualization/UserSettings
