using System;
using UnityEngine;
using UnityEngine.UIElements;
using GravityVis.Data;

namespace GravityVis.UI
{
    public sealed class MainMenuController
    {
        public event Action<ScenarioDescriptor> OnScenarioSelected;

        private readonly VisualElement _root;
        private readonly VisualElement _list;
        private ScenarioDescriptor _selected;

        public MainMenuController(VisualElement root)
        {
            _root = root;
            if (_root == null) return;
            _list = _root.Q<VisualElement>("ScenarioList");
            var launchBtn = _root.Q<Button>("LaunchButton");
            if (launchBtn != null)
                launchBtn.clicked += () =>
                {
                    if (_selected != null) OnScenarioSelected?.Invoke(_selected);
                };

            PopulateScenarios();
        }

        private void PopulateScenarios()
        {
            if (_list == null) return;
            _list.Clear();

            var scenarios = ScenarioCatalog.Discover();
            if (scenarios.Length == 0)
            {
                var empty = new Label("Нет данных в папке results/ml-prediction");
                empty.AddToClassList("scenario-meta");
                _list.Add(empty);
                _selected = null;
                return;
            }

            // Если ранее выбранный сценарий пропал из папки — сбрасываем выбор.
            if (_selected != null && Array.FindIndex(scenarios, x => x.Id == _selected.Id) < 0)
                _selected = null;

            foreach (var s in scenarios)
            {
                var card = new VisualElement();
                card.AddToClassList("scenario-card");

                var idLabel = new Label(s.Id);
                idLabel.AddToClassList("scenario-id");
                card.Add(idLabel);

                var nameLabel = new Label(s.DisplayName);
                nameLabel.AddToClassList("scenario-name");
                card.Add(nameLabel);

                var meta = new Label(s.BodyCount > 0 ? $"{s.BodyCount} тел" : "ML-сравнение");
                meta.AddToClassList("scenario-meta");
                card.Add(meta);

                card.RegisterCallback<ClickEvent>(_ =>
                {
                    foreach (var child in _list.Children())
                        child.RemoveFromClassList("scenario-card--selected");
                    card.AddToClassList("scenario-card--selected");
                    _selected = s;
                });

                _list.Add(card);
            }
        }

        public void Show()
        {
            if (_root == null) return;
            // Перечитываем папку при каждом показе меню — добавленный файл появится сразу.
            PopulateScenarios();
            _root.style.display = DisplayStyle.Flex;
        }
        public void Hide() { if (_root != null) _root.style.display = DisplayStyle.None; }
    }
}
