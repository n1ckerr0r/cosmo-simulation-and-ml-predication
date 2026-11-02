package physics

// Step advances all bodies by one time step using their current accelerations.
func Step(bodies []Body, dt float64) []Body {
	n := len(bodies)

	for i := 0; i < n; i++ {
		b := &bodies[i]

		// Use the uniformly accelerated motion formula
		b.Position = b.Position.Add(b.Velocity.Mul(dt)).Add(b.Acceleration.Mul(0.5 * dt * dt))
	}

	newAcceleration := CalculateAccelerations(bodies)

	// Compute the new accelerations
	for i := 0; i < n; i++ {
		b := &bodies[i]

		b.Velocity = b.Velocity.Add(newAcceleration[i].Mul(dt))
		b.Acceleration = newAcceleration[i]
	}

	return bodies
}
