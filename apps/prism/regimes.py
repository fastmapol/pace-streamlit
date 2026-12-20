"""Illustrative scattering-regime map."""
from pathlib import Path
import numpy as np
import plotly.graph_objects as go
import streamlit as st

def render_regimes(frames,colors):
    st.subheader("Scattering regimes")
    st.image(str(Path(__file__).parent/"assets/regimes.svg"),use_container_width=True)
    st.latex(r"x=2\pi r/\lambda,\qquad t_{\rm abs}=4m_ix")
    x=np.geomspace(.01,1e4,400)
    f=go.Figure()
    f.add_vrect(x0=.01,x1=.3,fillcolor="#6cb6e8",opacity=.15,line_width=0)
    f.add_vrect(x0=.3,x1=10,fillcolor="#a0a0a0",opacity=.12,line_width=0)
    xx=np.geomspace(10,1e4,200)
    f.add_trace(go.Scatter(x=np.r_[xx,xx[::-1]],y=np.r_[.025/xx,np.full(len(xx),1e-6)],fill="toself",fillcolor="rgba(22,131,107,.15)",line=dict(width=0),name="Large + weak absorption"))
    for k,c in [(0.1,"#16836b"),(1.,"#d97706")]:
        f.add_trace(go.Scatter(x=x,y=k/(4*x),name=f"4mi x = {k:g}",line=dict(color=c,dash="dash")))
    for i,d in enumerate(frames):
        p=d.mi>0
        f.add_trace(go.Scatter(x=d.loc[p,"x_eff"],y=d.loc[p,"mi"],mode="lines+markers",name=d.curve.iloc[0],marker=dict(size=4),line=dict(color=colors[i%len(colors)]),customdata=d.loc[p,"wavelength_nm"],hovertemplate="x=%{x:.3g}<br>mi=%{y:.3g}<br>λ=%{customdata:.1f} nm<extra>%{fullData.name}</extra>"))
    f.update_layout(height=460,xaxis=dict(type="log",range=[-2,4],title="Effective size parameter"),yaxis=dict(type="log",range=[-6,0],title="Imaginary RI magnitude"),legend=dict(orientation="h"))
    st.plotly_chart(f,use_container_width=True)
    st.caption("Blue: Rayleigh candidate (also require |m|x small). Green: x ≥ 10 and 4mi x ≤ 0.1. Internal optical depth above one indicates substantial attenuation. Zero mi omitted on log axes. Effective radius markers are not bounds on every particle. These are heuristic limits.")
