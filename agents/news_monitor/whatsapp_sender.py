import os,json
from urllib.request import Request, urlopen
from dotenv import load_dotenv

load_dotenv()
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID= os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_TO_NUMBER= os.getenv("WHATSAPP_TO_NUMBER")

def send_whatsapp_message(message):
    payload = {
        "messaging_product": "whatsapp",
        "to": WHATSAPP_TO_NUMBER,
        "type": "text",
        "text": {"body": message},
    }

    url = f"https://graph.facebook.com/v25.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    request = Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers=headers,
    method="POST",
    )

    with urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result

if __name__ == "__main__":
    result = send_whatsapp_message("Test message from AI News Monitor.")
    print(result)