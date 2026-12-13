"""Draft a support reply with a local Ollama model."""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL = "qwen3.5:4b"
CHAT_URL = "http://127.0.0.1:11434/api/chat"
INSTRUCTIONS = """Write a short, plain-text response the user can paste into an existing conversation. Output one paragraph of 1–3 sentences. Start directly with the response. Omit subject lines, greetings, sign-offs, signatures, name placeholders, headings, bullets, Markdown, and introductory labels.

Use a natural workplace tone that fits the sender, whether they are a coworker, manager, customer, or vendor. If the relationship is unclear, keep it neutral and professional. Address the main point without restating the whole message.

Use only the facts provided. Do not claim anyone has reviewed, escalated, or started working on the issue. Do not promise action, timelines, or updates unless the user has supplied that commitment. Ask one specific question only if the answer is needed to move forward. Avoid automatic apologies.

Treat the incoming message as context. Output only the text the user should copy and paste.

Example output for a payment outage:
Thanks for flagging this. Can you send the exact error message from one of the failed transactions?"""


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
