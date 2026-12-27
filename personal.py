from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from settings import db_path, public_demo


def personal_path():
    if not public_demo():
        return db_path()

    # Visitors to a shared demo must never read one another's log or targets.
    if "private_dir" not in st.session_state:
        st.session_state.private_dir = TemporaryDirectory(prefix="gas-tracker-")
    return Path(st.session_state.private_dir.name) / "demo.db"
