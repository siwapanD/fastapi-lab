import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

class FlightApiTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict('os.environ', {'USE_LLM': '0'})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_predict_ok_and_validation(self):
        ok = client.post('/predict', json={'airline': 'IndiGo', 'stops': 0})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()['predicted_price'], 6015.0)
        self.assertEqual(client.post('/predict', json={'airline': 'IndiGo'}).status_code, 422)
        self.assertEqual(client.post('/predict', json={'airline': 'IndiGo', 'stops': '0'}).status_code, 422)
        self.assertEqual(client.get('/predict').status_code, 405)

    def test_guided_chat(self):
        turn = client.post('/chat', json={}).json()
        self.assertEqual(turn['status'], 'need_input')
        turn = client.post('/chat', json={'state': turn['state'], 'message': 'IndiGo'}).json()
        turn = client.post('/chat', json={'state': turn['state'], 'message': 'บินตรง'}).json()
        self.assertEqual(turn['status'], 'complete')
        self.assertNotIn('explanation', turn)

    def test_llm_free_text_never_guesses(self):
        with patch.dict('os.environ', {'USE_LLM': '1', 'LLM_API_KEY': 'sk-test'}), \
             patch('app.llm.chat_json', return_value={'airline': None, 'stops': 0}), \
             patch('app.llm.chat', return_value='ok'):
            turn = client.post('/chat', json={'message': 'ขอบินตรง'}).json()
        self.assertEqual(turn['status'], 'need_input')
        self.assertEqual(turn['state']['stops'], 0)
        self.assertIsNone(turn['state']['airline'])

if __name__ == '__main__':
    unittest.main()
