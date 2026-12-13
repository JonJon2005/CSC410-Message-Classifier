# CSC410 Message Classifier

Message Lab classifies pasted workplace messages and drafts plain-text replies for urgent ones. It runs locally in your browser. You review and copy any draft yourself.

## Run the local GUI

### Classifier only

1. Download and extract the repo via **Code → Download ZIP**, or clone it with Git.
2. With Python 3.9 or newer, open a terminal in the folder containing `local_gui.py` and run `python3 local_gui.py` on macOS or Linux, or `python local_gui.py` on Windows.
3. Open [Message Lab](http://127.0.0.1:8765/). Paste a message or load an example, then click **Classify only**.

The saved classifier is included. No Python packages or Ollama setup are required. Keep the terminal open while you use the GUI. Click **Close Message Lab** or press **Ctrl+C** to stop it. Closing also releases Qwen if you used it to draft a reply.

### Optional full demo

Run the launcher for your OS from the same folder.

| OS | Command |
| --- | --- |
| macOS | `bash setup-demo.sh` |
| Windows PowerShell | `.\setup-demo.ps1` |

The launcher installs Ollama if needed, downloads Qwen3.5 4B if it is missing, and opens Message Lab. The first run needs internet access and disk space for Ollama and the roughly 4 GB model. Follow the Ollama installer prompts if they appear. No API key is required. [Ollama download](https://ollama.com/download) · [Qwen model](https://ollama.com/library/qwen3.5:4b)

Select **Try urgent example**, then **Check and draft if urgent**. The classifier displays the label, score, and cutoff. **Urgent (1)** sends the original message to the local Qwen model for a draft. **Not urgent (0)** skips drafting. Try one example from each category.

For manual setup, install and open Ollama, run `ollama pull qwen3.5:4b`, then start the GUI as above. See the [standalone reply generator](reply_generator/) for CLI usage.

## Classifier and evaluation

The custom perceptron-style model averages learned word weights and compares the score with a cutoff. The score is a decision value. Open **Scoring details** to see individual word contributions. The classifier ignores word order and can miss urgency expressed through a phrase. When it misses an urgent message, the GUI skips drafting.

The saved model scored **96.33% (578/600)** on its synthetic test split, with 16 false positives and 6 false negatives. It used 1,200 training messages over 11 passes with seed 42. The trainer used the first 1,800 of 2,400 rows and checked the same test split after each pass. These results apply to the saved classifier on that split. Qwen drafts require human review.

The team expanded the original 800 synthetic examples to 2,400 with ChatGPT. [Original Support Urgency v1 dataset](https://huggingface.co/datasets/decisionmodelhub/support-urgency) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

## Command-line tools

From the repo root, run `python3 "main model version/predict.py" --demo` for two saved test examples, or use `--explain` to enter your own messages. The [classifier folder](main%20model%20version/) contains the dataset, saved weights, and trainer.

To reproduce the saved weights, install the optional [training dependency](requirements.txt) in a virtual environment, then run `python3 "main model version/export_model.py" --seed 42`. The export overwrites the saved weights.

## Repository contents

- [Local GUI server](local_gui.py) and [browser interface](gui/index.html)
- [Classifier and data](main%20model%20version/) and [Qwen reply generator](reply_generator/)
- [Report folder](report/) and [slides folder](slides/)
