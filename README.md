# CSC410 Message Classifier

A support-message urgency classifier developed for CSC 410. It predicts **not urgent (`0`)** or **urgent (`1`)** using a custom perceptron-style model with learned word weights and a decision threshold.

This is the completed classifier component of a planned message-replier system. A future small language model (SLM) will draft replies to messages classified as urgent. Reply generation is not implemented here.

## Run the saved model

Requires Python 3.9 or newer. Prediction needs no additional packages, network connection, or retraining.

```bash
git clone https://github.com/JonJon2005/CSC410-Message-Classifier.git
cd CSC410-Message-Classifier
cd "main model version"
python3 predict.py --demo
```

Enter your own messages interactively:

```bash
python3 predict.py --explain
```

Paste one message on one line, then press Return. Press Return on an empty line to quit. Omit `--explain` for shorter output.

Classify a single message:

```bash
python3 predict.py "Nobody on my staff can get the analytics dashboard to load today, so none of us can see our membership numbers."
```

Keep `predict.py` and `weighted_dictionary.json` together. The script resolves the saved model relative to its own location, so it also works when invoked from another directory.

## Files

The model files live in [`main model version/`](main%20model%20version/):

| File | Purpose |
| --- | --- |
| `percipetron.py` | Original training and evaluation script; filename retained as supplied |
| `predict.py` | Interactive and command-line prediction, explanations, and prepared demonstration |
| `export_model.py` | Runs the original trainer and exports a reproducible saved model |
| `weighted_dictionary.json` | Learned weights, correction statistics, threshold, training metadata, and saved evaluation |
| `urgency_dataset_expanded.csv` | 2,400 labeled synthetic support messages |
| `urgency_score.png` | Explanation of the implemented scoring equation |
| `DEMO_README.txt` | Detailed demonstration instructions |

## How it works

The classifier lowercases each message, removes selected punctuation, and splits on literal spaces. It scores known words except `a` and `the`; unknown words contribute zero. Each learned weight combines normalized correction history with custom consistency and frequency adjustments. Contributions are summed and divided by the total number of split tokens, including ignored and unknown tokens.

A score at or above the learned threshold produces `1`; a score below it produces `0`. Scores are decision values, not probabilities. If no learned words match, the prediction follows the threshold alone.

## Saved evaluation

The supplied artifact uses random seed **42** and **11 total training passes**:

| Measure | Value |
| --- | --- |
| Training messages | 1,200 |
| Held-out test messages | 600 |
| Correct test predictions | 578 / 600 |
| Test accuracy | 96.33% |
| False positives | 16 |
| False negatives | 6 |

The current trainer uses only the first 1,800 rows of the 2,400-row dataset. It leaves the remaining 600 unused and evaluates the same test set after each pass. These implementation details are preserved in the saved model. The results describe this split and do not establish accuracy on new real-world messages.

`--demo` performs predictions on two selected correctly classified held-out examples and displays saved evaluation metrics. It does not rerun the full evaluation or train the model.

## Optional training and export

From the repository root, create an environment and install the training dependency:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cd "main model version"
python3 export_model.py --seed 42
```

The export overwrites `weighted_dictionary.json`. It checks exported scores and labels against the original scoring formula for all 2,400 dataset messages, then checks the saved model's 600 test predictions against the trainer's final metrics.

To run the original trainer directly from that same directory:

```bash
python3 percipetron.py
```

The original trainer does not set a random seed, so its split and results can vary. `export_model.py` sets a seed before executing it without modifying the original source.

## Data attribution and limitations

The team's data documentation identifies [Support Urgency v1 by DecisionModelHub](https://huggingface.co/datasets/decisionmodelhub/support-urgency) as the original source, published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The team expanded the original 800 synthetic messages to a balanced 2,400-row CSV using ChatGPT. The included CSV is the team's modified dataset, not an unchanged copy of the original benchmark or its original development/test split.

The classifier treats messages as individual-word evidence and does not represent word order. Synthetic data may limit generalization. Future work includes a revised data split, a separate validation set, independent message evaluation, and the planned SLM reply-drafting component.
