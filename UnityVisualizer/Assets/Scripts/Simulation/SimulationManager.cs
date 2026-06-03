using System;
using System.Collections;
using UnityEngine;
using GravityVis.Data;
using GravityVis.Rendering;

namespace GravityVis.Simulation
{
    public sealed class SimulationManager : MonoBehaviour
    {
        public static SimulationManager Instance { get; private set; }

        public PlaybackController Playback { get; } = new PlaybackController();
        public SimulationData Current { get; private set; }
        public ScenarioDescriptor CurrentScenario { get; private set; }

        public BodyVisualizer BodyVisualizer;

        public bool MLVisible { get; private set; } = true;
        public bool RealVisible { get; private set; } = true;
        public bool PathsVisible { get; private set; } = false;

        public event Action<SimulationData> OnSimulationLoaded;
        public event Action<bool> OnMLVisibilityChanged;
        public event Action<bool> OnRealVisibilityChanged;
        public event Action<bool> OnPathsVisibilityChanged;

        public void ToggleMLVisibility()
        {
            MLVisible = !MLVisible;
            if (BodyVisualizer != null) BodyVisualizer.SetMLVisible(MLVisible);
            OnMLVisibilityChanged?.Invoke(MLVisible);
        }

        public void ToggleRealVisibility()
        {
            RealVisible = !RealVisible;
            if (BodyVisualizer != null) BodyVisualizer.SetRealVisible(RealVisible);
            OnRealVisibilityChanged?.Invoke(RealVisible);
        }

        public void TogglePathsVisibility()
        {
            PathsVisible = !PathsVisible;
            if (BodyVisualizer != null) BodyVisualizer.SetPathsVisible(PathsVisible);
            OnPathsVisibilityChanged?.Invoke(PathsVisible);
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
        }

        private void Update()
        {
            Playback.Tick(Time.deltaTime);
            if (BodyVisualizer != null && Playback.TryGetInterpolatedFrame(out var frame, out var t))
            {
                var next = Playback.GetNextFrame();
                BodyVisualizer.RenderFrame(frame, next, t);
                FeedCameraWithBounds();
            }
        }

        private void FeedCameraWithBounds()
        {
            if (BodyVisualizer == null) return;
            if (!BodyVisualizer.TryGetCurrentBounds(out var b)) return;
            var cam = UnityEngine.Camera.main;
            if (cam == null) return;
            var orbit = cam.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit != null) orbit.SetBounds(b);
        }

        public void LoadScenario(ScenarioDescriptor desc, Action<float> onProgress = null, Action onComplete = null)
        {
            StartCoroutine(LoadRoutine(desc, onProgress, onComplete));
        }

        private IEnumerator LoadRoutine(ScenarioDescriptor desc, Action<float> onProgress, Action onComplete)
        {
            CurrentScenario = desc;
            bool done = false;
            yield return DataLoader.Instance.LoadScenarioAsync(desc, onProgress, sim =>
            {
                Current = sim;
                if (sim != null) Playback.Load(sim);
                if (BodyVisualizer != null)
                {
                    BodyVisualizer.Build(sim);
                    // Re-apply current toggle states to the freshly built bodies.
                    BodyVisualizer.SetMLVisible(MLVisible);
                    BodyVisualizer.SetRealVisible(RealVisible);
                    BodyVisualizer.SetPathsVisible(PathsVisible);
                }
                AdjustCameraForScenario(sim);
                OnSimulationLoaded?.Invoke(sim);
                done = true;
            });
            while (!done) yield return null;
            onComplete?.Invoke();
            Playback.Play();
        }

        private void AdjustCameraForScenario(SimulationData sim)
        {
            if (sim == null) return;
            var camera = UnityEngine.Camera.main;
            if (camera == null) return;
            var orbit = camera.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit == null) return;

            float baseDistance = Mathf.Clamp(sim.MaxRadius * 2.5f, 25f, 250f);
            orbit.MinDistance = Mathf.Max(5f, sim.MaxRadius * 0.3f);
            orbit.MaxDistance = sim.MaxRadius * 8f;
            orbit.SetBaseDistance(baseDistance);
            orbit.CommitAsInitial();
            Debug.Log($"[SimulationManager] Adjusted camera: MaxRadius={sim.MaxRadius:F2}, BaseDistance={baseDistance:F2}");
        }
    }
}
