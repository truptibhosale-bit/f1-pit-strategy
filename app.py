import json

import pandas as pd
import streamlit as st

from optimizer import search

st.set_page_config(page_title="F1 Pit-Stop Strategy Explorer", layout="wide")


@st.cache_data
def load_params():
    with open("model_params.json") as f:
        return json.load(f)


@st.cache_data
def run_search(race_name, pit_loss, min_stint, max_stops):
    return search(PARAMS, PARAMS["races"][race_name], pit_loss, min_stint, max_stops)


def plan_name(combo):
    return " - ".join(c.title() for c in combo)


PARAMS = load_params()

st.title("F1 Pit-Stop Strategy Explorer")
st.caption(
    "Model fitted on 21 dry 2024 races (OpenF1 data). It ranks strategies under "
    "stated assumptions. It does not predict race results."
)

race_name = st.sidebar.selectbox(
    "Race", sorted(PARAMS["races"]), index=sorted(PARAMS["races"]).index("Barcelona")
)
race = PARAMS["races"][race_name]
measured = race["pit_loss"] if race["pit_loss"] is not None else PARAMS["pit_loss_default"]
pit_loss = st.sidebar.slider("Pit loss per stop (s)", 10.0, 40.0, float(round(measured, 1)), 0.5)
min_stint = st.sidebar.slider("Shortest allowed stint (laps)", 5, 15, 8)
max_stops = st.sidebar.radio("Maximum stops", [1, 2], index=1, horizontal=True)

st.sidebar.write(f"Race length: {race['laps']} laps")
st.sidebar.write(f"Measured pit loss: {measured:.1f} s from {race['pit_stops_measured']} stops")
if race["pit_stops_measured"] < 12:
    st.sidebar.warning("Few stops were measured here, so this pit loss is unreliable.")

plans = run_search(race_name, pit_loss, min_stint, max_stops)
if not plans:
    st.error("No valid strategy with these settings. Try a shorter minimum stint.")
    st.stop()

best_total, best_combo, best_cuts = plans[0]

st.subheader(f"Best plan under the model: {race_name}")
c1, c2, c3 = st.columns(3)
c1.metric("Tyres", plan_name(best_combo))
c2.metric("Pit after lap", ", ".join(str(c) for c in best_cuts))
c3.metric("Predicted race time", f"{best_total / 60:.2f} min")

near = [p for p in plans if p[0] - best_total <= 1.0 and len(p[2]) == len(best_cuts)]
laps_used = sorted({p[2][0] for p in near})
st.info(
    f"{len(plans):,} strategies tried. {len(near)} plans with the same number of stops are "
    f"within 1 s of the best, with the first stop between laps {laps_used[0]} and {laps_used[-1]}. "
    "Treat the result as a window, not one exact lap."
)

st.subheader("Top 10 plans")
top = pd.DataFrame(
    [{"Tyres": plan_name(c), "Stops": len(k), "Pit after lap": ", ".join(map(str, k)),
      "Gap to best (s)": round(t - best_total, 1)} for t, c, k in plans[:10]]
)
st.dataframe(top, hide_index=True, width="stretch")

st.subheader("Best plan for each number of stops")
rows = []
for s in range(1, max_stops + 1):
    sub = [p for p in plans if len(p[2]) == s]
    if sub:
        t, c, k = sub[0]
        rows.append({"Stops": s, "Tyres": plan_name(c), "Pit after lap": ", ".join(map(str, k)),
                     "Gap to best (s)": round(t - best_total, 1)})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

st.subheader("How the answer changes with pit loss")
sens = []
for pl in [10, 15, 20, 25, 30, 35, 40]:
    t, c, k = run_search(race_name, float(pl), min_stint, max_stops)[0]
    sens.append({"Pit loss (s)": pl, "Stops": len(k), "Tyres": plan_name(c),
                 "Pit after lap": ", ".join(map(str, k))})
st.dataframe(pd.DataFrame(sens), hide_index=True, width="stretch")

with st.expander("Assumptions and limits (read this)"):
    st.markdown(
        "- Lap time = driver baseline + lap slope x lap number + compound offset + wear x tyre age.\n"
        "- Tyre wear is assumed linear. Real tyres can fall off a cliff.\n"
        "- Not modelled: traffic, track position, safety cars, weather, other drivers.\n"
        "- Soft wear rests on about 1,300 laps. Medium and hard wear cannot be told apart.\n"
        "- Compound starting-pace differences are uncertain, so close plans are not truly ranked.\n"
        "- At least two different compounds are required, as in a dry race.\n"
        "- In Barcelona 2024 the model preferred one stop, but every driver stopped at least twice."
    )
