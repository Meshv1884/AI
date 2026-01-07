from flask import Flask, request, jsonify, render_template # Added render_template
from flask_cors import CORS
import os
import requests
from dotenv import load_dotenv
from pathlib import Path

import google.generativeai as genai
# We might not need to import 'types' directly for simple config.
# If you need specific type hints for other parts of the SDK, you can keep it.
from google.generativeai import types

app = Flask(__name__)
CORS(app)

# --- .env file existence check ---
script_dir = Path(__file__).resolve().parent
env_file_path = script_dir / '.env'

if not env_file_path.exists():
    print("-" * 70)
    print("CRITICAL WARNING: .env file not found!")
    print(f"Expected to find it at: {env_file_path}")
    print("Please create a .env file in the same directory as this script and add:")
    print("GEMINI_API_KEY=YOUR_API_KEY_HERE")
    print("-" * 70)

# Load environment variables from a .env file
load_dotenv()

# Configure the Google Generative AI client with the API key
gemini_api_key = os.getenv('GEMINI_API_KEY')
if not gemini_api_key:
    print("CRITICAL ERROR: GEMINI_API_KEY environment variable not set or .env file not loaded correctly.")
    print("Ensure you have 'GEMINI_API_KEY=YOUR_ACTUAL_API_KEY' in your .env file.")
    gemini_configured = False
else:
    try:
        genai.configure(api_key=gemini_api_key)
        print("Gemini API configured successfully.")
        gemini_configured = True
    except Exception as e:
        print(f"CRITICAL ERROR: Error configuring Gemini API: {e}. Please check your API key and network connection.")
        gemini_configured = False


# --- NEW FRONTEND ROUTES ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/speech')
def speech_page():
    return render_template('speech.html')

@app.route('/code')
def code_page():
    return render_template('code.html')

# --- Existing API Endpoints ---

# Placeholder for a backend Speech-to-Text API (currently client-side)
# If you decide to integrate a backend STT service (e.g., Google Cloud Speech-to-Text),
# you would implement the logic here to receive audio, process it, and return text.
@app.route('/api/speech-to-text', methods=['POST'])
def speech_to_text_api():
    # Example placeholder:
    # transcribed_text = "Backend simulated transcription: Hello from backend!"
    # return jsonify({'transcribed_text': transcribed_text}), 200

    return jsonify({'error': 'Backend Speech-to-Text not implemented (currently client-side).'}), 501 # Not Implemented


# --- Code Generation Endpoint ---
@app.route('/api/code-generation', methods=['POST'])
def code_generation():
    global gemini_configured
    if not gemini_configured:
        app.logger.error("Gemini API not configured. Cannot generate code.")
        return jsonify({'error': 'AI service not ready. Check API key and backend logs.'}), 500

    data = request.get_json()
    prompt = data.get('prompt')

    if not prompt:
        return jsonify({'error': 'No prompt provided'}), 400

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')

        response = model.generate_content(
            contents=prompt,
            # No 'config=' or 'types.GenerateContentConfig' needed with newer SDK versions
        )

        generated_text = response.text
        if not generated_text:
            generated_text = "No code generated. Please try a different prompt."

        return jsonify({'generated_code': generated_text}), 200

    except Exception as e:
        app.logger.error(f"Code generation error with Gemini SDK: {e}")
        if "403" in str(e) or "authentication" in str(e).lower() or "api key" in str(e).lower():
            return jsonify({'error': 'Authentication failed with Gemini API. Check your API key.'}), 500
        elif "rate limit" in str(e).lower():
            return jsonify({'error': 'Gemini API rate limit exceeded. Please try again later.'}), 429
        else:
            return jsonify({'error': f'Code generation failed: {str(e)}. Please check backend logs.'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)