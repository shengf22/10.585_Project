[README.md](https://github.com/user-attachments/files/36464795/README.md)
# Four-notebook analysis

The four original notebooks are preserved byte for byte. The folder contains
their raw data, active helper functions, required precomputed inputs, current
outputs, and one verified Python environment (`.venv-3`, Python 3.12.5).

## Run

From this folder, run all four notebooks in order without rewriting them:

```sh
.venv-3/bin/python src/run_notebooks.py
```

To run one notebook, append `01`, `02`, `03`, or `04`:

```sh
.venv-3/bin/python src/run_notebooks.py 04
```

The launcher executes the original cells and saves their CSV/PNG/SVG outputs
in the existing `outputs/` folders. It checks that each notebook file remains
unchanged. Notebook 2 refits the full cohort and can take considerable time.
Notebook 3 uses its existing evolving-color fit cache when present.

For interactive use, select `.venv-3/bin/python` as the notebook kernel.
**Notebook 2 already used `D` before loading it.** The launcher supplies this
missing initialization. To run its untouched cells interactively, first run
the following in the kernel console or an unsaved scratch cell:

```python
%run src/run_notebooks.py --prepare
```

For a new environment, use Python 3.12 and install `requirements.txt`, which
records the package versions verified during cleanup.

## Retained inputs and outputs

- `data.h5`, key `df`: the original measured traces and metadata.
- `src/`: acquisition timing, onset bounds, kinetic fits, plot/display helpers,
  the frozen network/input conversion, and the launcher. Retained scientific
  function bodies were preserved.
- `reference_evidence/original_dl/models/regression_model/model_weights.pth`:
  the frozen weights loaded by Notebook 4; this path is required by its helper.
- `outputs/01_pl_features_and_intervals/`: inventory, example features,
  feature-extraction figures, and t0–t90 interval selections.
- `outputs/02_kinetic_model_comparison/`: cohort membership and the current
  t0–t90 fits, model comparisons, distributions, and processing/PCE summaries.
- `outputs/03_strength_and_color_tests/review_figures/`: evolving-color fits,
  comparisons, distributions, and processing summaries. The historical folder
  name is kept because Notebook 3 uses it directly.
- `outputs/04_dl_explainability/`: the four required upstream CSV inputs and
  the current six-descriptor/Avrami alignment tables and figures.

Cohort membership and Notebook 4's upstream CSV inputs are required existing
analysis products; the current four notebooks do not regenerate them. Keep
these files and the model weights when copying the project.
