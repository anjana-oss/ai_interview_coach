

def generate_question_tool(role:str, experience_level:str, difficulty:str, personality:str):
    from providers.gemini_provider import (
    generate_question
   )  
    print("tool called")
    return generate_question(
        role,
        experience_level,
        difficulty,
        personality,
    )


def generate_followup_question_tool(context):
    return generate_followup_question(context)


def evaluate_answer_tool(question, answer):
    return evaluate_answer(question, answer)


def end_interview_tool():
    return {
        "message": "Interview ended successfully."
    }