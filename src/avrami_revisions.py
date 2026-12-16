"""Baseline audit and effective optical-onset bounds used by Notebook 2."""
import numpy as np
from scipy.signal import savgol_filter


def baseline_audit(signal, baseline_window, fit_window, dt):
    y = np.asarray(signal, dtype=float)
    b0, b1 = map(int, baseline_window)
    start, stop = map(int, fit_window)
    if y.ndim != 1 or not np.isfinite(y).all() or not np.isfinite(dt) or dt <= 0:
        raise ValueError("Use a finite 1D trace and positive finite sampling interval.")
    if not (0 <= b0 < b1 <= start < stop <= len(y)) or b1-b0 < 5 or stop-start < 20:
        raise ValueError("Use >=5 baseline samples before >=20 fit samples.")
    baseline = y[b0:b1]
    median = float(np.median(baseline))
    sigma = float(1.4826*np.median(abs(baseline-median)))
    floor = max(1e-8, abs(median)*1e-8)
    span = 3*max(sigma, floor)
    t = np.arange(b1-b0)*dt
    slope = float(np.polyfit(t-t.mean(), baseline, 1)[0])
    excursion = float(np.max(y[start:stop])-median)
    if excursion <= max(5*sigma, floor):
        raise ValueError("No resolved positive optical excursion.")
    return dict(baseline_median=median, baseline_robust_scatter=sigma,
                baseline_lower=median-span, baseline_upper=median+span,
                baseline_slope_per_s=slope,
                baseline_observed_swing_fraction=abs(slope)*(t[-1]-t[0])/excursion,
                extrapolated_swing_fraction=abs(slope)*(stop-b1)*dt/excursion,
                selected_excursion=excursion, baseline_points=b1-b0,
                bounds_interpretation="median +/-3 robust scatter; conservative sensitivity band, not a CI")



def optical_onset_bounds(short_signal, baseline_window, fit_window, dt, padding=5):
    """Common SP775-derived bracket for the per-channel effective onset fits.

    Threshold crossings over raw/5/7/11-point traces, at 3/5/10 robust scatter,
    plus a stated padding. The upper bound does not exceed the first raw 10%
    optical-excursion crossing. The padding covers up to the half-support of the
    largest smoothing window; it is not a physical or statistical uncertainty.
    """
    y = np.asarray(short_signal, dtype=float)
    audit = baseline_audit(y, baseline_window, fit_window, dt)
    start, stop = map(int, fit_window)
    b = audit["baseline_median"]
    sigma = max(audit["baseline_robust_scatter"], 1e-8)
    crossings = []
    for window in [0, 5, 7, 11]:
        z = y if window == 0 else savgol_filter(y, window, 2)
        for multiplier in [3, 5, 10]:
            hit = z[:stop] > b+multiplier*sigma
            runs = np.convolve(hit.astype(int), np.ones(5, dtype=int), mode="valid")
            ix = np.flatnonzero(runs == 5)
            if len(ix) and ix[0] >= baseline_window[1]:
                crossings.append(int(ix[0]))
    if not crossings:
        raise ValueError("No resolved onset bracket from the initial short-band rise.")
    raw10 = np.flatnonzero(y[:stop]-b >= .1*audit["selected_excursion"])
    upper10 = float(raw10[0]) if len(raw10) else float(stop-1)
    lower = max(float(start), float(min(crossings)-padding))
    upper = min(float(stop-1), float(max(crossings)+padding), upper10)
    if upper <= lower:
        raise ValueError("Onset bracket is empty; inspect the selected event.")
    return dict(onset_lower_index=lower, onset_upper_index=upper,
                threshold_detection_min=min(crossings), threshold_detection_max=max(crossings),
                padding_observations=padding, raw_SP775_t10_index=upper10,
                onset_interpretation="effective optical-origin sensitivity bracket; not a measured nucleation interval")

