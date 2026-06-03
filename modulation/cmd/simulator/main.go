package main

import (
	"fmt"
	"os"

	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/output"
	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"
	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/simulation"
)

func main() {
	for _, scenario := range simulation.ProjectScenarios() {
		if err := runScenario(scenario); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}

	fmt.Println("Simulation finished")
}

func runScenario(scenario simulation.Scenario) error {
	bodies := simulation.PrepareBodies(scenario.Bodies)
	engine := simulation.NewEngine(bodies, scenario.Dt)
	writer, err := output.NewWriter(scenario.OutputPath)
	if err != nil {
		return err
	}

	var runErr error
	engine.Run(scenario.Steps, physics.Step, func(step int, bodies []physics.Body) {
		simulation.ApplyFixedBodies(bodies, scenario)
		simulation.ApplyVelocityDamping(bodies, scenario.VelocityDamping)

		if step%scenario.SampleEvery == 0 && runErr == nil {
			runErr = writer.Write(step, bodies)
		}

		if step%(scenario.SampleEvery*100) == 0 {
			energy := physics.TotalEnergy(bodies)
			fmt.Println("scenario:", scenario.Name, "step:", step, "energy:", energy)
		}
	})

	if err := writer.Close(); err != nil && runErr == nil {
		runErr = err
	}
	if runErr != nil {
		return runErr
	}

	fmt.Println("saved:", scenario.OutputPath)
	return nil
}
