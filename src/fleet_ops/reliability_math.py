"""Weibull reliability mathematics: standalone functions used by predictive maintenance.

These pure functions perform Weibull distribution calculations
without depending on storage or manager state.
"""

import math


def weibull_reliability(t: float, shape: float, scale: float) -> float:
    """Calculate Weibull reliability R(t) = exp(-(t/scale)^shape)."""
    if t < 0 or scale <= 0 or shape <= 0:
        return 0.0
    exponent = (t / scale) ** shape
    return math.exp(-exponent)


def weibull_failure_probability(t: float, shape: float, scale: float) -> float:
    """Calculate Weibull cumulative failure probability F(t) = 1 - R(t)."""
    return 1.0 - weibull_reliability(t, shape, scale)


def weibull_hazard_rate(t: float, shape: float, scale: float) -> float:
    """Calculate Weibull instantaneous hazard rate h(t)."""
    if t <= 0 or scale <= 0 or shape <= 0:
        return 0.0
    return (shape / scale) * ((t / scale) ** (shape - 1))


def weibull_pdf(t: float, shape: float, scale: float) -> float:
    """Calculate Weibull probability density function f(t)."""
    if t <= 0 or scale <= 0 or shape <= 0:
        return 0.0
    return weibull_hazard_rate(t, shape, scale) * weibull_reliability(t, shape, scale)


def weibull_mean_life(shape: float, scale: float) -> float:
    """Calculate Weibull mean time to failure (MTTF) = scale * Gamma(1 + 1/shape)."""
    if shape <= 0 or scale <= 0:
        return 0.0
    return scale * math.gamma(1.0 + 1.0 / shape)


def weibull_median_life(shape: float, scale: float) -> float:
    """Calculate Weibull median life = scale * (ln(2))^(1/shape)."""
    if shape <= 0 or scale <= 0:
        return 0.0
    return scale * (math.log(2.0) ** (1.0 / shape))


def weibull_mode(shape: float, scale: float) -> float:
    """Calculate Weibull mode for shape > 1."""
    if shape <= 1 or scale <= 0:
        return 0.0
    return scale * (((shape - 1.0) / shape) ** (1.0 / shape))


def weibull_variance(shape: float, scale: float) -> float:
    """Calculate Weibull variance."""
    if shape <= 0 or scale <= 0:
        return 0.0
    g1 = math.gamma(1.0 + 1.0 / shape)
    g2 = math.gamma(1.0 + 2.0 / shape)
    return (scale**2) * (g2 - g1**2)


def remaining_useful_life(
    current_hours: float,
    shape: float,
    scale: float,
    confidence: float = 0.90,
) -> float:
    """Estimate remaining useful life (RUL) at given confidence level."""
    if shape <= 0 or scale <= 0 or confidence <= 0 or confidence >= 1:
        return 0.0
    if current_hours < 0:
        current_hours = 0
    r_current = weibull_reliability(current_hours, shape, scale)
    if r_current <= 0:
        return 0.0
    target_reliability = r_current * (1.0 - confidence)
    if target_reliability <= 0:
        return 0.0
    inner = -math.log(target_reliability)
    if inner < 0:
        return 0.0
    t_total = scale * (inner ** (1.0 / shape))
    rul = t_total - current_hours
    return max(0.0, rul)


def optimal_replacement_interval(
    shape: float,
    scale: float,
    preventive_cost: float,
    corrective_cost: float,
) -> dict:
    """Find the optimal preventive replacement interval minimizing cost per unit time."""
    if shape <= 0 or scale <= 0:
        return {"error": "Invalid Weibull parameters"}
    if preventive_cost < 0 or corrective_cost < 0:
        return {"error": "Costs cannot be negative"}
    if preventive_cost >= corrective_cost:
        mttf = weibull_mean_life(shape, scale)
        return {
            "optimal_interval": float("inf"),
            "strategy": "run_to_failure",
            "reason": "Preventive cost >= corrective cost",
            "cost_rate_rtf": (corrective_cost / mttf if mttf > 0 else 0),
        }
    if shape <= 1.0:
        mttf = weibull_mean_life(shape, scale)
        return {
            "optimal_interval": float("inf"),
            "strategy": "run_to_failure",
            "reason": "shape <= 1 means constant or decreasing failure rate",
            "cost_rate_rtf": corrective_cost / mttf if mttf > 0 else 0,
        }
    best_interval = 0.0
    best_cost_rate = float("inf")
    num_steps = 500
    max_t = scale * 3.0
    step = max_t / num_steps
    for i in range(1, num_steps + 1):
        t = i * step
        r_t = weibull_reliability(t, shape, scale)
        f_t = 1.0 - r_t
        numerator = preventive_cost * r_t + corrective_cost * f_t
        integral_steps = 50
        dt = t / integral_steps
        integral = 0.0
        for j in range(integral_steps):
            u_left = j * dt
            u_right = (j + 1) * dt
            r_left = weibull_reliability(u_left, shape, scale)
            r_right = weibull_reliability(u_right, shape, scale)
            integral += (r_left + r_right) * dt / 2.0
        if integral <= 0:
            continue
        cost_rate = numerator / integral
        if cost_rate < best_cost_rate:
            best_cost_rate = cost_rate
            best_interval = t
    mttf = weibull_mean_life(shape, scale)
    rtf_cost_rate = corrective_cost / mttf if mttf > 0 else float("inf")
    savings_pct = (rtf_cost_rate - best_cost_rate) / rtf_cost_rate * 100 if rtf_cost_rate > 0 else 0
    return {
        "optimal_interval_hours": round(best_interval, 1),
        "optimal_cost_rate_per_hour": round(best_cost_rate, 4),
        "run_to_failure_cost_rate": round(rtf_cost_rate, 4),
        "savings_vs_rtf_pct": round(savings_pct, 2),
        "strategy": "preventive_replacement",
    }
