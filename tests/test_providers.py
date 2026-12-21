from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aquilume.providers import LLMProvider


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.ok = status_code < 400
        self.text = str(payload)
    def json(self):
        return self.payload


def test_gemini_generation_contract():
    payload = {"candidates": [{"content": {"parts": [{"text": "The answer is in the source. [S1]"}]}}]}
    with patch("aquilume.providers.requests.post", return_value=FakeResponse(payload)):
        answer = LLMProvider("Google Gemini", "test-key", "gemini-test-model").generate("prompt")
    assert "[S1]" in answer


def test_openai_generation_contract():
    payload = {"id": "resp_test", "output": [{"content": [{"type": "output_text", "text": "Grounded answer. [S2]"}]}]}
    with patch("aquilume.providers.requests.post", return_value=FakeResponse(payload)):
        answer = LLMProvider("OpenAI", "test-key", "test-model").generate("prompt")
    assert "[S2]" in answer


def test_gemini_embedding_contract():
    payload = {"embeddings": [{"values": [0.1, 0.2]}, {"values": [0.3, 0.4]}]}
    with patch("aquilume.providers.requests.post", return_value=FakeResponse(payload)):
        vectors = LLMProvider("Google Gemini", "test-key", "gemini-embedding-001").embed(["one", "two"])
    assert vectors == [[0.1, 0.2], [0.3, 0.4]]


def test_openai_embedding_contract():
    payload = {"data": [{"index": 1, "embedding": [0.3, 0.4]}, {"index": 0, "embedding": [0.1, 0.2]}]}
    with patch("aquilume.providers.requests.post", return_value=FakeResponse(payload)):
        vectors = LLMProvider("OpenAI", "test-key", "text-embedding-3-small").embed(["one", "two"])
    assert vectors == [[0.1, 0.2], [0.3, 0.4]]


if __name__ == "__main__":
    for test in [test_gemini_generation_contract, test_openai_generation_contract, test_gemini_embedding_contract, test_openai_embedding_contract]:
        test()
        print(f"PASS: {test.__name__}")
