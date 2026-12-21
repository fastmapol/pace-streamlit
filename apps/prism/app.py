"""Interactive aerosol optics lab, independent of validation data."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

def render():
    st.title("Optics Lab")
    st.caption("Numerical spherical Mie scattering · research demonstration, not a PACE retrieval")
    page=st.radio("Explore", ["Scattering & absorption", "Refractive-index spectra"], horizontal=True, key="optics_page", label_visibility="collapsed")
    if page=="Refractive-index spectra":
        from opac_ui import render_opac
        render_opac()
        return
    render_scattering()

def render_scattering():
    try:
        from mie import spectrum, BANDS_NM, M6_RADII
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
    st.subheader("Scattering and absorption spectra")
    st.plotly_chart(figs,use_container_width=True,config={"displaylogo":False})
    render_limits_summary()
    from ri_spectra import render_ri
    render_ri(all_frames, colors, BANDS_NM)
    st.caption("Solid: numerical Mie. Dotted: Rayleigh approximation. Dashed: large-particle weak-absorption straight-chord approximation. Limits are masked outside illustrative applicability criteria; they are not fitted Mie curves. Vertical guides mark HARP2 plus 355/2250 nm.")
    df=pd.concat(all_frames,ignore_index=True)
    tabs=st.tabs(["Size and absorption regimes","Volume extinction","Band table","Formulas and assumptions","Mueller matrix"])
    with tabs[0]:
        from regimes import render_regimes
        render_regimes(all_frames,colors)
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

    with tabs[4]:
        render_angular(combos,all_frames,colors,mr,cr,model,width,BANDS_NM)


def render_limits_summary():
    st.subheader("Physical limits: cross sections and single scattering albedo")
    st.caption("Single homogeneous sphere in air; r and λ in the same units. F=(m²−1)/(m²+2), m=mr+i mi, and α=4π mi/λ. For a size distribution integrate cross sections over particle number before forming SSA.")
    a,b=st.columns(2)
    with a:
        st.markdown("**Small particles — Rayleigh limit**")
        st.latex(r"x=2\pi r/\lambda\ll1,\quad |m|x\ll1")
        st.latex(r"C_{\rm sca}\simeq\frac{8\pi}{3}r^2x^4|F|^2")
        st.latex(r"C_{\rm abs}\simeq4\pi r^2x\,\mathrm{Im}(F)")
        st.latex(r"C_{\rm ext}\simeq C_{\rm sca}+C_{\rm abs}")
        st.latex(r"\omega_0\simeq\frac{1}{1+\frac{3\mathrm{Im}(F)}{2x^3|F|^2}}")
        st.caption("At nearly constant mr and weak absorption: scattering scales as r⁶/λ⁴; absorption as r³ mi/λ. Small absorbing particles can have low SSA.")
    with b:
        st.markdown("**Large particles — geometric optics**")
        st.latex(r"x\gg1,\quad x|m-1|\gg1")
        st.latex(r"C_{\rm ext}\simeq2\pi r^2")
        st.latex(r"C_{\rm abs}\simeq\frac{4\pi r^3}{3}\alpha,\quad 2r\alpha\ll1")
        st.latex(r"\omega_0\simeq1-\frac{2r\alpha}{3}=1-\frac43m_ix")
        st.caption("Weak internal absorption: straight-chord approximation, neglecting refraction and reflection. For strong absorption it fails; an ideal black sphere tends to Cabs≈πr² and SSA≈0.5. Real particles may reflect light.")
    st.caption("Between limits use numerical Mie theory. The plotted dashed curves apply only to large weakly absorbing particles; neither limiting formula is a universal approximation.")

def render_angular(combos, all_frames, colors, mr, cr, model, width, BANDS_NM):
    from mie import angular_matrix, ELEMENTS
    st.subheader("Angular scattering and polarization")
    st.caption("Spherical Mueller matrix; choose the comparisons and explicitly run the angular solver.")
    cached=st.cache_data(max_entries=64,show_spinner=False)(angular_matrix)
    direction=st.radio("Angular curve colors",["Current spectral comparison","Wavelength"],horizontal=True,key="angular_direction")
    names=[d.curve.iloc[0] for d in all_frames]
    if direction=="Current spectral comparison":
        choices=st.multiselect("Compare curves",names,default=names,key="angular_curves")
        w=st.selectbox("Wavelength (nm)",list(BANDS_NM)+[550.],index=2,format_func=lambda v:f"{v:g}",key="angular_band")
        selected=[(i,w,names[i]) for i in range(len(names)) if names[i] in choices]
    else:
        idx=st.selectbox("Fixed aerosol",list(range(len(names))),format_func=lambda i:names[i],key="angular_aerosol")
        ws=st.multiselect("Wavelengths (nm)",list(BANDS_NM)+[550.],default=list(BANDS_NM),key="angular_bands")
        selected=[(idx,w,f"{w:g} nm") for w in ws]
    n=st.select_slider("Angular radial quadrature",options=[41,81,161,321],value=81,key="angular_nodes") if model=="Volume lognormal" else 81
    key=(tuple(combos),tuple(selected),float(mr),float(cr),model,width,n)
    if st.button("Calculate angular scattering",type="primary",key="run_angular"):
        if not selected:
            st.info("Choose at least one curve.");return
        records=[]
        try:
            with st.spinner("Calculating angular Mie matrices…"):
                for idx,w,label in selected:
                    r,b,beta=combos[idx]
                    sigma=0. if model=="Single sphere" else (width if width is not None else (.35 if r<=.3 else .5))
                    result=cached(float(r),float(sigma),float(w),float(mr),float(b),float(cr),float(beta),int(n))
                    records.append((label,r,sigma,w,b,beta,result))
        except ValueError as exc:
            st.error(str(exc));return
        st.session_state["angular_result"]=(key,records)
    saved=st.session_state.get("angular_result")
    if saved is None or saved[0]!=key:
        st.info("Calculate after changing aerosol parameters or wavelengths. Previous results are not reused for a changed configuration.")
        return
    records=saved[1]
    kind=st.radio("Angular representation",["phase","ratio","fixed_volume","fixed_aod"],horizontal=True,
                  format_func=lambda k:{"phase":"Phase matrix (4π)","ratio":"Pij/P11","fixed_volume":"Fixed volume","fixed_aod":"Fixed AOD at 550 nm"}[k],key="angular_representation")
    window=st.slider("Scattering-angle range (degrees)",0,180,(0,180),key="angular_window")
    log_intensity=st.checkbox("Logarithmic P11 axis",True,key="angular_log")
    fig=make_subplots(rows=2,cols=3,subplot_titles=list(ELEMENTS),vertical_spacing=.13)
    pol=go.Figure()
    frames=[];checks=[]
    for i,(label,r,sigma,w,b,beta,d) in enumerate(records):
        color=colors[i%len(colors)]
        y=d[kind]
        for k,element in enumerate(ELEMENTS):
            row,col=divmod(k,3);row+=1;col+=1
            v=y[k]
            if k==0 and log_intensity and kind!="ratio":v=np.where(v>0,v,np.nan)
            fig.add_trace(go.Scatter(x=d["angle_deg"],y=v,name=label,legendgroup=label,
                                     showlegend=k==0,line=dict(color=color,width=1.7)),row=row,col=col)
            fig.update_xaxes(title_text="Scattering angle (°)",range=list(window),row=row,col=col)
            fig.update_yaxes(type="log" if k==0 and log_intensity and kind!="ratio" else "linear",
                             row=row,col=col)
        pol.add_trace(go.Scatter(x=d["angle_deg"],y=-d["ratio"][1],name=label,line=dict(color=color,width=2)))
        checks.append(dict(curve=label,phase_integral=d["integral"],g_phase=d["g_integral"],g_mie=d["g_mie"]))
        frame=pd.DataFrame(dict(curve=label,radius_um=r,sigma_ln=sigma,wavelength_nm=w,mi550=b,beta=beta,
                                angle_deg=d["angle_deg"]))
        for rep in ("phase","ratio","fixed_volume","fixed_aod"):
            for j,e in enumerate(ELEMENTS):frame[rep+"_"+e]=d[rep][j]
        frames.append(frame)
    fig.update_layout(height=720,legend=dict(orientation="h",y=1.12),margin=dict(t=100,b=30))
    st.plotly_chart(fig,use_container_width=True,config={"displaylogo":False})
    pol.update_layout(height=370,xaxis=dict(title="Scattering angle (°)",range=list(window)),
                      yaxis=dict(title="−P12/P11",range=[-1.05,1.05]))
    st.plotly_chart(pol,use_container_width=True,config={"displaylogo":False})
    st.latex(r"P_{ij}^{\rm bulk}=\frac{\int (dV/d\ln r)(3Q_{\rm sca}/4r)P_{ij}\,d\ln r}{K_{\rm sca}}")
    st.latex(r"S_{ij}^{V}=\frac{K_{\rm sca}P_{ij}}{4\pi},\qquad S_{ij}^{\tau_{550}}=\frac{K_{\rm sca}P_{ij}}{4\pi K_{\rm ext}(550)}")
    st.caption("Sphere identities: P22=P11 and P44=P33. P34 follows miepython's convention. Fixed AOD removes reference loading differences, not all atmospheric radiative-transfer effects. −P12/P11 is signed linear polarization for unpolarized incident light, not satellite DoLP.")
    audit=pd.DataFrame(checks)
    if (np.abs(audit.phase_integral-1)>.02).any() or (np.abs(audit.g_phase-audit.g_mie)>.02).any():
        st.warning("Angular normalization or asymmetry error exceeds 2% / 0.02. Refine the angular integration before quantitative interpretation.")
    with st.expander("Numerical angular diagnostics"):
        st.dataframe(audit,hide_index=True)
        st.caption("Phase integral should equal 1 after division by 4π. Compare different radial node counts for convergence; angular sampling is fixed.")
    st.download_button("Download Mueller matrices (CSV)",pd.concat(frames,ignore_index=True).to_csv(index=False),
                       "mie_mueller_matrices.csv","text/csv",key="angular_csv")

if __name__=="__main__":
    if not st.session_state.get("_mapol_hub_active", False):
        st.set_page_config(page_title="Optics Lab",layout="wide")
    render()
