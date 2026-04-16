from flask import Flask, render_template, request, jsonify
import os
from utils import extract_text_from_pdf, analyze_match

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max upload

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        job_description = request.form.get('job_description', '').strip()
        resume_text = ''

        # Handle PDF upload
        if 'resume_file' in request.files:
            file = request.files['resume_file']
            if file and file.filename.endswith('.pdf'):
                resume_text = extract_text_from_pdf(file)
            elif file and file.filename != '':
                return jsonify({'error': 'Only PDF files are supported.'}), 400

        # Handle pasted resume text
        if not resume_text:
            resume_text = request.form.get('resume_text', '').strip()

        if not resume_text:
            return jsonify({'error': 'Please provide a resume (upload PDF or paste text).'}), 400
        if not job_description:
            return jsonify({'error': 'Please provide a job description.'}), 400

        result = analyze_match(resume_text, job_description)
        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

if __name__ == '__main__':
    print("🔥 Flask is starting...")
    app.run(debug=True)