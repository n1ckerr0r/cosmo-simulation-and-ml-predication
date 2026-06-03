#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using GravityVis.Bootstrap;

namespace GravityVis.EditorTools
{
    /// <summary>
    /// One-click setup: creates the Main scene with [AppBootstrap] and saves it.
    /// Menu: Tools > Gravity Vis > Create Main Scene
    /// </summary>
    public static class SceneSetupTool
    {
        [MenuItem("Tools/Gravity Vis/Create Main Scene")]
        public static void CreateMainScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            scene.name = "Main";

            var bootstrap = new GameObject("[AppBootstrap]");
            bootstrap.AddComponent<AppBootstrap>();

            var eventSystem = new GameObject("EventSystem");
            eventSystem.AddComponent<UnityEngine.EventSystems.EventSystem>();
            eventSystem.AddComponent<UnityEngine.EventSystems.StandaloneInputModule>();

            const string scenesDir = "Assets/Scenes";
            if (!AssetDatabase.IsValidFolder(scenesDir))
                AssetDatabase.CreateFolder("Assets", "Scenes");

            EditorSceneManager.SaveScene(scene, scenesDir + "/Main.unity");

            var buildScenes = new[] { new EditorBuildSettingsScene(scenesDir + "/Main.unity", true) };
            EditorBuildSettings.scenes = buildScenes;

            Debug.Log("[GravityVis] Main scene created at Assets/Scenes/Main.unity and added to Build Settings.");
        }

        [MenuItem("Tools/Gravity Vis/Open Main Scene")]
        public static void OpenMainScene()
        {
            const string path = "Assets/Scenes/Main.unity";
            if (System.IO.File.Exists(path))
                EditorSceneManager.OpenScene(path);
            else
                Debug.LogWarning($"Scene not found at {path}. Use 'Create Main Scene' first.");
        }
    }
}
#endif
