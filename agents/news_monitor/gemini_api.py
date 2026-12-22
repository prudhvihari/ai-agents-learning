import time

from dotenv import load_dotenv
from google import genai


load_dotenv()
client = genai.Client()
MIN_SECONDS_BETWEEN_REQUESTS_PER_MODEL = 4.5
_last_request_started: dict[str, float] = {}


def generate_content(model: str, **kwargs):
    """Pace Gemini requests per model to stay below a 15 RPM free-tier limit."""
    now = time.monotonic()
    last_started = _last_request_started.get(model)
    if last_started is not None:
        wait_seconds = MIN_SECONDS_BETWEEN_REQUESTS_PER_MODEL - (now - last_started)
        if wait_seconds > 0:
            print(
                f"Waiting {wait_seconds:.1f}s before the next {model} request "
                "to respect the request-per-minute limit."
            )
            time.sleep(wait_seconds)

    _last_request_started[model] = time.monotonic()
    return client.models.generate_content(model=model, **kwargs)
