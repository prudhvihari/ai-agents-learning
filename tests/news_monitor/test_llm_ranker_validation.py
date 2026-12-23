import unittest

from agents.news_monitor.llm_ranker import _validate_rankings


def make_ranking(
    severity,
    affected,
    proximity,
    urgency,
    interest_bonus=0,
    fatal_incident=False,
):
    return {
        "id": 1,
        "severity_score": severity,
        "affected_score": affected,
        "proximity_score": proximity,
        "urgency_score": urgency,
        "interest_bonus": interest_bonus,
        "confidence": 90,
        "fatal_incident": fatal_incident,
        "reason": "Test case",
    }


class RankingValidationTests(unittest.TestCase):
    def validate(self, ranking):
        _validate_rankings([ranking], {1}, 1)
        return ranking

    def test_score_four_is_p3(self):
        result = self.validate(make_ranking(2, 1, 0, 1))
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["priority"], "P3")

    def test_score_five_is_p2(self):
        result = self.validate(make_ranking(2, 2, 0, 1))
        self.assertEqual(result["score"], 5)
        self.assertEqual(result["priority"], "P2")

    def test_score_eight_is_p1(self):
        result = self.validate(make_ranking(3, 3, 1, 1))
        self.assertEqual(result["score"], 8)
        self.assertEqual(result["priority"], "P1")

    def test_fatality_raises_score_four_to_p2(self):
        result = self.validate(
            make_ranking(3, 0, 0, 1, fatal_incident=True)
        )
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["priority"], "P2")


if __name__ == "__main__":
    unittest.main()