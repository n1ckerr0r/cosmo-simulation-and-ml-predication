using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace GravityVis.Data
{
    public static class SplitFileAssembler
    {
        public static IEnumerator LoadCsvAsync(string fullPath, System.Action<string> onDone)
        {
            string directCsv = Path.ChangeExtension(fullPath, ".csv");
            string asCsv = directCsv.EndsWith(".csv") ? directCsv : directCsv + ".csv";

            string text = null;
            yield return LoadFile(asCsv, t => text = t, isOptional: true);
            if (!string.IsNullOrEmpty(text))
            {
                onDone(text);
                yield break;
            }

            string partsDir = asCsv + ".parts";
            var sb = new StringBuilder();
            int i = 1;
            while (true)
            {
                string partPath = Path.Combine(partsDir, $"part{i:D3}");
                string part = null;
                bool missing = false;
                yield return LoadFile(partPath, t => part = t, isOptional: true, onMissing: () => missing = true);
                if (missing && i > 1) break;
                if (missing && i == 1)
                {
                    onDone(null);
                    yield break;
                }
                sb.Append(part);
                i++;
            }
            onDone(sb.ToString());
        }

        private static IEnumerator LoadFile(string path, System.Action<string> onText,
            bool isOptional = false, System.Action onMissing = null)
        {
            string url = ToUrl(path);
            using (var req = UnityWebRequest.Get(url))
            {
                yield return req.SendWebRequest();
                if (req.result != UnityWebRequest.Result.Success)
                {
                    if (isOptional) { onMissing?.Invoke(); yield break; }
                    Debug.LogError($"[SplitFileAssembler] Failed to load {path}: {req.error}");
                    yield break;
                }
                onText(req.downloadHandler.text);
            }
        }

        private static string ToUrl(string path)
        {
            if (path.Contains("://")) return path;
            return "file:///" + path.Replace("\\", "/");
        }
    }
}
