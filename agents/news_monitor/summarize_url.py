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