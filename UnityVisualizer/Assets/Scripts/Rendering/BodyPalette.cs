using UnityEngine;

namespace GravityVis.Rendering
{
    public static class BodyPalette
    {
        private static readonly (Color color, float intensity)[] Palette =
        {
            (new Color(1.0f, 0.96f, 0.75f), 3.0f),  // 0 — star (yellow-white)
            (new Color(0.0f, 0.75f, 1.0f),  2.5f),  // 1 — cyan
            (new Color(1.0f, 0.42f, 0.0f),  2.5f),  // 2 — orange
            (new Color(0.75f, 0.0f, 1.0f),  2.0f),  // 3 — violet
            (new Color(0.0f, 1.0f, 0.50f),  2.0f),  // 4 — green
            (new Color(1.0f, 0.0f, 0.50f),  2.0f),  // 5 — pink
            (new Color(0.0f, 1.0f, 1.0f),   2.0f),  // 6 — turquoise
            (new Color(1.0f, 0.13f, 0.0f),  2.0f),  // 7 — red
        };

        public static Color BaseColor(int bodyId) => Palette[bodyId % Palette.Length].color;
        public static float Intensity(int bodyId) => Palette[bodyId % Palette.Length].intensity;
        public static Color HdrColor(int bodyId)
        {
            var c = BaseColor(bodyId);
            float i = Intensity(bodyId);
            return new Color(c.r * i, c.g * i, c.b * i, 1f);
        }

        public static Color ErrorColor(double err, double maxErr)
        {
            if (maxErr <= 0) return Color.green;
            float t = Mathf.Clamp01((float)(err / maxErr));
            if (t < 0.5f) return Color.Lerp(Color.green, Color.yellow, t * 2f);
            return Color.Lerp(Color.yellow, Color.red, (t - 0.5f) * 2f);
        }
    }
}
