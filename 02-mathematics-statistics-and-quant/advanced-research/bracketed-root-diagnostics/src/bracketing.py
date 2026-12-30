"""Bisección con diagnóstico explícito de convergencia."""
import math


def bisect_checked(function, lower, upper, *, atol=1e-12, rtol=1e-10, max_iter=200):
    """Busca una raíz en un intervalo con cambio de signo."""
    lo, hi = float(lower), float(upper)
    if not all(map(math.isfinite, (lo, hi, atol, rtol))):
        raise ValueError("Se requieren límites y tolerancias finitos")
    if not lo < hi or atol <= 0 or not 0 <= rtol < 1:
        raise ValueError("Intervalo o tolerancias inválidos")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter debe ser un entero positivo")

    def evaluate(x):
        value = float(function(x))
        if not math.isfinite(value):
            raise ValueError("La función debe ser finita en los puntos evaluados")
        return value

    def result(x, fx, steps, converged, reason):
        return dict(root=x, residual=fx, bracket=(lo, hi), iterations=steps,
                    converged=converged, reason=reason)

    flo, fhi = evaluate(lo), evaluate(hi)
    if flo == 0:
        return result(lo, flo, 0, True, "endpoint")
    if fhi == 0:
        return result(hi, fhi, 0, True, "endpoint")
    if (flo > 0) == (fhi > 0):
        raise ValueError("Los extremos deben tener signos opuestos")
    for step in range(1, max_iter + 1):
        width = hi - lo
        half = width / 2 if math.isfinite(width) else hi / 2 - lo / 2
        mid = lo + half if math.isfinite(width) else lo / 2 + hi / 2
        fm = evaluate(mid)
        if fm == 0:
            return result(mid, fm, step, True, "exact")
        if half <= atol + rtol * abs(mid):
            return result(mid, fm, step, True, "tolerance")
        if mid == lo or mid == hi:
            return result(mid, fm, step, False, "precision")
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi, fhi = mid, fm
    return result(mid, fm, max_iter, False, "iteration_limit")
