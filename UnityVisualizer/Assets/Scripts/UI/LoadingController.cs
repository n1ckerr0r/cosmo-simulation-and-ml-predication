using UnityEngine.UIElements;

namespace GravityVis.UI
{
    public sealed class LoadingController
    {
        private readonly VisualElement _root;
        private readonly Label _label;
        private readonly ProgressBar _bar;

        public LoadingController(VisualElement root)
        {
            _root = root;
            if (_root == null) return;
            _label = _root.Q<Label>("LoadingLabel");
            _bar = _root.Q<ProgressBar>("LoadingBar");
        }

        public void SetProgress(float p, string text)
        {
            if (_label != null) _label.text = text;
            if (_bar != null) _bar.value = p * 100f;
        }

        public void Show() { if (_root != null) _root.style.display = DisplayStyle.Flex; }
        public void Hide() { if (_root != null) _root.style.display = UnityEngine.UIElements.DisplayStyle.None; }
    }
}
