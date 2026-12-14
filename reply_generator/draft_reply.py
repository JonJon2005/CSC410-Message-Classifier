"""Draft a support reply with a local Ollama model."""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL = "qwen3.5:4b"
CHAT_URL = "http://127.0.0.1:11434/api/chat"
INSTRUCTIONS = """Write only a short, plain-text reply for an existing workplace conversation. Do not recap the incoming message. Omit subject lines, greetings, sign-offs and names.

Choose the reply style from the sender's situation. An internal status update, such as a payroll file issue or event logistics, gets one useful question or suggested next step in a colleague's voice. Example: Can you send the exact validation error so we can see which field needs fixing? Use neutral workplace wording when the situation is unclear. Do not volunteer actions, add deadlines, or invent facts.

A customer requesting help with a failed product or service gets a support reply. This includes a merchant saying their payment gateway is returning errors and all orders are blocked. Start every support reply with the approved opening: Thanks for flagging this. We'll work to resolve this as soon as possible. Then ask for one useful missing detail in a third sentence. If there is an error, ask for the exact error message. Use this opening only for support replies. Return only the reply."""


def draft_reply(message):
    """Return a draft for human review."""
    if not message.strip():
        raise ValueError("Enter a support message.")

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": message.strip()},
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
    }
    request = Request(
        CHAT_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=120) as response:
            result = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            raise RuntimeError(
                f"Ollama could not find the model. Run: ollama pull {MODEL}"
            ) from error
        raise RuntimeError(f"Ollama returned HTTP {error.code}.") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            "Could not get a reply from Ollama. Check that Ollama is running on port 11434."
        ) from error
    except ValueError as error:
        raise RuntimeError("Ollama returned an invalid response.") from error

    if result.get("done_reason") == "length":
        raise RuntimeError("Ollama reached the output limit before finishing the draft.")
    draft = result.get("message", {}).get("content", "").strip()
    if not draft:
        raise RuntimeError("Ollama returned an empty draft.")
    return draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", nargs="?", help="Support message in quotes")
    args = parser.parse_args()
    if args.message is None and sys.stdin.isatty():
        parser.error("Supply a quoted message or pipe a message into this command.")
    message = args.message if args.message is not None else sys.stdin.read()
    try:
        print(draft_reply(message))
    except (ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
