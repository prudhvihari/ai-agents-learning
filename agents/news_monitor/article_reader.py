from urllib.request import Request, urlopen
from bs4 import BeautifulSoup


# def inspect_article_page(url: str) -> None:
#     request = Request(url, headers={"User-Agent": "Mozilla/5.0"})

#     with urlopen(request, timeout=20) as response:
#         html = response.read()

#     soup = BeautifulSoup(html, "html.parser")

#     print("Title:", soup.select_one("h1").get_text(" ", strip=True)
#           if soup.select_one("h1") else "No h1 found")

#     candidates = soup.select(
#         "main, article, "
#         "[class*='article'], [class*='content'], [class*='story']"
#     )

#     for node in candidates:
#         text = node.get_text(" ", strip=True)
#         if len(text) > 200:
#             print(
#                 "\nTag:", node.name,
#                 "| Classes:", node.get("class"),
#                 "| ID:", node.get("id"),
#                 "| Text length:", len(text),
#             )
#             print(text[:500])

def scrape_article_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})

    with urlopen(request, timeout=20) as response:
        html = response.read()

    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.select_one("h1")
    title = title_tag.get_text(" ", strip=True) if title_tag else "No h1 found"

    candidates = soup.select(
        "main, article, "
        "[class*='article'], [class*='content'], [class*='story']"
    )

    parts = [f"Title: {title}"]

    for node in candidates:
        text = node.get_text(" ", strip=True)
        parts.append(
            f"Tag: {node.name} | "
            f"Classes: {node.get('class')} | "
            f"ID: {node.get('id')} | "
            f"Text length: {len(text)}\n{text}"
        )

    return "\n\n".join(parts)

if __name__ == "__main__":
    article_url = input("Paste one selected article URL: ").strip()

    if not article_url:
        print("Please enter an article URL.")
    else:
        print(scrape_article_text(article_url))