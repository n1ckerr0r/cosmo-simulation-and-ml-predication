package physics

import "math"

// Vector хранит трёхмерное значение для координат, скоростей и ускорений.
type Vector struct {
	X, Y, Z float64
}

// Add возвращает покомпонентную сумму двух векторов.
func (v Vector) Add(o Vector) Vector {
	return Vector{v.X + o.X, v.Y + o.Y, v.Z + o.Z}
}

// Sub возвращает покомпонентную разность двух векторов.
func (v Vector) Sub(o Vector) Vector {
	return Vector{v.X - o.X, v.Y - o.Y, v.Z - o.Z}
}

// Mul возвращает вектор, умноженный на скаляр.
func (v Vector) Mul(s float64) Vector {
	return Vector{v.X * s, v.Y * s, v.Z * s}
}

// Length возвращает евклидову длину вектора.
func (v Vector) Length() float64 {
	return math.Sqrt(v.X*v.X + v.Y*v.Y + v.Z*v.Z)
}
