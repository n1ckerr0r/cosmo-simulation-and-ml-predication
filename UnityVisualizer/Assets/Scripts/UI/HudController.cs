using System;
using UnityEngine;
using UnityEngine.UIElements;
using GravityVis.Data;
using GravityVis.Simulation;

namespace GravityVis.UI
{
    public sealed class HudController
    {
        public event Action OnBackToMenu;

        private readonly VisualElement _root;
        private readonly Label _title;
        private readonly Label _stepLabel;
        private readonly Label _speedLabel;
        private readonly Button _backBtn;
        private readonly Button _playPauseBtn;
        private readonly Button _stopBtn;
        private readonly Button _restartBtn;
        private readonly Button _loopBtn;
        private readonly Button _mlBtn;
        private readonly Button _realBtn;
        private readonly Button _pathsBtn;
        private readonly Button _autoCamBtn;
        private readonly Button _resetCamBtn;
        private readonly Button _zoomInBtn;
        private readonly Button _zoomOutBtn;
        private readonly Slider _scrubber;
        private readonly VisualElement _speedButtons;
        private readonly Label _telemetry;

        private static readonly float[] Speeds = { 0.25f, 0.5f, 1f, 2f, 5f, 10f };
        private bool _scrubbing;

        public HudController(VisualElement root)
        {
            _root = root;
            if (_root == null) return;

            _title = _root.Q<Label>("Title");
            _stepLabel = _root.Q<Label>("StepLabel");
            _speedLabel = _root.Q<Label>("SpeedLabel");
            _backBtn = _root.Q<Button>("BackButton");
            _playPauseBtn = _root.Q<Button>("PlayPauseButton");
            _stopBtn = _root.Q<Button>("StopButton");
            _restartBtn = _root.Q<Button>("RestartButton");
            _loopBtn = _root.Q<Button>("LoopButton");
            _mlBtn = _root.Q<Button>("MLButton");
            _realBtn = _root.Q<Button>("RealButton");
            _pathsBtn = _root.Q<Button>("PathsButton");
            _autoCamBtn = _root.Q<Button>("AutoCamButton");
            _resetCamBtn = _root.Q<Button>("ResetCamButton");
            _zoomInBtn = _root.Q<Button>("ZoomInButton");
            _zoomOutBtn = _root.Q<Button>("ZoomOutButton");
            _scrubber = _root.Q<Slider>("Scrubber");
            _speedButtons = _root.Q<VisualElement>("SpeedButtons");
            _telemetry = _root.Q<Label>("Telemetry");

            if (_backBtn != null) _backBtn.clicked += () => OnBackToMenu?.Invoke();
            if (_playPauseBtn != null) _playPauseBtn.clicked += OnPlayPause;
            if (_stopBtn != null) _stopBtn.clicked += OnStop;
            if (_restartBtn != null) _restartBtn.clicked += OnRestart;
            if (_loopBtn != null) _loopBtn.clicked += OnToggleLoop;
            if (_mlBtn != null) _mlBtn.clicked += OnToggleML;
            if (_realBtn != null) _realBtn.clicked += OnToggleReal;
            if (_pathsBtn != null) _pathsBtn.clicked += OnTogglePaths;
            if (_autoCamBtn != null) _autoCamBtn.clicked += OnAutoCam;
            if (_resetCamBtn != null) _resetCamBtn.clicked += OnResetCam;
            if (_zoomInBtn != null) _zoomInBtn.clicked += () => AdjustZoom(-1f);
            if (_zoomOutBtn != null) _zoomOutBtn.clicked += () => AdjustZoom(+1f);

            if (_scrubber != null)
            {
                _scrubber.lowValue = 0f;
                _scrubber.highValue = 1f;
                _scrubber.RegisterCallback<PointerDownEvent>(_ => _scrubbing = true);
                _scrubber.RegisterCallback<PointerUpEvent>(_ => _scrubbing = false);
                _scrubber.RegisterValueChangedCallback(evt =>
                {
                    if (_scrubbing) SimulationManager.Instance.Playback.ScrubTo(evt.newValue);
                });
            }

            BuildSpeedButtons();

            var sim = SimulationManager.Instance;
            if (sim != null)
            {
                sim.Playback.OnStepChanged += OnStepChanged;
                sim.Playback.OnStateChanged += OnPlaybackStateChanged;
                sim.OnMLVisibilityChanged += OnMLVisibilityChanged;
                sim.OnRealVisibilityChanged += OnRealVisibilityChanged;
                sim.OnPathsVisibilityChanged += OnPathsVisibilityChanged;
            }
        }

        public void BindScenario(ScenarioDescriptor desc)
        {
            if (_title != null) _title.text = $"{desc.Id} · {desc.DisplayName}";
            UpdateLoopLabel();
            UpdateMLLabel(SimulationManager.Instance.MLVisible);
            UpdateRealLabel(SimulationManager.Instance.RealVisible);
            UpdatePathsLabel(SimulationManager.Instance.PathsVisible);
            UpdateSpeedLabel();
            UpdatePlayPauseLabel();
            UpdateCamModeLabel();
        }

        private void UpdateCamModeLabel()
        {
            if (_autoCamBtn == null) return;
            var cam = UnityEngine.Camera.main;
            if (cam == null) return;
            var orbit = cam.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit != null) _autoCamBtn.text = orbit.ModeLabel;
        }

        public void Show() { if (_root != null) _root.style.display = DisplayStyle.Flex; }
        public void Hide() { if (_root != null) _root.style.display = DisplayStyle.None; }

        private void BuildSpeedButtons()
        {
            if (_speedButtons == null) return;
            _speedButtons.Clear();
            foreach (var s in Speeds)
            {
                var btn = new Button(() =>
                {
                    SimulationManager.Instance.Playback.Speed = s;
                    UpdateSpeedLabel();
                    HighlightSpeed(s);
                }) { text = $"{s}×" };
                btn.AddToClassList("speed-btn");
                if (Mathf.Approximately(s, 1f)) btn.AddToClassList("speed-btn--active");
                _speedButtons.Add(btn);
            }
        }

        private void HighlightSpeed(float s)
        {
            if (_speedButtons == null) return;
            foreach (var c in _speedButtons.Children())
                c.RemoveFromClassList("speed-btn--active");
            foreach (var c in _speedButtons.Children())
            {
                if (c is Button b && b.text == $"{s}×")
                    b.AddToClassList("speed-btn--active");
            }
        }

        private void OnPlayPause()
        {
            var pb = SimulationManager.Instance.Playback;
            if (pb.State == PlaybackState.Playing) pb.Pause(); else pb.Play();
            UpdatePlayPauseLabel();
        }

        private void OnStop()
        {
            SimulationManager.Instance.Playback.Stop();
            UpdatePlayPauseLabel();
        }

        private void OnRestart()
        {
            SimulationManager.Instance.BodyVisualizer.ResetTrails();
            SimulationManager.Instance.Playback.Restart();
            UpdatePlayPauseLabel();
        }

        private void OnToggleLoop()
        {
            var pb = SimulationManager.Instance.Playback;
            pb.Loop = !pb.Loop;
            UpdateLoopLabel();
        }

        private void OnToggleML()
        {
            SimulationManager.Instance.ToggleMLVisibility();
        }

        private void OnToggleReal()
        {
            SimulationManager.Instance.ToggleRealVisibility();
        }

        private void OnTogglePaths()
        {
            SimulationManager.Instance.TogglePathsVisibility();
        }

        private void OnAutoCam()
        {
            var cam = UnityEngine.Camera.main;
            if (cam == null) return;
            var orbit = cam.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit == null) return;
            orbit.CycleMode();
            if (_autoCamBtn != null) _autoCamBtn.text = orbit.ModeLabel;
        }

        private void OnResetCam()
        {
            var cam = UnityEngine.Camera.main;
            if (cam == null) return;
            var orbit = cam.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit != null) orbit.ResetView();
            UpdateCamModeLabel();
        }

        private void AdjustZoom(float delta)
        {
            var cam = UnityEngine.Camera.main;
            if (cam == null) return;
            var orbit = cam.GetComponent<GravityVis.CameraCtrl.OrbitCameraController>();
            if (orbit != null) orbit.AdjustZoom(delta);
        }

        private void OnStepChanged(int step)
        {
            var pb = SimulationManager.Instance.Playback;
            if (_stepLabel != null) _stepLabel.text = $"Step: {step} / {pb.StepCount - 1}";
            if (_scrubber != null && !_scrubbing) _scrubber.SetValueWithoutNotify(pb.Normalized);
            UpdateTelemetry();
        }

        private void OnPlaybackStateChanged(PlaybackState s) => UpdatePlayPauseLabel();
        private void OnMLVisibilityChanged(bool on) => UpdateMLLabel(on);
        private void OnRealVisibilityChanged(bool on) => UpdateRealLabel(on);
        private void OnPathsVisibilityChanged(bool on) => UpdatePathsLabel(on);

        private void UpdatePlayPauseLabel()
        {
            if (_playPauseBtn == null) return;
            var pb = SimulationManager.Instance.Playback;
            _playPauseBtn.text = pb.State == PlaybackState.Playing ? "⏸ Pause" : "▶ Play";
        }

        private void UpdateLoopLabel()
        {
            if (_loopBtn == null) return;
            _loopBtn.text = SimulationManager.Instance.Playback.Loop ? "🔁 Loop: ON" : "🔁 Loop: OFF";
        }

        private void UpdateMLLabel(bool on)
        {
            if (_mlBtn == null) return;
            _mlBtn.text = on ? "🤖 ML: ON" : "🤖 ML: OFF";
        }

        private void UpdateRealLabel(bool on)
        {
            if (_realBtn == null) return;
            _realBtn.text = on ? "👁 Real: ON" : "👁 Real: OFF";
        }

        private void UpdatePathsLabel(bool on)
        {
            if (_pathsBtn == null) return;
            _pathsBtn.text = on ? "〰 Paths: ON" : "〰 Paths: OFF";
        }

        private void UpdateSpeedLabel()
        {
            if (_speedLabel == null) return;
            _speedLabel.text = $"Speed: {SimulationManager.Instance.Playback.Speed}×";
        }

        private void UpdateTelemetry()
        {
            if (_telemetry == null) return;
            var sim = SimulationManager.Instance;
            var data = sim.Current;
            if (data == null) { _telemetry.text = ""; return; }

            var frame = sim.Playback.GetFrameAt(sim.Playback.CurrentStep);
            if (frame == null) return;

            double energy = 0;
            for (int i = 0; i < frame.Bodies.Length; i++) energy += frame.Bodies[i].Energy;

            var sb = new System.Text.StringBuilder();
            sb.AppendLine($"<b>Bodies:</b> {data.BodyCount}");
            sb.AppendLine($"<b>Steps:</b> {data.StepCount}");
            sb.AppendLine($"<b>Energy Σ:</b> {energy:0.##e+0}");
            if (data.HasML)
            {
                double curErr = 0; int n = 0;
                for (int i = 0; i < frame.Bodies.Length; i++)
                    if (frame.Bodies[i].HasML) { curErr += frame.Bodies[i].Error; n++; }
                if (n > 0) sb.AppendLine($"<b>ML err:</b> {(curErr / n):0.##e+0}");
                sb.AppendLine($"<b>ML max err:</b> {data.MaxError:0.##e+0}");
            }
            _telemetry.text = sb.ToString();
        }
    }
}
