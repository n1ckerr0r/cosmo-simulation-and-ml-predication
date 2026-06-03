using UnityEngine;
using UnityEngine.UIElements;
using GravityVis.Data;
using GravityVis.Simulation;

namespace GravityVis.UI
{
    public sealed class UIRoot : MonoBehaviour
    {
        private UIDocument _document;
        private MainMenuController _menu;
        private HudController _hud;
        private LoadingController _loading;

        private void Awake()
        {
            _document = gameObject.GetComponent<UIDocument>();
            if (_document == null) _document = gameObject.AddComponent<UIDocument>();

            var settings = Resources.Load<PanelSettings>("UI/PanelSettings");
            if (settings != null) _document.panelSettings = settings;
            else Debug.LogWarning("[UIRoot] PanelSettings not found at Resources/UI/PanelSettings — create one in Unity.");

            var visualTree = Resources.Load<VisualTreeAsset>("UI/AppRoot");
            if (visualTree != null) _document.visualTreeAsset = visualTree;
            else Debug.LogError("[UIRoot] AppRoot.uxml not found at Resources/UI/AppRoot.");
        }

        private void OnEnable()
        {
            if (_document == null) return;
            var root = _document.rootVisualElement;
            if (root == null)
            {
                StartCoroutine(WaitForRootAndInit());
                return;
            }
            InitControllers(root);
        }

        private System.Collections.IEnumerator WaitForRootAndInit()
        {
            while (_document.rootVisualElement == null) yield return null;
            InitControllers(_document.rootVisualElement);
        }

        private void InitControllers(VisualElement root)
        {
            if (_menu != null) return;

            var menuRoot = root.Q<VisualElement>("MainMenu");
            var hudRoot = root.Q<VisualElement>("HUD");
            var loadingRoot = root.Q<VisualElement>("Loading");

            _menu = new MainMenuController(menuRoot);
            _hud = new HudController(hudRoot);
            _loading = new LoadingController(loadingRoot);

            _menu.OnScenarioSelected += StartScenario;
            _hud.OnBackToMenu += ShowMenu;

            ShowMenu();
        }

        private void ShowMenu()
        {
            _menu?.Show();
            _hud?.Hide();
            _loading?.Hide();
        }

        private void StartScenario(ScenarioDescriptor desc)
        {
            _menu.Hide();
            _loading.Show();
            _loading.SetProgress(0f, $"Loading {desc.DisplayName}...");

            SimulationManager.Instance.LoadScenario(desc,
                onProgress: p => _loading.SetProgress(p, $"Loading {desc.DisplayName}... {Mathf.RoundToInt(p * 100)}%"),
                onComplete: () =>
                {
                    _loading.Hide();
                    _hud.BindScenario(desc);
                    _hud.Show();
                });
        }
    }
}
