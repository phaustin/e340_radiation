# MODTRAN reference runs

Raw output from the University of Chicago page
<https://climatemodels.uchicago.edu/modtran/> (MODTRAN3 version 1.3), saved on 2026-12-25.

| File | CO2 (ppm) |
|---|---|
| `tropical_co2_400.txt` | 400 |
| `tropical_co2_800.txt` | 800 |

The other settings are the page's defaults: CH4 1.7 ppm, tropospheric ozone 28 ppb, scale
factors of 1 for stratospheric ozone, water vapour and freons, no temperature offset, tropical
atmosphere, no clouds or rain, sensor at 70 km looking down.

Both runs came from this address, with `pco2` changed:

    https://climatemodels.uchicago.edu/cgi-bin/modtran/modtran.cgi?pco2=800&ch4=1.7&trop_o3=28&strat_o3=1&Toffset=0&h2otscaled=0&h2orat=1&scalefreon=1&model=1&icld=0&altitude=70&i_obs=180&i_save=0

With exactly the default settings the page shows a saved file instead of running the model, so
the 400 ppm run used `pco2=400.0`. This is a shared teaching server: save runs and reuse them.
