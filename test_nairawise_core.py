import unittest

from nairawise_core import parse_detector_output


class ParseDetectorOutputTests(unittest.TestCase):
    def test_exact_prompt_format(self):
        parsed = parse_detector_output(
            "VERDICT: scam\n"
            "TYPE: financial\n"
            "CONFIDENCE: high\n"
            "WHY: It promises guaranteed returns.\n"
            "WHAT TO DO: Do not send money."
        )

        self.assertEqual(parsed["verdict"], "scam")
        self.assertEqual(parsed["scam_type"], "financial")
        self.assertEqual(parsed["confidence"], "high")
        self.assertEqual(parsed["why"], "It promises guaranteed returns.")
        self.assertEqual(parsed["what_to_do"], "Do not send money.")

    def test_common_model_format_drift(self):
        parsed = parse_detector_output(
            "**VERDICT**: yes\n"
            "**TYPE**: social-engineering\n"
            "**CONFIDENCE**: medium\n"
            "**WHY**: It asks for an OTP.\n"
            "**WHAT TO DO**: Do not share the code."
        )

        self.assertEqual(parsed["verdict"], "scam")
        self.assertEqual(parsed["scam_type"], "social_engineering")
        self.assertEqual(parsed["confidence"], "medium")

    def test_misplaced_type_in_verdict_field(self):
        parsed = parse_detector_output(
            "VERDICT: safety\n"
            "TYPE: none\n"
            "CONFIDENCE: high\n"
            "WHY: It asks the person to enter a staff bus.\n"
            "WHAT TO DO: Do not go."
        )

        self.assertEqual(parsed["verdict"], "scam")
        self.assertEqual(parsed["scam_type"], "safety")

    def test_legit_forces_type_to_none(self):
        parsed = parse_detector_output(
            "VERDICT: legitimate\n"
            "TYPE: financial\n"
            "CONFIDENCE: high\n"
            "WHY: It is a normal bank alert.\n"
            "WHAT TO DO: No action needed."
        )

        self.assertEqual(parsed["verdict"], "legit")
        self.assertIsNone(parsed["scam_type"])


if __name__ == "__main__":
    unittest.main()
