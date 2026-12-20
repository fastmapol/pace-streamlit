# MAPOL Visualization Lab

Independent scientific web applications for aerosol optics and satellite validation. Research results are preliminary; this is not an official NASA data distribution service.

## Launch

From the repository root, using Python 3.12 recommended:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The landing page links to two independent applications:

| Application | Entry point | Documentation |
|---|---|---|
| Validation Explorer | `apps/narwhal/app.py` | [User guide](apps/narwhal/README.md) |
| Optics Lab | `apps/prism/app.py` | [User guide](apps/prism/README.md) |

For a standalone installation, install only the corresponding application's requirements and launch its entry point:

```bash
# Validation Explorer
python -m pip install -r apps/narwhal/requirements.txt
python -m streamlit run apps/narwhal/app.py

# Optics Lab (independent environment if desired)
python -m pip install -r apps/prism/requirements.txt
python -m streamlit run apps/prism/app.py
```

For Streamlit Community Cloud, set the main file to root `app.py` for the complete hub. Existing deployments using `explorer/app.py` also open the same hub through a minimal compatibility launcher. No scientific code lives in that directory. Root `app.py` is the recommended entry for new deployments.

## Repository layout

```text
app.py                 # Navigation and landing page only
apps/
  narwhal/             # Validation Explorer: data, statistics, imagery
  prism/               # Optics Lab: Mie scattering, Mueller matrices, regimes
tests/
  narwhal/             # Validation tests
  prism/               # Optical calculation tests
compact_csv.py         # Validation dataset preparation
requirements.txt       # Combined runtime dependencies
.streamlit/            # Shared Streamlit configuration
```

Each application owns its scientific code, assets, dependencies and user guide. Neither imports the other or HUB5. To add a tool, create a new directory in `apps/`, provide its own entry point and requirements, and register it in the root `TOOLS` list.

## Tests

```bash
python -m pip install pytest
python -m pytest tests -q
```

Run interface smoke checks for the hub and both standalone entry points before deployment.

## About and acknowledgments

Developed and maintained by Meng Gao ([meng.gao@nasa.gov](mailto:meng.gao@nasa.gov)). Supported by the NASA PACE Team for PACE polarimeter product validation and scientific exploration. We acknowledge AERONET, NASA GIBS and Natural Earth. See the [Validation Explorer guide](apps/narwhal/README.md) for detailed data conventions and attribution. Authorship and acknowledgments do not establish copyright ownership or a software license; formal reuse terms remain subject to applicable release review.
