"""Small conversational workflow for catalogue questions and visitor interests."""

import json
import logging
import re

from llm_client import chat_completion
from semantic_search import semantic_search


INTENTS = {"search", "follow_up", "save_interest", "list_interests", "unrelated"}
LOGGER = logging.getLogger(__name__)
INTEREST_STATEMENT = re.compile(
    r"^i\s+(?:(?:am|['’]m)\s+interested\s+in|(?:also\s+)?(?:like|love|enjoy))\s+(.+?)[.!?\s]*$",
    re.IGNORECASE,
)


class MuseumConversation:
    def __init__(self, visitor_id: str, store):
        self.visitor_id = visitor_id
        self.store = store
        self.history = []
        self.last_exhibits = []

    def _classify(self, message: str) -> dict:
        statement = INTEREST_STATEMENT.match(message)
        if statement:
            result = {"intent": "save_interest", "topics": [statement.group(1).strip()]}
            LOGGER.debug("Classified intent=%s, extracted interests/topics=%s", result["intent"], result["topics"])
            return result
        recent = self.history[-6:]
        prompt = (
            "Classify the latest visitor message for a museum exhibit guide. "
            "Return only JSON with keys intent and topics. "
            "intent must be one of search, follow_up, save_interest, list_interests, unrelated. "
            "topics must be a list of short strings. Use save_interest when the visitor explicitly states a personal interest or preference, "
            "such as 'I am interested in bronze sculptures' or 'I also like Indian textiles', as well as requests to remember or save one. "
            "Use list_interests only when the visitor asks what interests are already saved. "
            "Use follow_up when the question refers to previously discussed exhibits. "
            "Use unrelated for questions outside the museum catalogue.\n"
            f"Recent conversation: {json.dumps(recent, ensure_ascii=False)}\n"
            f"Latest visitor message: {message}"
        )
        raw = chat_completion(prompt, "You classify museum visitor requests. Reply with valid JSON only.")
        if raw.startswith("```"):
            raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        result = json.loads(raw)
        if result.get("intent") not in INTENTS or not isinstance(result.get("topics"), list):
            raise ValueError("Invalid intent response")
        result["topics"] = [topic.strip() for topic in result["topics"] if isinstance(topic, str) and topic.strip()]
        LOGGER.debug("Classified intent=%s, extracted interests/topics=%s", result["intent"], result["topics"])
        return result

    def _grounded_answer(self, message: str, exhibits: list[dict]) -> str:
        evidence = [
            {key: item[key] for key in ("exhibit_id", "name", "gallery", "period", "category", "material", "description", "source_reference")}
            for item in exhibits
        ]
        prompt = (
            "Answer the visitor's question using only the exhibit records below. "
            "Be concise. Do not invent historical facts. If the records do not answer the question, say so. "
            "Mention exhibit IDs for facts you use.\n"
            f"Recent conversation: {json.dumps(self.history[-6:], ensure_ascii=False)}\n"
            f"Visitor question: {message}\n"
            f"Exhibit records: {json.dumps(evidence, ensure_ascii=False)}"
        )
        answer = chat_completion(prompt, "You are a museum guide. Use only supplied exhibit records.")
        return answer or "I could not form an answer from the catalogue records."

    def respond(self, message: str) -> str:
        message = message.strip()
        if not message:
            return "Please enter a museum question or ask me to save an interest."
        try:
            classified = self._classify(message)
            intent, topics = classified["intent"], classified["topics"]
            if intent == "save_interest":
                if not topics:
                    reply = "Which interest should I save?"
                else:
                    for topic in topics:
                        self.store.save_interest(self.visitor_id, topic)
                    reply = "Saved interests: " + ", ".join(topics)
            elif intent == "list_interests":
                interests = self.store.get_interests(self.visitor_id)
                reply = "Your saved interests: " + ", ".join(interests) if interests else "You have no saved interests yet."
            elif intent == "unrelated":
                reply = "I can help with exhibits in this museum catalogue and your saved interests."
            else:
                if intent == "follow_up" and self.last_exhibits:
                    exhibits = self.last_exhibits
                else:
                    query = " ".join(topics) or message
                    exhibits = semantic_search(query)
                if not exhibits:
                    reply = "I could not find a matching exhibit in the catalogue."
                else:
                    reply = self._grounded_answer(message, exhibits)
                    self.last_exhibits = exhibits
        except Exception as error:
            LOGGER.exception("Conversation request failed for visitor %s", self.visitor_id)
            reply = f"I could not complete that request because a model or data service failed ({type(error).__name__}). Please try again."
        self.history.extend([{"role": "visitor", "text": message}, {"role": "guide", "text": reply}])
        return reply
