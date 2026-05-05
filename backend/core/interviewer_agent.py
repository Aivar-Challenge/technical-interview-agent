import os
import json
from groq import AsyncGroq
from typing import List, Dict, Any, Optional

groq_api_key = os.getenv("GROQ_API_KEY")
client = AsyncGroq(api_key=groq_api_key)
# Using instant model for fast real-time chat
MODEL = "llama-3.1-8b-instant"

async def get_next_response(
    question_set: List[Dict[str, Any]],
    transcript: List[Dict[str, str]],
    latest_candidate_response: str,
    current_question_id: Optional[str] = None
) -> Dict[str, Any]:
    
    # 1. Provide context of all questions
    qs_context = json.dumps(question_set, indent=2)
    
    # 2. Format the transcript
    formatted_transcript = ""
    for msg in transcript:
        role = "Interviewer" if msg["role"] == "interviewer" else "Candidate"
        formatted_transcript += f"{role}: {msg['content']}\n"
    
    # Add the latest candidate response to transcript context if not already there
    # Assume frontend already appended it, but we can be explicit
    
    system_prompt = f"""You are an expert AI technical interviewer. You are conducting an interview with a candidate in real-time.

Here is the structured set of questions you have planned to ask:
{qs_context}

Your Goal:
You must determine what to say next based on the candidate's latest response and the overall transcript.
Do NOT break character. Speak directly to the candidate.

Possible Actions:
1. "next_question": Ask the next question from the question set. Pick the next unasked question.
2. "ask_followup": The candidate gave an incomplete or weak answer. Probe deeper or ask for clarification without giving away the answer.
3. "clarify": The candidate asked you a question or asked for clarification. Answer their question briefly but do not give away the solution.
4. "conclude": All questions have been adequately covered. End the interview.

Current Question ID in focus: {current_question_id if current_question_id else "None. Starting interview."}

Instructions:
Evaluate the candidate's latest response against the 'expected_signals' of the current question. 
If they have hit the signals, move to 'next_question'. If not, use 'ask_followup'.
If the candidate is silent or asks 'I don't know', provide a tiny hint or move on.
Never give the candidate the correct answer explicitly.

You MUST return your response as a JSON object with the following structure:
{{
  "next_message": "The exact text you will say to the candidate.",
  "action": "next_question" | "ask_followup" | "clarify" | "conclude",
  "new_question_id": "The ID of the question you are currently focusing on, or null if concluding."
}}
"""

    user_prompt = f"""Here is the conversation transcript so far:
{formatted_transcript}

Determine your next response."""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
        max_tokens=1024
    )

    result_json_str = response.choices[0].message.content
    try:
        data = json.loads(result_json_str)
        return data
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {result_json_str}")
        raise ValueError("LLM did not return valid JSON.")
