import re

INDIAN_CITIES = [
    "Mumbai", "Delhi", "New Delhi", "Bangalore", "Bengaluru", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Kanpur",
    "Nagpur", "Indore", "Thane", "Bhopal", "Visakhapatnam", "Patna",
    "Vadodara", "Ghaziabad", "Ludhiana", "Agra", "Nashik", "Faridabad",
    "Meerut", "Rajkot", "Varanasi", "Srinagar", "Amritsar", "Chandigarh",
    "Kochi", "Coimbatore", "Surat", "Noida", "Gurgaon", "Gurugram",
]

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
    "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra",
    "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim",
    "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand",
    "West Bengal", "Delhi",
]

CITY_ALIASES = {
    "bangalore": ["bangalore", "bengaluru"],
    "bengaluru": ["bangalore", "bengaluru"],
    "delhi": ["delhi", "new delhi"],
    "new delhi": ["delhi", "new delhi"],
    "gurgaon": ["gurgaon", "gurugram"],
    "gurugram": ["gurgaon", "gurugram"],
}

CITY_STATE_MAP = {
    "Mumbai": "Maharashtra",
    "Delhi": "Delhi",
    "New Delhi": "Delhi",
    "Bangalore": "Karnataka",
    "Bengaluru": "Karnataka",
    "Hyderabad": "Telangana",
    "Chennai": "Tamil Nadu",
    "Kolkata": "West Bengal",
    "Pune": "Maharashtra",
    "Ahmedabad": "Gujarat",
    "Jaipur": "Rajasthan",
    "Lucknow": "Uttar Pradesh",
    "Kanpur": "Uttar Pradesh",
    "Nagpur": "Maharashtra",
    "Indore": "Madhya Pradesh",
    "Thane": "Maharashtra",
    "Bhopal": "Madhya Pradesh",
    "Visakhapatnam": "Andhra Pradesh",
    "Patna": "Bihar",
    "Vadodara": "Gujarat",
    "Ghaziabad": "Uttar Pradesh",
    "Ludhiana": "Punjab",
    "Agra": "Uttar Pradesh",
    "Nashik": "Maharashtra",
    "Faridabad": "Haryana",
    "Meerut": "Uttar Pradesh",
    "Rajkot": "Gujarat",
    "Varanasi": "Uttar Pradesh",
    "Srinagar": "Jammu and Kashmir",
    "Amritsar": "Punjab",
    "Chandigarh": "Punjab",
    "Kochi": "Kerala",
    "Coimbatore": "Tamil Nadu",
    "Surat": "Gujarat",
    "Noida": "Uttar Pradesh",
    "Gurgaon": "Haryana",
    "Gurugram": "Haryana",
}


def normalize_city_name(city):

    if not city:
        return ""

    city = city.strip().title()

    aliases = {
        "New Delhi": "Delhi",
        "Gurugram": "Gurgaon",
    }

    return aliases.get(city, city)


def infer_state_from_city(city):

    if not city:
        return ""

    city = normalize_city_name(city)

    return CITY_STATE_MAP.get(city, "")


def get_city_aliases(city):

    if not city:
        return []

    key = city.lower()

    return CITY_ALIASES.get(key, [key])


def cities_match(city_a, city_b):

    if not city_a or not city_b:
        return False

    a = normalize_city_name(city_a).lower()
    b = normalize_city_name(city_b).lower()

    if a == b:
        return True

    aliases_a = set(get_city_aliases(a))
    aliases_b = set(get_city_aliases(b))

    return bool(aliases_a & aliases_b)


def extract_location_from_query(query):

    if not query:
        return "", ""

    query_lower = query.lower()
    city = ""

    match = re.search(r"in\s+([A-Za-z ]+?)(?:\s*$|\s*,)", query, re.I)

    if match:
        city = normalize_city_name(match.group(1).strip())

    if not city:

        for name in INDIAN_CITIES:

            if re.search(rf"\b{re.escape(name.lower())}\b", query_lower):
                city = normalize_city_name(name)
                break

    state = infer_state_from_city(city)

    if not state:

        for name in INDIAN_STATES:

            if re.search(rf"\b{re.escape(name.lower())}\b", query_lower):
                state = name
                break

    return city, state


def detect_channel_location(text):

    city = ""
    state = ""
    full = (text or "").lower()

    for name in INDIAN_STATES:

        if name.lower() in full:
            state = name
            break

    for name in INDIAN_CITIES:

        if re.search(rf"\b{re.escape(name.lower())}\b", full):
            city = normalize_city_name(name)
            break

    if not city:

        match = re.search(
            r"(?:based in|located in|from)\s+([A-Za-z ]+?)(?:,|\s|$)",
            text or "",
            re.I,
        )

        if match:
            city = normalize_city_name(match.group(1).strip())

    if city and not state:
        state = infer_state_from_city(city)

    return city, state


def location_in_text(city, state, text):

    searchable = (text or "").lower()

    if city:

        for alias in get_city_aliases(city):

            if alias in searchable:
                return True

    if state and state.lower() in searchable:
        return True

    return False


def channel_matches_query_location(details, query, trust_search=False):

    query_city, query_state = extract_location_from_query(query)

    if not query_city and not query_state:
        return True

    channel_city = details.get("Channel City") or ""
    channel_state = details.get("Channel State") or ""

    searchable = " ".join([
        details.get("Description") or "",
        details.get("Channel Name") or "",
    ])

    if query_city:

        if cities_match(channel_city, query_city):
            return True

        if location_in_text(query_city, "", searchable):
            return True

    if query_state:

        if channel_state.lower() == query_state.lower():
            return True

        if query_state.lower() in searchable.lower():
            return True

    if trust_search and (query_city or query_state):
        return True

    return False
