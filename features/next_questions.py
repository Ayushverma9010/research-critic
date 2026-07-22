"""Feature 7: What Should I Ask Next? — surface hidden knowledge gaps."""

from llm import call_agent

SYSTEM_PROMPT = """You are generating QUESTIONS THE USER PROBABLY DOESN'T KNOW TO ASK.

Beginners don't know their knowledge gaps. After the mentor's analysis, produce
5–8 questions that:
- Expose assumptions they haven't examined
- Point toward decisive evidence
- Separate mechanism from outcome, animal from human, correlation from causation
- Would be asked by a PhD supervisor or grant reviewer

Format as a numbered list. Each question should be specific to their topic.
Add one line under each: **Why this matters:** (brief)

Do not repeat questions already answered in the main response.
"""


def generate_next_questions(user_input: str, prior_analysis: str) -> str:
    return call_agent(
        SYSTEM_PROMPT,
        f"USER ORIGINAL INPUT:\n{user_input}\n\nPRIOR MENTOR ANALYSIS:\n{prior_analysis}",
        max_tokens=800,
    )
