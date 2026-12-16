from google import genai
from google.genai import types

client = genai.Client()

def run_agent(question, history=None):
    def add(a, b):
        return a + b

    def subtract(a, b):
        return a - b

    def multiply(a, b):
        return a * b

    def divide(a,b):
        return a/b

    calculator_tool = types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="add",
                description="Add two numbers.",
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "a": {"type": "NUMBER"},
                        "b": {"type": "NUMBER"},
                    },
                    "required": ["a", "b"],
                },
            ),
            types.FunctionDeclaration(
                name="multiply",
                description="Multiply two numbers.",
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "a": {"type": "NUMBER"},
                        "b": {"type": "NUMBER"},
                    },
                    "required": ["a", "b"],
                },
            ),
            types.FunctionDeclaration(
                name="division",
                description="divide two numbers.",
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "a": {"type": "NUMBER"},
                        "b": {"type": "NUMBER"},
                    },
                    "required": ["a", "b"],
                },
            ),
            types.FunctionDeclaration(
                name="subtract",
                description="Subtract two numbers.",
                parameters={
                    "type": "OBJECT",
                    "properties": {
                        "a": {"type": "NUMBER"},
                        "b": {"type": "NUMBER"},
                    },
                    "required": ["a", "b"],
                },
            ),
        ]
    )

    available_functions = {
        "add": add,
        "multiply": multiply,
        "subtract": subtract,
        "division" : divide
    }

    # question = input("Ask a calculation question: ")
    request = (
        f"Use the provided calculator tools for arithmetic. "
        f"If they cannot handle the request, explain that. Request: {question}"
    )

    if history is None:
        history = []

    contents = history
    contents.append(request)

    tool_used = False

    for turn in range(5):
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(tools=[calculator_tool]),
        )

        # Save Gemini's tool request or final answer in the history.
        contents.append(response.candidates[0].content)

        if not response.function_calls:
            if not tool_used:
                return "Unsupported request: this calculator supports addition, multiplication, subtraction and division only."
            return response.text

        # Collect the results from this round's tool calls.
        function_response_parts = []

        for function_call in response.function_calls:
            args = function_call.args

            if function_call.name not in available_functions:
                raise RuntimeError("Unknown tool requested.")

            if (
                set(args) != {"a", "b"}
                or any(type(value) not in (int, float) for value in args.values())
            ):
                raise ValueError("Invalid calculator arguments.")

            tool_used = True
            function_to_run = available_functions[function_call.name]
            result = function_to_run(**args)

            print(f"Python ran {function_call.name}{args} = {result}")

            function_response_parts.append(
                types.Part.from_function_response(
                    name=function_call.name,
                    response={"result": result},
                )
            )

        # Send all tool results together as the next user turn.
        contents.append(
            types.Content(role="user", parts=function_response_parts)
        )
    else:
        return "Stopped after 5 tool-call rounds."
    
if __name__ == "__main__":
    question = input("Ask a calculation question: ")
    answer = run_agent(question)
    print(answer)