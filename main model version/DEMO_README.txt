MESSAGE URGENCY DEMONSTRATION

Run with Python 3.9 or newer. The prediction script needs no extra packages,
no dataset, no internet connection, and no retraining.

Keep predict.py and weighted_dictionary.json together in this folder.
The dictionary path is resolved beside the script, even when you run it from
a different working directory.

1. Open Terminal in the "main model version" folder containing these files.
On macOS, right-click the folder in Finder and choose Services > New Terminal
at Folder (the location of this option can vary).

2. Run the prepared presentation demonstration:

python3 predict.py --demo

This displays saved evaluation results and runs predictions on two selected,
correctly classified held-out test messages. Each example shows its actual label,
predicted label, score, threshold, processed tokens, and influential words.
The examples demonstrate a working path; the test results cover all 600 test rows.

3. Enter your own messages interactively:

python3 predict.py --explain

Paste one message on one line and press Return to see the prediction.
Repeat for more messages. Press Return on an empty line to quit.
Omit --explain for a shorter display.

4. Alternatively, classify a single message:

python3 predict.py "Nobody on my staff can get the analytics dashboard to load today, so none of us can see our membership numbers."

WHAT THE OUTPUT MEANS

Prediction 1 = URGENT; prediction 0 = NOT URGENT.
A score at or above the learned threshold produces 1; below it produces 0.
Scores and word contributions are decision values, not probabilities.
Positive word contributions favor urgency; negative ones favor non-urgency.
Unknown words contribute zero. If no learned words match, the output explicitly
says that the prediction follows the threshold alone.

WHAT WAS SAVED

weighted_dictionary.json contains the learned threshold, precomputed word weights,
the underlying correction/frequency statistics, training size, saved evaluation,
the selected held-out examples, and source/dataset SHA-256 hashes.

The export runs the original percipetron.py unchanged, with random seed 42 set
before execution. It preserves the original preprocessing, scoring, threshold,
and training behavior. There are 11 training passes, not 10 total.

The CSV has 2,400 messages, but the original trainer uses the first 1,800 only:
1,200 training, 600 testing, and 600 unused. This behavior was preserved.
In the saved run, 578/600 test messages were classified correctly (96.33%), with
16 false positives and 6 false negatives. The same test set is evaluated after
each epoch. These results are not a claim of accuracy on new real-world emails.

The presentation runner adds input/output display and explanations. It does not
add an inbox connection, reply generator, or new learning algorithm. It loads a
trained artifact rather than training live. The two demo examples are selected
successes from the held-out set, not new independent evaluation data.

OPTIONAL: REBUILD THE SAVED MODEL

This is unnecessary for presenting. export_model.py requires pandas because it
executes the original trainer. In a Python environment with pandas installed:

python3 export_model.py --seed 42

This overwrites weighted_dictionary.json with a newly trained export and checks
all 2,400 message scores/labels against the original scoring formula. It also
checks the saved model's 600 test predictions against the trainer's final metrics.
Changing the source, dataset, or seed can change the results and examples.
