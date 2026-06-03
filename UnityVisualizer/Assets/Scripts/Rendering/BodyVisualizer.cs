using System.Collections.Generic;
using UnityEngine;
using GravityVis.Data;

namespace GravityVis.Rendering
{
    public sealed class BodyVisualizer : MonoBehaviour
    {
        private readonly List<BodyInstance> _bodies = new List<BodyInstance>();
        private double _maxError = 1.0;
        private bool _mlVisible = true;
        private bool _realVisible = true;
        private bool _pathsVisible = false;
        private bool _clearTrailsNextFrame = false;

        public void SetMLVisible(bool visible)
        {
            _mlVisible = visible;
            // ML spheres/trails are shown/hidden in RenderFrame via MLBodyGO.SetActive;
            // here we just keep the ML trajectory line in sync.
            ApplyPathVisibility();
        }

        public void SetRealVisible(bool visible)
        {
            _realVisible = visible;
            foreach (var b in _bodies)
            {
                if (b.SphereRenderer != null) b.SphereRenderer.enabled = visible;
                if (b.Light != null) b.Light.enabled = visible;
                if (b.Trail != null) b.Trail.enabled = visible;
            }
            ApplyPathVisibility();
        }

        public void SetPathsVisible(bool visible)
        {
            _pathsVisible = visible;
            ApplyPathVisibility();
        }

        private void ApplyPathVisibility()
        {
            foreach (var b in _bodies)
            {
                if (b.PathLine != null) b.PathLine.enabled = _pathsVisible && _realVisible;
                if (b.MLPathLine != null) b.MLPathLine.enabled = _pathsVisible && _mlVisible;
            }
        }

        private sealed class BodyInstance
        {
            public int BodyId;
            public Transform Root;
            public MeshRenderer SphereRenderer;
            public Light Light;
            public TrailRenderer Trail;

            public GameObject MLBodyGO;
            public Transform MLBody;
            public TrailRenderer MLTrail;
            public LineRenderer ErrorLine;

            public LineRenderer PathLine;    // full ground-truth trajectory
            public LineRenderer MLPathLine;  // full ML-predicted trajectory

            public float Radius;
        }

        public void Build(SimulationData data)
        {
            ClearChildren();
            _bodies.Clear();
            if (data == null) return;
            _maxError = data.MaxError > 0 ? data.MaxError : 1.0;

            float massMin = float.MaxValue, massMax = float.MinValue;
            if (data.Frames.Count > 0)
            {
                foreach (var b in data.Frames[0].Bodies)
                {
                    float m = (float)System.Math.Log10(System.Math.Max(1.0, b.Mass));
                    if (m < massMin) massMin = m;
                    if (m > massMax) massMax = m;
                }
            }

            for (int i = 0; i < data.BodyCount; i++)
            {
                var b = data.Frames[0].Bodies[i];
                var root = new GameObject($"Body_{b.BodyId}").transform;
                root.SetParent(transform, false);
                // Place the body at its start position BEFORE the trail is created,
                // otherwise the trail records a streak from the world origin (the sun)
                // out to the body on the first frame.
                root.position = b.Position;

                var sphereGO = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                Destroy(sphereGO.GetComponent<Collider>());
                sphereGO.transform.SetParent(root, false);

                // Size scales with mass (log). We map over a window that is at least
                // ~2.5 decades wide, so near-equal masses (e.g. a balanced binary) look
                // near-equal in size, and only order-of-magnitude differences (star vs
                // planet) produce a big visual gap. Floor keeps light bodies visible.
                float logMass = (float)System.Math.Log10(System.Math.Max(1.0, b.Mass));
                float center = 0.5f * (massMin + massMax);
                float halfSpan = Mathf.Max((massMax - massMin) * 0.5f, 1.25f);
                float t = Mathf.Clamp01(Mathf.InverseLerp(center - halfSpan, center + halfSpan, logMass));
                float massRadius = Mathf.Lerp(1.3f, 7.0f, t);

                // Don't let a body swallow a close neighbour's orbit (critical for the
                // Sun+Planet+Moon case, where the moon orbits the planet at ~0.7 while a
                // mass-only radius would be ~5). Cap by the distance to the nearest body
                // at the start; heavier bodies are allowed a larger share of that gap.
                float nnDist0 = NearestNeighborDistance(data.Frames[0].Bodies, i);
                float cap = 0.6f * nnDist0 * Mathf.Lerp(0.4f, 1.0f, t);
                float radius = Mathf.Max(0.08f, Mathf.Min(massRadius, cap));
                sphereGO.transform.localScale = Vector3.one * radius;

                var baseCol = BodyPalette.BaseColor(b.BodyId);
                var hdrCol = BodyPalette.HdrColor(b.BodyId);
                var mat = MaterialFactory.CreateEmissiveBody(baseCol, hdrCol);
                var sphereRenderer = sphereGO.GetComponent<MeshRenderer>();
                sphereRenderer.sharedMaterial = mat;

                bool isStar = t > 0.85f;

                var lightGO = new GameObject("Light");
                lightGO.transform.SetParent(root, false);
                var light = lightGO.AddComponent<Light>();
                light.type = LightType.Point;
                light.color = baseCol;
                light.intensity = Mathf.Lerp(0.8f, 2.2f, t);
                light.range = Mathf.Lerp(8f, 20f, t);
                light.renderMode = LightRenderMode.ForceVertex;

                var trailGO = new GameObject("Trail");
                trailGO.transform.SetParent(root, false);
                var trail = trailGO.AddComponent<TrailRenderer>();
                trail.time = isStar ? 0.5f : 2.5f;
                trail.startWidth = isStar ? 0.0f : radius * 0.35f;
                trail.endWidth = 0.01f;
                trail.minVertexDistance = 0.1f;
                trail.material = MaterialFactory.CreateTrailMaterial(hdrCol);
                var grad = new Gradient();
                grad.SetKeys(
                    new[] { new GradientColorKey(baseCol, 0f), new GradientColorKey(baseCol, 1f) },
                    new[] { new GradientAlphaKey(0.95f, 0f), new GradientAlphaKey(0f, 1f) });
                trail.colorGradient = grad;
                trail.emitting = !isStar;

                // ===== ML body (separate root, moves independently) =====
                var mlGO = new GameObject($"MLBody_{b.BodyId}");
                mlGO.transform.SetParent(transform, false);

                var mlSphereGO = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                Destroy(mlSphereGO.GetComponent<Collider>());
                mlSphereGO.transform.SetParent(mlGO.transform, false);
                mlSphereGO.transform.localScale = Vector3.one * radius;

                // ML "ghost" gets a cyan accent (not white — white made it blend with
                // the real body). The body keeps its own hue, so ML bodies are still
                // distinguishable from each other, but clearly read as the prediction.
                var mlAccent = new Color(0.25f, 0.9f, 1.0f);
                var mlBaseCol = Color.Lerp(baseCol, mlAccent, 0.4f);
                var mlHdrCol = new Color(mlBaseCol.r, mlBaseCol.g, mlBaseCol.b, 1f) * (BodyPalette.Intensity(b.BodyId) * 0.9f);
                var mlMat = MaterialFactory.CreateEmissiveBody(mlBaseCol, mlHdrCol);
                mlSphereGO.GetComponent<MeshRenderer>().sharedMaterial = mlMat;

                var mlTrailGO = new GameObject("MLTrail");
                mlTrailGO.transform.SetParent(mlGO.transform, false);
                var mlTrail = mlTrailGO.AddComponent<TrailRenderer>();
                mlTrail.time = isStar ? 0.5f : 2.5f;
                mlTrail.startWidth = isStar ? 0.0f : radius * 0.25f;
                mlTrail.endWidth = 0.01f;
                mlTrail.minVertexDistance = 0.1f;
                mlTrail.material = MaterialFactory.CreateTrailMaterial(mlHdrCol);
                var mlGrad = new Gradient();
                mlGrad.SetKeys(
                    new[] { new GradientColorKey(mlBaseCol, 0f), new GradientColorKey(mlBaseCol, 1f) },
                    new[] { new GradientAlphaKey(0.7f, 0f), new GradientAlphaKey(0f, 1f) });
                mlTrail.colorGradient = mlGrad;
                mlTrail.emitting = !isStar;

                mlGO.SetActive(false);

                // ErrorLine connects real <-> ML position (world-space).
                var lineGO = new GameObject($"ErrorLine_{b.BodyId}");
                lineGO.transform.SetParent(transform, false);
                var line = lineGO.AddComponent<LineRenderer>();
                line.useWorldSpace = true;
                line.startWidth = 0.08f;
                line.endWidth = 0.08f;
                line.material = MaterialFactory.CreateUnlit(Color.green);
                line.positionCount = 2;
                line.enabled = false;
                line.alignment = LineAlignment.View;
                line.numCapVertices = 2;

                // Full trajectory lines (built once from all frames, toggled on demand).
                var pathLine = CreatePathLine($"Path_{b.BodyId}", baseCol,
                    Mathf.Max(0.05f, radius * 0.06f), 0.55f, data, i, useML: false);
                LineRenderer mlPathLine = null;
                if (data.HasML)
                {
                    mlPathLine = CreatePathLine($"MLPath_{b.BodyId}", mlBaseCol,
                        Mathf.Max(0.05f, radius * 0.06f), 0.45f, data, i, useML: true);
                }

                var instance = new BodyInstance
                {
                    BodyId = b.BodyId,
                    Root = root,
                    SphereRenderer = sphereRenderer,
                    Light = light,
                    Trail = trail,
                    MLBodyGO = mlGO,
                    MLBody = mlGO.transform,
                    MLTrail = mlTrail,
                    ErrorLine = line,
                    PathLine = pathLine,
                    MLPathLine = mlPathLine,
                    Radius = radius,
                };
                _bodies.Add(instance);
            }

            // Apply current toggle states to the freshly built bodies.
            SetRealVisible(_realVisible);
            ApplyPathVisibility();

            // Drop any trail history accumulated during construction on the next frame.
            _clearTrailsNextFrame = true;
        }

        private LineRenderer CreatePathLine(string name, Color color, float width,
            float alpha, SimulationData data, int bodyIndex, bool useML)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var lr = go.AddComponent<LineRenderer>();
            lr.useWorldSpace = true;
            lr.widthMultiplier = width;
            lr.numCornerVertices = 2;
            lr.numCapVertices = 1;
            lr.alignment = LineAlignment.View;
            lr.textureMode = LineTextureMode.Stretch;
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            lr.receiveShadows = false;
            lr.material = MaterialFactory.CreateAdditive(color);

            // Sample the whole trajectory, striding so very long sims stay light.
            int frameCount = data.Frames.Count;
            int stride = Mathf.Max(1, frameCount / 3000);
            var pts = new List<Vector3>(frameCount / stride + 2);
            for (int f = 0; f < frameCount; f += stride)
            {
                var bodies = data.Frames[f].Bodies;
                if (bodyIndex >= bodies.Length) continue;
                pts.Add(useML ? bodies[bodyIndex].MLPosition : bodies[bodyIndex].Position);
            }
            if (frameCount > 0)
            {
                var last = data.Frames[frameCount - 1].Bodies;
                if (bodyIndex < last.Length)
                    pts.Add(useML ? last[bodyIndex].MLPosition : last[bodyIndex].Position);
            }

            lr.positionCount = pts.Count;
            lr.SetPositions(pts.ToArray());

            var col = new Color(color.r, color.g, color.b, alpha);
            var g = new Gradient();
            g.SetKeys(
                new[] { new GradientColorKey(col, 0f), new GradientColorKey(col, 1f) },
                new[] { new GradientAlphaKey(alpha, 0f), new GradientAlphaKey(alpha, 1f) });
            lr.colorGradient = g;
            lr.enabled = false;
            return lr;
        }

        public void RenderFrame(SimulationFrame frame, SimulationFrame nextFrame, float t)
        {
            if (frame == null) return;
            for (int i = 0; i < _bodies.Count && i < frame.Bodies.Length; i++)
            {
                var instance = _bodies[i];
                var b = frame.Bodies[i];

                bool hasNext = nextFrame != null && i < nextFrame.Bodies.Length;

                // Ground-truth (modulation) position.
                Vector3 p = b.Position;
                if (hasNext) p = Vector3.Lerp(b.Position, nextFrame.Bodies[i].Position, t);
                instance.Root.position = p;

                // Per-body ML-predicted position, carried inside the same frame.
                if (b.HasML && _mlVisible)
                {
                    Vector3 mlP = b.MLPosition;
                    if (hasNext && nextFrame.Bodies[i].HasML)
                        mlP = Vector3.Lerp(b.MLPosition, nextFrame.Bodies[i].MLPosition, t);

                    if (!instance.MLBodyGO.activeSelf)
                    {
                        instance.MLBodyGO.SetActive(true);
                        // Snap the ML trail to the new starting position to avoid a long line from origin.
                        if (instance.MLTrail != null) instance.MLTrail.Clear();
                    }
                    instance.MLBody.position = mlP;

                    // Error line only makes sense when both real and ML are visible.
                    bool showError = _realVisible;
                    instance.ErrorLine.enabled = showError;
                    if (showError)
                    {
                        instance.ErrorLine.SetPosition(0, p);
                        instance.ErrorLine.SetPosition(1, mlP);
                        var c = BodyPalette.ErrorColor(b.Error, _maxError);
                        instance.ErrorLine.startColor = c;
                        instance.ErrorLine.endColor = c;
                    }
                }
                else
                {
                    if (instance.MLBodyGO.activeSelf) instance.MLBodyGO.SetActive(false);
                    instance.ErrorLine.enabled = false;
                }
            }

            // First frame after a (re)build: wipe trail history so no streak from origin.
            if (_clearTrailsNextFrame)
            {
                foreach (var bb in _bodies)
                {
                    if (bb.Trail != null) bb.Trail.Clear();
                    if (bb.MLTrail != null) bb.MLTrail.Clear();
                }
                _clearTrailsNextFrame = false;
            }
        }

        public void ResetTrails()
        {
            foreach (var b in _bodies)
            {
                if (b.Trail != null) b.Trail.Clear();
                if (b.MLTrail != null) b.MLTrail.Clear();
            }
            // Also clear again next frame, after bodies snap back to the start position.
            _clearTrailsNextFrame = true;
        }

        public bool TryGetCurrentBounds(out Bounds bounds)
        {
            bounds = default;
            if (_bodies.Count == 0) return false;
            bool first = true;
            foreach (var b in _bodies)
            {
                if (b.Root == null) continue;
                if (first) { bounds = new Bounds(b.Root.position, Vector3.zero); first = false; }
                else bounds.Encapsulate(b.Root.position);

                if (b.MLBodyGO != null && b.MLBodyGO.activeSelf)
                    bounds.Encapsulate(b.MLBody.position);
            }
            return !first;
        }

        private static float NearestNeighborDistance(BodyState[] bodies, int i)
        {
            float best = float.MaxValue;
            Vector3 pi = bodies[i].Position;
            for (int j = 0; j < bodies.Length; j++)
            {
                if (j == i) continue;
                float d = Vector3.Distance(pi, bodies[j].Position);
                if (d < best) best = d;
            }
            return best == float.MaxValue ? 1000f : best;
        }

        private void ClearChildren()
        {
            for (int i = transform.childCount - 1; i >= 0; i--)
                Destroy(transform.GetChild(i).gameObject);
        }
    }
}
