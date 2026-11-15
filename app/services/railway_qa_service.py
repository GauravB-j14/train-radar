"""Route natural-language railway questions to read-only MCP tools.

This is an intent router, not a generative language model. It understands varied
wording for supported railway lookups and returns the provider's sourced result.
"""
import re

from app.services.railway_mcp_service import call_railway_tool

HELP = (
    "Ask in your own words about train status, delays, the last halt, upcoming "
    "stations, a full route, arrival/departure at a station, train-name search, "
    "or station-code search. Include a train number or a recognizable train name. "
    "Examples: “Has 12925 reached Vapi?”, “When does 12925 arrive at BCT?”, "
    "“Find trains named Deccan Queen”, or “What is the code for Pune station?”"
)


def _tool(name: str, args: dict) -> str:
    try:
        result = call_railway_tool(name, args)
    except Exception as exc:
        raise RuntimeError("Railway data service is temporarily unavailable.") from exc
    return result or "The railway provider returned no information for that request."


def _station_code(text: str) -> str | None:
    # Use a code only when the user explicitly provided a short all-caps token.
    candidates = re.findall(r"\b[A-Z]{2,5}\b", text)
    ignored = {"TRAIN", "ROUTE", "NEXT", "LAST", "STOP", "STATION", "STATUS", "DELAY", "ETA"}
    return next((code for code in candidates if code not in ignored), None)


def _station_phrase(text: str) -> str | None:
    match = re.search(
        r"\b(?:arrive at|reach|reaches|reached|depart at|departure from|leave from|at|from|to|for)\s+([A-Za-z][A-Za-z .'-]{1,50}?)(?:\?|$|\s+(?:station|today|tomorrow))",
        text,
        re.IGNORECASE,
    )
    if not match:
        return None
    value = match.group(1).strip(" .,'")
    value = re.sub(r"^(?:the )?(?:train )?\d{4,6}\s*", "", value, flags=re.I)
    return value or None


def answer_railway_question(
    question: str, context_train_number: str | None = None
) -> tuple[str, str | None]:
    text = question.strip()
    lowered = text.lower()
    if re.search(r"\b(help|what can i ask|how do i use)\b", lowered):
        return HELP, context_train_number

    # Name/code search questions do not need an existing train context.
    if (
        any(word in lowered for word in ("station code", "find station", "search station", "station named"))
        or ("code" in lowered and "station" in lowered)
    ):
        name = _station_phrase(text) or re.sub(
            r"(?i).*?(?:code for|find|search for|named)\s+", "", text
        ).strip(" ?.")
        if name:
            return _tool("search_station_codes", {"station_name": name}), context_train_number

    if any(word in lowered for word in ("find train", "search train", "train named", "trains named")):
        name = _station_phrase(text) or re.sub(
            r"(?i).*?(?:find|search for|named)\s+", "", text
        ).strip(" ?.")
        name = re.sub(r"(?i)\s+trains?$", "", name)
        if name:
            return _tool("search_train_numbers", {"train_name": name}), None

    number_match = re.search(r"\b\d{4,6}\b", text)
    train_number = number_match.group(0) if number_match else context_train_number

    # A train name can be used as a search; when ambiguous, ask the user to pick a number.
    if not train_number and any(word in lowered for word in ("train", "express", "rajdhani", "shatabdi", "mail", "delayed", "running", "cancelled", "where is", "status of")):
        candidate = re.sub(
            r"(?i)\b(where is|where's|status of|track|show|tell me|what is|what's|find|search for|the|train|right now|currently|now|delayed|running|cancelled|is|has|reached)\b",
            " ", text,
        )
        candidate = re.sub(r"\s+", " ", candidate).strip(" ?.,")
        if candidate:
            return (
                _tool("search_train_numbers", {"train_name": candidate})
                + "\nIf multiple trains match, ask again with the train number.",
                None,
            )

    if not train_number:
        return (
            "I can look that up if you include a train number or train name. "
            "For example: “Is the Deccan Queen delayed?”",
            None,
        )

    common = {"train_number": train_number, "start_day": 0}

    station_code = _station_code(text)
    station_name = _station_phrase(text)
    asks_departure = any(word in lowered for word in ("depart", "departure", "leaves", "leave", "starts from"))
    asks_arrival = any(word in lowered for word in ("arrive", "arrival", "reach", "reaches", "reached", "when will", "eta"))
    if station_code and (asks_arrival or asks_departure):
        tool = "get_train_departure_at_station" if asks_departure else "get_train_arrival_at_station"
        return _tool(tool, {**common, "station_code": station_code}), train_number
    if station_name and (asks_arrival or asks_departure):
        matches = _tool("search_station_codes", {"station_name": station_name})
        codes = list(dict.fromkeys(re.findall(r"\(([A-Z0-9]{2,5})\)", matches)))
        if len(codes) == 1:
            tool = "get_train_departure_at_station" if asks_departure else "get_train_arrival_at_station"
            return _tool(tool, {**common, "station_code": codes[0]}), train_number
        return (
            matches + "\nPlease include the station code if you want a specific arrival or departure time.",
            train_number,
        )

    if any(word in lowered for word in ("route", "all stations", "full journey", "stops at", "stopping at")):
        tool, args = "get_train_complete_route", {**common, "include_non_stops": False}
    elif any(word in lowered for word in ("next station", "next stop", "upcoming", "coming up", "what stations", "stations ahead")):
        tool, args = "get_next_stations", {**common, "limit": 5}
    elif any(word in lowered for word in ("last halt", "last station", "passed", "crossed", "previous stop", "where did it stop")):
        tool, args = "get_last_halt_station", common
    elif any(word in lowered for word in ("brief", "summary", "quick update")):
        tool, args = "get_brief_train_summary", common
    else:
        # For varied wording and questions like "has it reached X?", return the
        # broadest live report; exact GPS and timetable fields depend on provider data.
        tool, args = "get_live_train_status", common

    return _tool(tool, args), train_number
