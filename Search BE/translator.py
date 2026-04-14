import json
import requests
from typing import Dict, Any, List

class LLMTranslator:
    """
    Translates natural language queries into synthetic Kinematic (K) parameters
    using Gemma 4 via Ollama API.
    """
    def __init__(self, model_name: str = "gemma4:e4b"):
        self.model_name = model_name
        self.api_url = "http://localhost:11434/api/generate"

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
        
        max_retries = 2
        for attempt in range(max_retries):
            try:
                payload = {
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False
                }
                # Increased timeout to 120s to handle model loading/heavy load
                response = requests.post(self.api_url, json=payload, timeout=600)
                response.raise_for_status()
                
                raw_output = response.json().get('response', '').strip()
                print(f"\n--- RAW GEMMA 4 OUTPUT (Attempt {attempt+1}) ---\n{raw_output}\n---------------------------\n")
                
                # Clean the output in case the LLM adds markdown code blocks
                output = raw_output
                if "```json" in output:
                    output = output.split("```json")[1].split("```")[0].strip()
                elif "```" in output:
                    output = output.split("```")[1].split("```")[0].strip()
                    
                return json.loads(output)
            except requests.exceptions.Timeout:
                print(f"Attempt {attempt+1}: LLM request timed out. Retrying...")
                if attempt == max_retries - 1:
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
