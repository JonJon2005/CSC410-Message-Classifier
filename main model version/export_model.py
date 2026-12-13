"""Run the unchanged original trainer and export its final state (requires pandas)."""

import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import runpy

from predict import predict


BASE = Path(__file__).resolve().parent


def export_model(seed=42):
    original = BASE / "percipetron.py"
    dataset = BASE / "urgency_dataset_expanded.csv"
    previous_directory = Path.cwd()
    previous_random_state = random.getstate()
    try:
        os.chdir(BASE)
        random.seed(seed)
        with redirect_stdout(io.StringIO()):
            state = runpy.run_path(str(original))
    finally:
        os.chdir(previous_directory)
        random.setstate(previous_random_state)

    training_count = len(state["training_rows"])
    testing_count = len(state["testing_rows"])
    dictionary = {}
    for word, (_, net, corrections, positive, frequency) in state["dictionary"].items():
        weight = net / corrections * (math.cos(positive / corrections * 2 * math.pi) + 1) / (
            2 * (1 + math.log(training_count / frequency))
        )
        dictionary[word] = {
            "net_corrections": net,
            "correction_count_including_initial_one": corrections,
            "positive_corrections": positive,
            "training_message_frequency": frequency,
            "weight": weight,
        }

    available = len(state["df"])
    used = training_count + testing_count
    fp_share, fn_share, accuracy = state["accuracies"][-1]
    model = {
        "format_version": 1,
        "model_type": "Custom perceptron-style urgency classifier",
        "source_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
        "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "threshold": state["threshold"],
        "training": {
            "random_seed": seed,
            "available_messages": available,
            "used_messages": used,
            "unused_messages": available - used,
            "training_messages": training_count,
            "testing_messages": testing_count,
            "epochs": len(state["accuracies"]),
            "split_note": "Original code preserved: random 600-row test set from first 1800 rows; remaining 1200 train.",
        },
        "evaluation": {
            "accuracy": accuracy,
            "correct_predictions": round(accuracy * testing_count),
            "false_positives": round(fp_share * testing_count),
            "false_negatives": round(fn_share * testing_count),
            "note": "Same held-out test set evaluated after each epoch; results describe this seeded run only.",
        },
        "preprocessing": {
            "removed_characters": ".,!?;:[]'\"",
            "lowercase": True,
            "split_separator": " ",
            "ignored_words": ["a", "the"],
            "denominator": "All split tokens, including ignored and unknown words and empty tokens.",
        },
        "dictionary": dictionary,
        "demo_examples": [],
    }

    # Check the exported representation against the original formula for every
    # dataset message, then pick one correctly classified held-out row per class.
    for row in state["df"].itertuples(index=False):
        words = row.message.translate(str.maketrans({c: "" for c in ".,!?;:[]'\""})).lower().split(" ")
        original_score = 0
        for word in words:
            if word in ("a", "the") or word not in state["dictionary"]:
                continue
            _, net, corrections, positive, frequency = state["dictionary"][word]
            original_score += net / corrections * (math.cos(positive / corrections * 2 * math.pi) + 1) / (
                2 * (1 + math.log(training_count / frequency))
            )
        original_score /= len(words)
        result = predict(row.message, model)
        if result["score"] != original_score or result["prediction"] != int(original_score >= state["threshold"]):
            raise RuntimeError("Exported prediction differs from the original model.")

    for label in (0, 1):
        for index in state["testing_rows"]:
            row = state["df"].loc[index]
            if int(row.urgent) == label and predict(row.message, model)["prediction"] == label:
                model["demo_examples"].append({
                    "dataset_row_index": index,
                    "message": row.message,
                    "urgent": label,
                    "source": "Selected correctly classified held-out test example",
                })
                break
    if len(model["demo_examples"]) != 2:
        raise RuntimeError("Could not find a correct held-out example for each label.")

    # Verify serialization as well as the in-memory export.
    encoded = json.dumps(model, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    restored = json.loads(encoded)
    rows = state["df"].loc[state["testing_rows"]]
    results = [(int(row.urgent), predict(row.message, restored)["prediction"]) for row in rows.itertuples(index=False)]
    counts = {
        "correct_predictions": sum(actual == predicted for actual, predicted in results),
        "false_positives": sum(actual == 0 and predicted == 1 for actual, predicted in results),
        "false_negatives": sum(actual == 1 and predicted == 0 for actual, predicted in results),
    }
    if any(model["evaluation"][key] != value for key, value in counts.items()):
        raise RuntimeError("Saved model evaluation differs from the original evaluation.")
    destination = BASE / "weighted_dictionary.json"
    destination.write_text(encoded, encoding="utf-8")
    print(f"Saved {destination}")
    print(f"Verified exact score and label agreement on all {available:,} dataset messages.")
    print(f"Held-out accuracy: {accuracy:.2%} ({counts['correct_predictions']}/{testing_count})")
    print("Ready: python3 predict.py --demo")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    export_model(args.seed)
