import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()


def read_news_page(url: str) -> None:
    if not os.getenv("GEMINI_API_KEY"):
        print("GEMINI_API_KEY is not available.")
        print("Add it to your local .env file. Do not share it here.")
        return

    client = genai.Client()

    prompt = f"""
Read this news listing page: {url}

and read the total page and get the each news and coresponding url which is linked to the news with anchor link to that news article 
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"url_context": {}}]
        ),
    )

    print("\nGemini response:")
    print(response.text)

    print("\nURL retrieval details:")
    print(response.candidates[0].url_context_metadata)


if __name__ == "__main__":
    page_url = input("Paste the same news listing page URL: ").strip()

    if not page_url:
        print("Please enter a URL.")
    else:
        read_news_page(page_url)