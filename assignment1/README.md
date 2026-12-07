# Assignment 1 — Gemini runner

Put run_gemini.py next to your existing prompts/ folder. Use Python 3.9 or later.

    run_gemini.py
    prompts/
      pair1_direct.txt
      pair1_structured.txt
      pair2_direct.txt
      pair2_structured.txt
      pair3_direct.txt
      pair3_structured.txt

Each UTF-8 file should contain the complete prompt for that run, including the two paper excerpts. The runner sends the file text as written, with no added instructions or excerpts. Use --prompts PATH to read the six files from another folder.

## Check the files without an API key

    python run_gemini.py --dry-run

The dry run checks that all six files are readable and non-empty and copies them into a new run directory. It makes no network requests.

## Run the six requests

In PowerShell:

    $env:GEMINI_API_KEY = "YOUR_API_KEY"
    python run_gemini.py

On macOS or Linux:

    export GEMINI_API_KEY="YOUR_API_KEY"
    python3 run_gemini.py

You can create a key in [Google AI Studio](https://aistudio.google.com/apikey).. Pass --model MODEL_ID to choose a different Gemini API model.

Each run saves the six input prompts and writes one JSON file per valid response under runs/gemini-.../outputs/. If a response is invalid, its raw text is saved as a .txt file and the script continues with the remaining prompts. The model's original category wording is preserved.

The six responses in the report came from the Gemini web interface. API runs are independent and can produce different answers.

The used outputs for the report are stored in `./outputs/`
