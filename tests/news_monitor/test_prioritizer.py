import unittest

from agents.news_monitor.prioritizer import classify_priority


class PriorityTests(unittest.TestCase):
    def test_local_aap_is_priority_one(self):
        result = classify_priority(is_local=True, mentions_aap=True, is_flash=False)
        self.assertEqual(result.priority, "P1")
        self.assertFalse(result.needs_review)

    def test_local_aap_flash_keeps_priority_one(self):
        result = classify_priority(is_local=True, mentions_aap=True, is_flash=True)
        self.assertEqual(result.priority, "P1")

    def test_local_flash_without_aap_is_priority_two(self):
        result = classify_priority(is_local=True, mentions_aap=False, is_flash=True)
        self.assertEqual(result.priority, "P2")

    def test_other_state_aap_is_priority_three_even_if_flash(self):
        result = classify_priority(is_local=False, mentions_aap=True, is_flash=True)
        self.assertEqual(result.priority, "P3")

    def test_other_state_flash_without_aap_is_priority_four(self):
        result = classify_priority(is_local=False, mentions_aap=False, is_flash=True)
        self.assertEqual(result.priority, "P4")

    def test_other_news_is_priority_five(self):
        result = classify_priority(is_local=False, mentions_aap=False, is_flash=False)
        self.assertEqual(result.priority, "P5")

    def test_missing_signal_is_held_for_review(self):
        result = classify_priority(is_local=True, mentions_aap=None, is_flash=True)
        self.assertIsNone(result.priority)
        self.assertTrue(result.needs_review)
        self.assertIn("mentions_aap", result.reason)

    def test_invalid_signal_type_is_rejected(self):
        with self.assertRaises(TypeError):
            classify_priority(is_local="yes", mentions_aap=False, is_flash=False)


if __name__ == "__main__":
    unittest.main()
