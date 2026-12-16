"""Nominal acquisition timing and optical detection used by Notebook 2."""
import numpy as np
from scipy.signal import savgol_filter

DT_SECONDS = 1 / 3
NOMINAL_FIRST_TIME_SECONDS = 31 / 3


def nominal_time_axis(n_observations):
    return NOMINAL_FIRST_TIME_SECONDS + np.arange(n_observations)*DT_SECONDS



def smooth(signal):
    y = np.asarray(signal, dtype=float)
    if y.ndim != 1 or len(y) < 15 or not np.isfinite(y).all():
        raise ValueError("Expected a finite one-dimensional trace with >=15 points.")
    return savgol_filter(y, 11, 2)



def first_detection(signal, threshold=5., sustain=5):
    y = np.asarray(signal, dtype=float)
    s = smooth(y)
    baseline = float(np.median(y[:10]))
    noise = max(float(1.4826*np.median(np.abs(y[:10]-baseline))), 1e-8)
    hits = np.convolve((s > baseline+threshold*noise).astype(int),
                       np.ones(sustain, dtype=int), mode="valid")
    ix = np.flatnonzero(hits == sustain)
    if not len(ix):
        return np.nan
    # A very early crossing may indicate a bad baseline or left censoring.
    return float(ix[0]) if ix[0] >= 10 else np.nan

