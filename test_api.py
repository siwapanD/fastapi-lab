import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import EXAMPLE, app


class FlightApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = cls.enterClassContext(TestClient(app))
        cls.enterClassContext(patch.dict("os.environ", {"USE_LLM": "0"}))

    def test_post_predict_returns_price_currency_and_context(self):
        response = self.client.post("/predict", json=EXAMPLE)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertGreater(result["estimated_price"], 0)
        self.assertEqual(result["currency"], "INR")
        self.assertEqual(result["inputs"], EXAMPLE)
        self.assertIn("2019", result["note"])

    def test_get_does_not_call_predict(self):
        self.assertEqual(self.client.get("/predict").status_code, 405)

    def test_invalid_predict_payloads(self):
        for body in (
            {"source": "Delhi"},
            {**EXAMPLE, "stops": "0"},
            {**EXAMPLE, "stops": -1},
            {**EXAMPLE, "destination": "Hyderabad"},
            {**EXAMPLE, "duration_minutes": 74},
            {**EXAMPLE, "price": 0},
        ):
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/predict", json=body).status_code, 422)

    def test_chat_collects_answers_then_uses_same_model(self):
        response = self.client.post("/chat", json={})
        self.assertEqual(response.status_code, 200)
        result = response.json()
        for field, answer in EXAMPLE.items():
            self.assertEqual(result["status"], "need_input")
            self.assertEqual(result["missing_fields"][0], field)
            response = self.client.post("/chat", json={"answers": result["answers"], "message": str(answer)})
            self.assertEqual(response.status_code, 200, response.text)
            result = response.json()
        self.assertEqual(result["status"], "predicted")
        self.assertEqual(result["prediction"], self.client.post("/predict", json=EXAMPLE).json())
        self.assertIn("190 นาที", result["reply"])
        self.assertTrue(result["next_step"])

    def test_chat_accepts_multiple_structured_answers_at_once(self):
        response = self.client.post("/chat", json={"answers": {"source": "Delhi", "destination": "Cochin", "stops": 0}})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["missing_fields"], ["airline", "duration_minutes"])
        self.assertEqual(response.json()["answers"]["stops"], 0)

    def test_chat_rejects_unknown_fields_and_wrong_answer(self):
        self.assertEqual(self.client.post("/chat", json={"answers": {"price": 1}}).status_code, 422)
        self.assertEqual(self.client.post("/chat", json={"message": " "}).status_code, 422)
        self.assertEqual(self.client.post("/chat", json={"message": "Bangkok"}).status_code, 422)

    def test_chat_does_not_use_model_guesses_for_unmentioned_fields(self):
        guess = {"source": "Delhi", "duration_minutes": 120}
        with (
            patch.dict("os.environ", {"USE_LLM": "1", "LLM_API_KEY": "sk-test"}),
            patch("main.llm.chat_json", return_value=guess),
        ):
            result = self.client.post("/chat", json={"message": "อยากบินพรุ่งนี้"}).json()
        self.assertEqual(result["missing_fields"], list(EXAMPLE))

    def test_llm_failure_returns_502(self):
        with (
            patch.dict("os.environ", {"USE_LLM": "1", "LLM_API_KEY": "sk-test"}),
            patch("main.llm.chat_json", side_effect=main_llm_error()),
        ):
            self.assertEqual(self.client.post("/chat", json={"message": "Delhi"}).status_code, 502)

def main_llm_error():
    import llm
    return llm.LLMError("down")

if __name__ == "__main__":
    unittest.main()
