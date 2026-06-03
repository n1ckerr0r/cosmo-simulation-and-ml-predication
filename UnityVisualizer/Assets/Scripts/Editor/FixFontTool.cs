#if UNITY_EDITOR
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
using TMPro;

namespace GravityVis.EditorTools
{
    /// <summary>
    /// Brute-force font fixer for UI Toolkit:
    /// 1. Finds any TMP_FontAsset in the project.
    /// 2. Assigns it directly to PanelSettings (themeUss / fallback font fields).
    /// 3. Removes need for a runtime theme.
    /// Menu: Tools > Gravity Vis > Fix UI Font
    /// </summary>
    public static class FixFontTool
    {
        private const string PanelSettingsPath = "Assets/Resources/UI/PanelSettings.asset";

        [MenuItem("Tools/Gravity Vis/Fix UI Font")]
        public static void Run()
        {
            var panel = AssetDatabase.LoadAssetAtPath<PanelSettings>(PanelSettingsPath);
            if (panel == null)
            {
                EditorUtility.DisplayDialog("Fix UI Font",
                    $"PanelSettings not found at {PanelSettingsPath}.\n" +
                    "Create it: right-click in Resources/UI → Create → UI Toolkit → Panel Settings Asset.",
                    "OK");
                return;
            }

            // Step 1: ensure a TMP font asset exists.
            var fontAsset = FindAnyTmpFontAsset();
            if (fontAsset == null)
            {
                EditorUtility.DisplayDialog("Fix UI Font",
                    "Не найден ни один TMP_FontAsset в проекте.\n\n" +
                    "Сделай: Window → TextMeshPro → Import TMP Essential Resources.\n" +
                    "Потом снова запусти Tools → Gravity Vis → Fix UI Font.",
                    "OK");
                return;
            }
            Debug.Log($"[FixFont] Using font: {AssetDatabase.GetAssetPath(fontAsset)}");

            // Step 2: assign the TMP font directly to PanelSettings via SerializedObject.
            // PanelSettings has internal fields for fallback font:
            //   - m_TextSettings (in newer Unity)
            //   - or m_FontAsset (older)
            var so = new SerializedObject(panel);
            bool changed = false;

            // Try every plausible serialized field name.
            string[] candidates = { "m_FontAsset", "m_FallbackFontAsset", "m_DefaultFontAsset", "fontAsset", "fallbackFontAsset" };
            foreach (var name in candidates)
            {
                var p = so.FindProperty(name);
                if (p != null && p.propertyType == SerializedPropertyType.ObjectReference)
                {
                    p.objectReferenceValue = fontAsset;
                    changed = true;
                    Debug.Log($"[FixFont] Set {name} on PanelSettings.");
                }
            }

            // PanelTextSettings (Unity 6 path)
            var textSettingsProp = so.FindProperty("m_TextSettings");
            if (textSettingsProp != null && textSettingsProp.propertyType == SerializedPropertyType.ObjectReference)
            {
                var textSettings = textSettingsProp.objectReferenceValue as PanelTextSettings;
                if (textSettings == null)
                {
                    textSettings = ScriptableObject.CreateInstance<PanelTextSettings>();
                    AssetDatabase.CreateAsset(textSettings, "Assets/Resources/UI/PanelTextSettings.asset");
                    textSettingsProp.objectReferenceValue = textSettings;
                    changed = true;
                }
                var tso = new SerializedObject(textSettings);
                var defaultFont = tso.FindProperty("m_DefaultFontAsset");
                if (defaultFont != null)
                {
                    defaultFont.objectReferenceValue = fontAsset;
                    tso.ApplyModifiedProperties();
                    EditorUtility.SetDirty(textSettings);
                    Debug.Log("[FixFont] Set PanelTextSettings.m_DefaultFontAsset.");
                    changed = true;
                }
            }

            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(panel);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            if (changed)
            {
                EditorUtility.DisplayDialog("Fix UI Font",
                    "Готово! Шрифт назначен на PanelSettings.\nНажми Play.", "OK");
            }
            else
            {
                EditorUtility.DisplayDialog("Fix UI Font",
                    "Не удалось найти поле для шрифта в PanelSettings.\n" +
                    "Открой PanelSettings вручную, поле Theme Style Sheet → выбери UnityDefaultRuntimeTheme.",
                    "OK");
            }
        }

        private static TMP_FontAsset FindAnyTmpFontAsset()
        {
            // Prefer LiberationSans, then anything.
            string[] preferred = { "LiberationSans SDF", "LiberationSans", "Roboto-Regular SDF" };
            foreach (var name in preferred)
            {
                var guids = AssetDatabase.FindAssets($"{name} t:TMP_FontAsset");
                foreach (var g in guids)
                {
                    var path = AssetDatabase.GUIDToAssetPath(g);
                    var fa = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(path);
                    if (fa != null) return fa;
                }
            }

            // Fallback: any TMP_FontAsset.
            var anyGuids = AssetDatabase.FindAssets("t:TMP_FontAsset");
            if (anyGuids.Length > 0)
            {
                var path = AssetDatabase.GUIDToAssetPath(anyGuids[0]);
                return AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(path);
            }
            return null;
        }
    }
}
#endif
