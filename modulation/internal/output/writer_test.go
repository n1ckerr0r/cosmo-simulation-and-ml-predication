package output

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/n1ckerr0r/cosmo-simulation-and-ml-predictions/modulation/internal/physics"
)

func TestWriterWritesCSV(t *testing.T) {
	path := filepath.Join(t.TempDir(), "nested", "orbit.csv")
	writer, err := NewWriter(path)
	if err != nil {
		t.Fatal(err)
	}
	if err := writer.Write(7, []physics.Body{
		{
			Mass:     1,
			Position: physics.Vector{X: 1, Y: 2, Z: 3},
			Velocity: physics.Vector{X: 4, Y: 0, Z: 0},
		},
	}); err != nil {
		t.Fatal(err)
	}
	if err := writer.Write(8, []physics.Body{
		{
			Mass:     1,
			Position: physics.Vector{X: 5, Y: 2, Z: 3},
			Velocity: physics.Vector{X: 4, Y: 0, Z: 0},
		},
	}); err != nil {
		t.Fatal(err)
	}
	if err := writer.Close(); err != nil {
		t.Fatal(err)
	}

	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}

	got := string(data)
	if !strings.Contains(got, "step,body,mass,x,y,z,vx,vy,vz,ax,ay,az,speed,acceleration,energy,center_x,center_y,center_z,rel_x,rel_y,rel_z,rel_vx,rel_vy,rel_vz,radius_to_center,next_x,next_y,next_z") {
		t.Fatalf("missing header in %q", got)
	}
	if !strings.Contains(got, "7,0,1.000000e+00,1.000000e+00,2.000000e+00,3.000000e+00,4.000000e+00") {
		t.Fatalf("missing body row in %q", got)
	}
	if !strings.Contains(got, "5.000000e+00,2.000000e+00,3.000000e+00") {
		t.Fatalf("missing next position in %q", got)
	}
}
