package simulation

import (
	"math"
	"testing"

	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"
)

func TestProjectScenariosContainExamples(t *testing.T) {
	scenarios := ProjectScenarios()

	if len(scenarios) != 6 {
		t.Fatalf("len(ProjectScenarios()) = %v, want 6", len(scenarios))
	}
	if scenarios[0].Name != "001_binary_inward_spiral" {
		t.Fatalf("scenario name = %q, want 001_binary_inward_spiral", scenarios[0].Name)
	}
	if scenarios[1].Name != "002_binary_collision" {
		t.Fatalf("scenario name = %q, want 002_binary_collision", scenarios[1].Name)
	}
	if scenarios[2].Name != "003_massive_flyby_perturbation" {
		t.Fatalf("scenario name = %q, want 003_massive_flyby_perturbation", scenarios[2].Name)
	}
	if scenarios[3].Name != "004_sun_two_planets" {
		t.Fatalf("scenario name = %q, want 004_sun_two_planets", scenarios[3].Name)
	}
	if scenarios[4].Name != "005_sun_seven_planets" {
		t.Fatalf("scenario name = %q, want 005_sun_seven_planets", scenarios[4].Name)
	}
	if scenarios[5].Name != "006_sun_earth_moon" {
		t.Fatalf("scenario name = %q, want 006_sun_earth_moon", scenarios[5].Name)
	}
	if len(scenarios[0].Bodies) != 2 {
		t.Fatalf("bodies = %v, want 2", len(scenarios[0].Bodies))
	}
	if len(scenarios[1].Bodies) != 2 {
		t.Fatalf("bodies = %v, want 2", len(scenarios[1].Bodies))
	}
	if len(scenarios[2].Bodies) != 3 {
		t.Fatalf("bodies = %v, want 3", len(scenarios[2].Bodies))
	}
	if len(scenarios[3].Bodies) != 3 {
		t.Fatalf("bodies = %v, want 3", len(scenarios[3].Bodies))
	}
	if len(scenarios[4].Bodies) != 8 {
		t.Fatalf("bodies = %v, want 8", len(scenarios[4].Bodies))
	}
	if len(scenarios[5].Bodies) != 3 {
		t.Fatalf("bodies = %v, want 3", len(scenarios[5].Bodies))
	}
}

func TestPrepareBodiesCopiesInputAndSetsAccelerations(t *testing.T) {
	input := ProjectScenarios()[0].Bodies

	prepared := PrepareBodies(input)

	if len(prepared) != len(input) {
		t.Fatalf("len = %v, want %v", len(prepared), len(input))
	}
	if prepared[1].Acceleration == (physics.Vector{}) {
		t.Fatal("planet acceleration was not initialized")
	}
	prepared[0].Mass = 1
	if input[0].Mass == 1 {
		t.Fatal("PrepareBodies changed input slice")
	}
}

func TestProjectScenarioBodiesStayInVisualizationCube(t *testing.T) {
	for _, scenario := range ProjectScenarios() {
		bodies := PrepareBodies(scenario.Bodies)
		engine := NewEngine(bodies, scenario.Dt)

		maxAbsCoord := 0.0
		engine.Run(scenario.Steps, physics.Step, func(_ int, bodies []physics.Body) {
			ApplyFixedBodies(bodies, scenario)
			ApplyVelocityDamping(bodies, scenario.VelocityDamping)
			for _, body := range bodies {
				maxAbsCoord = math.Max(maxAbsCoord, math.Abs(body.Position.X))
				maxAbsCoord = math.Max(maxAbsCoord, math.Abs(body.Position.Y))
				maxAbsCoord = math.Max(maxAbsCoord, math.Abs(body.Position.Z))
			}
		})

		if maxAbsCoord > 50 {
			t.Fatalf("%s max abs coordinate = %v, want <= 50", scenario.Name, maxAbsCoord)
		}
	}
}

func TestSecondProjectScenarioBodiesCollide(t *testing.T) {
	scenario := ProjectScenarios()[1]
	bodies := PrepareBodies(scenario.Bodies)
	engine := NewEngine(bodies, scenario.Dt)

	initialDistance := pairDistance(bodies)
	minDistance := initialDistance
	previousAngle := angleBetweenPair(bodies)
	totalAngle := 0.0
	engine.Run(scenario.Steps, physics.Step, func(_ int, bodies []physics.Body) {
		ApplyVelocityDamping(bodies, scenario.VelocityDamping)
		minDistance = math.Min(minDistance, pairDistance(bodies))
		currentAngle := angleBetweenPair(bodies)
		delta := currentAngle - previousAngle
		if delta < -math.Pi {
			delta += 2 * math.Pi
		}
		if delta > math.Pi {
			delta -= 2 * math.Pi
		}
		totalAngle += math.Abs(delta)
		previousAngle = currentAngle
	})

	if minDistance >= 0.5 {
		t.Fatalf("min pair distance = %v, want collision distance < 0.5", minDistance)
	}
	if minDistance >= initialDistance {
		t.Fatalf("min pair distance = %v, want less than initial %v", minDistance, initialDistance)
	}
	if totalAngle < 20*math.Pi {
		t.Fatalf("total angle = %v, want at least ten full turns before collision", totalAngle)
	}
}

func TestThirdProjectScenarioFlybyPerturbsWithoutCollision(t *testing.T) {
	scenario := ProjectScenarios()[2]
	bodies := PrepareBodies(scenario.Bodies)
	engine := NewEngine(bodies, scenario.Dt)

	initialPairDistance := pairDistance(bodies)
	minFlybyDistance := math.Inf(1)
	engine.Run(scenario.Steps, physics.Step, func(_ int, bodies []physics.Body) {
		minFlybyDistance = math.Min(minFlybyDistance, bodies[0].Position.Sub(bodies[2].Position).Length())
		minFlybyDistance = math.Min(minFlybyDistance, bodies[1].Position.Sub(bodies[2].Position).Length())
	})
	finalPairDistance := pairDistance(engine.Bodies)
	flybyY := engine.Bodies[2].Position.Y

	if minFlybyDistance <= 10 {
		t.Fatalf("flyby min distance = %v, want > 10", minFlybyDistance)
	}
	if finalPairDistance >= initialPairDistance*0.6 {
		t.Fatalf("final pair distance = %v, want much less than initial %v", finalPairDistance, initialPairDistance)
	}
	if flybyY <= 30 {
		t.Fatalf("flyby final y = %v, want it to fly away past y=30", flybyY)
	}
}

func TestSolarSystemScenariosKeepPlanetsAroundSun(t *testing.T) {
	for _, scenario := range ProjectScenarios()[3:] {
		bodies := PrepareBodies(scenario.Bodies)
		engine := NewEngine(bodies, scenario.Dt)

		maxDistanceFromSun := 0.0
		engine.Run(scenario.Steps, physics.Step, func(_ int, bodies []physics.Body) {
			ApplyFixedBodies(bodies, scenario)
			sun := bodies[0].Position
			for _, body := range bodies[1:] {
				maxDistanceFromSun = math.Max(maxDistanceFromSun, body.Position.Sub(sun).Length())
			}
		})

		if maxDistanceFromSun > 45 {
			t.Fatalf("%s max planet distance from sun = %v, want <= 45", scenario.Name, maxDistanceFromSun)
		}
	}
}

func TestSunEarthMoonScenarioKeepsMoonNearEarth(t *testing.T) {
	scenario := ProjectScenarios()[5]
	bodies := PrepareBodies(scenario.Bodies)
	engine := NewEngine(bodies, scenario.Dt)

	maxCentralOffset := 0.0
	minPlanetDistance := math.Inf(1)
	maxPlanetDistance := 0.0
	minMoonDistance := math.Inf(1)
	maxMoonDistance := 0.0
	previousMoonAngle := angleBetweenBodies(bodies, 1, 2)
	totalMoonAngle := 0.0

	engine.Run(scenario.Steps, physics.Step, func(_ int, bodies []physics.Body) {
		ApplyFixedBodies(bodies, scenario)
		maxCentralOffset = math.Max(maxCentralOffset, bodies[0].Position.Length())

		planetDistance := bodies[1].Position.Sub(bodies[0].Position).Length()
		minPlanetDistance = math.Min(minPlanetDistance, planetDistance)
		maxPlanetDistance = math.Max(maxPlanetDistance, planetDistance)

		moonDistance := bodies[2].Position.Sub(bodies[1].Position).Length()
		minMoonDistance = math.Min(minMoonDistance, moonDistance)
		maxMoonDistance = math.Max(maxMoonDistance, moonDistance)

		currentMoonAngle := angleBetweenBodies(bodies, 1, 2)
		delta := currentMoonAngle - previousMoonAngle
		if delta < -math.Pi {
			delta += 2 * math.Pi
		}
		if delta > math.Pi {
			delta -= 2 * math.Pi
		}
		totalMoonAngle += math.Abs(delta)
		previousMoonAngle = currentMoonAngle
	})

	if maxCentralOffset > 0.05 {
		t.Fatalf("central body max offset = %v, want <= 0.05", maxCentralOffset)
	}
	if minPlanetDistance < 18 {
		t.Fatalf("planet min distance from central body = %v, want >= 18", minPlanetDistance)
	}
	if maxPlanetDistance > 22 {
		t.Fatalf("planet max distance from central body = %v, want <= 22", maxPlanetDistance)
	}
	if minMoonDistance < 0.3 {
		t.Fatalf("moon min distance from earth = %v, want >= 0.3", minMoonDistance)
	}
	if maxMoonDistance > 1.5 {
		t.Fatalf("moon max distance from earth = %v, want <= 1.5", maxMoonDistance)
	}
	if totalMoonAngle < 6*math.Pi {
		t.Fatalf("moon total angle = %v, want at least three full turns", totalMoonAngle)
	}
}

func pairDistance(bodies []physics.Body) float64 {
	return bodies[0].Position.Sub(bodies[1].Position).Length()
}

func angleBetweenPair(bodies []physics.Body) float64 {
	relative := bodies[1].Position.Sub(bodies[0].Position)
	return math.Atan2(relative.Y, relative.X)
}

func angleBetweenBodies(bodies []physics.Body, center, orbiting int) float64 {
	relative := bodies[orbiting].Position.Sub(bodies[center].Position)
	return math.Atan2(relative.Y, relative.X)
}
