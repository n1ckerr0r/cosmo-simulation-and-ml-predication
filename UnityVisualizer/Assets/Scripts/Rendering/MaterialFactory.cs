using UnityEngine;

namespace GravityVis.Rendering
{
    public static class MaterialFactory
    {
        private static Shader _urpLit;
        private static Shader _urpUnlit;

        private static Shader UrpLit
        {
            get
            {
                if (_urpLit == null)
                {
                    _urpLit = Shader.Find("Universal Render Pipeline/Lit");
                    if (_urpLit == null) _urpLit = Shader.Find("Standard");
                }
                return _urpLit;
            }
        }

        private static Shader UrpUnlit
        {
            get
            {
                if (_urpUnlit == null)
                {
                    _urpUnlit = Shader.Find("Universal Render Pipeline/Unlit");
                    if (_urpUnlit == null) _urpUnlit = Shader.Find("Unlit/Color");
                }
                return _urpUnlit;
            }
        }

        public static Material CreateEmissiveBody(Color baseColor, Color hdrEmission)
        {
            var mat = new Material(UrpLit);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", baseColor);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", baseColor);
            if (mat.HasProperty("_EmissionColor")) mat.SetColor("_EmissionColor", hdrEmission);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 0.7f);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 0.1f);
            mat.EnableKeyword("_EMISSION");
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            return mat;
        }

        public static Material CreateUnlit(Color color)
        {
            var mat = new Material(UrpUnlit);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            return mat;
        }

        // Additive, unlit material — great for glow halos and trajectory lines:
        // contributions add up and feed bloom, alpha controls intensity.
        public static Material CreateAdditive(Color color)
        {
            var mat = new Material(UrpUnlit);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", color);
            mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            if (mat.HasProperty("_Surface")) mat.SetFloat("_Surface", 1f); // transparent
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.One); // additive
            mat.SetInt("_ZWrite", 0);
            return mat;
        }

        public static Material CreateTrailMaterial(Color hdrColor)
        {
            var mat = new Material(UrpUnlit);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", hdrColor);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", hdrColor);
            mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            mat.SetFloat("_Surface", 1f); // transparent
            mat.SetFloat("_Blend", 0f);   // alpha blend
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            return mat;
        }
    }
}
