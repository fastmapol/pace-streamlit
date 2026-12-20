# Optics Lab

Select **Optics Lab** on the hub, or run independently:

```bash
python -m pip install -r apps/prism/requirements.txt
python -m streamlit run apps/prism/app.py
```

Interactive numerical spherical Mie spectra for Qext, Qsca, Qabs and SSA; compare sizes (M6 presets), absorption magnitudes or spectral absorption exponents. Single spheres and volume lognormals, wavelength or effective-size-parameter axes, UV/HARP2/SWIR markers, analytical limiting curves, Kext and extinction correction, regime indicators and CSV export. Constant RI is the default. Spectral extrapolation is illustrative. No validation data required. The model is not an atmospheric radiative transfer or retrieval processor.

The **Mueller matrix** tab computes six independent spherical scattering elements versus scattering angle on explicit request. Compare the current aerosol curves at a fixed wavelength or multiple wavelengths for a fixed aerosol. Includes signed polarization, normalized ratios, fixed-volume and fixed-reference-AOD kernels, angular checks and CSV export. No PRISM dependency; angular calculation can be expensive for broad coarse modes.

### Development

`mie.py` implements numerical scattering and analytical limiting curves; `regimes.py` renders the regime map; `app.py` contains the interface. Run `python -m pytest tests/prism -q` from repository root after installing pytest. No HUB5 runtime dependency.

### Refractive index spectra

Expand **Refractive index spectra** above the optical efficiency plots to inspect the real and imaginary RI actually used for each wavelength. Repeated spectra are deduplicated separately in each panel. The imaginary axis can be linear (including zero) or logarithmic. The wavelength axis remains in nm even when optical efficiencies use size parameter x. No additional Mie calculations are required.

### OPAC reference comparison

Expand **OPAC aerosol types — spectral RI fitting** and load the original OPAC 4.0b ZIP on demand (Zenodo record 7275005), or upload a local copy. Select native aerosol components and humidity, adjust the wavelength interval and four independent fitting parameters, optionally fit one selected reference, and compare real/imaginary RMSE across selected components. Imaginary RI uses a logarithmic axis by default. Native signed imaginary RI is converted to positive magnitude as in the PRISM database parser. No interpolation or extrapolation of reference samples; zero absorption is excluded only for log plots and log metrics. Fitting is independent from the main Mie controls. No HUB5 runtime dependency. Network failure is handled without blocking the Optics Lab.
