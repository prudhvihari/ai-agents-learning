# from dotenv import load_dotenv
# from google import genai
# from google.genai import types

# load_dotenv()
# client = genai.Client()

# # url = input("Paste article URL: ").strip()

# def summarize_article(url: str):
#     prompt = f"""Read the news article at this {url} and summarize the content presentable as whats app message. Keep names, dates, and numbers accurate.
#     If you cannot retrieve the article, say so clearly instead of guessing. also dont sound it as third person just summarize the article as you worte it"""

#     response = client.models.generate_content(
#         model="gemini-3.5-flash-lite",
#         contents=prompt,
#         config=types.GenerateContentConfig(
#             tools=[{"url_context": {}}]
#         ),
#     )

#     print("Summary:")
#     print(response.text)

#     print("URL retrieval details:")
#     print(response.candidates[0].url_context_metadata)

#     return response.text

from dotenv import load_dotenv
from groq import Groq


load_dotenv()
client = Groq()


def summarize_article(title: str, page_text: str) -> str:
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Summarize the article for a WhatsApp news message. "
                    "Use only the supplied page text. Focus on the story "
                    "matching the headline, ignore navigation and unrelated "
                    "page content, and do not invent facts."
                ),
            },
            {
                "role": "user",
                "content": f"Headline: {title}\n\nPage text:\n{page_text}",
            },
        ],
    )

    return response.choices[0].message.content.strip()