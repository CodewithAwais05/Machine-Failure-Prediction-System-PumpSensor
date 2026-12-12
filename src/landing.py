from __future__ import annotations

import streamlit as st

from src import hero3d, theme
from src.neural_background import inject as inject_neural_background

_ARCHITECTURE = """
<svg class="p1-architecture" viewBox="0 0 1120 300" role="img"
     aria-label="Phase-01 architecture: Kaggle telemetry, Parquet partitions, FastAPI extraction, Pydantic validation, ETL and feature engineering, EDA and baseline risk inference">
 <defs>
  <linearGradient id="p1line" x1="0" x2="1"><stop stop-color="var(--pf-brand)"/><stop offset="1" stop-color="var(--pf-accent)"/></linearGradient>
  <filter id="p1glow"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <marker id="p1arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="var(--pf-accent)"/></marker>
 </defs>
 <path d="M145 132 H975" stroke="url(#p1line)" stroke-width="2.5" stroke-dasharray="7 7" marker-end="url(#p1arrow)" opacity=".85"/>
 <g font-family="IBM Plex Sans, sans-serif" text-anchor="middle">
  <g transform="translate(18 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-brand)"/>
   <circle cx="75" cy="38" r="20" fill="color-mix(in srgb, var(--pf-brand) 16%, transparent)" stroke="var(--pf-brand-hi)"/>
   <path d="M64 38h22M75 27v22M67 30l16 16M83 30L67 46" stroke="var(--pf-accent)" stroke-width="2"/>
   <text x="75" y="82" fill="var(--pf-fg)" font-size="14" font-weight="700">RAW TELEMETRY</text>
   <text x="75" y="104" fill="var(--pf-muted)" font-size="11">Kaggle sensor.csv</text>
   <text x="75" y="121" fill="var(--pf-muted)" font-size="10">220,320 readings</text>
  </g>
  <g transform="translate(205 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-border)"/>
   <path d="M57 27h36v32H57zM64 35h22M64 43h22M64 51h15" stroke="var(--pf-accent)" fill="none" stroke-width="2"/>
   <text x="75" y="82" fill="var(--pf-fg)" font-size="14" font-weight="700">PARQUET STORE</text>
   <text x="75" y="104" fill="var(--pf-muted)" font-size="11">25 chronological</text>
   <text x="75" y="121" fill="var(--pf-muted)" font-size="10">partitions</text>
  </g>
  <g transform="translate(392 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-border)"/>
   <circle cx="75" cy="42" r="18" fill="none" stroke="var(--pf-accent)" stroke-width="2"/>
   <path d="M66 42h18M75 33v18M69 36l12 12M81 36L69 48" stroke="var(--pf-accent)" stroke-width="2"/>
   <text x="75" y="82" fill="var(--pf-fg)" font-size="14" font-weight="700">FASTAPI</text>
   <text x="75" y="104" fill="var(--pf-muted)" font-size="11">Authenticated</text>
   <text x="75" y="121" fill="var(--pf-muted)" font-size="10">paged extraction</text>
  </g>
  <g transform="translate(579 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-border)"/>
   <path d="M75 24l23 12v25L75 73 52 61V36z" fill="color-mix(in srgb, var(--pf-accent) 13%, transparent)" stroke="var(--pf-accent)" stroke-width="2"/>
   <path d="M64 48l8 8 15-17" fill="none" stroke="var(--pf-ok-fg)" stroke-width="3"/>
   <text x="75" y="96" fill="var(--pf-fg)" font-size="14" font-weight="700">PYDANTIC</text>
   <text x="75" y="117" fill="var(--pf-muted)" font-size="11">Validate &amp; quarantine</text>
  </g>
  <g transform="translate(766 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-border)"/>
   <path d="M55 31h40M55 42h30M55 53h34M55 64h24" stroke="var(--pf-accent)" stroke-width="3" stroke-linecap="round"/>
   <text x="75" y="96" fill="var(--pf-fg)" font-size="14" font-weight="700">ETL + FEATURES</text>
   <text x="75" y="117" fill="var(--pf-muted)" font-size="11">Clean · transform</text>
  </g>
  <g transform="translate(953 62)">
   <rect width="150" height="142" rx="13" fill="var(--pf-card)" stroke="var(--pf-accent)" filter="url(#p1glow)"/>
   <path d="M55 55l15-16 13 9 17-23" fill="none" stroke="var(--pf-ok-fg)" stroke-width="3"/>
   <path d="M95 25h5v5" fill="none" stroke="var(--pf-ok-fg)" stroke-width="2"/>
   <text x="75" y="96" fill="var(--pf-fg)" font-size="14" font-weight="700">EDA + RISK</text>
   <text x="75" y="117" fill="var(--pf-muted)" font-size="11">Explore &amp; estimate</text>
  </g>
  <text x="560" y="252" fill="var(--pf-accent)" font-size="11" letter-spacing="2">PHASE-01 · DATA ENGINEERING &amp; EXPLORATORY ANALYSIS</text>
 </g>
</svg>
"""

def _enter_workspace() -> None:
    """Persist the workspace choice before Streamlit reruns the app."""
    st.session_state["phase01_entered"] = True


def render() -> None:
    """Render the Phase-01 introduction without starting extraction or ETL."""
    inject_neural_background()
    current_theme = theme.resolve(st.session_state.get("theme_name", theme.DEFAULT_THEME))
    hero3d.render(palette=theme.PALETTES[current_theme], page="phase01", height=470)
    st.markdown("""
<style>
.p1-topline{height:3px;border-radius:8px;background:linear-gradient(90deg,var(--pf-brand),var(--pf-brand-hi),var(--pf-accent));margin:.25rem 0 1.8rem;box-shadow:0 0 22px var(--pf-accent)33}
.p1-eyebrow{font:700 .72rem 'Manrope',sans-serif;letter-spacing:.2em;text-transform:uppercase;color:var(--pf-accent);margin-bottom:1rem}
.p1-hero{padding:clamp(1.6rem,4.4vw,3.6rem);border:1px solid var(--pf-border);border-radius:20px;background:linear-gradient(115deg,color-mix(in srgb,var(--pf-card) 96%,transparent),color-mix(in srgb,var(--pf-bg) 88%,transparent) 68%,color-mix(in srgb,var(--pf-brand) 18%,var(--pf-card)));box-shadow:0 24px 80px #0006,inset 0 1px #ffffff0b;position:relative;overflow:hidden;transform-style:preserve-3d}
.p1-hero:after{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 88% 30%,color-mix(in srgb,var(--pf-accent) 11%,transparent),transparent 34%),linear-gradient(color-mix(in srgb,var(--pf-fg) 5%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--pf-fg) 5%,transparent) 1px,transparent 1px);background-size:auto,34px 34px,34px 34px;mask-image:linear-gradient(90deg,transparent,#000)}
.p1-hero-inner{position:relative;z-index:1;max-width:850px}
.p1-hero h1{font:700 clamp(2.2rem,5.2vw,4.4rem)/1.04 'Sora',sans-serif;letter-spacing:-.04em;color:var(--pf-fg);margin:.2rem 0 1rem}
.p1-accent{color:var(--pf-accent)}
.p1-lead{font-size:1.04rem;line-height:1.8;color:var(--pf-muted);max-width:780px}
.p1-kicker{display:inline-flex;align-items:center;gap:.55rem;border:1px solid var(--pf-border);background:var(--pf-input);border-radius:999px;padding:.42rem .8rem;color:var(--pf-accent);font-size:.75rem;font-weight:700;letter-spacing:.08em}
.p1-kicker i{width:7px;height:7px;border-radius:50%;background:var(--pf-ok-fg);box-shadow:0 0 12px var(--pf-ok-fg);display:inline-block}
.p1-section{margin:1.35rem 0;padding:1.45rem 1.55rem;border:1px solid var(--pf-border);border-radius:16px;background:linear-gradient(145deg,color-mix(in srgb,var(--pf-card) 96%,transparent),color-mix(in srgb,var(--pf-bg) 94%,transparent));box-shadow:0 16px 48px #0003,inset 0 1px #ffffff08;backdrop-filter:blur(12px);transition:transform .28s ease,border-color .28s ease,box-shadow .28s ease}.p1-section:hover{transform:translateY(-3px);border-color:var(--pf-accent);box-shadow:0 22px 56px #0005,0 0 28px color-mix(in srgb,var(--pf-accent) 4%,transparent)}
.p1-section h2{font:650 1.35rem 'Sora',sans-serif;color:var(--pf-fg);margin:0 0 .65rem}
.p1-muted{color:var(--pf-muted);line-height:1.75}
.p1-metric{height:100%;padding:1.15rem 1.2rem;border:1px solid var(--pf-border);border-radius:14px;background:linear-gradient(145deg,color-mix(in srgb,var(--pf-card) 96%,transparent),color-mix(in srgb,var(--pf-bg) 94%,transparent));box-shadow:0 12px 32px #0003;transition:transform .25s ease,border-color .25s ease}.p1-metric:hover{transform:translateY(-4px);border-color:var(--pf-accent)}
.p1-metric b{display:block;font:700 1.8rem 'Sora',sans-serif;color:var(--pf-accent)}
.p1-metric span{font-size:.76rem;color:var(--pf-muted);letter-spacing:.08em;text-transform:uppercase}
.p1-step{height:100%;padding:1.1rem;border:1px solid var(--pf-border);border-top:2px solid var(--pf-brand-hi);border-radius:12px;background:linear-gradient(145deg,color-mix(in srgb,var(--pf-card) 96%,transparent),color-mix(in srgb,var(--pf-bg) 94%,transparent));box-shadow:0 12px 30px #0003;transition:transform .25s ease,border-color .25s ease}.p1-step:hover{transform:translateY(-4px);border-color:var(--pf-accent)}
.p1-step small{color:var(--pf-accent);font:700 .68rem ui-monospace,monospace;letter-spacing:.12em}
.p1-step b{display:block;margin:.45rem 0;color:var(--pf-fg)}
.p1-step p{font-size:.82rem;color:var(--pf-muted);line-height:1.6;margin:0}
.p1-architecture{display:block;width:100%;height:auto;min-width:760px}
.p1-diagram-scroll{overflow-x:auto;padding:.3rem 0}
.p1-foot{color:var(--pf-muted);font-size:.76rem;letter-spacing:.04em}
div[data-testid="stButton"] button[kind="primary"]{min-height:3.1rem;border-radius:9px;background:linear-gradient(110deg,var(--pf-brand),var(--pf-brand-hi))!important;border:1px solid var(--pf-accent)!important;box-shadow:0 10px 30px color-mix(in srgb,var(--pf-brand) 22%,transparent)!important;font-weight:700;letter-spacing:.03em}
@media(max-width:700px){.p1-section{padding:1rem}.p1-lead{font-size:.94rem}}\n#p1-neural-canvas{opacity:.58!important}\n@media(prefers-reduced-motion:reduce){.p1-section,.p1-metric,.p1-step{transition:none!important}}
@media(prefers-reduced-motion:no-preference){.p1-hero,.p1-section{animation:p1rise .65s ease both}@keyframes p1rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}}
</style>
<div class="p1-topline"></div>
<section class="p1-hero">
 <div class="p1-hero-inner">
  <div class="p1-eyebrow">NEXORA · INDUSTRIAL INTELLIGENCE PLATFORM · PHASE 01 / 03</div>
  <div class="p1-kicker"><i></i> DATA ENGINEERING &amp; EXPLORATORY ANALYSIS</div>
  <h1>From raw machine signals<br>to <span class="p1-accent">actionable intelligence.</span></h1>
  <p class="p1-lead">An end-to-end industrial telemetry workflow that extracts pump sensor data, validates records, cleans time-series signals, engineers health indicators and explores patterns associated with machine breakdown.</p>
 </div>
</section>
""", unsafe_allow_html=True)

    cols = st.columns(4)
    for col, value, label in zip(
        cols,
        ["220,320", "52", "25", "24 h"],
        ["Source readings", "Sensor channels", "Parquet partitions", "Warning horizon"],
    ):
        col.markdown(
            f'<div class="p1-metric"><b>{value}</b><span>{label}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown("""
<section class="p1-section">
 <h2>Project overview</h2>
 <p class="p1-muted">Phase-01 establishes the data foundation for the PumpSensor predictive-maintenance project. It works with chronological industrial telemetry, validates incoming and cleaned records with Pydantic, handles invalid rows through quarantine, applies time-series-aware cleaning and builds sensor-deviation features. The resulting dataset supports exploratory analysis and a baseline failure-risk estimate.</p>
</section>
""", unsafe_allow_html=True)

    st.markdown(
        f"""
<section class="p1-section">
 <h2>System architecture</h2>
 <p class="p1-muted">The diagram follows the documented Phase-01 implementation, from the source dataset through API extraction and validation to the analytical outputs.</p>
 <div class="p1-diagram-scroll">{_ARCHITECTURE}</div>
 <p class="p1-foot">DOCUMENTED WORKFLOW · CHRONOLOGICAL DATA FLOW · INVALID ROWS ARE QUARANTINED, NOT SILENTLY DISCARDED</p>
</section>
""",
        unsafe_allow_html=True,
    )

    st.markdown('<section class="p1-section"><h2>What happens in this phase?</h2><p class="p1-muted">Four connected stages turn raw telemetry into a dataset that can be explored and used for baseline risk inference.</p></section>', unsafe_allow_html=True)
    steps = [
        ("01", "Extract & validate", "Read authenticated API batches and validate raw records against the input schema."),
        ("02", "Clean time series", "Handle duplicate records, sentinel values, gaps and status-aware outliers."),
        ("03", "Engineer features", "Create healthy-baseline deviations, z-scores and rolling statistics."),
        ("04", "Explore & report", "Compare before/after data, inspect failure patterns and review the baseline risk output."),
    ]
    cols = st.columns(4)
    for col, (number, title, description) in zip(cols, steps):
        col.markdown(
            f'<div class="p1-step"><small>STAGE {number}</small><b>{title}</b><p>{description}</p></div>',
            unsafe_allow_html=True,
        )

    st.markdown("""
<section class="p1-section">
 <h2>Technology stack</h2>
 <p class="p1-muted">Python · Pandas · NumPy · PyArrow / Parquet · FastAPI · Pydantic v2 · Matplotlib · Streamlit · scikit-learn baseline</p>
</section>
<section class="p1-section">
 <h2>Project boundaries &amp; data context</h2>
 <p class="p1-muted">The source dataset contains 220,320 minute-level readings from one pump, 52 anonymous sensor channels and three machine-status values. The source has only seven BROKEN rows. The default early-warning target marks readings within the configured 24-hour horizon before a BROKEN event. This is a research and educational predictive-maintenance workflow; its baseline score is an estimate, not a guarantee of future equipment condition.</p>
</section>
<section class="p1-section" style="text-align:center">
 <div class="p1-eyebrow">PHASE 01 · READY TO BEGIN</div>
 <h2>Enter the data engineering workspace</h2>
 <p class="p1-muted">Continue to the live pipeline, EDA dashboard, before/after analysis and risk inference tools.</p>
</section>
""", unsafe_allow_html=True)

    st.button(
        "ENTER PHASE-01 WORKSPACE  →",
        type="primary",
        use_container_width=True,
        on_click=_enter_workspace,
        key="phase01_enter_workspace",
    )

    st.markdown('<p class="p1-foot" style="text-align:center">The pipeline starts only after you enter the workspace.</p>', unsafe_allow_html=True)
