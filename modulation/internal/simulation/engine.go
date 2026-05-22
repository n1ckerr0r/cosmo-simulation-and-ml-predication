package simulation

import "github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"

// Engine хранит изменяемое состояние тел и шаг времени для запуска симуляции.
type Engine struct {
	Bodies []physics.Body
	Dt     float64
}

// NewEngine создаёт движок симуляции для заданных тел и шага времени.
func NewEngine(bodies []physics.Body, dt float64) *Engine {
	return &Engine{
		Bodies: bodies,
		Dt:     dt,
	}
}

// Run выполняет заданное количество шагов интегрирования и вызывает callback после каждого шага.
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
