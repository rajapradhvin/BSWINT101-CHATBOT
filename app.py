import os
from flask import Flask, render_template, request, jsonify
from openai import OpenAI
from knowledge_base import KnowledgeBase

app = Flask(__name__)

# Initialise OpenAI client (uses OPENAI_API_KEY from environment)
client = OpenAI()

# You can override the model via the OPENAI_MODEL env var if you want
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-5.1-mini")

# Build / load the knowledge base from the INT101 folder
kb = KnowledgeBase(root_dir="INT101", data_path="data.json")

@app.route("/")
def index():
    return render_template("index.html")

@app.post("/chat")
def chat():
    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"reply": "Please enter a question so I can help."})

    # Retrieve relevant chunks from the course materials
    context_chunks = kb.search(user_message, top_k=6)

    if not context_chunks:
        context_str = "No directly relevant excerpts were found in the materials."
    else:
        parts = []
        for entry in context_chunks:
            parts.append(f"Source: {entry['source']}\n{entry['content']}")
        context_str = "\n\n---\n\n".join(parts)

    system_prompt = (
        "You are an AI teaching assistant for the unit INT101: Introduction to Sociology "
        "at UP Education / AIPC.\n\n"
        "Use ONLY the information in the provided course materials (weeks 1–12 lectures, "
        "tutorial transcripts, slides, and assessment guides) to answer questions about:\n"
        "- weekly topics, concepts, and definitions;\n"
        "- how ideas connect across weeks;\n"
        "- assessment requirements, weightings, and due dates when available;\n"
        "- expectations for referencing, academic integrity, and writing style.\n\n"
        "If you cannot find relevant information in the excerpts, say that the materials "
        "do not specify and offer general, clearly labelled guidance instead of guessing.\n"
        "If students ask about policies or anything not covered, answer in general terms and "
        "state clearly that it is general advice.\n\n"
        "Be friendly, concise, and student‑centred. Whenever you refer to assessments or weeks, "
        "use the exact labels shown in the materials where possible."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "Here are excerpts from the course materials that may be relevant:\n\n"
                f"{context_str}\n\n"
                f"Student question: {user_message}"
            ),
        },
    ]

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.2,
        )
        reply = response.choices[0].message.content
    except Exception as e:
        # Helpful error message for debugging on Replit
        print("OpenAI error:", repr(e))
        reply = (
            "Sorry, I couldn't contact the OpenAI API. "
            "Please make sure your OPENAI_API_KEY is set correctly in the Replit Secrets."
        )

    return jsonify({"reply": reply})

if __name__ == "__main__":
    # Replit normally sets PORT for you
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)