from .agent import agent


def main():
    while True:
        try:
            question = input("\nYou: ").strip()

            if question.lower() in ["exit", "quit"]:
                print("PharmaAssist: Thank you! Goodbye.")
                break

            if not question:
                print("PharmaAssist: Please enter a question.")
                continue

            response = agent.invoke({
                "messages": [
                    {"role": "user", "content": question}
                ]
            })

            final_answer = response["messages"][-1].content

            print("\nPharmaAssist:", final_answer)

        except KeyboardInterrupt:
            print("\nPharmaAssist: Application stopped.")
            break

        except Exception as error:
            print(f"\nError: {error}")
