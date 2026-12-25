---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3 (ipykernel)
  language: python
  name: python3
---

# Longwave spectrum of a tropical atmosphere with ARTS

This notebook uses the line-by-line model [ARTS](https://www.radiativetransfer.org) to compute
the infrared spectrum seen by a sensor looking down from 70 km, with 400 ppm CO$_2$ and
1.7 ppm CH$_4$. It is the reference calculation for a web page similar to the University of
Chicago [MODTRAN page](https://climatemodels.uchicago.edu/modtran/), and is compared with that page below.

The first run downloads about 1 GB of ARTS data (3 GB unpacked) into `~/.cache/arts`.

```{code-cell} ipython3
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import pyarts

pyarts.cat.download.retrieve()

c = pyarts.arts.constants.c
h = pyarts.arts.constants.h
kb = pyarts.arts.constants.k
CM1 = 100 * c  # Hz per cm^-1
```

## Set up the model

- **Lines:** H$_2$O, CO$_2$, O$_3$, CH$_4$, N$_2$O, N$_2$ and O$_2$, from the ARTS line catalog.
- **Continuum:** MT_CKD 4.3 for water vapour, and older MT_CKD versions for the other gases.
- **Line cutoff:** 25 cm$^{-1}$, which the MT_CKD continuum assumes. ARTS can't combine a cutoff
  with line mixing, so line mixing is off. This affects the CO$_2$ band near 667 cm$^{-1}$ most.
- **Surface:** a blackbody at the temperature of the lowest level.

```{code-cell} ipython3
SPECIES = {
    "H2O": "H2O, H2O-SelfContCKDMT430, H2O-ForeignContCKDMT430",
    "CO2": "CO2, CO2-CKDMT252",
    "O3": "O3",
    "CH4": "CH4",
    "N2O": "N2O",
    "N2": "N2, N2-CIAfunCKDMT252, N2-CIArotCKDMT252",
    "O2": "O2, O2-CIAfunCKDMT100",
}
GAS = {name: i for i, name in enumerate(SPECIES)}


def make_workspace():
    """Load the spectroscopy and choose the model options."""
    ws = pyarts.workspace.Workspace(verbosity=0)
    ws.PlanetSet(option="Earth")
    ws.water_p_eq_agendaSet()
    ws.iy_main_agendaSet(option="Emission")
    ws.ppath_agendaSet(option="FollowSensorLosPath")
    ws.ppath_step_agendaSet(option="GeometricPath")
    ws.iy_space_agendaSet()
    ws.iy_surface_agendaSet()
    ws.surface_rtprop_agendaSet(option="Blackbody_SurfTFromt_surface")
    ws.stokes_dim = 1
    ws.AtmosphereSet1D()
    ws.jacobianOff()
    ws.cloudboxOff()
    ws.iy_unit = "1"

    ws.f_grid = np.array([2.0, 2200.0]) * CM1  # replaced in each run
    ws.abs_speciesSet(species=list(SPECIES.values()))
    ws.abs_lines_per_speciesReadSpeciesSplitCatalog(basename="lines/")
    ws.abs_lines_per_speciesCutoff(option="ByLine", value=25 * CM1)
    ws.abs_lines_per_speciesTurnOffLineMixing()
    ws.ReadXML(ws.predefined_model_data, "model/mt_ckd_4.3/H2O.xml")
    ws.propmat_clearsky_agendaAuto()
    ws.lbl_checkedCalc()
    return ws


def set_atmosphere(ws, name="tropical", co2_ppm=400.0, ch4_ppm=1.7):
    """Read an AFGL (Fascod) profile and scale CO2 and CH4 to the given surface values."""
    ws.p_grid = np.geomspace(1013e2, 3.0, 81)
    ws.AtmRawRead(basename=f"planets/Earth/Fascod/{name}/{name}")
    ws.AtmFieldsCalc()
    vmr = np.array(ws.vmr_field.value)
    for gas, ppm in (("CO2", co2_ppm), ("CH4", ch4_ppm)):
        vmr[GAS[gas]] *= ppm * 1e-6 / vmr[GAS[gas], 0, 0, 0]
    ws.vmr_field = vmr
    z, t = np.array(ws.z_field.value), np.array(ws.t_field.value)
    ws.z_surface = z[0]
    ws.t_surface = t[0]
    return z[:, 0, 0], t[:, 0, 0], vmr[:, :, 0, 0]


def radiance(ws, wavenumbers, altitude=70e3, zenith=(180.0,)):
    """Monochromatic radiance in W m-2 sr-1 (cm-1)-1, one row per zenith angle.

    A zenith angle of 180 degrees looks straight down and 0 looks straight up.
    """
    zenith = np.asarray(zenith, dtype=float)
    ws.f_grid = wavenumbers * CM1
    ws.atmfields_checkedCalc()
    ws.atmgeom_checkedCalc()
    ws.cloudbox_checkedCalc()
    ws.sensorOff()
    ws.sensor_pos = np.full((zenith.size, 1), altitude)
    ws.sensor_los = zenith[:, None]
    ws.sensor_checkedCalc()
    ws.yCalc()
    return np.array(ws.y.value).reshape(zenith.size, -1) * CM1


def planck(wavenumbers, temperature):
    """Blackbody radiance in W m-2 sr-1 (cm-1)-1."""
    f = wavenumbers * CM1
    return 2 * h * f**3 / c**2 / np.expm1(h * f / (kb * temperature)) * CM1


ws = make_workspace()
height, temperature, vmr = set_atmosphere(ws)
print(f"surface temperature {temperature[0]:.1f} K, top level {height[-1] / 1e3:.0f} km")
```

## The atmosphere

```{code-cell} ipython3
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 5), sharey=True)
ax1.plot(temperature, height / 1e3)
ax1.set(xlabel="temperature (K)", ylabel="height (km)")
for gas in ("H2O", "CO2", "O3", "CH4", "N2O"):
    ax2.semilogx(vmr[GAS[gas]] * 1e6, height / 1e3, label=gas)
ax2.set(xlabel="mixing ratio (ppm)")
ax2.legend()
fig.suptitle("AFGL tropical profile")
for ax in (ax1, ax2):
    ax.grid(alpha=0.3)
```

## The spectrum looking down from 70 km

ARTS computes the radiance at single wavenumbers, here every 0.1 cm$^{-1}$. This takes one to two
minutes. The radiances are then averaged over 2 cm$^{-1}$, centred on 2, 4, ... 2200 cm$^{-1}$ like
the MODTRAN output, and multiplied by $\pi$ to give the flux that a surface with the same radiance
in every direction would emit.

```{code-cell} ipython3
step, width = 0.1, 2.0
n = round(width / step)
fine = 1 + step * (np.arange(round(2200 / step)) + 0.5)
spectrum = radiance(ws, fine)[0]

k_plot = fine.reshape(-1, n).mean(axis=1)
flux_plot = np.pi * spectrum.reshape(-1, n).mean(axis=1)

fig, ax = plt.subplots(figsize=(10, 5.5))
for T in (300, 280, 260, 240, 220):
    ax.plot(k_plot, np.pi * planck(k_plot, T), "--", lw=1, label=f"{T} K")
ax.plot(k_plot, flux_plot, "k", lw=1, label="ARTS")
ax.set(
    xlabel="wavenumber (cm$^{-1}$)",
    ylabel=r"$\pi \times$ radiance (W m$^{-2}$ / cm$^{-1}$)",
    title="Tropical atmosphere, 400 ppm CO$_2$, looking down from 70 km",
    xlim=(0, 2200),
    ylim=(0, None),
)
ax.legend()
ax.grid(alpha=0.3)
print(f"pi x nadir radiance, 1-2201 cm-1: {np.pi * spectrum.sum() * step:.1f} W/m2")
```

## Comparison with MODTRAN

The saved runs in `data/modtran` come from the Chicago page, which uses MODTRAN3 version 1.3 from
1995. Its "Upward IR Heat Flux" is also $\pi$ times the radiance straight down. MODTRAN includes
freons, which this ARTS setup does not, and its tropospheric ozone is set to 28 ppb.

```{code-cell} ipython3
def read_modtran(path):
    """Wavenumber (cm-1) and pi x total radiance (W m-2 / cm-1) from raw MODTRAN output."""
    rows, started = [], False
    for line in Path(path).read_text(errors="replace").splitlines():
        words = line.split()
        if "FREQ" in words[:2]:
            started = True
        if not started or len(words) != 12:
            continue
        try:
            rows.append([float(word) for word in words])
        except ValueError:  # a page header
            continue
    table = np.array(rows)
    return table[:, 0], np.pi * 1e4 * table[:, 8]


k_mod, flux_mod = read_modtran("../data/modtran/tropical_co2_400.txt")
_, flux_mod_800 = read_modtran("../data/modtran/tropical_co2_800.txt")
assert np.allclose(k_mod, k_plot)

fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(10, 7.5), sharex=True, height_ratios=(3, 1), layout="constrained"
)
ax1.plot(k_plot, planck(k_plot, temperature[0]) * np.pi, "--", color="0.6", lw=1, label="surface")
ax1.plot(k_mod, flux_mod, color="tab:orange", lw=1, label="MODTRAN3")
ax1.plot(k_plot, flux_plot, color="tab:blue", lw=1, label="ARTS")
ax1.set(ylabel=r"$\pi \times$ radiance (W m$^{-2}$ / cm$^{-1}$)", ylim=(0, None))
ax1.legend()
ax2.plot(k_plot, flux_plot - flux_mod, "k", lw=0.7)
ax2.set(xlabel="wavenumber (cm$^{-1}$)", ylabel="ARTS - MODTRAN", xlim=(0, 2200))
for ax in (ax1, ax2):
    ax.grid(alpha=0.3)

print("band (cm-1)   MODTRAN    ARTS   difference (W/m2)")
edges = [1, 100, 300, 540, 620, 720, 800, 980, 1080, 1250, 1400, 2201]
for low, high in [*zip(edges[:-1], edges[1:]), (1, 2201)]:
    band = (k_plot > low) & (k_plot <= high)
    mod, arts = 2 * flux_mod[band].sum(), 2 * flux_plot[band].sum()
    print(f"{low:5d}-{high:<5d} {mod:9.2f} {arts:8.2f} {arts - mod:+8.2f}")
```

## Upward flux and the effect of doubling CO$_2$

The real upward flux adds up radiance over all downward-looking angles:

$$F = 2\pi \int_0^1 I(\mu)\, \mu \, d\mu$$

Three Gaussian angles are used here, with one wavenumber every 1 cm$^{-1}$. That spacing is far too
coarse for a spectrum, but the errors average out in the total.

```{code-cell} ipython3
def upward_flux(ws, step=1.0):
    """Flux at 70 km, 1-2201 cm-1 (W m-2), and pi x the nadir radiance."""
    k = np.arange(1 + step / 2, 2201, step)
    x, w = np.polynomial.legendre.leggauss(3)
    mu, w = (x + 1) / 2, w / 2
    rad = radiance(ws, k, zenith=np.append(180 - np.degrees(np.arccos(mu)), 180.0))
    total = rad.sum(axis=1) * step
    return 2 * np.pi * np.sum(w * mu * total[:3]), np.pi * total[3]


results = {}
for co2 in (400, 800):
    set_atmosphere(ws, co2_ppm=co2)
    results[co2] = upward_flux(ws)
    print(f"{co2} ppm: flux {results[co2][0]:.2f}, pi x nadir {results[co2][1]:.2f} W/m2")
print(f"doubling CO2 cuts the flux by {results[400][0] - results[800][0]:.2f} W/m2")
print(f"pi x nadir falls by {results[400][1] - results[800][1]:.2f} W/m2 in ARTS "
      f"and {2 * (flux_mod - flux_mod_800).sum():.2f} W/m2 in MODTRAN")
```

## Check: no absorbing gases

With every gas removed, the sensor should see the surface as a blackbody.

```{code-cell} ipython3
set_atmosphere(ws)
ws.vmr_field = np.zeros_like(np.array(ws.vmr_field.value))
k = np.arange(100.0, 1501.0, 10.0)
bare = radiance(ws, k)[0]
error = np.max(np.abs(bare / planck(k, temperature[0]) - 1))
print(f"largest relative difference from the Planck function: {error:.1e}")
```
