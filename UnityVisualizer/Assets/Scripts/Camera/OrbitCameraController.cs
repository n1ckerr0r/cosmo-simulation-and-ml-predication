using UnityEngine;
using UnityEngine.UIElements;

namespace GravityVis.CameraCtrl
{
    public enum CameraMode { Manual, AutoRotate, Cinematic }

    public sealed class OrbitCameraController : MonoBehaviour
    {
        public Transform Target;
        public float Distance = 80f;
        public float MinDistance = 10f;
        public float MaxDistance = 400f;
        public float RotateSpeed = 220f;
        public float ZoomSpeed = 30f;
        public float PanSpeed = 0.5f;
        public float AutoRotateSpeed = 8f;

        // Cinematic settings — STATIC distance now (computed from MaxRadius once, not per-frame).
        public float CinematicPivotSmooth = 2f;
        public float CinematicDistanceSmooth = 1.2f;
        public float CinematicSlowRotateSpeed = 4f;
        public bool CinematicAutoRotate = true;

        // Zoom multiplier (user-controlled). 1.0 = stock, 0.5 = closer, 2.0 = farther.
        public float ZoomMultiplier = 1f;

        public CameraMode Mode { get; private set; } = CameraMode.Cinematic;

        private float _yaw = 30f;
        private float _pitch = 22f;
        private Vector3 _pivot;
        private float _targetDistance;
        private float _baseDistance = 80f;       // Set by SimulationManager via SetBaseDistance().

        private Vector3 _initialPivot;
        private float _initialYaw, _initialPitch, _initialDistance;

        // External bounds — only used to set pivot, not distance.
        private Bounds _externalBounds;
        private bool _hasExternalBounds;

        // UI panel reference for proper hover detection (UI Toolkit).
        private UIDocument _uiDocument;

        private void Start()
        {
            if (Target != null) _pivot = Target.position;
            _targetDistance = Distance;
            _baseDistance = Distance;
            _initialPivot = _pivot;
            _initialYaw = _yaw;
            _initialPitch = _pitch;
            _initialDistance = Distance;
            Apply();
        }

        public void SetTarget(Transform t)
        {
            Target = t;
            if (Target != null) _pivot = Target.position;
            _initialPivot = _pivot;
            _initialDistance = Distance;
            _targetDistance = Distance;
        }

        public void SetBaseDistance(float baseDist)
        {
            _baseDistance = baseDist;
            Distance = baseDist * ZoomMultiplier;
            _targetDistance = Distance;
            _initialDistance = Distance;
        }

        public void CommitAsInitial()
        {
            _initialPivot = _pivot;
            _initialYaw = _yaw;
            _initialPitch = _pitch;
            _initialDistance = Distance;
            _targetDistance = Distance;
            Apply();
        }

        public void SetBounds(Bounds b)
        {
            _externalBounds = b;
            _hasExternalBounds = true;
        }

        public void CycleMode()
        {
            Mode = (CameraMode)(((int)Mode + 1) % 3);
        }

        public void SetMode(CameraMode m) => Mode = m;

        public void AdjustZoom(float delta)
        {
            // delta > 0 -> camera farther; delta < 0 -> closer.
            // Does NOT change Mode — works for Cinematic / Orbit / Manual all the same.
            ZoomMultiplier = Mathf.Clamp(ZoomMultiplier * Mathf.Pow(1.25f, delta), 0.2f, 6f);
            _targetDistance = _baseDistance * ZoomMultiplier;
        }

        public string ModeLabel
        {
            get
            {
                switch (Mode)
                {
                    case CameraMode.Manual: return "🎥 Manual";
                    case CameraMode.AutoRotate: return "🎥 Orbit";
                    case CameraMode.Cinematic: return "🎥 Cinematic";
                    default: return "🎥";
                }
            }
        }

        public void ResetView()
        {
            _pivot = _initialPivot;
            _yaw = _initialYaw;
            _pitch = _initialPitch;
            Distance = _baseDistance * ZoomMultiplier;
            _targetDistance = Distance;
            Mode = CameraMode.Cinematic;
            Apply();
        }

        private void Update()
        {
            bool overUI = IsPointerOverUI();

            // Rotation / pan are "intentional manual control" -> switch to Manual.
            // Zoom (scroll, +/-) is just a slider adjustment -> keep current Mode.
            bool intentionalDrag = false;
            if (!overUI)
            {
                if (Input.GetMouseButton(0))
                {
                    _yaw += Input.GetAxis("Mouse X") * RotateSpeed * Time.deltaTime;
                    _pitch -= Input.GetAxis("Mouse Y") * RotateSpeed * Time.deltaTime;
                    _pitch = Mathf.Clamp(_pitch, -85f, 85f);
                    intentionalDrag = true;
                }
                if (Input.GetMouseButton(1))
                {
                    Vector3 right = transform.right;
                    Vector3 up = transform.up;
                    float panScale = Distance * 0.05f;
                    _pivot -= right * Input.GetAxis("Mouse X") * PanSpeed * panScale;
                    _pivot -= up * Input.GetAxis("Mouse Y") * PanSpeed * panScale;
                    intentionalDrag = true;
                }
                float scroll = Input.GetAxis("Mouse ScrollWheel");
                if (Mathf.Abs(scroll) > 0.0001f)
                {
                    // Scroll adjusts the same ZoomMultiplier used by Cinematic.
                    AdjustZoom(scroll > 0 ? -0.6f : 0.6f);
                }
            }

            // Hotkeys: '[' / ']' adjust zoom (works in any mode, never breaks mode).
            if (Input.GetKeyDown(KeyCode.LeftBracket)) AdjustZoom(+1f);
            if (Input.GetKeyDown(KeyCode.RightBracket)) AdjustZoom(-1f);

            if (intentionalDrag) Mode = CameraMode.Manual;

            switch (Mode)
            {
                case CameraMode.Manual:
                    // Smoothly approach the target distance when user changed zoom.
                    Distance = Mathf.Lerp(Distance, _targetDistance, Time.deltaTime * 6f);
                    break;
                case CameraMode.AutoRotate:
                    _yaw += AutoRotateSpeed * Time.deltaTime;
                    Distance = Mathf.Lerp(Distance, _baseDistance * ZoomMultiplier, Time.deltaTime * CinematicDistanceSmooth);
                    break;
                case CameraMode.Cinematic:
                    UpdateCinematic();
                    break;
            }

            Apply();
        }

        private void UpdateCinematic()
        {
            Vector3 targetPivot = _hasExternalBounds
                ? _externalBounds.center
                : (Target != null ? Target.position : Vector3.zero);
            _pivot = Vector3.Lerp(_pivot, targetPivot, Time.deltaTime * CinematicPivotSmooth);

            _targetDistance = _baseDistance * ZoomMultiplier;
            Distance = Mathf.Lerp(Distance, _targetDistance, Time.deltaTime * CinematicDistanceSmooth);

            if (CinematicAutoRotate)
                _yaw += CinematicSlowRotateSpeed * Time.deltaTime;
        }

        private bool IsPointerOverUI()
        {
            if (_uiDocument == null)
            {
                var go = GameObject.Find("[UI]");
                if (go != null) _uiDocument = go.GetComponent<UIDocument>();
            }
            if (_uiDocument == null) return false;
            var root = _uiDocument.rootVisualElement;
            if (root == null || root.panel == null) return false;

            Vector2 mouse = Input.mousePosition;
            // Convert from screen (origin bottom-left) to panel coordinates (origin top-left).
            Vector2 panelPos = new Vector2(mouse.x, Screen.height - mouse.y);
            var picked = root.panel.Pick(panelPos);
            if (picked == null) return false;

            // Walk up the tree — if we hit an interactive element, block input.
            var v = picked;
            while (v != null)
            {
                if (v is Button || v is Slider || v is SliderInt || v is Toggle || v is TextField) return true;
                v = v.parent;
            }

            // Block input over visible HUD panels (top/bottom/telemetry).
            string[] blockingNames = { "Telemetry", "MainMenu", "Loading" };
            v = picked;
            while (v != null)
            {
                if (System.Array.IndexOf(blockingNames, v.name) >= 0) return true;
                if (v.ClassListContains("hud-top") || v.ClassListContains("hud-bottom") ||
                    v.ClassListContains("telemetry-panel") || v.ClassListContains("menu") ||
                    v.ClassListContains("loading"))
                    return true;
                v = v.parent;
            }
            return false;
        }

        private void Apply()
        {
            var rot = Quaternion.Euler(_pitch, _yaw, 0f);
            transform.position = _pivot + rot * (Vector3.back * Distance);
            transform.rotation = rot;
        }
    }
}
