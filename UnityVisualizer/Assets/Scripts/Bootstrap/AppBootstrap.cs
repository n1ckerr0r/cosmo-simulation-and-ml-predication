using UnityEngine;
using UnityEngine.Rendering;
using GravityVis.Data;
using GravityVis.Simulation;
using GravityVis.Rendering;
using GravityVis.CameraCtrl;
using GravityVis.UI;

namespace GravityVis.Bootstrap
{
    /// <summary>
    /// Builds the entire scene programmatically: camera, lights, root objects, UI.
    /// Avoids the need to hand-author a Unity .unity scene file.
    /// Attach to one empty GameObject placed in an otherwise empty scene.
    /// </summary>
    [DefaultExecutionOrder(-100)]
    public sealed class AppBootstrap : MonoBehaviour
    {
        private void Awake()
        {
            EnsureDataLoader();
            EnsureCamera();
            EnsurePostFx();
            EnsureStarfield();
            EnsureSimulationRoot();
            EnsureUI();
        }

        private void EnsurePostFx()
        {
            if (GameObject.Find("[PostFX]") != null) return;

            var go = new GameObject("[PostFX]");
            var volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 10f;

            var profile = ScriptableObject.CreateInstance<VolumeProfile>();

            // Bloom makes the HDR-emissive bodies, halos and trails glow.
            var bloom = profile.Add<UnityEngine.Rendering.Universal.Bloom>(true);
            bloom.intensity.overrideState = true; bloom.intensity.value = 1.1f;
            bloom.threshold.overrideState = true; bloom.threshold.value = 0.85f;
            bloom.scatter.overrideState = true; bloom.scatter.value = 0.72f;
            bloom.tint.overrideState = true; bloom.tint.value = new Color(0.9f, 0.95f, 1f);

            // Filmic tonemapping keeps bright cores from clipping to flat white.
            var tone = profile.Add<UnityEngine.Rendering.Universal.Tonemapping>(true);
            tone.mode.overrideState = true;
            tone.mode.value = UnityEngine.Rendering.Universal.TonemappingMode.ACES;

            // Subtle vignette focuses attention toward the centre.
            var vignette = profile.Add<UnityEngine.Rendering.Universal.Vignette>(true);
            vignette.intensity.overrideState = true; vignette.intensity.value = 0.28f;
            vignette.smoothness.overrideState = true; vignette.smoothness.value = 0.5f;

            volume.profile = profile;
        }

        private void EnsureDataLoader()
        {
            if (DataLoader.Instance != null) return;
            var go = new GameObject("[DataLoader]");
            go.AddComponent<DataLoader>();
        }

        private void EnsureCamera()
        {
            if (UnityEngine.Camera.main != null) return;
            var camGO = new GameObject("MainCamera");
            camGO.tag = "MainCamera";
            var cam = camGO.AddComponent<UnityEngine.Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.black;
            cam.nearClipPlane = 0.05f;
            cam.farClipPlane = 1000f;
            cam.allowHDR = true;
            var camData = camGO.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
            camData.renderPostProcessing = true;
            cam.fieldOfView = 55f;

            camGO.AddComponent<AudioListener>();

            var orbit = camGO.AddComponent<OrbitCameraController>();
            orbit.Distance = 90f;
        }

        private void EnsureStarfield()
        {
            if (GameObject.Find("[Starfield]") != null) return;
            var go = new GameObject("[Starfield]");
            go.AddComponent<StarfieldBackground>();
        }

        private void EnsureSimulationRoot()
        {
            if (SimulationManager.Instance != null) return;

            var simGO = new GameObject("[SimulationManager]");
            var sim = simGO.AddComponent<SimulationManager>();

            var bodiesRoot = new GameObject("[Bodies]");
            var visualizer = bodiesRoot.AddComponent<BodyVisualizer>();
            sim.BodyVisualizer = visualizer;

            var camera = UnityEngine.Camera.main;
            if (camera != null)
            {
                var orbit = camera.GetComponent<OrbitCameraController>();
                if (orbit != null) orbit.SetTarget(bodiesRoot.transform);
            }

            var ambGO = new GameObject("[AmbientLight]");
            var ambLight = ambGO.AddComponent<Light>();
            ambLight.type = LightType.Directional;
            ambLight.intensity = 0.15f;
            ambLight.color = new Color(0.5f, 0.6f, 1f);
            ambGO.transform.rotation = Quaternion.Euler(45f, -30f, 0f);

            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.05f, 0.05f, 0.1f);
            RenderSettings.fog = false;
            RenderSettings.skybox = null;
            RenderSettings.defaultReflectionMode = UnityEngine.Rendering.DefaultReflectionMode.Custom;
        }

        private void EnsureUI()
        {
            if (GameObject.Find("[UI]") != null) return;
            var ui = new GameObject("[UI]");
            ui.AddComponent<UIRoot>();
        }
    }
}
