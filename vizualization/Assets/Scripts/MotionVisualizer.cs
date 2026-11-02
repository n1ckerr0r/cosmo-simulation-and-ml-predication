using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Collections.Generic;
using UnityEngine;

public class MotionVisualizer : MonoBehaviour
{
	[Header("Data")]
	[SerializeField] private string fileName = "ml_pred.csv";
	[SerializeField] private int selectedSimId = 1;
	[SerializeField] private bool loadOnStart = true;

	[Header("Playback")]
	[SerializeField] private float visualScale = 1e-11f;
	[SerializeField] private float stepDuration = 0.02f;
	[SerializeField] private int stepSkip = 10;
	[SerializeField] private bool playOnStart = true;
	[SerializeField] private bool loopPlayback = true;

	[Header("Visual")]
	[SerializeField] private float trueSphereSize = 0.5f;
	[SerializeField] private float predSphereSize = 0.35f;
	[SerializeField] private bool showTrue = true;
	[SerializeField] private bool showPredicted = true;
	[SerializeField] private bool showTrails = true;
	[SerializeField] private int trailLength = 240;

	[Header("Demo UI")]
	[SerializeField] private bool showDemoPanel = true;
	[SerializeField] private bool enableKeyboardControls = true;
	[SerializeField] private bool createCameraAndLight = true;

	private readonly List<MotionRecord> records = new();
	private readonly List<int> steps = new();
	private readonly Dictionary<int, List<MotionRecord>> recordsByStep = new();
	private readonly Dictionary<int, GameObject> trueObjects = new();
	private readonly Dictionary<int, GameObject> predObjects = new();
	private readonly Dictionary<int, LineRenderer> trueTrails = new();
	private readonly Dictionary<int, LineRenderer> predTrails = new();
	private readonly Dictionary<int, Queue<Vector3>> trueTrailPoints = new();
	private readonly Dictionary<int, Queue<Vector3>> predTrailPoints = new();

	private Material trueMaterial;
	private Material predMaterial;
	private Material trueTrailMaterial;
	private Material predTrailMaterial;
	private Transform visualRoot;
	private float timer;
	private int currentStepIndex;
	private bool isPlaying;
	private string status = "Not loaded";

	public int SelectedSimId => selectedSimId;
	public int CurrentStep => steps.Count == 0 ? 0 : steps[currentStepIndex];
	public int StepCount => steps.Count;
	public bool IsPlaying => isPlaying;
	public string Status => status;

	private void Start()
	{
		EnsureMaterials();

		if (createCameraAndLight)
			EnsureSceneBasics();

		if (loadOnStart)
			LoadDemoVisualization(selectedSimId, fileName);

		isPlaying = playOnStart && steps.Count > 0;
	}

	private void Update()
	{
		if (enableKeyboardControls)
			HandleKeyboardInput();

		if (!isPlaying || steps.Count == 0)
			return;

		timer += Time.deltaTime;

		if (timer < Mathf.Max(0.001f, stepDuration))
			return;

		timer = 0f;
		GoToStepIndex(currentStepIndex + Mathf.Max(1, stepSkip));
	}

	public void LoadDemoVisualization(int simId)
	{
		LoadDemoVisualization(simId, fileName);
	}

	public void LoadDemoVisualization(int simId, string csvFileName)
	{
		EnsureMaterials();
		selectedSimId = simId;
		fileName = string.IsNullOrWhiteSpace(csvFileName) ? fileName : csvFileName;

		ClearSceneObjects();
		LoadData();
		CreateObjectsForFirstStep();
		RestartPlayback();

		isPlaying = playOnStart && steps.Count > 0;
	}

	public void SelectSimulation(int simId)
	{
		LoadDemoVisualization(simId, fileName);
	}

	public void PlayPlayback()
	{
		isPlaying = steps.Count > 0;
	}

	public void PausePlayback()
	{
		isPlaying = false;
	}

	public void TogglePlayback()
	{
		isPlaying = !isPlaying && steps.Count > 0;
	}

	public void RestartPlayback()
	{
		timer = 0f;
		currentStepIndex = 0;
		ClearTrailPositions();

		if (steps.Count > 0)
			ApplyStep(steps[0]);
	}

	public void SetPlaybackSpeed(float stepsPerSecond)
	{
		stepDuration = 1f / Mathf.Max(0.1f, stepsPerSecond);
	}

	public void SetStepSkip(int skip)
	{
		stepSkip = Mathf.Max(1, skip);
	}

	public void SeekToProgress(float normalizedProgress)
	{
		if (steps.Count == 0)
			return;

		int index = Mathf.RoundToInt(Mathf.Clamp01(normalizedProgress) * (steps.Count - 1));
		GoToStepIndex(index);
	}

	public void SeekToStepIndex(int stepIndex)
	{
		GoToStepIndex(stepIndex);
	}

	public void SetTrueLayerVisible(bool visible)
	{
		showTrue = visible;
		UpdateVisibility();
	}

	public void SetPredictedLayerVisible(bool visible)
	{
		showPredicted = visible;
		UpdateVisibility();
	}

	private void LoadData()
	{
		records.Clear();
		steps.Clear();
		recordsByStep.Clear();

		string path = Path.Combine(Application.streamingAssetsPath, fileName);

		if (!File.Exists(path))
		{
			status = $"File not found: {path}";
			Debug.LogError(status);
			return;
		}

		using StreamReader reader = new(path);
		string headerLine = reader.ReadLine();
		if (string.IsNullOrWhiteSpace(headerLine))
		{
			status = "CSV header is empty.";
			Debug.LogError(status);
			return;
		}

		Dictionary<string, int> columns = BuildColumnMap(headerLine);
		try
		{
			ValidateRequiredColumns(columns);
		}
		catch (Exception exception)
		{
			status = exception.Message;
			Debug.LogError(status);
			return;
		}

		int lineNumber = 1;
		while (!reader.EndOfStream)
		{
			lineNumber++;
			string line = reader.ReadLine();
			if (string.IsNullOrWhiteSpace(line))
				continue;

			string[] parts = line.Split(',');
			try
			{
				int simId = ParseInt(parts, columns["sim_id"]);
				if (simId != selectedSimId)
					continue;

				MotionRecord record = new()
				{
					simId = simId,
					step = ParseInt(parts, columns["step"]),
					body = ParseInt(parts, columns["body"]),
					modelName = TryGet(parts, columns, "model_name"),
					truePosition = ReadVector(parts, columns, "x_true", "y_true", "z_true") * visualScale,
					predPosition = ReadVector(parts, columns, "x_pred", "y_pred", "z_pred") * visualScale
				};

				records.Add(record);
				if (!recordsByStep.TryGetValue(record.step, out List<MotionRecord> stepRecords))
				{
					stepRecords = new List<MotionRecord>();
					recordsByStep[record.step] = stepRecords;
				}
				stepRecords.Add(record);
			}
			catch (Exception exception)
			{
				Debug.LogWarning($"Skipped CSV line {lineNumber}: {exception.Message}");
			}
		}

		steps.AddRange(recordsByStep.Keys.OrderBy(step => step));
		status = $"Loaded sim={selectedSimId}, records={records.Count}, steps={steps.Count}";
		Debug.Log(status);
	}

	private static Dictionary<string, int> BuildColumnMap(string headerLine)
	{
		string[] headers = headerLine.Split(',');
		Dictionary<string, int> columns = new(StringComparer.OrdinalIgnoreCase);
		for (int i = 0; i < headers.Length; i++)
			columns[headers[i].Trim()] = i;
		return columns;
	}

	private static void ValidateRequiredColumns(Dictionary<string, int> columns)
	{
		string[] required =
		{
			"sim_id", "step", "body",
			"x_true", "y_true", "z_true",
			"x_pred", "y_pred", "z_pred"
		};

		foreach (string column in required)
		{
			if (!columns.ContainsKey(column))
				throw new InvalidDataException($"Missing CSV column: {column}");
		}
	}

	private static int ParseInt(string[] parts, int index)
	{
		return int.Parse(GetPart(parts, index), CultureInfo.InvariantCulture);
	}

	private static float ParseFloat(string[] parts, int index)
	{
		return float.Parse(GetPart(parts, index), CultureInfo.InvariantCulture);
	}

	private static string TryGet(string[] parts, Dictionary<string, int> columns, string column)
	{
		return columns.TryGetValue(column, out int index) && index < parts.Length ? parts[index] : string.Empty;
	}

	private static string GetPart(string[] parts, int index)
	{
		if (index < 0 || index >= parts.Length)
			throw new FormatException($"Column index {index} is outside row bounds.");
		return parts[index].Trim();
	}

	private static Vector3 ReadVector(string[] parts, Dictionary<string, int> columns, string x, string y, string z)
	{
		return new Vector3(
			ParseFloat(parts, columns[x]),
			ParseFloat(parts, columns[y]),
			ParseFloat(parts, columns[z])
		);
	}

	private void CreateObjectsForFirstStep()
	{
		if (steps.Count == 0 || !recordsByStep.TryGetValue(steps[0], out List<MotionRecord> firstStepRecords))
			return;

		foreach (MotionRecord record in firstStepRecords)
		{
			trueObjects[record.body] = CreateSphere($"Body_{record.body}_True", record.truePosition, trueSphereSize, trueMaterial);
			predObjects[record.body] = CreateSphere($"Body_{record.body}_Pred", record.predPosition, predSphereSize, predMaterial);

			trueTrailPoints[record.body] = new Queue<Vector3>();
			predTrailPoints[record.body] = new Queue<Vector3>();
			trueTrails[record.body] = CreateTrail($"Body_{record.body}_True_Trail", trueTrailMaterial);
			predTrails[record.body] = CreateTrail($"Body_{record.body}_Pred_Trail", predTrailMaterial);
		}

		UpdateVisibility();
	}

	private GameObject CreateSphere(string objectName, Vector3 position, float size, Material material)
	{
		EnsureVisualRoot();
		GameObject sphere = GameObject.CreatePrimitive(PrimitiveType.Sphere);
		sphere.name = objectName;
		sphere.transform.SetParent(visualRoot, false);
		sphere.transform.position = position;
		sphere.transform.localScale = Vector3.one * size;
		sphere.GetComponent<Renderer>().material = material;
		return sphere;
	}

	private LineRenderer CreateTrail(string objectName, Material material)
	{
		EnsureVisualRoot();
		GameObject trailObject = new(objectName);
		trailObject.transform.SetParent(visualRoot, false);
		LineRenderer trail = trailObject.AddComponent<LineRenderer>();
		trail.material = material;
		trail.widthMultiplier = 0.035f;
		trail.positionCount = 0;
		trail.useWorldSpace = true;
		return trail;
	}

	private void ApplyStep(int step)
	{
		if (!recordsByStep.TryGetValue(step, out List<MotionRecord> stepRecords))
			return;

		foreach (MotionRecord record in stepRecords)
		{
			if (trueObjects.TryGetValue(record.body, out GameObject trueObject))
				trueObject.transform.position = record.truePosition;

			if (predObjects.TryGetValue(record.body, out GameObject predObject))
				predObject.transform.position = record.predPosition;

			if (showTrails && trueTrails.ContainsKey(record.body) && predTrails.ContainsKey(record.body))
			{
				AppendTrailPoint(trueTrailPoints[record.body], trueTrails[record.body], record.truePosition);
				AppendTrailPoint(predTrailPoints[record.body], predTrails[record.body], record.predPosition);
			}
		}
	}

	private void AppendTrailPoint(Queue<Vector3> points, LineRenderer trail, Vector3 point)
	{
		points.Enqueue(point);
		while (points.Count > Mathf.Max(2, trailLength))
			points.Dequeue();

		trail.positionCount = points.Count;
		trail.SetPositions(points.ToArray());
	}

	private void GoToStepIndex(int nextIndex)
	{
		if (steps.Count == 0)
			return;

		if (nextIndex >= steps.Count)
		{
			if (!loopPlayback)
			{
				isPlaying = false;
				nextIndex = steps.Count - 1;
			}
			else
			{
				nextIndex = 0;
				ClearTrailPositions();
			}
		}

		currentStepIndex = Mathf.Clamp(nextIndex, 0, steps.Count - 1);
		ApplyStep(steps[currentStepIndex]);
	}

	private void ClearSceneObjects()
	{
		if (visualRoot != null)
			Destroy(visualRoot.gameObject);

		visualRoot = null;

		trueObjects.Clear();
		predObjects.Clear();
		trueTrails.Clear();
		predTrails.Clear();
		trueTrailPoints.Clear();
		predTrailPoints.Clear();
	}

	private void ClearTrailPositions()
	{
		foreach (Queue<Vector3> points in trueTrailPoints.Values)
			points.Clear();
		foreach (Queue<Vector3> points in predTrailPoints.Values)
			points.Clear();
		foreach (LineRenderer trail in trueTrails.Values)
			trail.positionCount = 0;
		foreach (LineRenderer trail in predTrails.Values)
			trail.positionCount = 0;
	}

	private void UpdateVisibility()
	{
		foreach (GameObject item in trueObjects.Values)
			item.SetActive(showTrue);
		foreach (GameObject item in predObjects.Values)
			item.SetActive(showPredicted);
		foreach (LineRenderer item in trueTrails.Values)
			item.gameObject.SetActive(showTrue && showTrails);
		foreach (LineRenderer item in predTrails.Values)
			item.gameObject.SetActive(showPredicted && showTrails);
	}

	private void EnsureMaterials()
	{
		if (trueMaterial != null && predMaterial != null && trueTrailMaterial != null && predTrailMaterial != null)
			return;

		trueMaterial = CreateMaterial(new Color(0.1f, 0.85f, 0.35f));
		predMaterial = CreateMaterial(new Color(1f, 0.25f, 0.15f));
		trueTrailMaterial = CreateMaterial(new Color(0.1f, 0.85f, 0.35f, 0.55f));
		predTrailMaterial = CreateMaterial(new Color(1f, 0.25f, 0.15f, 0.45f));
	}

	private void EnsureVisualRoot()
	{
		if (visualRoot != null)
			return;

		GameObject root = new("Runtime Visualization");
		root.transform.SetParent(transform, false);
		visualRoot = root.transform;
	}

	private static Material CreateMaterial(Color color)
	{
		Shader shader =
			Shader.Find("Universal Render Pipeline/Lit") ??
			Shader.Find("Universal Render Pipeline/Simple Lit") ??
			Shader.Find("Sprites/Default") ??
			Shader.Find("Standard");

		return new Material(shader)
		{
			color = color
		};
	}

	private void EnsureSceneBasics()
	{
		if (Camera.main == null)
		{
			GameObject cameraObject = new("Demo Camera");
			Camera camera = cameraObject.AddComponent<Camera>();
			camera.transform.position = new Vector3(0f, 0f, -16f);
			camera.transform.rotation = Quaternion.identity;
			camera.clearFlags = CameraClearFlags.SolidColor;
			camera.backgroundColor = new Color(0.015f, 0.018f, 0.026f);
			camera.tag = "MainCamera";
		}

		if (FindFirstObjectByType<Light>() == null)
		{
			GameObject lightObject = new("Demo Directional Light");
			Light light = lightObject.AddComponent<Light>();
			light.type = LightType.Directional;
			light.intensity = 1.1f;
			light.transform.rotation = Quaternion.Euler(45f, 30f, 0f);
		}
	}

	private void HandleKeyboardInput()
	{
		if (Input.GetKeyDown(KeyCode.Space))
			TogglePlayback();
		if (Input.GetKeyDown(KeyCode.R))
			RestartPlayback();
		if (Input.GetKeyDown(KeyCode.RightArrow))
			GoToStepIndex(currentStepIndex + Mathf.Max(1, stepSkip));
		if (Input.GetKeyDown(KeyCode.LeftArrow))
			GoToStepIndex(currentStepIndex - Mathf.Max(1, stepSkip));
		if (Input.GetKeyDown(KeyCode.Alpha1))
			SelectSimulation(1);
		if (Input.GetKeyDown(KeyCode.Alpha2))
			SelectSimulation(2);
	}

	private void OnGUI()
	{
		if (!showDemoPanel)
			return;

		GUILayout.BeginArea(new Rect(16f, 16f, 360f, 190f), GUI.skin.box);
		GUILayout.Label("Cosmo ML visualization demo");
		GUILayout.Label(status);
		GUILayout.Label($"Step: {currentStepIndex + 1}/{Mathf.Max(steps.Count, 1)} ({CurrentStep})");

		GUILayout.BeginHorizontal();
		if (GUILayout.Button(isPlaying ? "Pause" : "Play"))
			TogglePlayback();
		if (GUILayout.Button("Restart"))
			RestartPlayback();
		GUILayout.EndHorizontal();

		float progress = steps.Count <= 1 ? 0f : currentStepIndex / (float)(steps.Count - 1);
		float nextProgress = GUILayout.HorizontalSlider(progress, 0f, 1f);
		if (Mathf.Abs(nextProgress - progress) > 0.001f)
			SeekToProgress(nextProgress);

		GUILayout.BeginHorizontal();
		if (GUILayout.Button("Sim 1"))
			SelectSimulation(1);
		if (GUILayout.Button("Sim 2"))
			SelectSimulation(2);
		GUILayout.EndHorizontal();

		showTrue = GUILayout.Toggle(showTrue, "True positions");
		showPredicted = GUILayout.Toggle(showPredicted, "Predicted positions");
		showTrails = GUILayout.Toggle(showTrails, "Trails");
		UpdateVisibility();
		GUILayout.EndArea();
	}
}
