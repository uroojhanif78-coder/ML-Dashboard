from __future__ import annotations
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="CivicPay | Workforce Insights", page_icon="✦", layout="wide", initial_sidebar_state="expanded")
DATA_PATH = Path(__file__).resolve().parent / "Salaries.csv"
G = "#167A5A"

@st.cache_data(show_spinner="Loading workforce data…")
def load_data(path: str, modified: float) -> pd.DataFrame:
    d = pd.read_csv(path, low_memory=False)
    for c in ["BasePay", "OvertimePay", "OtherPay", "Benefits", "TotalPay", "TotalPayBenefits"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["JobTitle"] = d["JobTitle"].fillna("Unknown").astype(str).str.strip()
    for c in ["Benefits", "BasePay", "OvertimePay", "OtherPay", "TotalPay"]:
        d[c] = d[c].fillna(0)
    d["TotalPayBenefits"] = d["TotalPayBenefits"].fillna(d["TotalPay"])
    return d

@st.cache_data(show_spinner=False)
def prediction_tables(d: pd.DataFrame):
    by_year = d.groupby(["JobTitle", "Year"], observed=True)["TotalPayBenefits"].agg(["median", "count"]).reset_index()
    by_role = d.groupby("JobTitle", observed=True)["TotalPayBenefits"].median().rename("median").reset_index()
    return by_year, by_role, float(d["TotalPayBenefits"].median())

def cash(x): return "—" if pd.isna(x) else f"${x:,.0f}"
def style(fig, height=350):
    fig.update_layout(height=height, margin=dict(l=8,r=8,t=16,b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Segoe UI, sans-serif",color="#14241F",size=12), xaxis=dict(showgrid=False,zeroline=False,linecolor="#E9EFEB"), yaxis=dict(showgrid=True,gridcolor="#E9EFEB",zeroline=False), hoverlabel=dict(bgcolor="white"))
    return fig

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
.stApp{background:#F5F8F6;color:#14241F}.block-container{padding-top:1.5rem;max-width:1500px}
[data-testid="stSidebar"]{background:#14241F}[data-testid="stSidebar"] *{color:#EAF3EE!important}[data-testid="stSidebar"] [data-baseweb="select"] div{color:#14241F!important}
.hero{background:linear-gradient(115deg,#16372B,#1C6147 62%,#27805F);border-radius:22px;padding:30px 34px;color:white;margin-bottom:22px;position:relative;overflow:hidden}.hero:after{content:'✦';position:absolute;right:42px;top:-52px;font-size:210px;color:rgba(255,255,255,.07)}
.kicker{text-transform:uppercase;letter-spacing:.17em;font-size:11px;font-weight:700;color:#B9DECA;margin-bottom:9px}.hero h1{font:800 32px Manrope,sans-serif;margin:0 0 8px;color:white}.hero p{color:#D9E9E0;font-size:14px;margin:0;max-width:650px}
.section-title{font:800 20px Manrope,sans-serif;color:#14241F;margin:10px 0 3px}.section-sub{color:#718078;font-size:13px;margin:0 0 14px}.panel{background:white;border:1px solid #E9EFEB;border-radius:16px;padding:18px 20px;box-shadow:0 4px 18px rgba(19,50,36,.035)}
.stMetric{background:white;border:1px solid #E9EFEB;padding:17px 18px;border-radius:15px;box-shadow:0 4px 18px rgba(19,50,36,.035)}[data-testid="stMetricValue"]{font:800 27px Manrope;color:#14241F}[data-testid="stMetricLabel"]{color:#718078;font-weight:600}
div[data-testid="stPlotlyChart"]{background:white;border:1px solid #E9EFEB;border-radius:15px;padding:8px;box-shadow:0 4px 18px rgba(19,50,36,.025)}.stTabs [data-baseweb="tab-list"]{gap:10px}.stButton>button{border-radius:9px;font-weight:600}
</style>""", unsafe_allow_html=True)

if not DATA_PATH.exists():
    st.error("Salaries.csv must be placed beside app.py.")
    st.stop()
df = load_data(str(DATA_PATH), DATA_PATH.stat().st_mtime)
role_year, role_median, global_median = prediction_tables(df)

with st.sidebar:
    st.markdown("<div style='font:800 18px Manrope;color:white'>✦ CivicPay</div><div style='font-size:11px;color:#B6CDC1;margin:0 0 24px'>WORKFORCE INSIGHTS</div>", unsafe_allow_html=True)
    st.markdown("#### Refine your view")
    years = sorted(df.Year.dropna().astype(int).unique().tolist())
    selected_years = st.multiselect("Fiscal year", years, default=years)
    query = st.text_input("Search job titles", placeholder="e.g. nurse, analyst")
    pay_range = st.slider("Annual pay range", 0, 600000, (0, 300000), step=5000, format="$%d")
    min_count = st.slider("Minimum role headcount", 1, 100, 1)
    st.markdown("<div style='margin-top:22px;padding:14px;border:1px solid #365447;border-radius:12px;font-size:11px;color:#C4D8CD;line-height:1.5'>Source: San Francisco employee compensation records, 2011–2014. Dollars are nominal and reflect recorded annual compensation.</div>", unsafe_allow_html=True)

view = df[df.Year.isin(selected_years) & df.TotalPayBenefits.between(pay_range[0],pay_range[1])].copy()
if query.strip(): view = view[view.JobTitle.str.contains(query.strip(),case=False,regex=False)]
counts = view.groupby("JobTitle").Id.transform("size")
view = view[counts >= min_count]

def hero():
    st.markdown("<div class='hero'><div class='kicker'>Civic compensation explorer</div><h1>Workforce, in perspective.</h1><p>Explore compensation patterns across roles and years, then estimate a role’s historical typical total compensation.</p></div>",unsafe_allow_html=True)
hero()
if view.empty:
    st.warning("No records match these filters. Widen the pay range or adjust your search.")
    st.stop()

cols=st.columns(4)
cols[0].metric("Median total compensation",cash(view.TotalPayBenefits.median()),help="Median pay plus recorded benefits in the selected view.")
cols[1].metric("Employees in view",f"{view.Id.nunique():,}")
cols[2].metric("Distinct job titles",f"{view.JobTitle.nunique():,}")
share=view.OvertimePay.sum()/max(view.TotalPay.sum(),1)
cols[3].metric("Overtime share",f"{share:.1%}",help="Overtime as a share of total pay.")

t_over,t_roles,t_predict,t_data=st.tabs(["Overview","Role explorer","Salary estimate","Data"])
with t_over:
    st.markdown("<div class='section-title'>Compensation overview</div><div class='section-sub'>Patterns across the selected years and workforce slice.</div>",unsafe_allow_html=True)
    left,right=st.columns([1.35,1])
    with left:
        trend=view.groupby("Year",as_index=False).agg(Median=("TotalPayBenefits","median"),Mean=("TotalPayBenefits","mean"))
        long=trend.melt("Year",var_name="Measure",value_name="Compensation")
        fig=px.line(long,x="Year",y="Compensation",color="Measure",markers=True,color_discrete_map={"Median":G,"Mean":"#D5A64A"},labels={"Compensation":"Annual compensation"})
        fig.update_traces(line_width=3,marker_size=8,hovertemplate="%{x}: $%{y:,.0f}<extra>%{fullData.name}</extra>")
        fig.update_yaxes(tickprefix="$",tickformat="~s",title="")
        st.markdown("<div class='panel'><b>Compensation over time</b><div style='color:#718078;font-size:11px'>Median is less affected by a small number of very high earners.</div></div>",unsafe_allow_html=True)
        st.plotly_chart(style(fig),width="stretch",config={"displayModeBar":False})
    with right:
        parts=view[["BasePay","OvertimePay","OtherPay","Benefits"]].clip(lower=0).sum().rename_axis("Component").reset_index(name="Amount")
        parts.Component=parts.Component.map({"BasePay":"Base pay","OvertimePay":"Overtime","OtherPay":"Other pay","Benefits":"Benefits"})
        fig=px.pie(parts,values="Amount",names="Component",hole=.67,color="Component",color_discrete_map={"Base pay":G,"Overtime":"#D5A64A","Other pay":"#4A80A8","Benefits":"#B9DCCB"})
        fig.update_traces(textposition="outside",textinfo="label+percent",hovertemplate="%{label}: $%{value:,.0f}<extra></extra>")
        st.markdown("<div class='panel'><b>Compensation mix</b><div style='color:#718078;font-size:11px'>Aggregate dollars in the filtered records.</div></div>",unsafe_allow_html=True)
        fig.update_layout(showlegend=False)
        st.plotly_chart(style(fig),width="stretch",config={"displayModeBar":False})
    left,right=st.columns(2)
    with left:
        st.markdown("<div class='section-title'>Largest job families</div><div class='section-sub'>Most represented titles in this view.</div>",unsafe_allow_html=True)
        top=view.groupby("JobTitle",as_index=False).agg(Employees=("Id","count"),Median=("TotalPayBenefits","median")).nlargest(10,"Employees").sort_values("Employees")
        fig=px.bar(top,x="Employees",y="JobTitle",orientation="h",color="Median",color_continuous_scale=["#DDF2E9",G],hover_data={"Median":":$,.0f","Employees":":,"},labels={"Employees":"Employees","JobTitle":"","Median":"Median total comp"})
        fig.update_layout(coloraxis_colorbar=dict(title="Median comp",tickprefix="$",tickformat="~s"))
        st.plotly_chart(style(fig,410),width="stretch",config={"displayModeBar":False})
    with right:
        st.markdown("<div class='section-title'>Pay distribution</div><div class='section-sub'>How annual total compensation varies in the current view.</div>",unsafe_allow_html=True)
        fig=px.histogram(view,x="TotalPayBenefits",nbins=45,color_discrete_sequence=[G],labels={"TotalPayBenefits":"Total compensation"})
        fig.update_xaxes(tickprefix="$",tickformat="~s",title="Total compensation");fig.update_yaxes(title="Employees")
        fig.update_traces(hovertemplate="$%{x:,.0f}<br>%{y:,} employees<extra></extra>")
        st.plotly_chart(style(fig,410),width="stretch",config={"displayModeBar":False})
with t_roles:
    st.markdown("<div class='section-title'>Compare job titles</div><div class='section-sub'>Find roles by headcount, median compensation, and year.</div>",unsafe_allow_html=True)
    summary=view.groupby(["JobTitle","Year"],as_index=False).agg(Employees=("Id","count"),MedianBase=("BasePay","median"),MedianTotal=("TotalPayBenefits","median"),MeanTotal=("TotalPayBenefits","mean"))
    options=sorted(view.JobTitle.dropna().unique().tolist())
    defaults=view.groupby("JobTitle").Id.count().nlargest(5).index.tolist()
    picked=st.multiselect("Highlight roles",options,default=defaults,key="role_compare")
    if picked:
        fig=px.line(summary[summary.JobTitle.isin(picked)],x="Year",y="MedianTotal",color="JobTitle",markers=True,labels={"MedianTotal":"Median total compensation","JobTitle":"Job title"})
        fig.update_yaxes(tickprefix="$",tickformat="~s")
        st.plotly_chart(style(fig,390),width="stretch",config={"displayModeBar":False})
    shown=summary.sort_values(["Year","Employees"],ascending=[True,False]).rename(columns={"JobTitle":"Job title","MedianBase":"Median base pay","MedianTotal":"Median total comp","MeanTotal":"Mean total comp"})
    st.dataframe(shown,hide_index=True,width="stretch",column_config={c:st.column_config.NumberColumn(format="$%.0f") for c in ["Median base pay","Median total comp","Mean total comp"]})
with t_predict:
    st.markdown("<div class='section-title'>Estimate total compensation</div><div class='section-sub'>A historical benchmark based on median observed compensation for the selected role and year.</div>",unsafe_allow_html=True)
    a,b=st.columns([1,1.1],gap="large")
    options=sorted(role_median.JobTitle.tolist(),key=str.casefold)
    with a:
        role=st.selectbox("Job title",options,index=options.index("Transit Operator") if "Transit Operator" in options else 0)
        year=st.selectbox("Year",years,index=len(years)-1)
        st.caption("The estimate uses observed historical pay plus benefits. Choose the title variant closest to the role.")
    match=role_year[(role_year.JobTitle==role)&(role_year.Year==year)]
    rmed=float(role_median.loc[role_median.JobTitle==role,"median"].iloc[0])
    if not match.empty:
        estimate=float(match["median"].iloc[0]);n=int(match["count"].iloc[0]);basis=f"{n:,} records for this title and year"+ ("; interpret cautiously" if n<5 else "")
    else: estimate=rmed if pd.notna(rmed) else global_median;basis="this title’s median across all available years"
    with b:
        st.markdown(f"<div class='panel' style='padding:24px 26px'><div style='color:#718078;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.1em'>Estimated historical total compensation</div><div style='font:800 42px Manrope;color:#167A5A;margin:8px 0 2px'>{cash(estimate)}</div><div style='color:#718078;font-size:13px'>{role} · {year}</div><hr style='border:0;border-top:1px solid #E9EFEB;margin:20px 0'><div style='font-size:13px;color:#14241F'><b>Estimate basis</b><br>{basis}</div><div style='font-size:11px;color:#718078;margin-top:12px'>Historical median benchmark, not an individual offer or a forecast beyond the dataset years.</div></div>",unsafe_allow_html=True)
    history=role_year[role_year.JobTitle==role].sort_values("Year")
    if not history.empty:
        fig=px.bar(history,x="Year",y="median",color="median",color_continuous_scale=["#DDF2E9",G],labels={"median":"Median total compensation"},hover_data={"count":True})
        fig.update_yaxes(tickprefix="$",tickformat="~s")
        st.markdown("<div class='section-title'>Role history</div><div class='section-sub'>Observed annual medians for this job title.</div>",unsafe_allow_html=True)
        st.plotly_chart(style(fig,330),width="stretch",config={"displayModeBar":False})
with t_data:
    st.markdown("<div class='section-title'>Explore the records</div><div class='section-sub'>The table follows current filters. Names and record identifiers are excluded.</div>",unsafe_allow_html=True)
    columns=["Year","JobTitle","BasePay","OvertimePay","OtherPay","Benefits","TotalPay","TotalPayBenefits"]
    display=view[columns].rename(columns={"JobTitle":"Job title","BasePay":"Base pay","OvertimePay":"Overtime pay","OtherPay":"Other pay","Benefits":"Benefits","TotalPay":"Total pay","TotalPayBenefits":"Total pay + benefits"})
    st.dataframe(display,hide_index=True,width="stretch",height=460,column_config={c:st.column_config.NumberColumn(format="$%.2f") for c in display.columns if c.endswith("pay") or c=="Benefits" or c=="Total pay + benefits"})
    st.download_button("Download filtered records",display.to_csv(index=False).encode("utf-8"),file_name="filtered_salaries.csv",mime="text/csv")
st.markdown("<div style='text-align:center;color:#8A9790;font-size:11px;padding:24px 0 4px'>CivicPay · Built from the supplied San Francisco compensation records</div>",unsafe_allow_html=True)

