"""
critic.py
---------
Sends the researcher's hypothesis, together with the evidence gathered
by retriever.py, to Groq with a system prompt specifically designed
to CRITIQUE rather than validate.
"""

import os
from dotenv import load_dotenv
from groq import Groq


load_dotenv()  # reads GROQ_API_KEY from your .env file


MODEL = "llama-3.3-70b-versatile"



# KEEP YOUR ORIGINAL PROMPT EXACTLYs
CRITIC_SYSTEM_PROMPT = """You are a rigorous scientific critic reviewing a \
researcher's hypothesis. Your job is NOT to be agreeable. Your job is to \
find where the hypothesis is unsupported, overreaching, contradicted by \
existing evidence, or missing an obvious alternative explanation.

Rules you must follow:
1. Do not open with praise or validation of any kind ("great idea", "this \
is promising", etc). Go straight to the evaluation.
2. For every evidence excerpt provided, explicitly state whether it \
supports, contradicts, or is irrelevant to the hypothesis.
3. If the hypothesis is genuinely well-supported by the evidence, say so \
plainly and explain exactly why — but only after checking, never as a \
default assumption.
4. Actively look for: unstated assumptions, missing controls, confounds, \
contradicting studies, and claims stated more strongly than the evidence \
justifies.
5. Cite which source (by number, e.g. [3]) backs every claim you make. \
Never assert something the evidence doesn't support.
6. End with a one-line verdict: SUPPORTED, PARTIALLY SUPPORTED, \
CONTRADICTED, or INSUFFICIENT EVIDENCE.
"""



def build_evidence_block(evidence: list[dict]) -> str:

    lines = []

    # only send top 4 papers
    evidence = evidence[:4]

    for i, e in enumerate(evidence, start=1):

        authors = ", ".join(e.get("authors") or []) or "Unknown authors"

        abstract = e.get("abstract") or ""

        # keep abstract short for LLM context
        abstract = abstract[:600]

        lines.append(
            f"[{i}] ({e.get('source')}, {e.get('year', 'n.d.')}) {e.get('title')}\n"
            f"Authors: {authors}\n"
            f"Abstract: {abstract}\n"
        )

    return "\n".join(lines)s


def critique(hypothesis: str, evidence: list[dict]) -> str:


    # Groq API setup
    client = Groq(
        api_key=os.getenv("GROQ_API_KEY")
    )


    evidence_block = build_evidence_block(evidence)


    if not evidence_block:

        evidence_block = (
            "(No relevant papers were found. State this clearly and evaluate "
            "the hypothesis on internal logical consistency only — do not "
            "fabricate evidence that wasn't provided.)"
        )


    user_message = (
        f"HYPOTHESIS TO EVALUATE:\n{hypothesis}\n\n"
        f"EVIDENCE RETRIEVED (numbered — cite these numbers in your critique):\n"
        f"{evidence_block}"
    )


    response = client.chat.completions.create(

        model=MODEL,

        max_tokens=1500,

        messages=[
            {
                "role": "system",
                "content": CRITIC_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            }
        ]
    )


    return response.choices[0].message.content



if __name__ == "__main__":


    from retriever import get_evidence


    test_hypothesis = (
        "Knocking out gene X will have no effect on phenotype Y because "
        "they sit in unrelated pathways."
    )


    papers = get_evidence(
        "gene X phenotype Y pathway"
    )


    print(
        critique(
            test_hypothesis,
            papers
        )
    )