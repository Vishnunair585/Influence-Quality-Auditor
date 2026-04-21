import streamlit as st
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
import plotly.express as px

st.set_page_config(page_title="Influence Quality Auditor", layout="wide")

st.title("🛡️ Influence Quality Auditor")
st.write("Advanced Fake Account Detection with Explainability & Analytics")


st.sidebar.header("⚙️ Model Settings")
contamination = st.sidebar.slider("Contamination (Strictness)", 0.01, 0.50, 0.20)


uploaded_file = st.file_uploader(
    "Upload your dataset (CSV or Excel)", 
    type=["csv", "xlsx", "xls"]
)

if uploaded_file is not None:
    try:
        
        file_type = uploaded_file.name.split('.')[-1].lower()

        if file_type == "csv":
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

        df.columns = df.columns.str.strip().str.lower()

        
        required_cols = ['username', 'followers', 'following', 'posts', 'account_age_days']
        missing = [col for col in required_cols if col not in df.columns]

        if missing:
            st.error(f"Missing columns: {missing}")
            st.stop()

        
        df = df.dropna()
        df = df[(df['followers'] >= 0) & (df['following'] >= 0)]

        
        df['ratio'] = df['followers'] / (df['following'] + 1)
        df['posts_per_day'] = df['posts'] / (df['account_age_days'] + 1)

        features = ['followers', 'following', 'posts_per_day']

       
        model = IsolationForest(contamination=contamination, random_state=42)
        df['anomaly'] = model.fit_predict(df[features])

        
        scores = model.decision_function(df[features])
        df['risk_score'] = (1 - (scores - scores.min()) / (scores.max() - scores.min())) * 100

        df['label'] = df['risk_score'].apply(
            lambda x: 'High Risk' if x > 70 else ('Medium Risk' if x > 40 else 'Low Risk')
        )

       
        colA, colB, colC = st.columns(3)
        colA.metric("Total Accounts", len(df))
        colB.metric("High Risk Accounts", len(df[df['label'] == 'High Risk']))
        colC.metric("Avg Followers", int(df['followers'].mean()))

        
        st.sidebar.header("🔍 Filters")
        risk_filter = st.sidebar.selectbox("Select Risk Level", ["All", "High Risk", "Medium Risk", "Low Risk"])

        if risk_filter != "All":
            df = df[df['label'] == risk_filter]

       
        col1, col2 = st.columns([1, 2])

        
        with col1:
            st.subheader("🚩 Flagged Accounts")
            flagged = df[df['label'] == 'High Risk']

            if not flagged.empty:
                st.dataframe(flagged[['username', 'risk_score', 'label']])
            else:
                st.write("No high-risk accounts")

            st.download_button(
                "📥 Download Results",
                df.to_csv(index=False),
                file_name="audit_results.csv"
            )

        
        with col2:
            st.subheader("🌐 3D Behavior Mapping (High Risk Highlighted)")

           
            df['plot_color'] = df['label'].apply(
                lambda x: 'High Risk' if x == 'High Risk' else 'Normal'
            )

            fig = px.scatter_3d(
                df,
                x='followers',
                y='following',
                z='posts_per_day',
                color='plot_color',
                size='risk_score',
                size_max=20,
                color_discrete_map={
                    'Normal': 'lightgray',
                    'High Risk': 'red'
                },
                hover_name='username'
            )

            fig.update_layout(margin=dict(l=0, r=0, b=0, t=0))
            st.plotly_chart(fig, use_container_width=True)

       
        st.subheader("📊 Behavior Analysis")

        col3, col4 = st.columns(2)

        with col3:
            fig1 = px.histogram(df, x="followers")
            st.plotly_chart(fig1, use_container_width=True)

        with col4:
            fig2 = px.scatter(df, x="followers", y="posts_per_day", color="label")
            st.plotly_chart(fig2, use_container_width=True)

        
        st.subheader("🧠 Why Accounts Are Flagged")

        def explain(row):
            reasons = []
            if row['ratio'] > 10:
                reasons.append("High follower/following ratio")
            if row['posts_per_day'] > df['posts_per_day'].mean() * 2:
                reasons.append("Unusual posting frequency")
            if row['followers'] < 50 and row['posts'] > 500:
                reasons.append("Low followers but high activity")
            return ", ".join(reasons) if reasons else "Normal behavior"

        df['reason'] = df.apply(explain, axis=1)

        st.dataframe(df[['username', 'label', 'risk_score', 'reason']].head(20))

    except Exception as e:
        st.error(f"Error processing file: {e}")