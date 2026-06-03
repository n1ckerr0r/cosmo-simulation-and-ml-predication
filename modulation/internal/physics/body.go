package physics

// Body описывает одно моделируемое тело и его текущее состояние интегрирования.
type Body struct {
	Mass         float64
	Position     Vector
	Velocity     Vector
	Acceleration Vector
}
