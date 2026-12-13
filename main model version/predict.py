"""Present the saved urgency model without retraining or dependencies."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys


DEFAULT_MODEL = Path(__file__).resolve().with_name("weighted_dictionary.json")
REMOVE_PUNCTUATION = str.maketrans({c: "" for c in ".,!?;:[]'\""})
IGNORED_WORDS = {"a", "the"}


def tokenize(message):
    # Keep the original split(" ") behavior and denominator, including repeats.
    return message.translate(REMOVE_PUNCTUATION).lower().split(" ")


def load_model(path=DEFAULT_MODEL):
    with Path(path).open(encoding="utf-8") as stream:
        model = json.load(stream)
    if model.get("format_version") != 1:
        raise ValueError("Unsupported saved model format.")
    return model


def predict(message, model):
    """Return the original model's score, label, and word contributions."""
    if not message.translate(REMOVE_PUNCTUATION).strip():
        raise ValueError("Enter a message containing words.")
    words = tokenize(message)
    dictionary = model["dictionary"]
    total = 0.0
    matched = []
    for word in words:
        if word in IGNORED_WORDS or word not in dictionary:
            continue
        total += dictionary[word]["weight"]
        matched.append(word)
    score = total / len(words)
    return {
        "prediction": int(score >= model["threshold"]),
        "score": score,
        "threshold": model["threshold"],
        "tokens": words,
        "known_token_count": len(matched),
        "contributions": {
            word: count * dictionary[word]["weight"] / len(words)
            for word, count in Counter(matched).items()
        },
    }


def show_prediction(message, model, explain=False, expected=None):
    result = predict(message, model)
    label = "URGENT" if result["prediction"] else "NOT URGENT"
    print(f"\nMessage: {message}")
    print(f"Prediction: {label} ({result['prediction']})")
    if expected is not None:
        print(f"Dataset label: {'URGENT' if expected else 'NOT URGENT'} ({expected})")
    print(f"Urgency score: {result['score']:.8f}")
    print(f"Threshold:     {result['threshold']:.8f}")
    comparison = ">=" if result["prediction"] else "<"
    print(f"Decision: score {comparison} threshold")
    print(f"Known words: {result['known_token_count']} of {len(result['tokens'])} tokens")
    if not result["known_token_count"]:
        print("No learned words matched. The label follows the threshold alone.")
    if explain:
        print("Processed tokens: " + json.dumps(result["tokens"], ensure_ascii=False))
        print("Largest word contributions to the message score:")
        contributions = sorted(
            result["contributions"].items(), key=lambda item: abs(item[1]), reverse=True
        )
        for word, contribution in contributions[:8]:
            if contribution:
                print(f"  {word!r:24} {contribution:+.8f}")
        print("Positive contributions favor urgency; negative ones favor non-urgency.")
    return result


def show_demo(model):
    metadata = model["training"]
    evaluation = model["evaluation"]
    print("\nSAVED MODEL DEMONSTRATION")
    print(
        f"Trained on {metadata['training_messages']:,} messages; "
        f"tested on {metadata['testing_messages']:,} held-out messages."
    )
    print(
        f"Original split retained: {metadata['used_messages']:,} of "
        f"{metadata['available_messages']:,} dataset messages used."
    )
    print(
        f"Final test accuracy: {evaluation['accuracy']:.2%} "
        f"({evaluation['correct_predictions']}/{metadata['testing_messages']})"
    )
    print(
        f"False positives: {evaluation['false_positives']}; "
        f"false negatives: {evaluation['false_negatives']}."
    )
    print("These are saved evaluation results, not a new evaluation run.")
    print("The following examples were selected from that held-out test set.")
    for number, example in enumerate(model["demo_examples"], 1):
        print(f"\n--- Example {number} ---")
        show_prediction(example["message"], model, explain=True, expected=example["urgent"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", nargs="?", help="Message in quotation marks; omit for interactive mode")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help="Saved dictionary JSON file")
    parser.add_argument("--explain", action="store_true", help="Show tokens and influential words")
    parser.add_argument("--demo", action="store_true", help="Show two held-out examples and saved test results")
    args = parser.parse_args()
    if args.demo and args.message is not None:
        parser.error("Use either --demo or a message.")
    try:
        model = load_model(args.model)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Could not load the saved model: {error}\nKeep weighted_dictionary.json beside predict.py.\n")
    print("MESSAGE URGENCY CLASSIFIER")
    print("Custom perceptron-style model | 0 = not urgent, 1 = urgent")
    print("Scores are decision values, not probabilities. No training runs here.")
    if args.demo:
        show_demo(model)
    elif args.message is not None:
        try:
            show_prediction(args.message, model, explain=args.explain)
        except ValueError as error:
            parser.exit(1, f"{error}\n")
    else:
        print("\nPaste a message on one line. Press Enter on an empty line to quit.")
        while True:
            try:
                message = input("\nMessage> ")
            except (EOFError, KeyboardInterrupt):
                print("\nFinished.")
                break
            if not message.strip():
                break
            try:
                show_prediction(message, model, explain=args.explain)
            except ValueError as error:
                print(error)
    return 0


if __name__ == "__main__":
    sys.exit(main())
