from __future__ import annotations

import base64
import time
from typing import Iterable

import requests


class ProviderError(RuntimeError):
    pass


class LLMProvider:
    def __init__(self, provider: str, api_key: str = "", model: str = ""):
        self.provider = provider
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.timeout = 90

    @property
    def ready(self) -> bool:
        return self.provider == "Local extractive" or bool(self.api_key)

    def _post(self, url: str, headers: dict, payload: dict) -> dict:
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise ProviderError(f"Could not connect to the model provider: {exc}") from exc
        if not resp.ok:
            detail = resp.text[:1200]
            raise ProviderError(f"Model provider returned HTTP {resp.status_code}: {detail}")
        try:
            return resp.json()
        except ValueError as exc:
            raise ProviderError("Model provider returned a non-JSON response.") from exc

    def generate(self, prompt: str, max_output_tokens: int = 1400) -> str:
        if self.provider == "Local extractive":
            raise ProviderError("Local extractive mode does not call an LLM. Use the evidence preview instead.")
        if self.provider == "Google Gemini":
            model = self.model or "gemini-2.5-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.15, "maxOutputTokens": max_output_tokens},
            }
            data = self._post(url, {"Content-Type": "application/json", "x-goog-api-key": self.api_key}, payload)
            try:
                return "\n".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
            except (KeyError, IndexError, TypeError) as exc:
                raise ProviderError(f"Could not read Gemini response: {data}") from exc
        if self.provider == "OpenAI":
            model = self.model or "gpt-6.3-astra"
            payload = {"model": model, "input": prompt, "max_output_tokens": max_output_tokens}
            data = self._post("https://api.openai.com/v1/responses", {
                "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"
            }, payload)
            texts = []
            for item in data.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        texts.append(content.get("text", ""))
            answer = "\n".join(texts).strip()
            if not answer:
                raise ProviderError(f"No text was returned by OpenAI. Response ID: {data.get('id', 'unknown')}")
            return answer
        raise ProviderError(f"Unsupported generation provider: {self.provider}")

    def transcribe_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        """Transcribe a short microphone recording with Gemini audio understanding."""
        if self.provider != "Google Gemini":
            raise ProviderError("Voice transcription currently requires the Google Gemini provider.")
        if not self.api_key:
            raise ProviderError("A Gemini API key is required for voice transcription.")
        if not audio_bytes:
            raise ProviderError("The microphone recording is empty.")
        if len(audio_bytes) > 10 * 1024 * 1024:
            raise ProviderError("The voice recording is larger than 10 MB. Please record a shorter question.")

        encoded_audio = base64.b64encode(audio_bytes).decode("ascii")
        model = self.model or "gemini-3.5-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "contents": [{
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Transcribe the spoken audio faithfully in the language spoken. "
                            "Return only the words that were spoken. Do not answer the question, "
                            "summarize, or add commentary. Preserve technical terms, acronyms, "
                            "identifiers, and numbers. If no intelligible speech is present, "
                            "return an empty transcript."
                        )
                    },
                    {"inlineData": {"mimeType": mime_type, "data": encoded_audio}},
                ],
            }],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 600},
        }
        data = self._post(
            url,
            {"Content-Type": "application/json", "x-goog-api-key": self.api_key},
            payload,
        )
        transcripts = []
        for candidate in data.get("candidates", []):
            content = candidate.get("content", {})
            for part in content.get("parts", []):
                text = part.get("text")
                if text:
                    transcripts.append(text)
            if transcripts:
                break
        transcript = "\n".join(transcripts).strip()
        if not transcript:
            raise ProviderError("Gemini could not detect a clear spoken question. Please try recording again or type your question.")
        return transcript

    def embed(self, texts: list[str], task: str = "document") -> list[list[float]]:
        if not self.api_key:
            raise ProviderError("An API key is required for semantic embeddings.")
        if not texts:
            return []
        if self.provider == "Google Gemini":
            model = "gemini-embedding-001"
            result: list[list[float]] = []
            # Batch requests keep upload-time API calls manageable.
            for start in range(0, len(texts), 64):
                batch = texts[start:start + 64]
                requests_body = []
                task_type = "RETRIEVAL_QUERY" if task == "query" else "RETRIEVAL_DOCUMENT"
                for text in batch:
                    requests_body.append({
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": text[:7000]}]},
                        "taskType": task_type,
                        "outputDimensionality": 768,
                    })
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
                data = self._post(url, {"Content-Type": "application/json", "x-goog-api-key": self.api_key}, {"requests": requests_body})
                result.extend([row["values"] for row in data.get("embeddings", [])])
                time.sleep(0.05)
            if len(result) != len(texts):
                raise ProviderError("Gemini returned an unexpected number of embeddings.")
            return result
        if self.provider == "OpenAI":
            model = "text-embedding-3-small"
            result: list[list[float]] = []
            for start in range(0, len(texts), 96):
                batch = texts[start:start + 96]
                data = self._post("https://api.openai.com/v1/embeddings", {
                    "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"
                }, {"model": model, "input": batch, "encoding_format": "float"})
                result.extend([row["embedding"] for row in sorted(data.get("data", []), key=lambda x: x["index"])])
            if len(result) != len(texts):
                raise ProviderError("OpenAI returned an unexpected number of embeddings.")
            return result
        raise ProviderError("Choose Google Gemini or OpenAI for semantic embeddings.")
