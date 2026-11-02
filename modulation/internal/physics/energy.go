package physics

// KineticEnergy returns the total kinetic energy of all bodies.
func KineticEnergy(bodies []Body) float64 {
	var energy float64

	for _, body := range bodies {
		velocity := body.Velocity.Length()
		energy += 0.5 * body.Mass * velocity * velocity
	}
	return energy
}

// PotentialEnergy returns the total pairwise gravitational potential energy.
func PotentialEnergy(bodies []Body) float64 {
	var energy float64

	for i := 0; i < len(bodies); i++ {
		for j := i + 1; j < len(bodies); j++ {
			// Add a small constant to avoid division by zero
			r := bodies[j].Position.Sub(bodies[i].Position).Length() + 1e-9
			energy -= G * bodies[i].Mass * bodies[j].Mass / r
		}
	}

	return energy
}

// TotalEnergy returns the sum of the kinetic and potential energy of the system.
func TotalEnergy(bodies []Body) float64 {
	return KineticEnergy(bodies) + PotentialEnergy(bodies)
}
