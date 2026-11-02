package physics

// Body describes one simulated body and its current integration state.
type Body struct {
	Mass         float64
	Position     Vector
	Velocity     Vector
	Acceleration Vector
}
