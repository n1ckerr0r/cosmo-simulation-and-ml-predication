# Unity 3D Visualization

A Unity project that plays back a CSV with true and predicted body coordinates. The visualization does not compute physics: it reads a ready-made CSV from `Assets/StreamingAssets/` and plays the trajectories. The CSV is not stored in the repository; provide your own.

## CSV Format

```csv
sim_id,step,body,x_true,y_true,z_true,x_pred,y_pred,z_pred,model_name
```

Required columns: `sim_id`, `step`, `body`, `x_true`, `y_true`, `z_true`, `x_pred`, `y_pred`, `z_pred`. The parser uses column names, so column order may vary.

## Quick Start

1. Open the `vizualization/` folder in Unity `6000.4.2f1`.
2. Put your CSV at `Assets/StreamingAssets/ml_pred.csv`.
3. Create an empty `GameObject`.
4. Add the `MotionVisualizer` component.
5. Set `File Name = ml_pred.csv` and `Selected Sim Id`.
6. Run the scene.

The script creates spheres, trails, a camera and a directional light if they are missing from the scene.

## C# Demo API

`MotionVisualizer` methods can be wired to Unity UI Buttons, called from another script, or used from Timeline/presentation scripts:

```csharp
public class DemoLauncher : MonoBehaviour
{
	[SerializeField] private MotionVisualizer visualizer;

	public void ShowFirstScenario()
	{
		visualizer.LoadDemoVisualization(1, "ml_pred.csv");
		visualizer.SetStepSkip(20);
		visualizer.SetPlaybackSpeed(30f);
		visualizer.PlayPlayback();
	}
}
```

Available methods:

- `LoadDemoVisualization(int simId, string csvFileName)`
- `SelectSimulation(int simId)`
- `PlayPlayback()`, `PausePlayback()`, `TogglePlayback()`, `RestartPlayback()`
- `SeekToProgress(float normalizedProgress)`
- `SeekToStepIndex(int stepIndex)`
- `SetPlaybackSpeed(float stepsPerSecond)`
- `SetStepSkip(int skip)`
- `SetTrueLayerVisible(bool visible)`
- `SetPredictedLayerVisible(bool visible)`

## Runtime Controls

- `Space` - play/pause
- `R` - restart
- `Left/Right Arrow` - step back/forward
- `1`/`2` - pick a simulation

A small `OnGUI` demo panel is also available; disable it with `Show Demo Panel`.

## Implementation Notes

- Data is indexed as `step -> records`, so playback does not run a LINQ search over the whole CSV every frame.
- The CSV is read as a stream via `StreamReader`.
- Malformed rows are skipped with a warning in the Unity Console.
- Objects and trails are recreated when the simulation changes, with no manual scene cleanup.
