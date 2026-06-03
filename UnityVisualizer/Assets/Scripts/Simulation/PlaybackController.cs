using System;
using UnityEngine;
using GravityVis.Data;

namespace GravityVis.Simulation
{
    public enum PlaybackState { Stopped, Playing, Paused }

    public sealed class PlaybackController
    {
        private SimulationData _data;
        private float _frameAccumulator;
        private int _currentStep;
        private float _speedMultiplier = 1f;
        private const float BaseStepsPerSecond = 60f;

        public bool Loop { get; set; } = true;
        public PlaybackState State { get; private set; } = PlaybackState.Stopped;
        public float Speed
        {
            get => _speedMultiplier;
            set => _speedMultiplier = Mathf.Clamp(value, 0.05f, 50f);
        }

        public int StepCount => _data?.StepCount ?? 0;
        public int CurrentStep => _currentStep;
        public float Normalized => StepCount <= 1 ? 0f : (float)_currentStep / (StepCount - 1);
        public SimulationData Data => _data;

        public event Action<int> OnStepChanged;
        public event Action OnLoopReset;
        public event Action<PlaybackState> OnStateChanged;

        public void Load(SimulationData data)
        {
            _data = data;
            _currentStep = 0;
            _frameAccumulator = 0f;
            SetState(PlaybackState.Stopped);
            OnStepChanged?.Invoke(_currentStep);
        }

        public void Play()
        {
            if (_data == null || _data.StepCount == 0) return;
            SetState(PlaybackState.Playing);
        }

        public void Pause() => SetState(PlaybackState.Paused);

        public void Stop()
        {
            // Stop halts on the current frame. Use Restart() to go back to step 0.
            SetState(PlaybackState.Stopped);
            _frameAccumulator = 0f;
            OnStepChanged?.Invoke(_currentStep);
        }

        public void Restart()
        {
            _currentStep = 0;
            _frameAccumulator = 0f;
            OnStepChanged?.Invoke(_currentStep);
            Play();
        }

        public void ScrubTo(float normalized)
        {
            if (_data == null) return;
            normalized = Mathf.Clamp01(normalized);
            _currentStep = Mathf.RoundToInt(normalized * (StepCount - 1));
            _frameAccumulator = 0f;
            OnStepChanged?.Invoke(_currentStep);
        }

        public void Tick(float deltaTime)
        {
            if (State != PlaybackState.Playing || _data == null) return;
            _frameAccumulator += deltaTime * BaseStepsPerSecond * _speedMultiplier;
            int advance = (int)_frameAccumulator;
            if (advance <= 0) return;
            _frameAccumulator -= advance;

            int next = _currentStep + advance;
            if (next >= StepCount - 1)
            {
                if (Loop)
                {
                    _currentStep = next % Mathf.Max(1, StepCount);
                    OnLoopReset?.Invoke();
                }
                else
                {
                    _currentStep = StepCount - 1;
                    SetState(PlaybackState.Paused);
                }
            }
            else
            {
                _currentStep = next;
            }
            OnStepChanged?.Invoke(_currentStep);
        }

        public bool TryGetInterpolatedFrame(out SimulationFrame frame, out float t)
        {
            frame = null;
            t = 0f;
            if (_data == null || _data.StepCount == 0) return false;
            int i = Mathf.Clamp(_currentStep, 0, _data.StepCount - 1);
            frame = _data.Frames[i];
            t = Mathf.Clamp01(_frameAccumulator);
            return true;
        }

        public SimulationFrame GetFrameAt(int step)
        {
            if (_data == null || _data.StepCount == 0) return null;
            return _data.Frames[Mathf.Clamp(step, 0, _data.StepCount - 1)];
        }

        public SimulationFrame GetNextFrame()
        {
            if (_data == null || _data.StepCount == 0) return null;
            int next = Mathf.Min(_currentStep + 1, _data.StepCount - 1);
            return _data.Frames[next];
        }

        private void SetState(PlaybackState s)
        {
            if (State == s) return;
            State = s;
            OnStateChanged?.Invoke(s);
        }
    }
}
