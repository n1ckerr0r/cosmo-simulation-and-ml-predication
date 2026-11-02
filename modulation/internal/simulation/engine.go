package simulation

import "github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"

// Engine holds the mutable body state and the time step used to run a simulation.
type Engine struct {
	Bodies []physics.Body
	Dt     float64
}

// NewEngine creates a simulation engine for the given bodies and time step.
func NewEngine(bodies []physics.Body, dt float64) *Engine {
	return &Engine{
		Bodies: bodies,
		Dt:     dt,
	}
}

// Run performs the given number of integration steps and calls the callback after each step.
func (e *Engine) Run(
	steps int,
	stepFunc func([]physics.Body, float64) []physics.Body,
	callback func(step int, bodies []physics.Body),
) {
	for i := 0; i < steps; i++ {
		e.Bodies = stepFunc(e.Bodies, e.Dt)

		if callback != nil {
			callback(i, e.Bodies)
		}
	}
}
