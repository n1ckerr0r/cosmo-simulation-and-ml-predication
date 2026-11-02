package simulation

import (
	"math"

	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"
)

// unitMass normalizes scenario masses so that the product G*mass stays convenient in formulas.
const unitMass = 1 / physics.G

// Scenario holds all inputs needed to run and export one simulation.
type Scenario struct {
	Name            string
	OutputPath      string
	Dt              float64
	Steps           int
	SampleEvery     int
	VelocityDamping float64
	FixedBodies     []int
	Bodies          []physics.Body
}

// ProjectScenarios returns the prepared set of example scenarios for the modulation module.
func ProjectScenarios() []Scenario {
	mass := 20 * unitMass
	sunMass := 90 * unitMass

	return []Scenario{
		{
			Name:        "001_binary_inward_spiral",
			OutputPath:  "intermediate-result/001_binary_inward_spiral_dataset.csv",
			Dt:          0.01,
			Steps:       500000,
			SampleEvery: 1,
			Bodies: []physics.Body{
				{
					Mass:     mass,
					Position: physics.Vector{X: -20, Y: 0, Z: -3},
					Velocity: physics.Vector{X: 0.02, Y: -0.5, Z: 0},
				},
				{
					Mass:     0.98 * mass,
					Position: physics.Vector{X: 20, Y: 0, Z: 3},
					Velocity: physics.Vector{X: -0.02, Y: 0.5, Z: 0},
				},
			},
		},
		{
			Name:            "002_binary_collision",
			OutputPath:      "intermediate-result/002_binary_collision_dataset.csv",
			Dt:              0.01,
			Steps:           25258,
			SampleEvery:     1,
			VelocityDamping: 0.00005,
			Bodies: []physics.Body{
				{
					Mass:     mass,
					Position: physics.Vector{X: -20, Y: 0, Z: -3},
					Velocity: physics.Vector{X: 0, Y: -0.5, Z: 0},
				},
				{
					Mass:     mass,
					Position: physics.Vector{X: 20, Y: 0, Z: 3},
					Velocity: physics.Vector{X: 0, Y: 0.5, Z: 0},
				},
			},
		},
		{
			Name:        "003_massive_flyby_perturbation",
			OutputPath:  "intermediate-result/003_massive_flyby_perturbation_dataset.csv",
			Dt:          0.01,
			Steps:       1600,
			SampleEvery: 1,
			Bodies: []physics.Body{
				{
					Mass:     mass,
					Position: physics.Vector{X: -20, Y: 0, Z: -2},
					Velocity: physics.Vector{X: 0, Y: 0, Z: 0},
				},
				{
					Mass:     mass,
					Position: physics.Vector{X: 20, Y: 0, Z: 2},
					Velocity: physics.Vector{X: 0, Y: 0, Z: 0},
				},
				{
					Mass:     4 * mass,
					Position: physics.Vector{X: 0, Y: -45, Z: -6},
					Velocity: physics.Vector{X: 0, Y: 5, Z: 0.4},
				},
			},
		},
		{
			Name:        "004_sun_two_planets",
			OutputPath:  "intermediate-result/004_sun_two_planets_dataset.csv",
			Dt:          0.01,
			Steps:       20000,
			SampleEvery: 1,
			Bodies: []physics.Body{
				{
					Mass:     sunMass,
					Position: physics.Vector{X: 0, Y: 0, Z: 0},
					Velocity: physics.Vector{X: 0, Y: 0, Z: 0},
				},
				orbitingBody(sunMass, 12, 0.0015*sunMass, 0, 0.08),
				orbitingBody(sunMass, 22, 0.002*sunMass, math.Pi, -0.12),
			},
		},
		{
			Name:        "005_sun_seven_planets",
			OutputPath:  "intermediate-result/005_sun_seven_planets_dataset.csv",
			Dt:          0.001,
			Steps:       200000,
			SampleEvery: 1,
			Bodies: []physics.Body{
				{
					Mass:     sunMass,
					Position: physics.Vector{X: 0, Y: 0, Z: 0},
					Velocity: physics.Vector{X: 0, Y: 0, Z: 0},
				},
				orbitingBody(sunMass, 8, 0.0007*sunMass, 0.0, 0.03),
				orbitingBody(sunMass, 12, 0.0008*sunMass, 0.9, -0.05),
				orbitingBody(sunMass, 16, 0.0010*sunMass, 1.8, 0.07),
				orbitingBody(sunMass, 20, 0.0011*sunMass, 2.7, -0.09),
				orbitingBody(sunMass, 24, 0.0012*sunMass, 3.6, 0.11),
				orbitingBody(sunMass, 29, 0.0013*sunMass, 4.5, -0.13),
				orbitingBody(sunMass, 35, 0.0014*sunMass, 5.4, 0.15),
			},
		},
		{
			Name:        "006_sun_earth_moon",
			OutputPath:  "intermediate-result/006_sun_planet_moon_dataset.csv",
			Dt:          0.00005,
			Steps:       160000,
			SampleEvery: 1,
			FixedBodies: []int{0},
			Bodies:      sunEarthMoonBodies(),
		},
	}
}

func orbitingBody(centralMass, radius, bodyMass, angle, inclination float64) physics.Body {
	speed := math.Sqrt(physics.G * centralMass / radius)

	return physics.Body{
		Mass: bodyMass,
		Position: physics.Vector{
			X: radius * math.Cos(angle),
			Y: radius * math.Sin(angle) * math.Cos(inclination),
			Z: radius * math.Sin(angle) * math.Sin(inclination),
		},
		Velocity: physics.Vector{
			X: -speed * math.Sin(angle),
			Y: speed * math.Cos(angle) * math.Cos(inclination),
			Z: speed * math.Cos(angle) * math.Sin(inclination),
		},
	}
}

func sunEarthMoonBodies() []physics.Body {
	centralMass := 5000 * unitMass
	planetMass := 20 * unitMass
	moonMass := 0.001 * unitMass

	planetRadius := 20.0
	moonRadius := 0.7
	planetInclination := 0.04
	moonInclination := 0.18

	planetSpeed := math.Sqrt(physics.G * centralMass / planetRadius)
	moonSpeed := math.Sqrt(physics.G * planetMass / moonRadius)

	planetPosition := physics.Vector{X: planetRadius, Y: 0, Z: 0}
	planetVelocity := physics.Vector{
		X: 0,
		Y: planetSpeed * math.Cos(planetInclination),
		Z: planetSpeed * math.Sin(planetInclination),
	}

	moonRelativePosition := physics.Vector{
		X: moonRadius,
		Y: 0,
		Z: 0,
	}
	moonRelativeVelocity := physics.Vector{
		X: 0,
		Y: moonSpeed * math.Cos(moonInclination),
		Z: moonSpeed * math.Sin(moonInclination),
	}

	return []physics.Body{
		{
			Mass:     centralMass,
			Position: physics.Vector{X: 0, Y: 0, Z: 0},
			Velocity: physics.Vector{X: 0, Y: 0, Z: 0},
		},
		{
			Mass:     planetMass,
			Position: planetPosition,
			Velocity: planetVelocity,
		},
		{
			Mass:     moonMass,
			Position: planetPosition.Add(moonRelativePosition),
			Velocity: planetVelocity.Add(moonRelativeVelocity),
		},
	}
}

// ApplyVelocityDamping reduces body velocities relative to the center of mass.
func ApplyVelocityDamping(bodies []physics.Body, damping float64) {
	if damping <= 0 {
		return
	}

	var totalMass float64
	centerVelocity := physics.Vector{}
	for _, body := range bodies {
		totalMass += body.Mass
		centerVelocity = centerVelocity.Add(body.Velocity.Mul(body.Mass))
	}
	centerVelocity = centerVelocity.Mul(1 / totalMass)

	factor := 1 - damping
	for i := range bodies {
		relativeVelocity := bodies[i].Velocity.Sub(centerVelocity)
		bodies[i].Velocity = centerVelocity.Add(relativeVelocity.Mul(factor))
	}
}

// ApplyFixedBodies pins the selected bodies to their initial scenario state.
func ApplyFixedBodies(bodies []physics.Body, scenario Scenario) {
	for _, bodyIndex := range scenario.FixedBodies {
		if bodyIndex < 0 || bodyIndex >= len(bodies) {
			continue
		}
		bodies[bodyIndex].Position = scenario.Bodies[bodyIndex].Position
		bodies[bodyIndex].Velocity = scenario.Bodies[bodyIndex].Velocity
		bodies[bodyIndex].Acceleration = physics.Vector{}
	}
}

// PrepareBodies copies the bodies and initializes their acceleration vectors.
func PrepareBodies(bodies []physics.Body) []physics.Body {
	prepared := make([]physics.Body, len(bodies))
	copy(prepared, bodies)

	accelerations := physics.CalculateAccelerations(prepared)
	for i := range prepared {
		prepared[i].Acceleration = accelerations[i]
	}

	return prepared
}
