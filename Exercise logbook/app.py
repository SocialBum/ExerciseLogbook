import streamlit as st
import pandas as pd
import os
from datetime import datetime

# =========================
# CONFIG
# =========================
st.set_page_config(page_title="Exercise Logbook", layout="centered")

DATA_FILE = "exercise_log.csv"
EXERCISE_FILE = "exercises.csv"

# =========================
# DATA HELPERS
# =========================
def load_data():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
    else:
        df = pd.DataFrame(columns=[
            "date", "session_id", "type", "exercise",
            "sets", "reps", "weight",
            "duration", "distance",
            "feeling", "notes"
        ])
    return df

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

def load_exercises():
    if os.path.exists(EXERCISE_FILE):
        return pd.read_csv(EXERCISE_FILE)["exercise"].dropna().tolist()
    return ["Bench Press", "Squat", "Deadlift", "Overhead Press", "Pull Ups"]

def save_exercises(ex_list):
    pd.DataFrame({"exercise": ex_list}).to_csv(EXERCISE_FILE, index=False)

# =========================
# INIT
# =========================
df = load_data()
df["date"] = pd.to_datetime(df["date"], errors="coerce")

exercise_list = load_exercises()

if "session_id" not in st.session_state:
    st.session_state.session_id = None

if "session_exercises" not in st.session_state:
    st.session_state.session_exercises = []

# =========================
# UI
# =========================
st.title("🏋️ Exercise Logbook")

# =========================
# START SESSION
# =========================
st.header("Workout Session")

if st.session_state.session_id is None:
    if st.button("Start New Session", use_container_width=True):
        st.session_state.session_id = datetime.now().strftime("%Y%m%d%H%M%S")
        st.session_state.session_exercises = []
        st.success("Session started!")

# =========================
# ACTIVE SESSION
# =========================
if st.session_state.session_id:

    st.subheader("Add Exercise")

    # Exercise selection + add new
    col1, col2 = st.columns([2, 1])

    with col1:
        selected_exercise = st.selectbox(
            "Exercise",
            exercise_list
        )

    with col2:
        new_exercise = st.text_input("New")

    if st.button("➕ Add New Exercise"):
        if new_exercise.strip() != "":
            if new_exercise not in exercise_list:
                exercise_list.append(new_exercise)
                save_exercises(exercise_list)
                st.success("Added exercise")
                st.rerun()

    # Training inputs
    colA, colB = st.columns(2)

    with colA:
        sets = st.number_input("Sets", min_value=1, step=1)
        reps = st.number_input("Reps", min_value=1, step=1)

    with colB:
        weight = st.number_input("Weight (kg)", min_value=0.0, step=2.5)
        feeling = st.selectbox("Effort", ["Easy", "Moderate", "Hard", "Near Failure"])

    # Add exercise to session
    if st.button("➕ Add to Session", use_container_width=True):
        st.session_state.session_exercises.append({
            "exercise": selected_exercise,
            "sets": sets,
            "reps": reps,
            "weight": weight,
            "feeling": feeling
        })
        st.success("Added")

    # =========================
    # CURRENT SESSION VIEW
    # =========================
    if st.session_state.session_exercises:

        st.subheader("Current Session")

        session_df = pd.DataFrame(st.session_state.session_exercises)

        session_df["volume"] = (
            session_df["sets"] * session_df["reps"] * session_df["weight"]
        )

        st.dataframe(session_df, use_container_width=True)

        total_volume = session_df["volume"].sum()
        st.metric("Total Session Volume", f"{total_volume:.0f}")

        # Save session
        if st.button("💾 Finish & Save Session", use_container_width=True):

            rows = []
            for ex in st.session_state.session_exercises:
                rows.append({
                    "date": pd.to_datetime(datetime.today()),
                    "session_id": st.session_state.session_id,
                    "type": "strength",
                    "exercise": ex["exercise"],
                    "sets": ex["sets"],
                    "reps": ex["reps"],
                    "weight": ex["weight"],
                    "duration": None,
                    "distance": None,
                    "feeling": ex["feeling"],
                    "notes": ""
                })

            df = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
            save_data(df)

            st.session_state.session_id = None
            st.session_state.session_exercises = []

            st.success("Session saved!")

# =========================
# STATS
# =========================
st.header("📊 Stats")

strength_df = df[df["type"] == "strength"].dropna(subset=["date"])

if not strength_df.empty:

    strength_df["volume"] = (
        strength_df["sets"] * strength_df["reps"] * strength_df["weight"]
    )

    selected_exercise = st.selectbox(
        "Select Exercise", strength_df["exercise"].dropna().unique()
    )

    ex_data = strength_df[
        strength_df["exercise"] == selected_exercise
    ].sort_values("date")

    if not ex_data.empty:

        st.subheader("📈 Weight Progress")
        st.line_chart(ex_data.set_index("date")["weight"])

        st.subheader("📊 Volume Progress")
        st.line_chart(ex_data.set_index("date")["volume"])

        st.metric("🏆 Personal Best", f"{ex_data['weight'].max():.1f} kg")

# =========================
# WEEKLY ACTIVITY
# =========================
st.subheader("📅 Weekly Activity")

if not df.empty:
    df["week"] = df["date"].dt.to_period("W").astype(str)
    weekly = df.groupby("week").size()
    st.bar_chart(weekly)

# =========================
# LOGS
# =========================
st.subheader("🧾 Recent Logs")

st.dataframe(
    df.sort_values(by="date", ascending=False),
    use_container_width=True
)