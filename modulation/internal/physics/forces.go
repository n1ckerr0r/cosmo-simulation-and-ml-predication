package physics

// G is the gravitational constant used in the simulation.
const G = 6.67430e-11

// CalculateAccelerations returns the gravitational acceleration of each body.
func CalculateAccelerations(bodies []Body) []Vector {

	n := len(bodies)
	newAccelerations := make([]Vector, n)

	for i := range n {
		for j := i + 1; j < n; j++ {
			// Distance between the bodies
			posDiff := bodies[j].Position.Sub(bodies[i].Position)

			// Add a small number to prevent division by zero
			dist := posDiff.Length() + 1e-9

			// Compute the force using the law of universal gravitation
			forceMag := G * bodies[i].Mass * bodies[j].Mass / (dist * dist)

			// Normalized direction vector
			direction := posDiff.Mul(1 / dist)

			// Normalized force
			force := direction.Mul(forceMag)

			newAccelerations[i] = newAccelerations[i].Add(force.Mul(1 / bodies[i].Mass))
			newAccelerations[j] = newAccelerations[j].Add(force.Mul(-1 / bodies[j].Mass))
		}
	}

	return newAccelerations
}
