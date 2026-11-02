package output

import (
	"encoding/csv"
	"fmt"
	"os"
	"path/filepath"
	"strconv"

	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"
)

// Writer exports simulation steps to a CSV dataset for ML.
type Writer struct {
	file           *os.File
	writer         *csv.Writer
	previousStep   int
	previousBodies []physics.Body
	hasPrevious    bool
}

// NewWriter creates a CSV writer for a physics simulation dataset.
func NewWriter(path string) (*Writer, error) {
	if dir := filepath.Dir(path); dir != "." {
		if err := os.MkdirAll(dir, 0o755); err != nil {
			return nil, fmt.Errorf("create output directory %q: %w", dir, err)
		}
	}

	file, err := os.Create(path)
	if err != nil {
		return nil, fmt.Errorf("create output file %q: %w", path, err)
	}

	writer := csv.NewWriter(file)

	if err := writer.Write(mlHeader()); err != nil {
		file.Close()
		return nil, fmt.Errorf("write header to %q: %w", path, err)
	}

	return &Writer{file: file, writer: writer}, nil
}

// Write stores the current step and writes the previous step with the next step's coordinates as targets.
func (w *Writer) Write(step int, bodies []physics.Body) error {
	if w.hasPrevious {
		if err := w.writeMLRows(w.previousStep, w.previousBodies, bodies); err != nil {
			return err
		}
	}

	w.previousStep = step
	w.previousBodies = cloneBodies(bodies)
	w.hasPrevious = true
	return nil
}

// Close flushes the CSV buffer and closes the output file.
func (w *Writer) Close() error {
	w.writer.Flush()
	if err := w.writer.Error(); err != nil {
		w.file.Close()
		return fmt.Errorf("flush csv writer: %w", err)
	}
	if err := w.file.Close(); err != nil {
		return fmt.Errorf("close output file: %w", err)
	}
	return nil
}

func toStr(v float64) string {
	return strconv.FormatFloat(v, 'e', 6, 64)
}

func mlHeader() []string {
	return []string{
		"step",
		"body",
		"mass",
		"x",
		"y",
		"z",
		"vx",
		"vy",
		"vz",
		"ax",
		"ay",
		"az",
		"speed",
		"acceleration",
		"energy",
		"center_x",
		"center_y",
		"center_z",
		"rel_x",
		"rel_y",
		"rel_z",
		"rel_vx",
		"rel_vy",
		"rel_vz",
		"radius_to_center",
		"next_x",
		"next_y",
		"next_z",
	}
}

func (w *Writer) writeMLRows(step int, bodies, nextBodies []physics.Body) error {
	energy := physics.TotalEnergy(bodies)
	center := centerOfMass(bodies)
	centerVelocity := centerOfMassVelocity(bodies)

	for i, b := range bodies {
		next := nextBodies[i]
		relativePosition := b.Position.Sub(center)
		relativeVelocity := b.Velocity.Sub(centerVelocity)

		if err := w.writer.Write([]string{
			strconv.Itoa(step),
			strconv.Itoa(i),
			toStr(b.Mass),
			toStr(b.Position.X),
			toStr(b.Position.Y),
			toStr(b.Position.Z),
			toStr(b.Velocity.X),
			toStr(b.Velocity.Y),
			toStr(b.Velocity.Z),
			toStr(b.Acceleration.X),
			toStr(b.Acceleration.Y),
			toStr(b.Acceleration.Z),
			toStr(b.Velocity.Length()),
			toStr(b.Acceleration.Length()),
			toStr(energy),
			toStr(center.X),
			toStr(center.Y),
			toStr(center.Z),
			toStr(relativePosition.X),
			toStr(relativePosition.Y),
			toStr(relativePosition.Z),
			toStr(relativeVelocity.X),
			toStr(relativeVelocity.Y),
			toStr(relativeVelocity.Z),
			toStr(relativePosition.Length()),
			toStr(next.Position.X),
			toStr(next.Position.Y),
			toStr(next.Position.Z),
		}); err != nil {
			return fmt.Errorf("write ml row for step %d body %d: %w", step, i, err)
		}
	}
	return nil
}

func centerOfMass(bodies []physics.Body) physics.Vector {
	var totalMass float64
	center := physics.Vector{}
	for _, body := range bodies {
		totalMass += body.Mass
		center = center.Add(body.Position.Mul(body.Mass))
	}
	return center.Mul(1 / totalMass)
}

func centerOfMassVelocity(bodies []physics.Body) physics.Vector {
	var totalMass float64
	centerVelocity := physics.Vector{}
	for _, body := range bodies {
		totalMass += body.Mass
		centerVelocity = centerVelocity.Add(body.Velocity.Mul(body.Mass))
	}
	return centerVelocity.Mul(1 / totalMass)
}

func cloneBodies(bodies []physics.Body) []physics.Body {
	cloned := make([]physics.Body, len(bodies))
	copy(cloned, bodies)
	return cloned
}
