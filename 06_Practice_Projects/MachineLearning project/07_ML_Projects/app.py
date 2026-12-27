from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent

@st.cache_resource
def load_artifacts():
    """Load the trained classifier and preprocessing artifacts once."""
    model = joblib.load(APP_DIR / "KNN_heart.pkl")
    scaler = joblib.load(APP_DIR / "scaler.pkl")
    feature_columns = joblib.load(APP_DIR / "coulumns.pkl")
    return model, scaler, feature_columns


st.set_page_config(
    page_title="Heart Health Estimator",
    page_icon="♥️",
    layout="centered",
)

st.markdown(
    """
    <style>
      .main {max-width: 900px; padding-top: 2rem;}
      .hero {padding: 1.5rem 1.7rem; border-radius: 18px;
             background: linear-gradient(120deg, #102a43, #176b70); color: white;}
      .hero h1 {margin: 0 0 .35rem 0; color: white;}
      .hero p {margin: 0; color: #e5f4f4;}
      div[data-testid="stForm"] {border: 1px solid #dbe4ea; border-radius: 14px; padding: 1rem 1.2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><h1>Heart Health Estimator</h1>'
    '<p>Enter the measurements below to get a prediction from the trained model.</p></div>',
    unsafe_allow_html=True,
)
st.write("")

try:
    model, scaler, feature_columns = load_artifacts()
except (FileNotFoundError, OSError, ValueError) as exc:
    st.error(f"Could not load the model files: {exc}")
    st.info("Keep KNN_heart.pkl, scaler.pkl, and coulumns.pkl beside app.py.")
    st.stop()

with st.form("patient_inputs"):
    st.subheader("Patient measurements")
    left, right = st.columns(2)

    with left:
        age = st.number_input("Age", min_value=18, max_value=120, value=50, step=1, help="Age in years")
        sex = st.selectbox("Sex", ["Female", "Male"])
        chest_pain = st.selectbox(
            "Chest pain type",
            ["Typical angina (TA)", "Atypical angina (ATA)", "Non-anginal pain (NAP)", "Asymptomatic"],
        )
        resting_bp = st.number_input(
            "Resting blood pressure", min_value=60, max_value=250, value=120, step=1, help="mm Hg"
        )
        cholesterol = st.number_input(
            "Cholesterol", min_value=80, max_value=700, value=200, step=1, help="mg/dL"
        )
        fasting_bs = st.selectbox("Fasting blood sugar above 120 mg/dL", ["No", "Yes"])

    with right:
        resting_ecg = st.selectbox("Resting ECG", ["Normal", "ST-T wave abnormality (ST)", "LV hypertrophy"])
        max_hr = st.number_input(
            "Maximum heart rate", min_value=60, max_value=250, value=150, step=1, help="Beats per minute"
        )
        exercise_angina = st.selectbox("Exercise-induced angina", ["No", "Yes"])
        oldpeak = st.number_input(
            "ST depression (Oldpeak)", min_value=-3.0, max_value=10.0, value=0.0, step=0.1, format="%.1f"
        )
        st_slope = st.selectbox("ST segment slope", ["Up", "Flat", "Down"])

    submitted = st.form_submit_button("Estimate", type="primary", use_container_width=True)

if submitted:
    # Match pandas get_dummies(..., drop_first=True) and the saved feature order.
    values = {
        "Age": age,
        "RestingBP": resting_bp,
        "Cholesterol": cholesterol,
        "FastingBS": int(fasting_bs == "Yes"),
        "MaxHR": max_hr,
        "Oldpeak": oldpeak,
        "Sex_M": int(sex == "Male"),
        "ChestPainType_ATA": int(chest_pain.startswith("Atypical")),
        "ChestPainType_NAP": int(chest_pain.startswith("Non-anginal")),
        "ChestPainType_TA": int(chest_pain.startswith("Typical")),
        "RestingECG_Normal": int(resting_ecg == "Normal"),
        "RestingECG_ST": int(resting_ecg.startswith("ST-T")),
        "ExerciseAngina_Y": int(exercise_angina == "Yes"),
        "ST_Slope_Flat": int(st_slope == "Flat"),
        "ST_Slope_Up": int(st_slope == "Up"),
    }

    try:
        input_row = pd.DataFrame([[values[column] for column in feature_columns]], columns=feature_columns)
        scaled_input = scaler.transform(input_row)
        prediction = int(model.predict(scaled_input)[0])
        probability = None
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(scaled_input)[0]
            classes = list(model.classes_)
            if 1 in classes:
                probability = float(probabilities[classes.index(1)])
    except (KeyError, ValueError) as exc:
        st.error(f"The saved model files do not match the expected inputs: {exc}")
        st.stop()

    st.subheader("Model result")
    if prediction == 1:
        st.warning("The model predicts heart disease.")
    else:
        st.success("The model does not predict heart disease.")
    if probability is not None:
        st.metric("Model probability for the positive class", f"{probability:.1%}")
        st.progress(probability)

st.caption(
    "This educational machine-learning demo is not a diagnosis or medical advice. "
    "For health concerns, consult a qualified healthcare professional."
)
