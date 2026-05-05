import os
import json
import uuid
from groq import AsyncGroq
from typing import List, Dict, Any

# Ensure Groq API Key is available
groq_api_key = os.getenv("GROQ_API_KEY")
client = AsyncGroq(api_key=groq_api_key)
# Using a smarter model for question generation
MODEL = "llama3-70b-8192" 

async def generate_questions(job_description: str, candidate_resume: str) -> List[Dict[str, Any]]:
    system_prompt = """You are an expert technical interviewer.
Your task is to generate a structured set of technical interview questions based on the provided Job Description and Candidate Resume.

Instructions:
1. Analyze the job description to identify the core technical skills, domain knowledge, and soft skills required.
2. Analyze the candidate's resume to identify their stated experience, projects, and potential areas to probe deeper.
3. Generate exactly 4-6 highly tailored interview questions. The questions should not be simple trivia; they should be situational or deep technical questions that probe the candidate's actual experience and problem-solving abilities.
4. For each question, provide "expected_signals" - specific things the interviewer should listen for to evaluate if the candidate truly understands the topic.
5. Provide a "topic" for each question (e.g., "System Design", "React Performance", "Database Optimization").

You MUST return the output in valid JSON format with the following structure:
{
  "questions": [
    {
      "question": "The actual question text to ask the candidate.",
      "expected_signals": ["Signal 1", "Signal 2"],
      "topic": "Topic Name"
    }
  ]
}
"""

    user_prompt = f"""Job Description:
{job_description}

Candidate Resume/Profile:
{candidate_resume}

Please generate the tailored interview questions in JSON format."""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
        max_tokens=2048
    )

    result_json_str = response.choices[0].message.content
    try:
        data = json.loads(result_json_str)
        questions = data.get("questions", [])
        
        # Assign a unique ID to each question
        for q in questions:
            q["id"] = str(uuid.uuid4())
            
        return questions
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {result_json_str}")
        raise ValueError("LLM did not return valid JSON.")
