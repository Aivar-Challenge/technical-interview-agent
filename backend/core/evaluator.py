import os
import json
from groq import AsyncGroq
from typing import List, Dict, Any

groq_api_key = os.getenv("GROQ_API_KEY")
client = AsyncGroq(api_key=groq_api_key)
MODEL = "llama3-70b-8192"

async def generate_evaluation(
    job_description: str,
    question_set: List[Dict[str, Any]],
    transcript: List[Dict[str, str]]
) -> Dict[str, Any]:
    
    qs_context = json.dumps(question_set, indent=2)
    
    formatted_transcript = ""
    for msg in transcript:
        role = "Interviewer" if msg["role"] == "interviewer" else "Candidate"
        formatted_transcript += f"{role}: {msg['content']}\n"

    system_prompt = f"""You are an expert technical interviewer and evaluator. The interview has just concluded.
Your task is to generate a structured evaluation report based on the candidate's performance.

Job Description:
{job_description}

Questions Planned:
{qs_context}

Instructions:
1. Analyze the transcript carefully.
2. Evaluate the candidate on "Technical Depth", "Communication", and "Problem Solving" on a scale of 1-5.
3. Write a structured markdown report. The report MUST include:
   - Overall Summary
   - Strengths
   - Weaknesses
   - Detailed Assessment (Citing specific things the candidate said. Use direct quotes from the transcript.)
4. Do NOT make up quotes. Only use exact statements from the transcript.

You MUST return the output as a JSON object with the following structure:
{{
  "markdown_report": "The full formatted markdown report string.",
  "scores": {{
    "technical_depth": 4,
    "communication": 5,
    "problem_solving": 3
  }}
}}
"""

    user_prompt = f"""Interview Transcript:
{formatted_transcript}

Generate the final evaluation report."""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
        max_tokens=2048
    )

    result_json_str = response.choices[0].message.content
    try:
        data = json.loads(result_json_str)
        return data
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {result_json_str}")
        raise ValueError("LLM did not return valid JSON.")
