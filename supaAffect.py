import os
from configparser import ConfigParser
from pathlib import Path

import streamlit as st
from supabase import create_client


def get_supabase_client():
    config = ConfigParser(interpolation=None)
    config.read(Path(__file__).with_name("supabase.local.ini"))
    local = config["supabase"] if "supabase" in config else {}
    url = os.getenv("SUPABASE_URL", local.get("url", "")).strip()
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", local.get("publishable_key", "")).strip()
    if not url or not key:
        raise ValueError("Fill in supabase.local.ini or set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in your environment.")
    return create_client(url, key)


def save_entry(table, data):
    try:
        client = get_supabase_client()
        client.table(table).insert(data, returning="minimal").execute()
    except Exception:
        st.error(f"Could not save. Check your Supabase settings and the {table} table.")
    else:
        st.success("Saved.")


def main():
    with st.form("score"):
        score = st.number_input(
            "Today's score?", min_value=-2147483648, max_value=2147483647,
            value=None, step=1,
        )
        if st.form_submit_button("Save score"):
            if score is None:
                st.warning("Enter an integer.")
            else:
                save_entry("daily_score", {"daily_score": score})

    with st.form("affect"):
        affect = st.text_input("Today's affect?", max_chars=500).strip()
        if st.form_submit_button("Save affect"):
            if not affect:
                st.warning("Enter an answer.")
            else:
                save_entry("daily_affect", {"affect": affect})


if __name__ == "__main__":
    main()
