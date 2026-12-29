import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors


load_dotenv()
client = genai.Client()
MIN_SECONDS_BETWEEN_REQUESTS_PER_MODEL = 4.5
_503_RETRY_WAITS = (10, 20, 40)  # seconds to wait before each retry on 503
_last_request_started: dict[str, float] = {}


def generate_content(model: str, **kwargs):
    """Pace Gemini requests and retry on 503 before raising."""
    for attempt, retry_wait in enumerate((*_503_RETRY_WAITS, None)):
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
        try:
            return client.models.generate_content(model=model, **kwargs)
        except errors.ServerError as error:
            if error.code != 503 or retry_wait is None:
                raise
            print(f"{model} returned 503; retrying in {retry_wait}s (attempt {attempt + 1}/{len(_503_RETRY_WAITS)}).")
            time.sleep(retry_wait)
