using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace GravityVis.Data
{
    public sealed class ScenarioDescriptor
    {
        public string Id;
        public string DisplayName;
        public int BodyCount;       // 0 = неизвестно заранее (считается при загрузке)
        public string CsvFileName;
    }

    public static class ScenarioCatalog
    {
        // Дружелюбные названия и число тел для встроенных сценариев (по числовому id).
        // Для остальных файлов имя берётся из имени файла.
        private static readonly Dictionary<string, KnownScenario> Known =
            new Dictionary<string, KnownScenario>
        {
            { "001", new KnownScenario("Binary Inward Spiral",       2) },
            { "002", new KnownScenario("Binary Collision",           2) },
            { "003", new KnownScenario("Massive Flyby Perturbation", 3) },
            { "004", new KnownScenario("Sun + Two Planets",          3) },
            { "005", new KnownScenario("Sun + Seven Planets",        8) },
            { "006", new KnownScenario("Sun + Planet + Moon",        3) },
        };

        private struct KnownScenario
        {
            public string Name;
            public int Bodies;
            public KnownScenario(string name, int bodies) { Name = name; Bodies = bodies; }
        }

        // Папка-источник: положи сюда *.csv (формат prediction_comparison) — и сценарий
        // появится в списке автоматически, без правки кода.
        public static string SourceDir =>
            Path.Combine(Application.streamingAssetsPath, "results", "ml-prediction");

        /// <summary>
        /// Сканирует папку-источник и строит список сценариев из найденных CSV.
        /// Поддерживает как обычные .csv, так и сплит-форму (директория .csv.parts).
        /// Каждый сценарий грузит ml-prediction CSV, где есть И реальные (modulation),
        /// И предсказанные (prediction) колонки для каждого тела.
        /// </summary>
        public static ScenarioDescriptor[] Discover()
        {
            var result = new List<ScenarioDescriptor>();
            string dir = SourceDir;
            if (!Directory.Exists(dir)) return result.ToArray();

            var csvNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            // Обычные .csv в папке.
            foreach (var path in Directory.GetFiles(dir, "*.csv"))
                csvNames.Add(Path.GetFileName(path));

            // Сплит-файлы, лежащие только как директория "<имя>.csv.parts".
            foreach (var partsDir in Directory.GetDirectories(dir, "*.csv.parts"))
            {
                string name = Path.GetFileName(partsDir);
                name = name.Substring(0, name.Length - ".parts".Length); // -> "<имя>.csv"
                csvNames.Add(name);
            }

            foreach (var csvName in csvNames)
            {
                string full = Path.Combine(dir, csvName);
                // Если файл читается напрямую — проверяем формат по заголовку и
                // пропускаем неподходящие (сырые датасеты и т.п.), чтобы не ломать загрузку.
                if (File.Exists(full) && !HasPredictionHeader(full))
                    continue;
                result.Add(DescribeFile(csvName));
            }

            result.Sort((a, b) => string.CompareOrdinal(a.Id, b.Id));
            return result.ToArray();
        }

        private static readonly string[] RequiredColumns =
        {
            "step", "body",
            "x_modulation", "y_modulation", "z_modulation",
            "x_prediction", "y_prediction", "z_prediction",
        };

        private static bool HasPredictionHeader(string fullPath)
        {
            try
            {
                string header;
                using (var sr = new StreamReader(fullPath))
                    header = sr.ReadLine();
                if (string.IsNullOrEmpty(header)) return false;

                var cols = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var c in header.Split(',')) cols.Add(c.Trim());

                foreach (var need in RequiredColumns)
                    if (!cols.Contains(need)) return false;
                return true;
            }
            catch
            {
                // Не удалось прочитать заголовок (напр. сплит-форма) — не блокируем.
                return true;
            }
        }

        private static ScenarioDescriptor DescribeFile(string csvFileName)
        {
            string baseName = csvFileName;
            if (baseName.EndsWith(".csv", StringComparison.OrdinalIgnoreCase))
                baseName = baseName.Substring(0, baseName.Length - 4);

            // Отбрасываем привычный суффикс проекта для аккуратного имени.
            const string suffix = "_prediction_comparison";
            if (baseName.EndsWith(suffix, StringComparison.OrdinalIgnoreCase))
                baseName = baseName.Substring(0, baseName.Length - suffix.Length);

            // Ведущий числовой id, напр. "007_my_system" -> id "007", остаток "my_system".
            string id = baseName;
            string rest = baseName;
            int us = baseName.IndexOf('_');
            if (us > 0 && IsAllDigits(baseName.Substring(0, us)))
            {
                id = baseName.Substring(0, us);
                rest = baseName.Substring(us + 1);
            }
            else if (IsAllDigits(baseName))
            {
                id = baseName;
                rest = "";
            }

            string display;
            int bodyCount = 0;
            if (Known.TryGetValue(id, out var known))
            {
                display = known.Name;
                bodyCount = known.Bodies;
            }
            else
            {
                display = Humanize(string.IsNullOrEmpty(rest) ? baseName : rest);
            }

            return new ScenarioDescriptor
            {
                Id = id,
                DisplayName = display,
                BodyCount = bodyCount,
                CsvFileName = csvFileName,
            };
        }

        private static bool IsAllDigits(string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            foreach (char c in s) if (!char.IsDigit(c)) return false;
            return true;
        }

        private static string Humanize(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return raw;
            var words = raw.Replace('_', ' ').Replace('-', ' ').Split(' ');
            for (int i = 0; i < words.Length; i++)
            {
                if (words[i].Length == 0) continue;
                words[i] = char.ToUpper(words[i][0]) +
                           (words[i].Length > 1 ? words[i].Substring(1) : string.Empty);
            }
            return string.Join(" ", words);
        }
    }

    public sealed class DataLoader : MonoBehaviour
    {
        public static DataLoader Instance { get; private set; }

        private readonly Dictionary<string, SimulationData> _cache = new Dictionary<string, SimulationData>();

        public string MLRoot => Path.Combine(Application.streamingAssetsPath, "results", "ml-prediction");

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
        }

        public IEnumerator LoadScenarioAsync(ScenarioDescriptor desc,
            System.Action<float> onProgress,
            System.Action<SimulationData> onDone)
        {
            string cacheKey = desc.Id;
            if (_cache.TryGetValue(cacheKey, out var cached))
            {
                onDone(cached);
                yield break;
            }

            onProgress?.Invoke(0.05f);

            string fullPath = Path.Combine(MLRoot, desc.CsvFileName);

            string csvText = null;
            yield return SplitFileAssembler.LoadCsvAsync(fullPath, t => csvText = t);
            onProgress?.Invoke(0.7f);

            SimulationData sim = null;
            if (!string.IsNullOrEmpty(csvText))
            {
                using (var sr = new StringReader(csvText))
                {
                    sim = CsvParser.ParseMLPrediction(desc.Id, desc.DisplayName, sr);
                }
                if (sim != null) _cache[cacheKey] = sim;
            }
            else
            {
                Debug.LogError($"[DataLoader] Failed to load {fullPath}");
            }

            onProgress?.Invoke(1f);
            onDone(sim);
        }
    }
}
