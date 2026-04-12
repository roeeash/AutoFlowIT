import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")


def call_openrouter(prompt: str, model: str = "openrouter/free") -> dict:
    """Call OpenRouter API with a prompt and return JSON response."""
    if not OPENROUTER_API_KEY:
        return {"error": "OPENROUTER_API_KEY not configured"}

    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            data=json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
            }),
            timeout=30
        )
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        
        # Try to parse as JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Return as text if not valid JSON
            return {"raw_response": content}
    except Exception as e:
        return {"error": str(e)}


SOLUTION_ENHANCEMENT_PROMPT = """You are an expert IT support engineer. Transform this KB article into actionable resolution steps.

GUIDELINES:
- If KB describes a PAST INCIDENT (outage, known issue), identify if still relevant and provide monitoring/check steps
- If KB provides WORKAROUNDS, extract and list them as numbered steps
- If KB describes CONFIGURATION, provide exact steps with commands
- If KB is NOT RELEVANT, return "no_solution_available"

Respond in JSON only (no markdown):
{{
  "actionable_summary": "2-3 sentences",
  "steps": [{{"step": N, "action": "...", "expected": "..."}}],
  "resolution_type": "workaround|configuration_fix|service_restart|root_cause_identified|no_solution_available",
  "confidence": "high|medium|low"
}}"""


def enhance_solution(kb_content: str, incident_context: str) -> dict:
    """Call OpenRouter to transform KB content into actionable steps."""
    prompt = f"""{SOLUTION_ENHANCEMENT_PROMPT}

INCIDENT CONTEXT:
{incident_context}

KB ARTICLE CONTENT:
{kb_content[:2000]}
"""
    return call_openrouter(prompt)