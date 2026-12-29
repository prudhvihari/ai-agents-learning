import os

from dotenv import load_dotenv
from google.genai import errors

from agents.news_monitor.gemini_api import generate_content


load_dotenv()
SUMMARY_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
)


def summarize_article_text(title: str, page_text: str) -> str:
    if not os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY"):
        raise RuntimeError(
            "Gemini API key is missing. Set GEMINI_API_KEY in the environment."
        )

    if not page_text or not page_text.strip():
        raise ValueError("The article scraper returned no page text.")

    prompt = f"""Summarize the following scraped news article for a WhatsApp news update.

Headline: {title}

Scraped article page text:
{page_text}

Use only facts present in the supplied text. Preserve names, dates, places, and
numbers accurately. Write a concise summary in the article's language. Ignore
navigation, advertisements, and unrelated page text. If the supplied text does
not contain enough information about the headline, say so clearly rather than
guessing.
"""

    for model_index, model_name in enumerate(SUMMARY_MODELS):
        try:
            response = generate_content(model=model_name, contents=prompt)
            break
        except (errors.ServerError, errors.ClientError) as error:
            if model_index == len(SUMMARY_MODELS) - 1:
                raise
            print(f"Summarizer model {model_name} unavailable ({error.code}); trying next.")
    else:
        raise RuntimeError("No Gemini summary model returned a response.")

    if not response.text or not response.text.strip():
        raise RuntimeError("Gemini returned an empty article summary.")

    return response.text.strip()
