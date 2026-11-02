# Browser Visualization

A standalone browser visualization for the ML part. The Unity folder `vizualization/` is not used or modified by it.

## Running

First train the models and export the data (`data/trajectories.json` is generated and not stored in git):

```bash
python3 ml-prediction/src/train_trajectory.py
```

Then start the Node.js server of the React app:

```bash
cd browser-visualization
npm run dev
```

Open `http://127.0.0.1:8090`.

## Pages

### CSV predictions

Shows one full revolution where the source simulation has one. `real` comes from the CSV for comparison only. `predicted` is built in a separate rollout mode: the model receives only the scenario's initial bodies and then steps along the trajectory on its own to the end of the revolution.

For scenarios without a closed orbit the UI shows the whole available flyby and marks it as an open trajectory.

### Real systems

Shows a catalog of scaled known systems: the inner Solar System, Earth-Moon, Jupiter and the Galilean moons, TRAPPIST-1, Alpha Centauri AB, Pluto-Charon. These are educational presets, not exact NASA ephemerides.

The scene offers a 3D camera, XY/XZ/YZ views, zoom, cycles, layer toggles, body editing and a quick forecast from initial conditions. The UI labels are currently in Russian.
