# Handoff: longwave spectrum website (2026-12-25)

## Goal

A web page that shows longwave atmospheric spectra with the same setup as the University of
Chicago [MODTRAN page](https://climatemodels.uchicago.edu/modtran/), but with modern radiation
code. The plan is to do the line-by-line physics once in Python with ARTS, save absorption tables,
and let a static page do the fast calculation in JavaScript. A static page can go on GitHub Pages
with no server to maintain.

## Where things stand

The ARTS reference calculation works and agrees with MODTRAN. No tables or web page exist yet.
Everything below is committed and pushed to `main`.

| File | What it is |
|---|---|
| `pixi.toml`, `pixi.lock` | ARTS (`pyarts`) 2.6.20 from the `rttools` conda channel, `osx-arm64` only |
| `notebooks/arts_tropical_spectrum.md`, `.ipynb` | the reference calculation; the `.ipynb` has saved plots |
| `myst.yml`, `index.md` | Jupyter Book 2 setup; add new notebooks (the `.ipynb`) under `toc` |
| `scripts/make_offline.py` | makes a copy of the book that opens from disk without a server |
| `data/modtran/` | two raw MODTRAN runs and a README with their settings and address |

ARTS keeps 3 GB of line data in `~/.cache/arts`; the notebook downloads it if it is missing.

To open the notebook:

    cd ~/repos/e340_radiation && pixi run jupyter lab notebooks/arts_tropical_spectrum.ipynb

To read the notebooks as static pages, without running anything:

    pixi run offline && open _build/offline/index.html

`pixi run book` builds the normal web version. For GitHub Pages it would need `BASE_URL` set to
`/e340_radiation`; the task leaves it empty. Nothing has been published.

To rerun the ARTS notebook (about 5 minutes on all cores), from `notebooks/`:

    pixi run jupytext --to ipynb --execute arts_tropical_spectrum.md

## Results

AFGL tropical profile, CH4 1.7 ppm, sensor at 70 km looking down, 1-2201 cm-1, W/m2:

| | MODTRAN3 | ARTS |
|---|---|---|
| pi x nadir radiance, 400 ppm CO2 | 298.7 | 299.1 |
| change for 800 ppm | -3.3 | -3.3 |
| true upward flux, 400 ppm | not available | 271.2 |
| change in true flux for 800 ppm | not available | -2.7 |

- No band in the notebook's table differs by more than 0.8 W/m2.
- With all gases removed, ARTS matches the surface Planck curve to 2e-15.
- Sampling every 1 cm-1 instead of 0.1 changes the total by about 0.2 W/m2 or less, so sampled
  wavenumbers should work in the browser.

The ARTS 400 ppm total is 299.1 on the 0.1 cm-1 grid and 298.9 on the 1 cm-1 grid. The changes
for 800 ppm use the 1 cm-1 grid.

## What we learned about the Chicago page

- It runs **MODTRAN3 version 1.3 (1995)**, 2-2200 cm-1 in steps of 2 cm-1.
- Its "Upward IR Heat Flux" is pi x the radiance straight down, not a flux over all angles. The
  page multiplies by 3.14, so it shows 298.5 where we get 298.7 with the full value of pi.
- Settings go in an ordinary web address, so runs can be fetched with `curl`; see
  `data/modtran/README.md`. The exact default settings return a saved file instead of a new run.
- It is a shared teaching server. Keep to a few dozen saved runs, not a large sweep.

Controls to reproduce, with defaults:

| Control | Default |
|---|---|
| CO2 (ppm) | 400 |
| CH4 (ppm) | 1.7 |
| tropospheric ozone (ppb) | 28 |
| stratospheric ozone, water vapour and freon scales | 1 |
| temperature offset (C) | 0 |
| with an offset, hold fixed | water vapour pressure (or relative humidity) |
| atmosphere | tropical; also midlatitude and subarctic summer and winter, 1976 US Standard |
| clouds and rain | none; 14 choices in all |
| altitude (km) | 70 |
| direction | looking down (or up) |

It also plots by wavenumber or wavelength, shows profiles (pressure, temperature, water vapour,
ozone, CO2, CH4), saves one run as a background curve, and shows the raw output.

## Next steps

1. **Build absorption tables from ARTS.** Per-gas absorption for H2O, CO2, O3, CH4 and N2O on a
   pressure and temperature grid, at single wavenumbers about 0.1 cm-1 apart. Don't average
   absorption over wider bins, because transmission isn't linear in it; average the radiances
   instead. Keep the water vapour continuum separate, since its self part depends on the square of
   the humidity. The earlier estimate of 15-20 MB was for 100-1500 cm-1, so allow about half as
   much again for 2-2200.
2. **Write the fast calculation in Python first,** with no scattering, and test it against the
   ARTS notebook and the saved MODTRAN runs.
3. Port it to JavaScript and build the page. Simple absorbing layers would do for clouds at first.

## Open questions

- **1250-1310 cm-1:** ARTS is lower than MODTRAN here, which is most of the largest band
  difference. Not investigated. Compare the CH4 and N2O amounts in the two models first.
- **Near 2200 cm-1:** ARTS drops slightly below MODTRAN. Tiny effect; cause unknown.
- **Line mixing is off.** ARTS refuses to combine it with the 25 cm-1 line cutoff that the MT_CKD
  continuum assumes. It mostly affects the CO2 band, so test its effect on CO2 doubling.
- **Freons** are in MODTRAN but not in our ARTS setup.
- **US Standard profile:** the ARTS `Fascod` folder has the other five atmospheres but not this one.
- **Not checked yet:** RRTMG fluxes (through `climlab`) and the Nimbus IRIS observations.
- **Show both numbers?** The page could give pi x nadir radiance and the true flux, labelled.

## Loose ends in other repos

- **`e440_clouds`:** `scripts/clean_eoas_ubc.py` is not committed. It deletes everything on the
  `eoas_ubc` conda channel except `osx-arm64` files. It has only been tested with a stand-in
  client, and nothing has been deleted. Without `--delete` it only lists files. The suggested
  command keeps two packages that the book may need:
  `python3 scripts/clean_eoas_ubc.py --delete --keep cloudlib gen_utils`
- **`e440_clouds`:** `cloudlib` and `gen_utils` are still paths on this Mac in `pyproject.toml`, so
  the environment can't install elsewhere. Both are on `eoas_ubc` (0.2.0 and 0.3.2), but nobody has
  checked that they match the local copies.
- **`e440_clouds`:** the book in `_build/html` was rebuilt at `5acf66b` but not published.
  `./doit.sh` publishes it, including the solutions, practice exam questions and textbook figures.
