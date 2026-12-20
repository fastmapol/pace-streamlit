"""Interactive aerosol optics lab, independent of validation data."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def render():
    st.title("Aerosol Optics Lab")
    st.caption("Numerical spherical Mie scattering · research demonstration, not a PACE retrieval")
    try:
        from aerosol_optics import spectrum, BANDS_NM, M6_RADII
    except ImportError as exc:
        st.error(f"Install the updated requirements.txt first: {exc}")
        return
    cached=st.cache_data(max_entries=64,show_spinner=False)(spectrum)
    st.sidebar.header("Aerosol parameters")
    model=st.sidebar.radio("Size distribution",["Single sphere","Volume lognormal"],index=0)
    compare=st.sidebar.radio("Color curves by",["Particle size","Absorption at 550 nm","Spectral absorption exponent"])
    if compare=="Particle size":
        preset=st.sidebar.checkbox("M6 size presets",True)
        if preset:
            radii=st.sidebar.multiselect("Volume median / particle radius (µm)",M6_RADII,default=list(M6_RADII))
        else:
            radii=[st.sidebar.number_input(f"Radius {i+1} (µm)",.005,20.,v,format="%.4f") for i,v in enumerate([.1,.3,1.,3.])]
    else:
        radii=[st.sidebar.number_input("Radius (µm)",.005,20.,.3,format="%.4f")]
    width_mode=st.sidebar.radio("Lognormal width",["M6-like (0.35 fine, 0.50 coarse)","Custom"]) if model=="Volume lognormal" else None
    width=st.sidebar.slider("σ ln r",.05,1.10,.35,.05) if width_mode=="Custom" else None
    mr=st.sidebar.slider("Real RI at 550 nm",1.33,1.65,1.45,.01)
    mi=st.sidebar.slider("Imaginary RI at 550 nm",0.,.08,.01,.0001,format="%.4f") if compare!="Absorption at 550 nm" else None
    mis=st.sidebar.multiselect("Absorption magnitudes",[0.,.0001,.001,.005,.01,.02,.03,.05,.08],default=[0.,.001,.01,.03]) if mi is None else [mi]
    spectral=st.sidebar.checkbox("Spectral RI (Cauchy + power law)",False,disabled=compare=="Spectral absorption exponent") or compare=="Spectral absorption exponent"
    cr=st.sidebar.slider("Real RI Cauchy coefficient",0.,.03,0.,.001) if spectral else 0.
    betas=st.sidebar.multiselect("β values",[-2.,-1.,0.,1.,2.,3.,4.],default=[-2.,0.,1.,3.]) if compare=="Spectral absorption exponent" else [st.sidebar.slider("Absorption exponent β",-2.,4.,0.,.1) if spectral else 0.]
    if spectral: st.warning("Spectral RI extrapolation to UV/SWIR is illustrative, not a qualified aerosol material model.")
    axis=st.sidebar.radio("Horizontal axis",["Wavelength (nm)","Effective size parameter x"])
    lo,hi=st.sidebar.slider("Wavelength range (nm)",300,2500,(355,2250),5)
    resolution=st.sidebar.select_slider("Spectral samples",options=[40,80,160,320],value=80)
    nodes=st.sidebar.select_slider("Lognormal quadrature nodes",options=[81,161,321],value=161) if model=="Volume lognormal" else 161
    limits=st.sidebar.checkbox("Overlay analytical limits where applicable",True)
    logq=st.sidebar.checkbox("Logarithmic efficiency axis",False)
    if not radii or not mis or not betas:
        st.info("Select at least one comparison curve.");return
    if lo>=hi:
        st.info("Choose a nonzero wavelength interval.");return
    wl=np.unique(np.r_[np.geomspace(lo,hi,resolution),[w for w in (*BANDS_NM,550.) if lo<=w<=hi]])
    combos=[(r,b,beta) for r in radii for b in mis for beta in betas]
    colors=["#2878b5","#e07a28","#249578","#9a62bd","#b63c57","#847135","#447e99","#686868","#d89f35"]
    figs=make_subplots(rows=2,cols=2,subplot_titles=["Extinction efficiency Qext","Scattering efficiency Qsca","Absorption efficiency Qabs","Single scattering albedo"],vertical_spacing=.13)
    all_frames=[]
    with st.spinner("Computing Mie spectra…"):
        for i,(r,b,beta) in enumerate(combos):
            sigma=0. if model=="Single sphere" else (width if width is not None else (.35 if r<=.3 else .5))
            name=f"r={r:g} µm" if compare=="Particle size" else (f"mi550={b:g}" if compare=="Absorption at 550 nm" else f"β={beta:g}")
            try:
                d=pd.DataFrame(cached(float(r),float(sigma),tuple(wl),float(mr),float(b),float(cr),float(beta),int(nodes)))
            except ValueError as exc:
                st.error(str(exc));return
            d["curve"]=name;d["radius_um"]=r;d["sigma_ln"]=sigma;d["mi550"]=b;d["mr550"]=mr;d["cr"]=cr;d["beta"]=beta
            all_frames.append(d)
            x=d.wavelength_nm if axis.startswith("Wavelength") else d.x_eff
            color=colors[i%len(colors)]
            for k,metric in enumerate(("Qext","Qsca","Qabs","SSA")):
                row,col=divmod(k,2);row+=1;col+=1
                y=d[metric].where(d[metric]>0) if logq and metric!="SSA" else d[metric]
                figs.add_trace(go.Scatter(x=x,y=y,name=name,legendgroup=name,showlegend=k==0,line=dict(color=color,width=2),customdata=d[["wavelength_nm","x_eff","mi"]],hovertemplate="%{y:.5g}<br>λ=%{customdata[0]:.1f} nm<br>x_eff=%{customdata[1]:.4g}<br>mi=%{customdata[2]:.4g}<extra>%{fullData.name}</extra>"),row=row,col=col)
                if limits:
                    for prefix,dash in (("Rayleigh","dot"),("Large","dash")):
                        a=d[prefix+"_"+metric]
                        if logq and metric!="SSA":a=a.where(a>0)
                        figs.add_trace(go.Scatter(x=x,y=a,name=name+" "+prefix,legendgroup=name,showlegend=False,line=dict(color=color,dash=dash,width=1.4),connectgaps=False,hovertemplate=prefix+": %{y:.5g}<extra></extra>"),row=row,col=col)
                figs.update_xaxes(title_text=axis,type="log",row=row,col=col)
                figs.update_yaxes(type="log" if logq and metric!="SSA" else "linear",row=row,col=col)
    figs.update_yaxes(range=[0,1.025],row=2,col=2)
    if axis.startswith("Wavelength"):
        for w in BANDS_NM:
            if lo<=w<=hi: figs.add_vline(x=w,line_width=.6,line_dash="dot",line_color="gray")
    figs.update_layout(height=720,legend=dict(orientation="h",y=1.12),margin=dict(t=100,b=30),hovermode="closest")
    st.plotly_chart(figs,use_container_width=True,config={"displaylogo":False})
    st.caption("Solid: numerical Mie. Dotted: Rayleigh approximation. Dashed: large-particle weak-absorption straight-chord approximation. Limits are masked outside illustrative applicability criteria; they are not fitted Mie curves. Vertical guides mark HARP2 plus 355/2250 nm.")
    df=pd.concat(all_frames,ignore_index=True)
    tabs=st.tabs(["Size and absorption regimes","Volume extinction","Band table","Formulas and assumptions"])
    with tabs[0]:
        fig=make_subplots(rows=1,cols=2,subplot_titles=["Effective size parameter","Internal diameter optical depth"])
        for i,d in enumerate(all_frames):
            for j,k in enumerate(("x_eff","diameter_absorption_depth")):
                fig.add_trace(go.Scatter(x=d.wavelength_nm,y=d[k].where(d[k]>0),name=d.curve.iloc[0],legendgroup=d.curve.iloc[0],showlegend=j==0,line=dict(color=colors[i%len(colors)])),row=1,col=j+1)
        for j in (1,2):
            fig.update_xaxes(type="log",title_text="Wavelength (nm)",row=1,col=j);fig.update_yaxes(type="log",row=1,col=j)
        for t in (.3,10):fig.add_hline(y=t,line_dash="dot",row=1,col=1)
        for t in (.1,1):fig.add_hline(y=t,line_dash="dot",row=1,col=2)
        fig.update_layout(height=400)
        st.plotly_chart(fig,use_container_width=True)
        st.caption("Zero absorption is omitted on logarithmic axes. For a distribution, these effective-radius indicators are not exact bounds on every particle.")
    with tabs[1]:
        fig=make_subplots(rows=1,cols=2,subplot_titles=["Kext (µm⁻¹)","Extinction correction ηext"])
        for i,d in enumerate(all_frames):
            for j,k in enumerate(("Kext","eta_ext")):
                fig.add_trace(go.Scatter(x=d.wavelength_nm,y=d[k],name=d.curve.iloc[0],legendgroup=d.curve.iloc[0],showlegend=j==0,line=dict(color=colors[i%len(colors)])),row=1,col=j+1)
        fig.add_hline(y=1,line_dash="dash",row=1,col=2)
        for j in (1,2):fig.update_xaxes(type="log",title_text="Wavelength (nm)",row=1,col=j)
        fig.update_layout(height=400);st.plotly_chart(fig,use_container_width=True)
    with tabs[2]:
        keep=df.wavelength_nm.isin([*BANDS_NM,550.])
        st.dataframe(df.loc[keep,["curve","wavelength_nm","reff_um","veff","mr","mi","x_eff","Qext","Qsca","Qabs","SSA","Kext","eta_ext"]],hide_index=True)
        st.download_button("Download all spectra (CSV)",df.to_csv(index=False),"mie_spectra.csv","text/csv")
    with tabs[3]:
        st.subheader("Exact definitions")
        st.latex(r"x=2\pi r/\lambda,\quad Q_{\rm ext}=Q_{\rm sca}+Q_{\rm abs},\quad \omega=Q_{\rm sca}/Q_{\rm ext}")
        st.latex(r"C_j=\pi r^2 Q_j,\quad m_r(\lambda)=m_{r,550}+c_r[(550/\lambda)^2-1],\quad m_i(\lambda)=m_{i,550}(550/\lambda)^\beta")
        st.markdown("For volume lognormals, the plotted bulk Q is projected-area weighted, and SSA is the ratio of integrated scattering and extinction, not the average of individual SSA values.")
        st.latex(r"r_{\rm eff}=r_v e^{-\sigma^2/2},\quad v_{\rm eff}=e^{\sigma^2}-1,\quad \bar Q_j=K_j/\langle 3/(4r)\rangle_V")
        st.latex(r"K_j=\langle 3Q_j/(4r)\rangle_V,\quad \tau=V_{\rm col}K_{\rm ext},\quad \eta_{\rm ext}=2r_{\rm eff}K_{\rm ext}/3")
        st.subheader("Rayleigh limit")
        st.latex(r"F=(m^2-1)/(m^2+2),\quad Q_{\rm sca}\simeq(8/3)x^4|F|^2,\quad Q_{\rm abs}\simeq4x\,\mathrm{Im}(F)")
        st.markdown("Positive imaginary RI convention in formulas; miepython receives mr−i mi. Leading-order weak-absorption scaling at fixed radius and nearly constant real RI:")
        st.latex(r"Q_{\rm sca}\propto\lambda^{-4},\quad Q_{\rm abs}\propto\lambda^{-(1+\beta)},\quad \omega\simeq[1+A\lambda^{3-\beta}]^{-1}")
        st.subheader("Large size, weak internal absorption")
        st.latex(r"x\gg1,\quad 4m_ix\ll1,\quad Q_{\rm ext}\simeq2")
        st.latex(r"Q_{\rm abs}\simeq(8/3)m_ix,\quad \omega\simeq1-(4/3)m_ix")
        st.markdown("The coefficient above is an illustrative straight-chord approximation (mean chord 4r/3), ignoring internal refraction and reflection; general weak-absorption scaling is proportional to mi x with RI-dependent coefficient. Absorption saturates outside this limit.")
        st.latex(r"\omega\simeq1-B\lambda^{-(1+\beta)},\quad K_{\rm ext}\simeq3/(2r_{\rm eff})")
        st.markdown("At constant RI, spherical dimensionless optical properties depend on x, not radius and wavelength separately. Lognormal bulk properties also depend on width. The limit overlays are masked using heuristic size/absorption criteria; they are not guaranteed error bounds. Increase quadrature nodes to assess convergence. This app does not calculate atmospheric REF/DoLP or retrieval information content.")

if __name__=="__main__":
    st.set_page_config(page_title="Aerosol Optics Lab",layout="wide")
    render()
