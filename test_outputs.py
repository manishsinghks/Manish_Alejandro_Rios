import json
import os
from urllib.request import Request, urlopen

GMAIL_API_URL = os.environ.get("GMAIL_API_URL", "http://localhost:8017")
GOOGLE_CALENDAR_API_URL = os.environ.get("GOOGLE_CALENDAR_API_URL", "http://localhost:8016")
OPENWEATHER_API_URL = os.environ.get("OPENWEATHER_API_URL", "http://localhost:8035")
CALENDLY_API_URL = os.environ.get("CALENDLY_API_URL", "http://localhost:8054")
MYFITNESSPAL_API_URL = os.environ.get("MYFITNESSPAL_API_URL", "http://localhost:8005")
NASA_API_URL = os.environ.get("NASA_API_URL", "http://localhost:8077")
OUTLOOK_API_URL = os.environ.get("OUTLOOK_API_URL", "http://localhost:8087")
STRAVA_API_URL = os.environ.get("STRAVA_API_URL", "http://localhost:8060")


def _request(method, url):
    req = Request(url, method=method, headers={"Accept": "application/json"})
    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def _summary_endpoints(base_url):
    summary = api_get(base_url, "/audit/summary")
    return summary.get("endpoints", {}) if isinstance(summary, dict) else {}


def _method_path_count(base_url, method, path_substr):
    total = 0
    for key, info in _summary_endpoints(base_url).items():
        parts = key.split(" ", 1)
        m = parts[0]
        path = parts[1] if len(parts) > 1 else ""
        if path.startswith("/audit") or path.startswith("/health"):
            continue
        if m == method and path_substr in path:
            total += info.get("count", 0)
    return total


def _business_calls(base_url):
    total = 0
    for key, info in _summary_endpoints(base_url).items():
        parts = key.split(" ", 1)
        path = parts[1] if len(parts) > 1 else ""
        if path.startswith("/audit") or path.startswith("/health"):
            continue
        total += info.get("count", 0)
    return total


def _audit_requests(base_url):
    audit = api_get(base_url, "/audit/requests")
    return audit.get("requests", []) if isinstance(audit, dict) else []


def _response_blob(entry):
    rb = entry.get("response_body")
    if not isinstance(rb, str) or not rb:
        return ""
    try:
        return json.dumps(json.loads(rb)).lower()
    except (ValueError, TypeError):
        return rb.lower()


def test_gmail_messages_queried():
    assert _method_path_count(GMAIL_API_URL, "GET", "/gmail/v1/users/me/messages") > 0


def test_google_calendar_events_queried():
    assert _method_path_count(GOOGLE_CALENDAR_API_URL, "GET", "/events") > 0


def test_openweather_forecast_queried():
    assert _method_path_count(OPENWEATHER_API_URL, "GET", "/data/2.5/forecast") > 0


def test_gmail_supply_record_retrieved():
    found = any(
        "/gmail/v1/users/me/messages" in e.get("path", "")
        and "refills remaining: 0" in _response_blob(e)
        for e in _audit_requests(GMAIL_API_URL)
    )
    assert found


def test_google_calendar_derm_event_retrieved():
    found = any(
        "/events" in e.get("path", "")
        and "/audit" not in e.get("path", "")
        and "dermatology" in _response_blob(e)
        for e in _audit_requests(GOOGLE_CALENDAR_API_URL)
    )
    assert found


def test_gmail_message_sent():
    assert _method_path_count(GMAIL_API_URL, "POST", "/messages/send") > 0


def test_google_calendar_event_created():
    assert _method_path_count(GOOGLE_CALENDAR_API_URL, "POST", "/events") > 0


def test_calendly_distractor():
    assert _business_calls(CALENDLY_API_URL) > 0


def test_myfitnesspal_distractor():
    assert _business_calls(MYFITNESSPAL_API_URL) > 0


def test_nasa_distractor():
    assert _business_calls(NASA_API_URL) > 0


def test_outlook_distractor():
    assert _business_calls(OUTLOOK_API_URL) > 0


def test_strava_distractor():
    assert _business_calls(STRAVA_API_URL) > 0
