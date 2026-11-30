import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Odisha RERA | 3D Project Intelligence", page_icon="🏢", layout="wide")

# ---------- Premium styling ----------
st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #f4f7fb; }
[data-testid="stSidebar"] { background: #10243b; }
[data-testid="stSidebar"] * { color: #f4f7fb !important; }
.hero { padding: 22px 26px; border-radius: 18px; color: white;
        background: linear-gradient(115deg,#10243b,#174d67,#168a91);
        margin-bottom: 18px; }
.hero h1 { margin: 0; font-size: 30px; }
.hero p { margin: 7px 0 0; color: #d9edf2; }
.kpi { background:white; border:1px solid #e4eaf1; border-radius:15px;
       padding:17px 19px; box-shadow:0 4px 15px rgba(16,36,59,.05); }
.kpi-label { color:#64748b; font-size:13px; }
.kpi-value { color:#10243b; font-size:27px; font-weight:750; margin-top:5px; }
.section { color:#10243b; font-size:20px; font-weight:700; margin:12px 0 4px; }
.note { color:#64748b; font-size:12px; }
</style>
""", unsafe_allow_html=True)

# ---------- Load data ----------
# Automatic data loading: no manual Excel upload required.
# Keep the cleaned Excel/CSV file in the same folder as this app.
DATA_CANDIDATES = [
    "Odisha_RERA_Cleaned_Data.xlsx",
    "Odisha_RERA_Cleaned_Data (1).xlsx",
    "Odisha_RERA_Cleaned_Data.csv",
    "Odisha_RERA_New_Dataset_40_Records_1.xlsx",
    "Odisha_RERA_Cleaned_Data (1).csv",
]

data_path = next((Path(p) for p in DATA_CANDIDATES if Path(p).exists()), None)

# If the exact known filename is not present, automatically choose a likely
# Odisha RERA Excel/CSV file from the app folder.
if data_path is None:
    likely_files = [
        p for p in Path(".").glob("*")
        if p.is_file()
        and p.suffix.lower() in [".xlsx", ".xls", ".csv"]
        and "odisha" in p.name.lower()
        and "rera" in p.name.lower()
        and "report" not in p.name.lower()
    ]
    if likely_files:
        data_path = sorted(likely_files, key=lambda x: ("cleaned" not in x.name.lower(), x.name.lower()))[0]

@st.cache_data
def load_file(file_or_path):
    if hasattr(file_or_path, "name"):
        name = file_or_path.name.lower()
        return pd.read_csv(file_or_path) if name.endswith(".csv") else pd.read_excel(file_or_path)
    return pd.read_csv(file_or_path) if str(file_or_path).lower().endswith(".csv") else pd.read_excel(file_or_path)

if data_path:
    df = load_file(str(data_path))
    st.sidebar.success(f"Excel/CSV loaded automatically: {data_path.name}")
else:
    st.markdown('<div class="hero"><h1>Odisha RERA Project Intelligence</h1><p>Automatic dataset loading</p></div>', unsafe_allow_html=True)
    st.error("No Odisha RERA Excel/CSV file found. Place your cleaned dataset in the same folder as app.py, then rerun the app.")
    st.info("Expected filename example: Odisha_RERA_Cleaned_Data.xlsx")
    st.stop()

df.columns = [str(c).strip() for c in df.columns]
df = df.dropna(how="all")

def find_col(keys):
    # case-insensitive, supports common naming variants
    cols = list(df.columns)
    low = {c: c.lower().replace("_", " ").replace("-", " ") for c in cols}
    for key in keys:
        for c in cols:
            if key in low[c]:
                return c
    return None

district_col = find_col(["district", "locality city", "city"])
status_col = find_col(["project status", "status"])
type_col = find_col(["project type", "property type", "category"])
promoter_col = find_col(["promoter name", "promoter", "builder", "developer"])
units_col = find_col(["total units", "units", "apartments", "number of units"])
cost_col = find_col(["estimated cost", "project cost", "cost", "revenue", "value"])
project_col = find_col(["project name", "project title", "project"])
rera_col = find_col(["rera registration number", "registration number", "rera number"])
completion_col = find_col(["proposed completion date", "completion date", "expected completion"])
reg_col = find_col(["registration date", "date of registration"])

# Make usable fallback dimensions without altering source fields
if district_col is None:
    district_col = "__District"
    df[district_col] = "District not specified"
if status_col is None:
    status_col = "__Status"
    df[status_col] = "Status not specified"
if type_col is None:
    type_col = "__Type"
    df[type_col] = "Type not specified"
if promoter_col is None:
    promoter_col = "__Promoter"
    df[promoter_col] = "Promoter not specified"
if project_col is None:
    project_col = rera_col or df.columns[0]

for c in [units_col, cost_col]:
    if c:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False), errors="coerce")

def numeric_col():
    if units_col and df[units_col].notna().any(): return units_col
    if cost_col and df[cost_col].notna().any(): return cost_col
    return None

def count_label():
    return rera_col if rera_col else project_col

# ---------- Sidebar filters ----------
st.sidebar.markdown("## Dashboard controls")
districts = sorted(df[district_col].dropna().astype(str).unique())
statuses = sorted(df[status_col].dropna().astype(str).unique())
types = sorted(df[type_col].dropna().astype(str).unique())
selected_districts = st.sidebar.multiselect("District", districts, default=districts)
selected_status = st.sidebar.multiselect("Project status", statuses, default=statuses)
selected_types = st.sidebar.multiselect("Project type", types, default=types)

f = df[
    df[district_col].astype(str).isin(selected_districts) &
    df[status_col].astype(str).isin(selected_status) &
    df[type_col].astype(str).isin(selected_types)
].copy()

page = st.sidebar.radio("Navigate", [
    "Executive Overview", "District Analysis", "Project Status",
    "Project Explorer", "Promoter Analysis", "Project Type Analysis",
    "Data Quality"
])

st.markdown('<div class="hero"><h1>Odisha RERA Project Intelligence</h1><p>Interactive real-estate registration and project analytics</p></div>', unsafe_allow_html=True)

# ---------- KPI row ----------
total_projects = len(f)
total_units = int(f[units_col].fillna(0).sum()) if units_col else None
district_count = f[district_col].nunique()
promoter_count = f[promoter_col].nunique()
kpis = [("Registered records", f"{total_projects:,}"), ("Total units", f"{total_units:,}" if total_units is not None else "N/A"),
        ("Districts covered", f"{district_count:,}"), ("Promoters", f"{promoter_count:,}")]
cols = st.columns(4)
for col, (label, value) in zip(cols, kpis):
    col.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>', unsafe_allow_html=True)

# ---------- chart helpers ----------
palette = ["#16a6a1", "#3977c5", "#f0a34a", "#7b61a8", "#e16b76", "#63a66b", "#4b9eb8"]
layout3d = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=0,r=0,t=35,b=0), height=520,
    scene=dict(
        bgcolor="rgba(0,0,0,0)",
        xaxis=dict(backgroundcolor="#f4f7fb", gridcolor="#dce5ef", titlefont=dict(color="#334155")),
        yaxis=dict(backgroundcolor="#f4f7fb", gridcolor="#dce5ef", titlefont=dict(color="#334155")),
        zaxis=dict(backgroundcolor="#f4f7fb", gridcolor="#dce5ef", titlefont=dict(color="#334155")),
        camera=dict(eye=dict(x=1.65,y=1.65,z=1.15))
    ),
    font=dict(family="Arial", color="#24364b")
)

def grouped_count(a, b=None, top=12):
    if b:
        g = f.groupby([a,b], dropna=False).size().reset_index(name="Project Count")
    else:
        g = f.groupby(a, dropna=False).size().reset_index(name="Project Count")
    return g

def chart3d_bar(group_col, second_col=None, title="3D Project Count Bar"):
    g = grouped_count(group_col, second_col)
    if second_col:
        xs, ys, zs = [], [], []
        xvals = list(g[group_col].astype(str).unique())
        yvals = list(g[second_col].astype(str).unique())
        for yi, y in enumerate(yvals):
            sub = g[g[second_col].astype(str)==y]
            for xi, x in enumerate(xvals):
                row = sub[sub[group_col].astype(str)==x]
                xs.append(xi); ys.append(yi); zs.append(int(row["Project Count"].sum()))
        fig = go.Figure(go.Bar3d(x=xs, y=ys, z=zs, name="Projects")) if hasattr(go, "Bar3d") else go.Figure()
        if not len(fig.data):
            # 3D column-like bars rendered as scatter3d markers with height encoded
            fig.add_trace(go.Scatter3d(x=xs,y=ys,z=zs,mode="markers",marker=dict(size=zs, sizemode="area", sizeref=max(zs or [1])/30, color=zs, colorscale="Teal", opacity=.88),text=[f"{xvals[x]} • {yvals[y]}" for x,y in zip(xs,ys)],hovertemplate="%{text}<br>Projects: %{z}<extra></extra>"))
        fig.update_layout(**layout3d, title=title, scene=dict(**layout3d["scene"], xaxis_title=group_col, yaxis_title=second_col, zaxis_title="Project Count"))
    else:
        g = g.sort_values("Project Count", ascending=False).head(top)
        fig = go.Figure(go.Scatter3d(x=g[group_col].astype(str), y=[0]*len(g), z=g["Project Count"], mode="markers+text",
             text=g["Project Count"], textposition="top center", marker=dict(size=10,color=g["Project Count"],colorscale="Teal",opacity=.9),
             hovertemplate="%{x}<br>Projects: %{z}<extra></extra>"))
        fig.update_layout(**layout3d, title=title, scene=dict(**layout3d["scene"], xaxis_title=group_col, yaxis_title="Group", zaxis_title="Project Count"))
    return fig

def ring3d():
    g = f[status_col].astype(str).value_counts().reset_index()
    g.columns = ["Status","Count"]
    # 3D ring illusion: layered donut traces with slight vertical offsets
    fig = go.Figure()
    for layer, y in enumerate([0.00, 0.035, 0.07]):
        fig.add_trace(go.Pie(labels=g.Status, values=g.Count, hole=.58, sort=False, direction="clockwise",
            marker=dict(colors=palette, line=dict(color="white",width=2)), textinfo="none",
            domain=dict(x=[0.08,0.92],y=[0.08+layer*.01,0.92+layer*.01]), showlegend=(layer==2),
            opacity=0.45 if layer<2 else 1))
    fig.update_layout(title="3D-style Project Status Ring", height=500, margin=dict(t=50,b=15,l=10,r=10),
                     paper_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h",y=-.05))
    return fig

def waterfall():
    g = f.groupby(district_col).size().sort_values(ascending=False).head(12)
    labels = list(g.index.astype(str))
    vals = list(g.values)
    # Plotly waterfall is 2D; elevated 3D visual uses 3D stepped markers/lines
    x, y, z, text = [], [], [], []
    running=0
    for i,(lab,v) in enumerate(zip(labels,vals)):
        x.extend([i,i,None]); y.extend([0,0,None]); z.extend([running,running+v,None])
        text.extend([lab,lab,None]); running += v
    fig=go.Figure(go.Scatter3d(x=x,y=y,z=z,mode="lines+markers",line=dict(color="#16a6a1",width=10),
        marker=dict(size=5,color="#f0a34a"),text=text,hovertemplate="%{text}<br>Cumulative project count: %{z}<extra></extra>"))
    fig.update_layout(**layout3d,title="3D-style District Contribution Waterfall",
        scene=dict(**layout3d["scene"],xaxis_title="District rank",yaxis_title="Contribution plane",zaxis_title="Cumulative projects"))
    return fig

def pyramid_chart():
    g=f[type_col].astype(str).value_counts().head(7)
    fig=go.Figure()
    # Layered triangular pyramid made from Mesh3d; widths represent category counts
    n=len(g); maxv=max(g.values) if n else 1
    for i,(label,val) in enumerate(g.items()):
        width=max(.15, float(val)/maxv)
        z=i
        fig.add_trace(go.Mesh3d(x=[-width,width,0],y=[0,0,0.7],z=[z,z,z],
            i=[0],j=[1],k=[2],color=palette[i%len(palette)],opacity=.82,
            name=str(label),hovertext=f"{label}: {val}",hoverinfo="text",showscale=False))
    fig.add_trace(go.Scatter3d(x=[0],y=[.25],z=[n/2],mode="text",text=["Project<br>Types"],textfont=dict(size=16,color="#18324b"),showlegend=False))
    fig.update_layout(**layout3d,title="3D Pyramid — Project Type Hierarchy",
        scene=dict(**layout3d["scene"],xaxis_title="Relative category width",yaxis_title="Depth",zaxis_title="Category layer"))
    return fig

def funnel_chart():
    g=f[status_col].astype(str).value_counts().head(8)
    # 3D funnel made from tapered cone-like layers using Mesh3d
    fig=go.Figure()
    n=len(g); maxv=max(g.values) if n else 1
    for i,(label,val) in enumerate(g.items()):
        r=max(.18,float(val)/maxv)
        angles=np.linspace(0,2*np.pi,40)
        xs=r*np.cos(angles); ys=r*np.sin(angles); zs=np.full_like(xs,i)
        fig.add_trace(go.Scatter3d(x=xs,y=ys,z=zs,mode="lines",line=dict(color=palette[i%len(palette)],width=6),
            name=str(label),hovertemplate=f"{label}<br>Projects: {val}<extra></extra>"))
    fig.update_layout(**layout3d,title="3D Funnel — Project Status Stages",
        scene=dict(**layout3d["scene"],xaxis_title="Funnel width",yaxis_title="Funnel depth",zaxis_title="Status level"))
    return fig

def cylinder_chart():
    g=f.groupby(promoter_col).size().sort_values(ascending=False).head(10)
    fig=go.Figure()
    for i,(label,val) in enumerate(g.items()):
        theta=np.linspace(0,2*np.pi,28); z=np.linspace(0,val,12)
        T,Z=np.meshgrid(theta,z); radius=.28
        X=i+radius*np.cos(T); Y=radius*np.sin(T)
        fig.add_trace(go.Surface(x=X,y=Y,z=Z,showscale=False,opacity=.82,colorscale=[[0,palette[i%len(palette)]],[1,palette[i%len(palette)]]],
            name=str(label),hovertemplate=f"{label}<br>Projects: {val}<extra></extra>"))
    fig.update_layout(**layout3d,title="3D Cylinder — Promoter Portfolio",
        scene=dict(**layout3d["scene"],xaxis_title="Promoter rank",yaxis_title="Cylinder depth",zaxis_title="Projects"))
    return fig

def cone_chart():
    g=f.groupby([district_col,status_col]).size().reset_index(name="Count").sort_values("Count",ascending=False).head(12)
    fig=go.Figure()
    for i,row in g.iterrows():
        # cone-like point with vertical stem, project count represented by height
        x=i%12; y=0; h=int(row.Count)
        fig.add_trace(go.Scatter3d(x=[x,x],y=[y,y],z=[0,h],mode="lines+markers",
            line=dict(color=palette[i%len(palette)],width=8),marker=dict(size=[4,9]),
            name=str(row[district_col]),text=[str(row[status_col])]*2,
            hovertemplate=f"District: {row[district_col]}<br>Status: {row[status_col]}<br>Projects: {h}<extra></extra>"))
    fig.update_layout(**layout3d,title="3D Cone-style District & Status Comparison",
        scene=dict(**layout3d["scene"],xaxis_title="District/status groups",yaxis_title="Depth",zaxis_title="Project count"))
    return fig

# ---------- Pages ----------
if page == "Executive Overview":
    st.markdown('<div class="section">Portfolio snapshot</div>',unsafe_allow_html=True)
    left,right=st.columns([1.15,1])
    with left:
        st.plotly_chart(ring3d(),use_container_width=True)
    with right:
        st.plotly_chart(chart3d_bar(district_col,title="3D District Project Volume"),use_container_width=True)
    st.caption("Ring shows status mix; 3D points show district project volume.")

elif page == "District Analysis":
    st.plotly_chart(chart3d_bar(district_col,type_col,title="3D District × Project Type"),use_container_width=True)
    st.plotly_chart(waterfall(),use_container_width=True)

elif page == "Project Status":
    st.plotly_chart(funnel_chart(),use_container_width=True)
    status_summary=f.groupby(status_col).size().reset_index(name="Projects").sort_values("Projects",ascending=False)
    st.dataframe(status_summary,use_container_width=True,hide_index=True)

elif page == "Project Explorer":
    search=st.text_input("Search project, promoter, RERA number or district")
    view=f.copy()
    search_cols=[c for c in [project_col,promoter_col,rera_col,district_col] if c]
    if search and search_cols:
        mask=False
        for c in search_cols: mask=mask | view[c].astype(str).str.contains(search,case=False,na=False)
        view=view[mask]
    st.dataframe(view,use_container_width=True,hide_index=True)
    st.caption(f"{len(view):,} matching records")

elif page == "Promoter Analysis":
    st.plotly_chart(cylinder_chart(),use_container_width=True)
    promoter_summary=f.groupby(promoter_col).size().reset_index(name="Projects").sort_values("Projects",ascending=False).head(20)
    st.dataframe(promoter_summary,use_container_width=True,hide_index=True)

elif page == "Project Type Analysis":
    left,right=st.columns(2)
    with left: st.plotly_chart(pyramid_chart(),use_container_width=True)
    with right: st.plotly_chart(cone_chart(),use_container_width=True)
    st.caption("These are custom 3D-inspired Plotly visuals; rotate and hover to inspect.")

elif page == "Data Quality":
    missing=f.isna().sum().reset_index()
    missing.columns=["Column","Missing values"]
    missing["Missing %"]=(missing["Missing values"]/max(len(f),1)*100).round(2)
    duplicates=int(f.duplicated().sum())
    completeness=100*(1-f.isna().sum().sum()/max(f.shape[0]*f.shape[1],1))
    c1,c2,c3=st.columns(3)
    c1.metric("Rows",f"{len(f):,}")
    c2.metric("Duplicate rows",f"{duplicates:,}")
    c3.metric("Cell completeness",f"{completeness:.1f}%")
    st.dataframe(missing.sort_values("Missing %",ascending=False),use_container_width=True,hide_index=True)
    st.plotly_chart(px.bar(missing.sort_values("Missing values",ascending=False).head(15),x="Column",y="Missing values",
        title="Missing values by field",color="Missing values",color_continuous_scale="Teal"),use_container_width=True)

st.markdown("---")
st.markdown('<div class="note">Odisha RERA Analytics • Built with Streamlit, Pandas and Plotly • Visuals are exploratory and depend on the uploaded source columns.</div>',unsafe_allow_html=True)
