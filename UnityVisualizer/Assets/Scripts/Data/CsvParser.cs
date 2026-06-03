using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace GravityVis.Data
{
    public static class CsvParser
    {
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        public static SimulationData ParseModulation(string id, string displayName, TextReader reader)
        {
            var data = new SimulationData { Id = id, DisplayName = displayName };
            var headerLine = reader.ReadLine();
            if (headerLine == null) return data;

            var headers = headerLine.Split(',');
            var idx = BuildIndex(headers);

            var framesByStep = new SortedDictionary<int, List<BodyState>>();
            var bodyIds = new HashSet<int>();

            string line;
            while ((line = reader.ReadLine()) != null)
            {
                if (line.Length == 0) continue;
                var cols = line.Split(',');
                int step = ParseInt(cols[idx["step"]]);
                int body = ParseInt(cols[idx["body"]]);
                bodyIds.Add(body);

                var state = new BodyState
                {
                    BodyId = body,
                    Mass = ParseDouble(cols[idx["mass"]]),
                    Position = new Vector3(
                        ParseFloat(cols[idx["x"]]),
                        ParseFloat(cols[idx["y"]]),
                        ParseFloat(cols[idx["z"]])),
                    Velocity = new Vector3(
                        ParseFloat(cols[idx["vx"]]),
                        ParseFloat(cols[idx["vy"]]),
                        ParseFloat(cols[idx["vz"]])),
                    Acceleration = new Vector3(
                        ParseFloat(cols[idx["ax"]]),
                        ParseFloat(cols[idx["ay"]]),
                        ParseFloat(cols[idx["az"]])),
                    Speed = ParseDouble(cols[idx["speed"]]),
                    Energy = ParseDouble(cols[idx["energy"]]),
                    RadiusToCenter = idx.ContainsKey("radius_to_center")
                        ? ParseDouble(cols[idx["radius_to_center"]]) : 0.0,
                };

                if (!framesByStep.TryGetValue(step, out var list))
                {
                    list = new List<BodyState>(8);
                    framesByStep[step] = list;
                }
                list.Add(state);
            }

            data.BodyCount = bodyIds.Count;

            Vector3 com = Vector3.zero;
            float maxR = 0f;
            int sampleCount = 0;

            foreach (var kv in framesByStep)
            {
                var frame = new SimulationFrame
                {
                    Step = kv.Key,
                    Bodies = kv.Value.ToArray()
                };
                Array.Sort(frame.Bodies, (a, b) => a.BodyId.CompareTo(b.BodyId));
                data.Frames.Add(frame);

                if (sampleCount < 10)
                {
                    foreach (var b in frame.Bodies)
                    {
                        com += b.Position;
                        maxR = Mathf.Max(maxR, b.Position.magnitude);
                    }
                    sampleCount++;
                }
            }

            if (sampleCount > 0 && data.BodyCount > 0)
                data.CenterOfMass = com / (sampleCount * data.BodyCount);
            data.MaxRadius = Mathf.Max(maxR, 10f);

            return data;
        }

        /// <summary>
        /// Parses an ml-prediction CSV (step, body, x/y/z_modulation, x/y/z_prediction, error)
        /// into a single SimulationData. Each body's ground-truth (modulation) position drives
        /// <see cref="BodyState.Position"/>, while the ML-predicted position is carried alongside
        /// in <see cref="BodyState.MLPosition"/> so both can be rendered together for every body.
        /// Mass is filled with a default (ML CSVs don't store it).
        /// </summary>
        public static SimulationData ParseMLPrediction(string id, string displayName, TextReader reader)
        {
            var data = new SimulationData { Id = id, DisplayName = displayName, HasML = true };
            var headerLine = reader.ReadLine();
            if (headerLine == null) return data;

            var headers = headerLine.Split(',');
            var idx = BuildIndex(headers);

            var framesByStep = new SortedDictionary<int, List<BodyState>>();
            var bodyIds = new HashSet<int>();
            const double DefaultMass = 1e9;
            double maxError = 0.0;

            string line;
            while ((line = reader.ReadLine()) != null)
            {
                if (line.Length == 0) continue;
                var cols = line.Split(',');
                int step = ParseInt(cols[idx["step"]]);
                int body = ParseInt(cols[idx["body"]]);
                bodyIds.Add(body);

                var modPos = new Vector3(
                    ParseFloat(cols[idx["x_modulation"]]),
                    ParseFloat(cols[idx["y_modulation"]]),
                    ParseFloat(cols[idx["z_modulation"]]));

                var predPos = new Vector3(
                    ParseFloat(cols[idx["x_prediction"]]),
                    ParseFloat(cols[idx["y_prediction"]]),
                    ParseFloat(cols[idx["z_prediction"]]));

                double error = idx.ContainsKey("error") ? ParseDouble(cols[idx["error"]]) : 0.0;
                if (error > maxError) maxError = error;

                var state = new BodyState
                {
                    BodyId = body,
                    Mass = idx.ContainsKey("mass") ? ParseDouble(cols[idx["mass"]]) : DefaultMass,
                    Position = modPos,
                    Velocity = Vector3.zero,
                    Acceleration = Vector3.zero,
                    Speed = 0,
                    Energy = error,
                    RadiusToCenter = modPos.magnitude,
                    HasML = true,
                    MLPosition = predPos,
                    Error = error,
                };

                if (!framesByStep.TryGetValue(step, out var list))
                {
                    list = new List<BodyState>(8);
                    framesByStep[step] = list;
                }
                list.Add(state);
            }

            data.BodyCount = bodyIds.Count;
            data.MaxError = maxError;

            Vector3 com = Vector3.zero;
            float maxR = 0f;
            int sampleCount = 0;

            foreach (var kv in framesByStep)
            {
                var frame = new SimulationFrame
                {
                    Step = kv.Key,
                    Bodies = kv.Value.ToArray()
                };
                Array.Sort(frame.Bodies, (a, b) => a.BodyId.CompareTo(b.BodyId));
                data.Frames.Add(frame);

                if (sampleCount < 50)
                {
                    foreach (var b in frame.Bodies)
                    {
                        com += b.Position;
                        maxR = Mathf.Max(maxR, b.Position.magnitude);
                        maxR = Mathf.Max(maxR, b.MLPosition.magnitude);
                    }
                    sampleCount++;
                }
            }

            if (sampleCount > 0 && data.BodyCount > 0)
                data.CenterOfMass = com / (sampleCount * data.BodyCount);
            data.MaxRadius = Mathf.Max(maxR, 10f);

            return data;
        }

        private static Dictionary<string, int> BuildIndex(string[] headers)
        {
            var idx = new Dictionary<string, int>(headers.Length);
            for (int i = 0; i < headers.Length; i++)
                idx[headers[i].Trim()] = i;
            return idx;
        }

        private static int ParseInt(string s) => int.Parse(s, Inv);
        private static float ParseFloat(string s) => float.Parse(s, Inv);
        private static double ParseDouble(string s) => double.Parse(s, Inv);
    }
}
