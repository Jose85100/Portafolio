"""Escenarios de caja y uso de una línea comprometida."""
import math


def liquidity_waterfall(inflows, outflows, *, initial_cash, buffer, facility_limit,
                        annual_effective_rate=0.0, periods_per_year=12):
    """La caja negativa registra déficit acumulado sin financiar."""
    inflows, outflows = list(inflows), list(outflows)
    if not inflows or len(inflows) != len(outflows):
        raise ValueError("Flujos no vacíos y alineados requeridos")
    parameters = [initial_cash, buffer, facility_limit, annual_effective_rate]
    if any(not math.isfinite(v) or v < 0 for v in inflows + outflows + parameters):
        raise ValueError("Los flujos y parámetros deben ser finitos y no negativos")
    if isinstance(periods_per_year, bool) or not isinstance(periods_per_year, int) or periods_per_year < 1:
        raise ValueError("periods_per_year debe ser un entero positivo")
    rate = math.expm1(math.log1p(annual_effective_rate) / periods_per_year)
    cash, debt, rows = float(initial_cash), 0.0, []
    for period, (incoming, outgoing) in enumerate(zip(inflows, outflows), 1):
        opening_cash, opening_debt = cash, debt
        interest = opening_debt * rate
        before = opening_cash + incoming - outgoing - interest
        draw = min(max(facility_limit - opening_debt, 0.0), max(buffer - before, 0.0))
        repay = min(opening_debt, max(before - buffer, 0.0))
        cash = before + draw - repay
        debt = opening_debt + draw - repay
        rows.append(dict(period=period, opening_cash=opening_cash, opening_debt=opening_debt,
                         inflow=incoming, outflow=outgoing, interest=interest, draw=draw,
                         repay=repay, cash=cash, debt=debt, buffer_gap=max(buffer - cash, 0.0)))
    return rows
