# Standalone reply generator

This command-line tool takes a workplace message and prints a short, plain-text reply draft for human review. The CLI drafts directly from the supplied text. In the [local GUI](../README.md#run-the-local-gui), the urgency classifier determines whether to call the reply generator.

## Setup

Use Python 3.9 or newer and [install Ollama](https://ollama.com/download). Open the Ollama app or run `ollama serve` in a separate terminal. Download the pretrained model once:

```sh
ollama pull qwen3.5:4b
```

The script uses Python's standard library and sends generation requests to the local Ollama server at `127.0.0.1:11434`. The model download is about 4 GB. [Qwen3.5 4B model](https://ollama.com/library/qwen3.5:4b)

## Draft a reply

Run this from the repository root:

```sh
python3 reply_generator/draft_reply.py "Every checkout terminal in our three stores stopped accepting payments this morning. Restarting the terminals did not help."
```

For a longer or multiline message, pipe a text file into the script:

```sh
python3 reply_generator/draft_reply.py < message.txt
```

The output is the proposed reply, ready for review. Check that it accurately reflects the message and offers a reasonable next step before using it.
