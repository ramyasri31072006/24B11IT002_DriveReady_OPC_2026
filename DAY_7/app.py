from langchain_core.messages import HumanMessage
from techfix_agent import graph

def main():
    print("TechFix Electronics Repair Center — AI Assistant")
    print("Type 'exit' to stop.\n")
    history = []

    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit", "bye"}:
            print("Assistant: Thank you for contacting TechFix. Goodbye!")
            break
        if not question:
            continue

        history.append(HumanMessage(content=question))
        try:
            result = graph.invoke({"messages": history})
            history = result["messages"]
            answer = history[-1].content
            print(f"Assistant: {answer}\n")
        except Exception as exc:
            print(
                "Assistant: Sorry, I couldn't process that right now. "
                "Please try again in a moment.\n"
            )
            print(f"(Technical detail: {exc})\n")

if __name__ == "__main__":
    main()
