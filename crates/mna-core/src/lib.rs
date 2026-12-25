//! VoltCore `mna-core`: Fast Modified Nodal Analysis (MNA) LU solver and
//! switched power-electronics stepping kernel in pure Rust (zero external deps).

/// Solves a dense linear system A * x = b using Gaussian elimination with partial pivoting.
pub fn solve_linear_system(mut a: Vec<Vec<f64>>, mut b: Vec<f64>) -> Result<Vec<f64>, String> {
    let n = b.len();
    if n == 0 || a.len() != n {
        return Err("Matrix dimensions do not match RHS vector".to_string());
    }
    for i in 0..n {
        let mut pivot_row = i;
        let mut max_val = a[i][i].abs();
        for r in (i + 1)..n {
            let v = a[r][i].abs();
            if v > max_val {
                max_val = v;
                pivot_row = r;
            }
        }
        if max_val < 1e-15 {
            return Err(format!("Singular MNA matrix at pivot column {i}"));
        }
        if pivot_row != i {
            a.swap(i, pivot_row);
            b.swap(i, pivot_row);
        }
        let pivot = a[i][i];
        for r in (i + 1)..n {
            let factor = a[r][i] / pivot;
            if factor.abs() > 0.0 {
                for c in i..n {
                    a[r][c] -= factor * a[i][c];
                }
                b[r] -= factor * b[i];
            }
        }
    }
    let mut x = vec![0.0; n];
    for i in (0..n).rev() {
        let mut sum = b[i];
        for c in (i + 1)..n {
            sum -= a[i][c] * x[c];
        }
        x[i] = sum / a[i][i];
    }
    Ok(x)
}

/// Stamps a resistor between nodes `n1` and `n2` (0 = ground, 1-indexed otherwise).
pub fn stamp_resistor(g: &mut [Vec<f64>], n1: usize, n2: usize, r_ohm: f64) {
    let cond = 1.0 / r_ohm;
    if n1 > 0 {
        g[n1 - 1][n1 - 1] += cond;
    }
    if n2 > 0 {
        g[n2 - 1][n2 - 1] += cond;
    }
    if n1 > 0 && n2 > 0 {
        g[n1 - 1][n2 - 1] -= cond;
        g[n2 - 1][n1 - 1] -= cond;
    }
}

/// Single-step backward-Euler switched Buck converter state update (i_L, v_C).
pub fn buck_step_euler(
    i_l: f64,
    v_c: f64,
    v_in: f64,
    switch_on: bool,
    l_h: f64,
    c_f: f64,
    r_load: f64,
    dt: f64,
) -> (f64, f64) {
    let v_sw = if switch_on { v_in } else { 0.0 };
    // Backward Euler on: L di/dt = v_sw - v_c, C dv/dt = i - v_c/R
    let a11 = 1.0;
    let a12 = dt / l_h;
    let a21 = -dt / c_f;
    let a22 = 1.0 + dt / (r_load * c_f);
    let b1 = i_l + (dt / l_h) * v_sw;
    let b2 = v_c;
    let det = a11 * a22 - a12 * a21;
    let next_i = (b1 * a22 - a12 * b2) / det;
    let next_v = (a11 * b2 - b1 * a21) / det;
    // Diode clamps inductor current >= 0 in DCM
    (next_i.max(0.0), next_v)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_voltage_divider_mna() {
        // 10V source -> 100 Ohm -> node 1 -> 100 Ohm -> GND
        let mut g = vec![vec![0.0; 2]; 2];
        let mut b = vec![0.0; 2];
        stamp_resistor(&mut g, 1, 2, 100.0);
        stamp_resistor(&mut g, 2, 0, 100.0);
        // Node 1 fixed to 10V via Norton equivalent or Dirichlet row
        g[0] = vec![1.0, 0.0];
        b[0] = 10.0;
        let x = solve_linear_system(g, b).unwrap();
        assert!((x[0] - 10.0).abs() < 1e-9);
        assert!((x[1] - 5.0).abs() < 1e-9);
    }
}
