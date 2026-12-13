# CSC410 Message Classifier

Message Lab helps office workers triage workplace emails and messages. Paste one message to see whether the classifier flags it as urgent. The optional reply generator drafts plain-text responses you can review and copy. The program runs locally and has no inbox connection or email delivery.

## Requirements

| Mode | What you need |
| --- | --- |
| Classifier only | Python 3.9 or newer and a web browser. Uses Python's standard library and the saved classifier bundled with this repo. |
| Full demo | The same setup plus Ollama and the pretrained Qwen3.5 4B model. Allow disk space for Ollama and about 4 GB for the model. Drafting speed depends on the computer's CPU, GPU, and memory. |

Neither mode requires an account or API key. Internet access is needed to download the repo and, for the full demo, to install Ollama and download Qwen. Both modes run locally after setup. [Ollama for macOS](https://docs.ollama.com/macos) · [Ollama for Windows](https://docs.ollama.com/windows) · [Ollama for Linux](https://docs.ollama.com/linux)

## Run the local GUI

### Classifier only

1. Download and extract the repo via **Code → Download ZIP**, or clone it with Git.
2. With Python 3.9 or newer, open a terminal in the folder containing `local_gui.py` and run `python3 local_gui.py` on macOS or Linux, or `python local_gui.py` on Windows.
3. Open [Message Lab](http://127.0.0.1:8765/). Paste one plain-text message of up to 8,000 characters or load an example, then click **Classify only**.

Keep the terminal open while you use the GUI. Click **Close Message Lab** or press **Ctrl+C** to stop it. Closing also releases Qwen if you used it to draft a reply.

### Optional full demo

Run the launcher for your OS from the same folder.

| OS | Command |
| --- | --- |
| macOS | `bash setup-demo.sh` |
| Windows PowerShell | `.\setup-demo.ps1` |

The launcher installs Ollama if needed, downloads Qwen3.5 4B if it is missing, and opens Message Lab. Follow any installer prompts. For manual setup, install and start Ollama, run `ollama pull qwen3.5:4b`, then start the GUI as above. [Ollama download](https://ollama.com/download) · [Qwen model](https://ollama.com/library/qwen3.5:4b)

### What to expect

The GUI shows the urgency label, score, and cutoff. A score at or above the cutoff results in **Urgent (1)**. A lower score results in **Not urgent (0)**. The score measures where the message falls relative to the cutoff.

For the full demo, paste either example below and click **Check and draft if urgent**. Only an urgent result sends the original text to Qwen.

| Example input | Expected output |
| --- | --- |
| Our payment gateway is returning errors on every transaction. All online orders are blocked and we need help immediately. | **Urgent (1)** and a plain-text reply draft for review. |
| Could you send the updated pricing list sometime next week? | **Not urgent (0)** and drafting skipped. |

The GUI listens on `127.0.0.1:8765` and uses Ollama at `127.0.0.1:11434` for drafting. If the GUI port is in use, close the previous Message Lab session or free the port before restarting.

## Classifier and evaluation

The team's perceptron-style classifier averages learned word weights. Open **Scoring details** to see individual word contributions. The classifier ignores word order and can miss urgency expressed through a phrase. When it misses an urgent message, the GUI skips drafting. Reply generation uses pretrained Qwen3.5 4B through Ollama.

The saved model scored **96.33% (578/600)** on its synthetic test split, with 16 false positives and 6 false negatives. It used 1,200 training messages over 11 passes with seed 42. The trainer used the first 1,800 of 2,400 rows and checked the same test split after each pass. These results apply to the saved classifier on that split. Qwen drafts require human review.

The [saved word weights](main%20model%20version/weighted_dictionary.json) and [expanded dataset](main%20model%20version/urgency_dataset_expanded.csv) come with the repo. The GUI uses the saved weights and requires no training. The team expanded the original 800 synthetic examples to 2,400 with ChatGPT. [Original Support Urgency v1 dataset](https://huggingface.co/datasets/decisionmodelhub/support-urgency) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

## Command-line tools

From the repo root, run `python3 "main model version/predict.py" --demo` for two saved test examples, or use `--explain` to enter your own messages. The [classifier folder](main%20model%20version/) contains the dataset, saved weights, and trainer.

To reproduce the saved weights, run `python3 -m pip install -r requirements.txt` in a virtual environment, then run `python3 "main model version/export_model.py" --seed 42`. The export overwrites the saved weights. To draft from the command line, see the [standalone reply generator](reply_generator/).

## Repository contents

- [Local GUI server](local_gui.py) and [browser interface](gui/index.html)
- [Classifier and data](main%20model%20version/) and [Qwen reply generator](reply_generator/)
- [Report folder](report/) and [slides folder](slides/)
