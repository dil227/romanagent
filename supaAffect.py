import os
from configparser import ConfigParser
from pathlib import Path

import streamlit as st
from postgrest.exceptions import APIError
from supabase import create_client


def get_supabase_client():
    config = ConfigParser(interpolation=None)
    config.read(Path(__file__).with_name("supabase.local.ini"))
    local = config["supabase"] if "supabase" in config else {}
    url = os.getenv("SUPABASE_URL", local.get("url", "")).strip()
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", local.get("publishable_key", "")).strip()
    if not url or not key:
        try:
            url = url or st.secrets.get("SUPABASE_URL", "").strip()
            key = key or st.secrets.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
        except FileNotFoundError:
            pass
    if not url or not key:
        raise ValueError("Missing Supabase settings")
    return create_client(url, key)


def save_entry(table, data):
    try:
        client = get_supabase_client()
    except ValueError:
        st.error("Check SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in Streamlit Secrets.")
        return
    except Exception:
        st.error("Could not initialize Supabase. Check the project URL and API key.")
        return
    try:
        client.table(table).insert(data, returning="minimal").execute()
    except APIError as error:
        st.error(f"Supabase rejected the insert into {table} (code {error.code}).")
    except Exception:
        st.error("Could not confirm the save. Check the Supabase connection.")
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
