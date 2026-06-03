using UnityEngine;

namespace GravityVis.Rendering
{
    public sealed class StarfieldBackground : MonoBehaviour
    {
        public int StarCount = 1500;
        public float Radius = 250f;
        public float MinSize = 0.05f;
        public float MaxSize = 0.35f;

        private ParticleSystem _ps;

        private void Awake()
        {
            _ps = gameObject.GetComponent<ParticleSystem>();
            if (_ps == null) _ps = gameObject.AddComponent<ParticleSystem>();
            ConfigurePS();
            EmitStars();
        }

        private void ConfigurePS()
        {
            var main = _ps.main;
            main.loop = false;
            main.playOnAwake = false;
            main.startLifetime = Mathf.Infinity;
            main.startSpeed = 0f;
            main.maxParticles = StarCount + 50;
            main.simulationSpace = ParticleSystemSimulationSpace.World;

            var emission = _ps.emission;
            emission.enabled = false;

            var shape = _ps.shape;
            shape.enabled = false;

            var renderer = _ps.GetComponent<ParticleSystemRenderer>();
            renderer.material = MaterialFactory.CreateTrailMaterial(new Color(1f, 1f, 1f, 1f) * 1.5f);
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
        }

        private void EmitStars()
        {
            var emit = new ParticleSystem.EmitParams();
            for (int i = 0; i < StarCount; i++)
            {
                Vector3 dir = Random.onUnitSphere;
                emit.position = dir * Radius;
                float size = Mathf.Lerp(MinSize, MaxSize, Mathf.Pow(Random.value, 3f));
                emit.startSize = size;
                float brightness = Random.Range(0.4f, 1f);
                float warm = Random.Range(0.85f, 1f);
                emit.startColor = new Color(brightness, brightness * warm, brightness * warm * warm, 1f);
                emit.startLifetime = Mathf.Infinity;
                _ps.Emit(emit, 1);
            }
        }
    }
}
