# INT101 Course Chatbot

This is a small Flask web app you can run on Replit (or locally) to give your
INT101 students a course-specific chatbot. The bot reads from the INT101
folder (weeks 1–12 + assessment documents) including PDFs and `.txt` lecture
transcripts.

## Files

- `app.py` – main Flask app and chat endpoint.
- `knowledge_base.py` – loads all PDFs and text from the `INT101` folder,
  chunks them, and performs simple lexical retrieval.
- `templates/index.html` – minimal chat UI.
- `static/style.css` – basic styling for the chat page.
- `INT101/` – your course content (weeks + assessments).
- `data.json` – cache of processed chunks; auto-created on first run.
- `requirements.txt` – Python dependencies.

## Running on Replit

1. Create a new **Python + Flask** Replit project (or plain Python).
2. Upload this entire zip and extract it so the files sit at the root of the
   Repl (you should see `app.py`, `knowledge_base.py`, `INT101/`, etc).
3. Make sure `requirements.txt` is present. Replit usually installs packages
   automatically, but if not, open the shell and run:

   ```bash
   pip install -r requirements.txt
   ```

4. In Replit, add your OpenAI API key:
   - Go to **Secrets**.
   - Add a new secret with:
     - Key: `OPENAI_API_KEY`
     - Value: *your actual API key*
   - (Optional) Add `OPENAI_MODEL` if you want to use a different model
     name, otherwise it defaults to `gpt-5.1-mini`.

5. Press **Run**. Replit will start the Flask server and show a web view
   with the chat UI.

## How it works

- On startup, `KnowledgeBase` scans the `INT101` folder for:
  - `.txt` files (lecture transcripts, notes),
  - `.pdf` files (slides, assessment guides, hints, etc.).
- It extracts and normalises the text, splits it into overlapping chunks,
  and saves those chunks to `data.json` for faster subsequent runs.
- When a student asks a question, the app:
  1. Finds the most relevant chunks using a simple word-overlap score.
  2. Sends those chunks + the student's question to the OpenAI model.
  3. Returns a concise, student-friendly answer.

The chatbot is intentionally constrained to what appears in the uploaded
materials. When something is not specified, it should say so and only offer
clearly-labelled general advice.

## Embedding in Moodle later

Once the Replit version looks good:

- You can either:
  - keep the Replit app running and embed its URL in Moodle using an iframe,
    or
  - deploy this Flask app to another hosting service and embed that URL.
- The HTML page is very simple, so you can also copy parts of `index.html`
  into a Moodle page if you prefer, as long as it still posts to the `/chat`
  endpoint.

## Customising behaviour

- To tune how much context is sent, adjust `top_k` in `kb.search(...)` in
  `app.py`.
- To tweak how the assistant speaks, edit the `system_prompt` string.
- If you add/replace PDFs or text files in the `INT101` folder, you can
  delete `data.json` and restart the app – it will rebuild the cache from
  the new content.