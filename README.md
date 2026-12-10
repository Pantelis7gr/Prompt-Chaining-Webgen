# Cot2

Cot2 is a local AI website generator and benchmarking toolkit built with Python and Ollama. It turns structured design prompts into complete static websites, with HTML, CSS, and optional JavaScript generated in separate steps.

Generated sites are saved under `outputs/<model>/<website>_<number>/` and opened automatically in the default browser.

## Features

- Generates HTML, CSS, and JavaScript with separate Ollama prompts
- Supports prompts for common app and website types
- Removes model `<think>` blocks from generated output
- Validates that HTML contains a complete `<!DOCTYPE html> ... </html>` document
- Rejects generated CSS or JavaScript embedded directly inside HTML
- Automatically links `style.css` and `script.js`
- Saves every result without overwriting previous runs
- Benchmarks models across all configured prompts
- Exports timing, token, throughput, and validation metrics to CSV

## Project Structure

```text
.
|-- main.py          # Website generation pipeline
|-- benchmark.py     # Multi-model and multi-prompt benchmark runner
|-- metrics.py       # Ollama response metrics and CSV record model
|-- prompt.json      # Website specifications
|-- bench_res.csv    # Benchmark results
`-- outputs/         # Generated websites grouped by model
```

## Requirements

- Python 3.12 or newer
- [Ollama](https://ollama.com/)
- An Ollama-compatible model already pulled locally

Install the Python Ollama client:

```powershell
python -m pip install ollama
```

Start Ollama and download a model used by the project:

```powershell
ollama pull gemma2:2b
```

## Quick Start

From the project directory, run:

```powershell
python main.py
```

The default configuration generates prompt `0` from `prompt.json` with `gemma2:2b`.

To generate another prompt or model from Python:

```python
from main import generate_website

stats = generate_website(
    model_name="gemma2:2b",
    promptNum=2,
)

print(stats.to_dict(
    model_name="gemma2:2b",
    website_name="TaskFlow Dashboard",
))
```

## Benchmarking

Set the models to test in `MODELS` inside `benchmark.py`, then run:

```powershell
python benchmark.py
```

The benchmark iterates through every entry in `prompt.json`. Successful and failed runs are appended to `bench_res.csv`.

Benchmark records include:

- Timestamp and model name
- Website name and run status
- Model load time
- Prompt and generated token counts
- Evaluation duration
- Tokens per second
- Seconds per token
- HTML, CSS, JavaScript, and total generation times
- CSS/JavaScript injection validation flags

## Prompt Format

Each entry in `prompt.json` has three prompt fields:

```json
{
  "website_name": "Example Website",
  "html": "Describe the required HTML structure.",
  "style": "Describe the visual design and responsive behavior.",
  "js": "Describe the interactions, or leave this empty."
}
```

The HTML prompt is generated first. CSS is then generated from the original style prompt and the generated HTML. JavaScript is generated only when `js` is not empty.

## Output Layout

```text
outputs/
`-- gemma2_2b/
    `-- Valkyrie Robotics_1/
        |-- index.html
        |-- style.css
        |-- script.js
        `-- prompt.json
```

The model separator `:` is replaced with `_` in output directory names. Runs with an existing website name are numbered automatically.
