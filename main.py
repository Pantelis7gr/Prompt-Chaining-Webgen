import json
import time
import re
from itertools import count
from pathlib import Path
import ollama
import webbrowser
from metrics import GenerationStats

#a function to strip <think>...</think> tags from the model output
def strip_thinking(text: str) -> str:
    text = re.sub(r"<think>[\s\S]*?</think>\s*", "", text)
    text = re.sub(r"<think>[\s\S]*$", "", text)
    return text.strip()

def generate_website(model_name, promptNum):
    script_start_time = time.time()
    stats = GenerationStats()

    with open("prompt.json", "r", encoding="utf-8") as f:
        prompts = json.load(f)

    HTML_PROMPT = prompts[promptNum]["html"]

    start_time = time.time()

    html_system_prompt = (
        "PRODUCE HTML ONLY. "
        "NO CSS <STYLE> OR JS <SCRIPT> TAGS SHOULD BE INLINED. "
        "You are an automated web generator. You output ONLY raw HTML code. "
        "No explanations, no markdown formatting. "
        "Your response MUST start exactly with <!DOCTYPE html> and end exactly with </html>."
        "include <head> and <body> tags. "
        "CRITICAL:NO CSS or JS should be inlined in the HTML. "
    )
    # 2. Call Ollama using the Pydantic schema to enforce the output format
    response = ollama.chat(
        model=model_name,
        messages=[
            {"role": "system", "content": html_system_prompt},
            {"role": "user", "content": HTML_PROMPT}
        ],
        options={"temperature": 0.3} #test temp of 0.3 to 0.5
    )
    # html_output = response['message']['content']
    html_output = strip_thinking(response["message"]["content"])
    stats.html_gen_time = time.time() - start_time
    stats.add_ollama_metrics(response)

    # =====================================================================
    # EXTRACT STRICT HTML (Ignore text before <!DOCTYPE> and after </html>)
    # =====================================================================

    html_match = re.search(r'<!DOCTYPE html>.*?</html>', html_output, re.IGNORECASE | re.DOTALL)

    if html_match:
        html_output = html_match.group(0) # Replaces html_output with ONLY the matched HTML

    else:
        msg = "The model did not output a valid <!DOCTYPE html> ... </html> block."
        print(f"\n❌ VALIDATION FAILED: {msg}")
        stats.total_runtime = time.time() - script_start_time
        raise ValueError(msg)

    print(f"1)⏱️ html complete in {round(stats.html_gen_time, 2)} seconds.")

    #check for css and js if found the SLM failed to listen
    contains_css = re.search(r'<style\b', html_output, re.IGNORECASE)
    contains_js = re.search(r'<script\b', html_output, re.IGNORECASE)
    #maybe retry here
    if contains_css or contains_js:
        error_msg = []
        if contains_css:
            stats.injected_css = True
            error_msg.append("CSS <style> tags")
        if contains_js:
            stats.injected_js = True
            error_msg.append("JS <script> tags")
        msg = f"The model injected {', '.join(error_msg)}!"
        print(f"\n❌ VALIDATION FAILED: {msg}")
        stats.total_runtime = time.time() - script_start_time
        raise ValueError(msg)


    #add the js and css links to the html
    # 1. Auto-inject CSS and JS tags into the raw HTML using regex
    # Inject stylesheet right before the closing </head> tag
    if re.search(r'</head>', html_output, re.IGNORECASE):
        html_output = re.sub(
            r'(</head>)',
            r'    <link rel="stylesheet" href="style.css">\n\1',
            html_output,
            flags=re.IGNORECASE
        )

    # Inject script tag right before the closing </body> tag
    if re.search(r'</body>', html_output, re.IGNORECASE):
        html_output = re.sub(
            r'(</body>)',
            r'    <script src="script.js"></script>\n\1',
            html_output,
            flags=re.IGNORECASE
        )

    # =====================================================================
    # STEP 2: CSS GENERATION
    # =====================================================================
    start_time = time.time()
    CSS_PROMPT = prompts[promptNum]["style"]
    css_system_prompt = (
        "You are an expert web developer. Based on the provided HTML, write the CSS required for styling. "
        "Output ONLY the CSS code inside a markdown block (```css ... ```). Do not include any other text."
    )
    response = ollama.chat(
        model=model_name,
        messages=[
            {"role": "system", "content": css_system_prompt},
            {"role": "user","content": f"Original request:\n{CSS_PROMPT}\n\nHere is the generated HTML:\n```html\n{html_output}\n```\n\nGenerate the CSS."},
        ],
        options={"temperature": 0.6} #test temp of 0.6 to 0.8
    )
    # Extract CSS from the response
    # raw_css_output = response["message"]["content"]
    raw_css_output = strip_thinking(response["message"]["content"])
    stats.css_gen_time = time.time() - start_time
    stats.add_ollama_metrics(response)
    print(f"2)⏱️ css complete in {round(stats.css_gen_time, 2)} seconds.\n")
    #first check if the output is in a markdown block, if not just use the raw output
    match_css = re.search(r"```css\n(.*?)```", raw_css_output, re.DOTALL)
    if match_css:
        css_code = match_css.group(1).strip()
    else:
        css_code = raw_css_output.replace("```css", "").replace("```", "").strip()

    # =====================================================================
    # STEP 3: JS GENERATION
    # =====================================================================
    start_time = time.time()
    js_prompt = prompts[promptNum]["js"]
    #check if js_prompt is empty or only whitespace
    js_code = ""
    if js_prompt and js_prompt.strip() != "":
        js_system_prompt = (
            "You are an expert web developer. Based on the provided HTML, write the JavaScript required for interactivity. "
            "Output ONLY the javascript code inside a markdown block (```javascript ... ```). Do not include any other text."
        )

        js_response = ollama.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": js_system_prompt},
                {
                    "role": "user",
                    "content": f"Original request:\n{js_prompt}\n\nHere is the generated HTML:\n```html\n{html_output}\n```\n\nGenerate the JavaScript."
                },
            ],
            think= False,  # Disable thinking for JS generation
            options={"temperature": 0.1}  # Test temp of 0.1 to 0.2
        )
        stats.js_gen_time = time.time() - start_time
        stats.add_ollama_metrics(js_response)
        print(f"2)⏱️ js complete in {round(stats.js_gen_time, 2)} seconds.\n")
        print(f"✅ Total generation time: {round(stats.total_asset_gen_time, 2)} seconds.")
        # raw_js_output = js_response["message"]["content"]
        raw_js_output = strip_thinking(js_response["message"]["content"])
        match_js = re.search(r"```(?:javascript|js)\n(.*?)```", raw_js_output, re.DOTALL)
        if match_js:
            js_code = match_js.group(1).strip()
        else:
            js_code = raw_js_output.replace("```javascript", "").replace("```js", "").replace("```", "").strip()

    # =====================================================================
    # SAVING
    # =====================================================================

    folder_name = Path(model_name.replace(":", "_"))
    (Path("outputs") / folder_name).mkdir(parents=True, exist_ok=True)

    for i in count(1):
        output_dir = "outputs" / folder_name / f"{prompts[promptNum]["website_name"]}_{i}"
        if not output_dir.exists():
            output_dir.mkdir(parents=True, exist_ok=True)

            (output_dir / "index.html").write_text(html_output, encoding="utf-8")
            (output_dir / "style.css").write_text(css_code, encoding="utf-8")
            (output_dir / "script.js").write_text(js_code, encoding="utf-8")
            (output_dir / "prompt.json").write_text(json.dumps(prompts[promptNum]), encoding="utf-8")
            # open on browser
            index_file_uri = (output_dir / "index.html").resolve().as_uri()
            webbrowser.open(index_file_uri)
            break

    stats.total_runtime = time.time() - script_start_time
    return stats

if __name__ == "__main__":
    model_name = "gemma2:2b"  # Default model for standalone execution
    promptNum = 0  # Default prompt index for standalone execution
    print(f"🚀 Initializing Tailwind request using model: {model_name}...")
    generate_website(model_name, promptNum)