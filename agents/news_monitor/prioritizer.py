from dataclasses import dataclass

from agents.news_monitor.location import is_local_state
from agents.news_monitor.models import NewsArticle


@dataclass(frozen=True)
class PriorityDecision:
    """A priority result plus the rule that produced it."""

    priority: str | None
    reason: str
    needs_review: bool = False


@dataclass(frozen=True)
class RankedNewsArticle:
    """An article paired with the priority assigned by the rules."""

    article: NewsArticle
    decision: PriorityDecision


def classify_priority(
    *,
    is_local: bool | None,
    mentions_aap: bool | None,
    is_flash: bool | None,
) -> PriorityDecision:
    """Legacy AAP-specific classifier retained for the earlier exercise.

    The current general-news scraper uses classify_news_priority instead.
    Precedence in these legacy rules:
    1. Local + AAP mention -> P1
    2. Other local flash news -> P2
    3. Other-state + AAP mention -> P3
    4. Other-state flash news -> P4
    5. Everything else -> P5
    """
    signals = {
        "is_local": is_local,
        "mentions_aap": mentions_aap,
        "is_flash": is_flash,
    }
    for name, value in signals.items():
        if value is not None and not isinstance(value, bool):
            raise TypeError(f"{name} must be True, False, or None")

    if any(value is None for value in signals.values()):
        missing = ", ".join(
            name for name, value in signals.items() if value is None
        )
        return PriorityDecision(
            priority=None,
            reason=f"Needs review: missing classification for {missing}.",
            needs_review=True,
        )

    if is_local and mentions_aap:
        return PriorityDecision("P1", "Local news mentioning AAP.")

    if is_local and is_flash:
        return PriorityDecision("P2", "Local flash news without an AAP match.")

    if not is_local and mentions_aap:
        return PriorityDecision("P3", "Other-state news mentioning AAP.")

    if not is_local and is_flash:
        return PriorityDecision("P4", "Other-state flash news without an AAP match.")

    return PriorityDecision("P5", "Does not match the current P1-P4 rules.")


URGENT_HEADLINE_TERMS = (
    "breaking",
    "flash",
    "urgent",
    "emergency",
    "alert",
    "accident",
    "dies",
    "died",
    "killed",
    "fire",
    "explosion",
    "flood",
    "earthquake",
    "attack",
    "missing",
    "బ్రేకింగ్",
    "అత్యవసరం",
    "ప్రమాదం",
    "మృతి",
    "మరణం",
    "పేలుడు",
    "వరద",
    "అగ్నిప్రమాదం",
    "దాడి",
)


def is_urgent_headline(title: str) -> bool:
    """First-pass urgency heuristic based on words in the headline only."""
    normalized_title = title.casefold()
    return any(term.casefold() in normalized_title for term in URGENT_HEADLINE_TERMS)


def classify_news_priority(
    *,
    is_local: bool | None,
    is_urgent: bool,
) -> PriorityDecision:
    """Classify a general news item using localness and headline urgency."""
    if is_local is not None and not isinstance(is_local, bool):
        raise TypeError("is_local must be True, False, or None")
    if not isinstance(is_urgent, bool):
        raise TypeError("is_urgent must be True or False")

    if is_local is None:
        return PriorityDecision(
            priority=None,
            reason="Needs review: the article location is not recognized.",
            needs_review=True,
        )
    if is_local and is_urgent:
        return PriorityDecision("P1", "Urgent headline from Andhra Pradesh.")
    if is_local:
        return PriorityDecision("P2", "Other news from Andhra Pradesh.")
    if is_urgent:
        return PriorityDecision("P3", "Urgent headline from outside Andhra Pradesh.")
    return PriorityDecision("P4", "Other news from outside Andhra Pradesh.")


def rank_news_articles(articles: list[NewsArticle]) -> list[RankedNewsArticle]:
    """Return articles ordered by P1-P4; uncertain locations appear last."""
    priority_order = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
    ranked = []

    for original_order, article in enumerate(articles):
        decision = classify_news_priority(
            is_local=is_local_state(article.location),
            is_urgent=is_urgent_headline(article.title),
        )
        ranked.append(
            (original_order, RankedNewsArticle(article=article, decision=decision))
        )

    ranked.sort(
        key=lambda item: (
            priority_order.get(item[1].decision.priority, 99),
            item[0],
        )
    )
    return [item[1] for item in ranked]
