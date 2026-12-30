"""Website entry point. Sets up the shared look and the top navigation."""
import streamlit as st

from ui import apply_style, footer

st.set_page_config(page_title="Backtester", page_icon="📈", layout="wide")
apply_style()

page = st.navigation(
    [
        st.Page("home.py", title="Home", icon=":material/home:", default=True),
        st.Page("views/1_Learn_strategies.py", title="Learn the strategies",
                icon=":material/school:", url_path="learn"),
        st.Page("views/2_Try_it.py", title="Try it", icon=":material/science:", url_path="try"),
    ],
    position="top",
)
page.run()
footer()
