import json
import os
import requests
from typing import Dict, Any

class LLMTranslator:
    """
    Translates natural language queries into synthetic Kinematic (K) parameters
    using either local Ollama or Google AI Studio.
    """
    def __init__(
        self,
        model_name: str = "gemma4:e4b",
        provider: str = "ollama",
        timeout_seconds: int = 120,
        max_retries: int = 2,
        google_api_key: str = "",
    ):
        self.model_name = model_name
        self.provider = provider.lower()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.api_url = "http://localhost:11434/api/generate"
        self.google_api_key = google_api_key or os.getenv("GOOGLE_API_KEY", "")
        self.google_base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def _generate_with_ollama(self, prompt: str) -> str:
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False
        }
        response = requests.post(self.api_url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.json().get("response", "").strip()

    def _generate_with_google_ai_studio(self, prompt: str) -> str:
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is missing. Set it as an environment variable.")

        url = f"{self.google_base_url}/{self.model_name}:generateContent?key={self.google_api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.2
            }
        }

        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()

        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"No candidates returned from Google AI Studio: {data}")

        parts = candidates[0].get("content", {}).get("parts", [])
        text_chunks = [p.get("text", "") for p in parts if isinstance(p, dict)]
        raw_text = "\n".join([c for c in text_chunks if c]).strip()
        if not raw_text:
            raise ValueError(f"Google AI Studio returned empty text: {data}")
        return raw_text

    def _clean_llm_output(self, raw_output: str) -> str:
        output = raw_output.strip()
        if "```json" in output:
            output = output.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in output:
            output = output.split("```", 1)[1].split("```", 1)[0].strip()
        return output

    def translate_text_to_k(self, text: str) -> Dict[str, Any]:
        prompt = f"""
        You are a VFX Kinematic Expert. Translate the following user request into a JSON kinematic representation.
        
        User Request: "{text}"
        
        Output MUST be a JSON object with this structure:
        {{
            "duration": float (1.0 to 15.0),
            "components": [
                {{
                    "id": "component_name",
                    "shape": "circle" | "sphere" | "cylinder",
                    "trail": [[delta_r, delta_theta, delta_phi]] * 8,
                    "colorTrail": [{{ "h": hue_0_to_1 }}] * 8
                }}
            ]
        }}
        
        Guidelines:
        - "Expanding" -> positive delta_r
        - "Swirling/Spiral" -> non-zero delta_phi
        - "Fast" -> higher delta_r, lower duration
        - "Slow" -> lower delta_r, higher duration
        - "Blue" -> h approx 0.6, "Red" -> h approx 0.0, "Green" -> h approx 0.3
        
        Return ONLY the JSON.
        """
        
        for attempt in range(self.max_retries):
            try:
                if self.provider == "google_ai_studio":
                    raw_output = self._generate_with_google_ai_studio(prompt)
                elif self.provider == "ollama":
                    raw_output = self._generate_with_ollama(prompt)
                else:
                    raise ValueError(f"Unsupported provider '{self.provider}'. Use 'ollama' or 'google_ai_studio'.")

                print(
                    f"\n--- RAW {self.provider.upper()} OUTPUT (Attempt {attempt + 1}) ---\n"
                    f"{raw_output}\n"
                    "---------------------------\n"
                )

                output = self._clean_llm_output(raw_output)
                return json.loads(output)
            except requests.exceptions.Timeout:
                print(f"Attempt {attempt+1}: LLM request timed out. Retrying...")
                if attempt == self.max_retries - 1:
                    print("Max retries reached. Using fallback.")
            except Exception as e:
                print(f"LLM Translation Error: {e}")
                break
        
        # Fallback to a neutral K
        return {
            "duration": 1.0,
            "components": [{"id": "default", "shape": "sphere", "trail": [[0,0,0]]*8, "colorTrail": [{"h":0}]*8}]
        }

if __name__ == "__main__":
    translator = LLMTranslator()
    test_query = "A fast expanding red explosion"
    print(f"Query: {test_query}")
    print(json.dumps(translator.translate_text_to_k(test_query), indent=2))
