import re
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup
from agents.news_monitor.models import NewsArticle
from agents.news_monitor.llm_ranker import (
    build_global_shortlist,
    select_global_top_three,
)
from agents.news_monitor.location import is_local_state
from agents.news_monitor.summarize_url import summarize_article
from agents.news_monitor.whatsapp_sender import send_whatsapp_message
from agents.news_monitor.article_reader import scrape_article_text
from agents.news_monitor.memory import setup_table, already_sent, mark_sent

ANDHRA_JYOTHY_URL = "https://www.andhrajyothy.com/latest-news"
HANS_INDIA_URL = "https://www.thehansindia.com/andhra-pradesh"
THE_HINDU_URL = "https://www.thehindu.com/"
PRAJASAKTI_URL = "https://prajasakti.com/"
VISALAANDHRA_URL = "https://visalaandhra.com/"
VAARTHA_URL = "https://vaartha.com/"
SURYAA_URL = "https://www.suryaa.com/"
SAKSHI_URL = "https://www.sakshi.com/"
TIMES_OF_INDIA_URL = "https://timesofindia.indiatimes.com/"
INDIAN_EXPRESS_URL = "https://indianexpress.com/"
HINDUSTAN_TIMES_URL = "https://www.hindustantimes.com/"

def print_andhra_jyothy_news(soup: BeautifulSoup, page_url: str) -> list[NewsArticle]:
    sections = soup.select("div.category_content")
    print(f"\nNews sections found: {len(sections)}")
    articles = []
    article_number = 0
    for section in sections:
        heading = section.select_one(".commonHD h1, .commonHD h2")
        section_name = (
            heading.get_text(" ", strip=True)
            if heading
            else "Unknown section"
        )
        print(f"\n{section_name}")

        seen_urls = set()
        for headline_link in section.select("h3 a[href]"):
            title = headline_link.get_text(" ", strip=True)
            article_url = urljoin(page_url, headline_link["href"])

            if not title or article_url in seen_urls:
                continue

            seen_urls.add(article_url)
            article_number += 1
            print(f"{article_number}. {title}")
            print(f"   Section: {section_name}")
            print(f"   URL: {article_url}")

            articles.append(
                NewsArticle(
                    title=title,
                    url=article_url,
                    source="andhrajyothy.com",
                    seen_at=None,
                    language="te",
                    source_country="India",
                    location="Andhra Pradesh",
                )
            )

    if article_number == 0:
        print("No headlines found in the expected Andhra Jyothy sections.")

    return articles

def print_hans_india_news(soup: BeautifulSoup, page_url: str) -> list[NewsArticle]:
    cards = soup.select("article.post-list-small-entry")
    print(f"\nNews cards found: {len(cards)}")

    articles = []
    for number, card in enumerate(cards, start=1):
        headline_link = card.select_one("h3 a[href]")
        if not headline_link:
            continue

        location_tag = card.select_one("a.entry-meta-author")
        date_tag = card.select_one("span.date")

        title = headline_link.get_text(" ", strip=True)
        article_url = urljoin(page_url, headline_link["href"])
        location = (
            location_tag.get_text(" ", strip=True)
            if location_tag
            else "Not found"
        )
        published = (
            date_tag.get_text(" ", strip=True)
            if date_tag
            else "Not found"
        )

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="thehansindia.com",
                seen_at=None,
                language="en",
                source_country="India",
                location=location,
            )
        )

    if not cards:
        print("No headlines found in the expected Hans India cards.")

    return articles


def hindu_location_from_url(article_url: str) -> str | None:
    parts = [
        part.replace("-", " ").casefold()
        for part in urlparse(article_url).path.strip("/").split("/")
    ]

    for section in ("national", "cities"):
        if section in parts:
            index = parts.index(section) + 1
            if index < len(parts):
                candidate = parts[index]
                if is_local_state(candidate) is not None:
                    return candidate.title()

    return None


def print_the_hindu_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select("a[href]"):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        headline = link.get_text(" ", strip=True)

        if hostname not in {"thehindu.com", "www.thehindu.com"}:
            continue
        if "/brandhub/" in parsed_url.path:
            continue
        if not re.search(r"/article\d+\.ece$", parsed_url.path):
            continue
        if not headline or headline.casefold() in {"live", "read more"}:
            continue

        previous_headline = headlines_by_url.get(article_url, "")
        if len(headline) > len(previous_headline):
            headlines_by_url[article_url] = headline

    articles = []
    for article_url, title in headlines_by_url.items():
        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="thehindu.com",
                seen_at=None,
                language="en",
                source_country="India",
                location=hindu_location_from_url(article_url),
            )
        )

    print(f"\nThe Hindu articles found: {len(articles)}")
    return articles


def print_prajasakti_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select('a[aria-label^="View news:"][href]'):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if not (hostname == "prajasakti.com" or hostname.endswith(".prajasakti.com")):
            continue

        aria_label = link.get("aria-label", "")
        title = aria_label.removeprefix("View news:").strip()
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = []
    for article_url, title in headlines_by_url.items():
        path_parts = urlparse(article_url).path.strip("/").split("/")
        is_ap_news = "ap-news" in path_parts or "andhrapradesh-83" in path_parts

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="prajasakti.com",
                seen_at=None,
                language="te",
                source_country="India",
                location="Andhra Pradesh" if is_ap_news else None,
            )
        )

    print(f"\nPrajasakti articles found: {len(articles)}")
    return articles


def print_visalaandhra_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select("h3.entry-title a[href]"):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"visalaandhra.com", "www.visalaandhra.com"}:
            continue

        title = link.get_text(" ", strip=True) or link.get("title", "").strip()
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = [
        NewsArticle(
            title=title,
            url=article_url,
            source="visalaandhra.com",
            seen_at=None,
            language="te",
            source_country="India",
            location=None,
        )
        for article_url, title in headlines_by_url.items()
    ]

    print(f"\nVisalaandhra articles found: {len(articles)}")
    return articles


def vaartha_location_from_url(article_url: str) -> str | None:
    """Infer an Indian state only when it appears as a known URL segment."""
    for part in urlparse(article_url).path.strip("/").split("/"):
        candidate = part.replace("-", " ")
        if is_local_state(candidate) is not None:
            return "Andhra Pradesh" if candidate == "andhra pradesh" else candidate.title()
    return None


def print_vaartha_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for card in soup.select('article[itemtype="https://schema.org/Article"]'):
        link = card.select_one('a[itemprop="url"][href]')
        headline = card.select_one('[itemprop="headline"]')
        if not link or not headline:
            continue

        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"vaartha.com", "www.vaartha.com"}:
            continue

        title = headline.get_text(" ", strip=True)
        if not title:
            continue

        headlines_by_url[article_url] = title

    articles = [
        NewsArticle(
            title=title,
            url=article_url,
            source="vaartha.com",
            seen_at=None,
            language="te",
            source_country="India",
            location=vaartha_location_from_url(article_url),
        )
        for article_url, title in headlines_by_url.items()
    ]

    print(f"\nVaartha articles found: {len(articles)}")
    return articles


def suryaa_location_from_url(article_url: str) -> str | None:
    """Return a state if the Suryaa article URL explicitly includes one."""
    for part in urlparse(article_url).path.strip("/").split("/"):
        candidate = part.replace("-", " ")
        if is_local_state(candidate) is not None:
            return "Andhra Pradesh" if candidate == "andhra pradesh" else candidate.title()
    return None


def print_suryaa_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for card in soup.select("article.list-article"):
        link = card.select_one('a[href*="/telugu-news/"]')
        if not link:
            continue

        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"suryaa.com", "www.suryaa.com"}:
            continue

        title = link.get_text(" ", strip=True)
        if not title:
            continue

        headlines_by_url[article_url] = title

    articles = [
        NewsArticle(
            title=title,
            url=article_url,
            source="suryaa.com",
            seen_at=None,
            language="te",
            source_country="India",
            location=suryaa_location_from_url(article_url),
        )
        for article_url, title in headlines_by_url.items()
    ]

    print(f"\nSuryaa articles found: {len(articles)}")
    return articles


def print_sakshi_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select('a[href*="/telugu-news/"]'):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if not (hostname == "sakshi.com" or hostname.endswith(".sakshi.com")):
            continue

        # Sakshi story URLs end with a numeric article ID; this excludes
        # section links such as /telugu-news/andhra-pradesh.
        if not re.search(r"/telugu-news/.+-\d+/?$", parsed_url.path):
            continue

        title = link.get_text(" ", strip=True)
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = []
    for article_url, title in headlines_by_url.items():
        path_parts = urlparse(article_url).path.strip("/").split("/")
        location = None
        if len(path_parts) > 1 and path_parts[0] == "telugu-news":
            candidate = path_parts[1].replace("-", " ")
            if is_local_state(candidate) is not None:
                location = "Andhra Pradesh" if candidate == "andhra pradesh" else candidate.title()

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="sakshi.com",
                seen_at=None,
                language="te",
                source_country="India",
                location=location,
            )
        )

    print(f"\nSakshi articles found: {len(articles)}")
    return articles


def print_times_of_india_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select('a[href*="/articleshow/"]'):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname != "timesofindia.indiatimes.com":
            continue
        if not re.search(r"/articleshow/\d+\.cms$", parsed_url.path):
            continue

        title = link.get_text(" ", strip=True)
        if not title:
            title = link.get("aria-label", "").strip()
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = []
    for article_url, title in headlines_by_url.items():
        path_parts = urlparse(article_url).path.strip("/").split("/")
        location = None
        if "city" in path_parts:
            city_index = path_parts.index("city") + 1
            if city_index < len(path_parts):
                candidate = path_parts[city_index].replace("-", " ")
                if is_local_state(candidate) is not None:
                    location = candidate.title()

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="timesofindia.indiatimes.com",
                seen_at=None,
                language="en",
                source_country="India",
                location=location,
            )
        )

    print(f"\nTimes of India articles found: {len(articles)}")
    return articles


def print_indian_express_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select('a[href*="/article/"]'):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"indianexpress.com", "www.indianexpress.com"}:
            continue

        title = link.get_text(" ", strip=True)
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = []
    for article_url, title in headlines_by_url.items():
        path_parts = urlparse(article_url).path.strip("/").split("/")
        location = None
        for section in ("cities", "city"):
            if section in path_parts:
                city_index = path_parts.index(section) + 1
                if city_index < len(path_parts):
                    candidate = path_parts[city_index].replace("-", " ")
                    if is_local_state(candidate) is not None:
                        location = candidate.title()
                break

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="indianexpress.com",
                seen_at=None,
                language="en",
                source_country="India",
                location=location,
            )
        )

    print(f"\nIndian Express articles found: {len(articles)}")
    return articles


def print_hindustan_times_news(
    soup: BeautifulSoup, page_url: str
) -> list[NewsArticle]:
    headlines_by_url = {}

    for link in soup.select(
        "h1.headline a[href], h2.headline a[href], "
        "h3.headline a[href], h4.headline a[href]"
    ):
        article_url = urljoin(page_url, link["href"])
        parsed_url = urlparse(article_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"hindustantimes.com", "www.hindustantimes.com"}:
            continue
        if not re.search(r"-\d+\.html$", parsed_url.path):
            continue

        title = link.get_text(" ", strip=True)
        if not title:
            continue

        previous_title = headlines_by_url.get(article_url, "")
        if len(title) > len(previous_title):
            headlines_by_url[article_url] = title

    articles = []
    for article_url, title in headlines_by_url.items():
        path_parts = urlparse(article_url).path.strip("/").split("/")
        location = None
        if "cities" in path_parts:
            city_index = path_parts.index("cities") + 1
            if city_index < len(path_parts):
                candidate = path_parts[city_index].replace("-", " ")
                candidate = re.sub(r"\s+news$", "", candidate)
                if is_local_state(candidate) is not None:
                    location = candidate.title()

        articles.append(
            NewsArticle(
                title=title,
                url=article_url,
                source="hindustantimes.com",
                seen_at=None,
                language="en",
                source_country="India",
                location=location,
            )
        )

    print(f"\nHindustan Times articles found: {len(articles)}")
    return articles


def scrape_news_page(url: str) -> list[NewsArticle]:
    request = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )

    with urlopen(request, timeout=20) as response:
        html = response.read()
        page_url = response.geturl()
        print(f"HTTP status: {response.status}")
        print(f"Page fetched: {page_url}")
        print(f"HTML size: {len(html)} bytes")

    soup = BeautifulSoup(html, "html.parser")
    hostname = (urlparse(page_url).hostname or "").lower()

    if hostname == "andhrajyothy.com" or hostname.endswith(".andhrajyothy.com"):
        return print_andhra_jyothy_news(soup, page_url)
    elif hostname == "thehansindia.com" or hostname.endswith(".thehansindia.com"):
        return print_hans_india_news(soup, page_url)
    elif hostname == "thehindu.com" or hostname.endswith(".thehindu.com"):
        return print_the_hindu_news(soup, page_url)
    elif hostname == "prajasakti.com" or hostname.endswith(".prajasakti.com"):
        return print_prajasakti_news(soup, page_url)
    elif hostname == "visalaandhra.com" or hostname.endswith(".visalaandhra.com"):
        return print_visalaandhra_news(soup, page_url)
    elif hostname == "vaartha.com" or hostname.endswith(".vaartha.com"):
        return print_vaartha_news(soup, page_url)
    elif hostname == "suryaa.com" or hostname.endswith(".suryaa.com"):
        return print_suryaa_news(soup, page_url)
    elif hostname == "sakshi.com" or hostname.endswith(".sakshi.com"):
        return print_sakshi_news(soup, page_url)
    elif hostname == "timesofindia.indiatimes.com":
        return print_times_of_india_news(soup, page_url)
    elif hostname == "indianexpress.com" or hostname.endswith(".indianexpress.com"):
        return print_indian_express_news(soup, page_url)
    elif hostname == "hindustantimes.com" or hostname.endswith(".hindustantimes.com"):
        return print_hindustan_times_news(soup, page_url)
    else:
        print(f"Unsupported news site: {hostname}")
        print("Supported sites: Andhra Jyothy, The Hans India, The Hindu, Prajasakti, Visalaandhra, Vaartha, Suryaa, Sakshi, Times of India, Indian Express, and Hindustan Times.")
        return []


def collect_top_three_articles() -> tuple[list[NewsArticle], list[dict]]:
    collected_articles = []
    for page_url in (
        ANDHRA_JYOTHY_URL,
        HANS_INDIA_URL,
        THE_HINDU_URL,
        PRAJASAKTI_URL,
        VISALAANDHRA_URL,
        VAARTHA_URL,
        SURYAA_URL,
        SAKSHI_URL,
        TIMES_OF_INDIA_URL,
        INDIAN_EXPRESS_URL,
        HINDUSTAN_TIMES_URL,
    ):
        try:
            source_articles = scrape_news_page(page_url)
            collected_articles.extend(source_articles)
            print(f"Using all {len(source_articles)} articles from this source.")
        except Exception as error:
            print(
                f"Could not scrape {page_url}: "
                f"{type(error).__name__}: {error}"
            )
            print("Continuing with the remaining news sources.")

    # A story may appear in more than one section or publisher listing.
    unique_articles = {
        article.url: article for article in collected_articles
    }
    collected_articles = list(unique_articles.values())

    # print(f"\nTotal unique articles collected: {len(collected_articles)}")

    finalists = build_global_shortlist(
        collected_articles,
        batch_size=20,
        finalists_per_batch=3,
    )
    top_three = select_global_top_three(finalists)
    return collected_articles, top_three


def run_news_pipeline(summary_backend: str = "groq") -> None:
    if summary_backend not in {"groq", "gemini"}:
        raise ValueError("summary_backend must be 'groq' or 'gemini'")

    setup_table()

    collected_articles, top_three = collect_top_three_articles()

    print("\nTop 3 priority news:")
    if not top_three:
        print("No news candidates were found.")
    else:
        from agents.news_monitor.whatsapp_sender import WHATSAPP_TO_NUMBERS
        for number, ranking in enumerate(top_three, start=1):
            try:
                article = collected_articles[ranking["id"] - 1]
                print(
                    f"\n{number}. {ranking['priority']} "
                    f"(score {ranking['score']}, "
                    f"confidence {ranking['confidence']}): {article.title}"
                )
                print(f"   Reason: {ranking['reason']}")

                if already_sent(article.url):
                    print(f"   Skipping — already sent before: {article.url}")
                    continue

                page_text = scrape_article_text(article.url)

                if summary_backend == "gemini":
                    from agents.news_monitor.gemini_text_summarizer import (
                        summarize_article_text,
                    )
                    summary = summarize_article_text(article.title, page_text)
                else:
                    summary = summarize_article(article.title, page_text)

                print(f"\n{summary_backend.title()} summary:")
                print(summary)

                whatsapp_summary = summary.replace("**", "*")
                message = (
                    f"{whatsapp_summary}\n\n"
                    f"Source: {article.url}"
                )

                print("\nWhatsApp message:")
                print(message)

                result = send_whatsapp_message(message)
                print(f"WhatsApp response for article {number}:", result)

                mark_sent(article.url, article.title, WHATSAPP_TO_NUMBERS)
                print(f"   Recorded in memory: {article.url}")
            except Exception as error:
                print(
                    f"Could not process selected article "
                    f"{number} (ID {ranking.get('id')}): "
                    f"{type(error).__name__}: {error}"
                )
                print("Continuing with the remaining selected articles.")


if __name__ == "__main__":
    run_news_pipeline()
