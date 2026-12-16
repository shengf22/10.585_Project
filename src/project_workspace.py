"""Shared paths and display helpers for the four curated notebooks."""

from plot_style import load_plt_setting
load_plt_setting()
from pathlib import Path
import pandas as pd
from IPython.display import Image,display
ROOT=Path(__file__).resolve().parents[1]
PARTS=('01_pl_features_and_intervals','02_kinetic_model_comparison','03_strength_and_color_tests','04_dl_explainability')
def output(part):return ROOT/'outputs'/PARTS[part-1]
def table(part,relative,**kwargs):return pd.read_csv(output(part)/relative,**kwargs)
def figure(part,relative):return display(Image(filename=str(output(part)/relative)))
