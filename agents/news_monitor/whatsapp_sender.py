import os
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from dotenv import load_dotenv

load_dotenv()

WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_TO_NUMBERS = [
    number.strip()
    for number in (os.getenv("WHATSAPP_TO_NUMBERS") or "").split(",")
    if number.strip()
]


def _send_to_number(message: str, to_number: str) -> dict:
    if not WHATSAPP_ACCESS_TOKEN:
        raise RuntimeError("WhatsApp access token is missing.")

    if not WHATSAPP_PHONE_NUMBER_ID:
        raise RuntimeError("WhatsApp Phone Number ID is missing.")

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message},
    }

    url = (
        f"https://graph.facebook.com/v25.0/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN.strip()}",
        "Content-Type": "application/json",
    }

    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        error_body = error.read().decode("utf-8")

        print("\nWhatsApp API Error!")
        print("HTTP Status:", error.code)
        print("Meta Response:", error_body)

        raise

    except URLError as error:
        print("Network Error:", error.reason)
        raise

def send_whatsapp_message(message: str) -> dict[str, dict]:
    """Send message to all numbers in WHATSAPP_TO_NUMBERS. Returns {number: result}."""
    if not WHATSAPP_TO_NUMBERS:
        raise RuntimeError("No recipient numbers found. Set WHATSAPP_TO_NUMBERS in .env.")

    results = {}
    for number in WHATSAPP_TO_NUMBERS:
        try:
            results[number] = _send_to_number(message, number)
            print(f"Sent to {number}: OK")
        except Exception as error:
            print(f"Failed to send to {number}: {type(error).__name__}: {error}")
            results[number] = {"error": str(error)}
    return results


if __name__ == "__main__":
    results = send_whatsapp_message("Test message from AI News Monitor.")
    print(results)