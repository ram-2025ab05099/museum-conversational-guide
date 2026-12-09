"""CLI entry point for the museum exhibit guide."""

import argparse
import logging
import sys

from museum_guide.chat import MuseumConversation
from museum_guide.memory import VisitorInterestStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Museum Exhibit Conversational Guide")
    parser.add_argument("--visitor-id", required=True, help="ID used for saved interests")
    parser.add_argument("--message", help="Ask one question and exit; omit for interactive conversation")
    parser.add_argument("--debug", action="store_true", help="Show intent decisions and error tracebacks")
    args = parser.parse_args()
    if args.debug:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s %(name)s: %(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not args.visitor_id.strip():
        parser.error("--visitor-id cannot be empty")
    conversation = MuseumConversation(args.visitor_id.strip(), VisitorInterestStore())
    if args.message is not None:
        print(conversation.respond(args.message))
        return
    print("Museum Exhibit Conversational Guide. Type 'exit' to quit.")
    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message.strip().lower() in {"exit", "quit"}:
            break
        print("Guide:", conversation.respond(message))


if __name__ == "__main__":
    main()
