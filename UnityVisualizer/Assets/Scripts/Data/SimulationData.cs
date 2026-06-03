using System.Collections.Generic;
using UnityEngine;

namespace GravityVis.Data
{
    public struct BodyState
    {
        public int BodyId;
        public double Mass;
        public Vector3 Position;
        public Vector3 Velocity;
        public Vector3 Acceleration;
        public double Speed;
        public double Energy;
        public double RadiusToCenter;

        // ML prediction data, carried per-body per-frame.
        // When HasML is true, MLPosition holds the ML-predicted position for this
        // body at this step and Error holds the distance error vs the modulation.
        public bool HasML;
        public Vector3 MLPosition;
        public double Error;
    }

    public sealed class SimulationFrame
    {
        public int Step;
        public BodyState[] Bodies;
    }

    public sealed class SimulationData
    {
        public string Id;
        public string DisplayName;
        public int BodyCount;
        public List<SimulationFrame> Frames = new List<SimulationFrame>();
        public Vector3 CenterOfMass;
        public float MaxRadius;

        // True when frames carry ML prediction data (loaded from ml-prediction CSVs).
        public bool HasML;
        public double MaxError;

        public int StepCount => Frames.Count;
    }
}
