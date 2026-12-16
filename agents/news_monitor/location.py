"""Normalize extracted Indian state names against the configured local state."""

import re

from agents.news_monitor.settings import LOCAL_STATE


INDIAN_STATES_AND_UTS = {
    "andhra pradesh",
    "arunachal pradesh",
    "assam",
    "bihar",
    "chhattisgarh",
    "goa",
    "gujarat",
    "haryana",
    "himachal pradesh",
    "jharkhand",
    "karnataka",
    "kerala",
    "madhya pradesh",
    "maharashtra",
    "manipur",
    "meghalaya",
    "mizoram",
    "nagaland",
    "odisha",
    "punjab",
    "rajasthan",
    "sikkim",
    "tamil nadu",
    "telangana",
    "tripura",
    "uttar pradesh",
    "uttarakhand",
    "west bengal",
    "andaman and nicobar islands",
    "chandigarh",
    "dadra and nagar haveli and daman and diu",
    "delhi",
    "jammu and kashmir",
    "ladakh",
    "lakshadweep",
    "puducherry",
}

# Common district/city labels returned by the Andhra Pradesh news pages.
# These count as local even when the outlet does not print the state name.
ANDHRA_PRADESH_PLACES = {
    "amaravati",
    "anantapur",
    "ananthapuram",
    "chittoor",
    "eluru",
    "east godavari",
    "guntur",
    "kadapa",
    "kakinada",
    "krishna",
    "kurnool",
    "nellore",
    "ongole",
    "prakasam",
    "rajahmundry",
    "sri potti sriramulu nellore",
    "srikakulam",
    "tirupati",
    "tirupathi",
    "visakhapatnam",
    "vizag",
    "vizianagaram",
    "west godavari",
    "vijayawada",
}


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", value.casefold())).strip()


def is_local_state(extracted_state: str | None) -> bool | None:
    """Return True/False for recognized states; None when location is uncertain."""
    if not isinstance(extracted_state, str) or not extracted_state.strip():
        return None

    state = _normalize(extracted_state)
    if state == _normalize(LOCAL_STATE):
        return True
    if state in ANDHRA_PRADESH_PLACES:
        return True
    if state in INDIAN_STATES_AND_UTS:
        return False
    return None
