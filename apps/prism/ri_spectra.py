"""Plot the exact RI spectra returned by the Mie calculation."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def ri_figure(frames, colors, bands, log_mi=False):
    fig = make_subplots(rows=1, cols=2, shared_xaxes=False,
                        subplot_titles=["Real refractive index", "Imaginary refractive index"])
    seen = [set(), set()]
    for i, frame in enumerate(frames):
        w = frame["wavelength_nm"].to_numpy()
        for col, field in enumerate(("mr", "mi"), 1):
            v = frame[field].to_numpy()
            signature = (tuple(w), tuple(v))
            if signature in seen[col-1]:
                continue
            seen[col-1].add(signature)
            label = (f"mr550={frame.mr550.iloc[0]:g}, cr={frame.cr.iloc[0]:g}" if field == "mr"
                     else f"mi550={frame.mi550.iloc[0]:g}, β={frame.beta.iloc[0]:g}")
            y = np.where(v > 0, v, np.nan) if field == "mi" and log_mi else v
            fig.add_trace(go.Scatter(x=w, y=y, name=label, mode="lines",
                                     line=dict(color=colors[i % len(colors)], width=2),
                                     hovertemplate="λ=%{x:.1f} nm<br>" + field + "=%{y:.6g}<extra>%{fullData.name}</extra>"),
                          row=1, col=col)
    if frames:
        lo, hi = frames[0].wavelength_nm.min(), frames[0].wavelength_nm.max()
        for band in bands:
            if lo <= band <= hi:
                fig.add_vline(x=band, line_width=.6, line_dash="dot", line_color="gray")
        if lo <= 550 <= hi:
            fig.add_vline(x=550, line_width=1.2, line_dash="dash", line_color="#64748b")
    for col in (1, 2):
        fig.update_xaxes(title_text="Wavelength (nm)", type="log", row=1, col=col)
    fig.update_yaxes(title_text="mr", row=1, col=1)
    fig.update_yaxes(title_text="mi (positive magnitude)", type="log" if log_mi else "linear", row=1, col=2)
    fig.update_layout(height=380, margin=dict(t=55,b=40), legend=dict(orientation="h", y=-.23))
    return fig

def render_ri(frames, colors, bands):
    with st.expander("Refractive index spectra", expanded=False):
        log_mi = st.checkbox("Logarithmic imaginary RI axis", value=False, key="ri_log_mi")
        st.plotly_chart(ri_figure(frames, colors, bands, log_mi), use_container_width=True,
                        config={"displaylogo": False})
        st.caption("Spectra used by the numerical Mie calculation, independent of particle size. Identical curves are shown once per panel; colors follow the first matching optical curve. Dotted guides: HARP2 bands and illustrative UV/SWIR bands; dashed: 550 nm.")
        if log_mi and any((d.mi == 0).any() for d in frames):
            st.caption("Zero absorption is omitted on the logarithmic axis. Switch to linear to display it.")
