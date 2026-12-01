def make_quiz_prompt(topic, number_of_questions, difficulty):
    # prompt = f"Create {number_of_questions} {difficulty} quiz questions about {topic}"
    if number_of_questions < 1:
        return "please request at least one question."
    if not topic.strip():
        return "please enter a topic."
    # return prompt
    request = {
        "topic": topic,
        "number_of_questions" : number_of_questions,
        "difficulty" : difficulty
    }
    return request

result = make_quiz_prompt("AI agent",2, "advanced")
print(result)

topic = result["topic"]
count = result["number_of_questions"]
difficulty = result["difficulty"]

prompt = f"Create {count} {difficulty} quiz questions about {topic}"
print(prompt)
