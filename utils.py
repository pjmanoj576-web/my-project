import re
from collections import Counter
import io

# Try to import PDF library
try:
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False


# ── ATS Keywords by category ──────────────────────────────────────────────────
SKILL_KEYWORDS = [
    # Programming & Tech
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'ruby', 'go', 'rust',
    'sql', 'nosql', 'html', 'css', 'bash', 'shell', 'r',
    # Frameworks
    'react', 'angular', 'vue', 'django', 'flask', 'fastapi', 'spring', 'node',
    'express', 'tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy',
    # Cloud & DevOps
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'jenkins',
    'ci/cd', 'git', 'github', 'gitlab', 'linux',
    # Data
    'machine learning', 'deep learning', 'nlp', 'data analysis', 'data science',
    'big data', 'spark', 'hadoop', 'etl', 'tableau', 'power bi',
    # Soft Skills
    'leadership', 'communication', 'teamwork', 'problem solving', 'agile',
    'scrum', 'project management', 'collaboration', 'mentoring',
]

EDUCATION_KEYWORDS = [
    'bachelor', 'master', 'phd', 'mba', 'degree', 'computer science',
    'engineering', 'mathematics', 'statistics', 'information technology',
    'b.tech', 'm.tech', 'b.e', 'm.e', 'b.sc', 'm.sc',
]

EXPERIENCE_KEYWORDS = [
    'years of experience', 'year experience', 'senior', 'junior', 'lead',
    'manager', 'director', 'intern', 'associate', 'principal',
]


def extract_text_from_pdf(file_obj) -> str:
    """Extract text from an uploaded PDF file object."""
    if not PDF_SUPPORT:
        raise ImportError("pdfplumber is not installed. Run: pip install pdfplumber")
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_obj.read())) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return '\n'.join(text_parts)


def clean_text(text: str) -> str:
    """Lowercase and remove punctuation for keyword matching."""
    text = text.lower()
    text = re.sub(r'[^\w\s/+#]', ' ', text)
    return text


def extract_keywords(text: str, keyword_list: list) -> list:
    """Return which keywords from the list appear in the text."""
    cleaned = clean_text(text)
    found = []
    for kw in keyword_list:
        pattern = r'\b' + re.escape(kw) + r'\b'
        if re.search(pattern, cleaned):
            found.append(kw)
    return found


def extract_word_tokens(text: str) -> set:
    """Extract meaningful single-word tokens (length > 3)."""
    cleaned = clean_text(text)
    tokens = set(w for w in cleaned.split() if len(w) > 3)
    return tokens


def compute_ats_score(resume_text: str, jd_text: str) -> dict:
    """
    Compute ATS match score across multiple dimensions.
    Returns score breakdown and matched/missing keywords.
    """
    # --- Skill keyword matching ---
    jd_skills = extract_keywords(jd_text, SKILL_KEYWORDS)
    resume_skills = extract_keywords(resume_text, SKILL_KEYWORDS)
    matched_skills = [s for s in jd_skills if s in resume_skills]
    missing_skills = [s for s in jd_skills if s not in resume_skills]

    skill_score = (len(matched_skills) / len(jd_skills) * 100) if jd_skills else 100

    # --- Education keywords ---
    jd_edu = extract_keywords(jd_text, EDUCATION_KEYWORDS)
    resume_edu = extract_keywords(resume_text, EDUCATION_KEYWORDS)
    matched_edu = [e for e in jd_edu if e in resume_edu]
    edu_score = (len(matched_edu) / len(jd_edu) * 100) if jd_edu else 100

    # --- General word overlap (content relevance) ---
    jd_tokens = extract_word_tokens(jd_text)
    resume_tokens = extract_word_tokens(resume_text)
    overlap = jd_tokens & resume_tokens
    content_score = (len(overlap) / len(jd_tokens) * 100) if jd_tokens else 0

    # --- Experience level detection ---
    exp_match = detect_experience_match(resume_text, jd_text)

    # --- Weighted overall score ---
    overall = round(
        skill_score * 0.50 +
        edu_score * 0.15 +
        content_score * 0.25 +
        exp_match['score'] * 0.10,
        1
    )

    return {
        'overall_score': min(overall, 100),
        'skill_score': round(skill_score, 1),
        'education_score': round(edu_score, 1),
        'content_score': round(content_score, 1),
        'experience_score': exp_match['score'],
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'matched_education': matched_edu,
        'experience_note': exp_match['note'],
        'total_jd_keywords': len(jd_skills),
        'matched_count': len(matched_skills),
    }


def detect_experience_match(resume_text: str, jd_text: str) -> dict:
    """Detect if experience level in JD matches resume."""
    levels = {
        'senior': 80, 'lead': 80, 'principal': 90, 'director': 90,
        'manager': 75, 'junior': 60, 'intern': 50, 'associate': 65,
        'mid': 70, 'entry': 55,
    }
    jd_lower = jd_text.lower()
    resume_lower = resume_text.lower()

    for level, score in levels.items():
        if level in jd_lower:
            if level in resume_lower:
                return {'score': 100, 'note': f'Experience level "{level}" matches ✓'}
            else:
                return {'score': score, 'note': f'JD requires "{level}" experience — verify your resume reflects this.'}

    return {'score': 100, 'note': 'No specific experience level required.'}


def generate_suggestions(result: dict) -> list:
    """Generate actionable improvement suggestions."""
    suggestions = []

    if result['overall_score'] < 50:
        suggestions.append("⚠️ Low match — consider tailoring your resume significantly for this role.")

    if result['missing_skills']:
        top_missing = result['missing_skills'][:5]
        suggestions.append(f"🔧 Add these missing skills if applicable: {', '.join(top_missing)}")

    if result['skill_score'] < 60:
        suggestions.append("📌 Your technical skills section needs more alignment with the job description.")

    if result['content_score'] < 40:
        suggestions.append("📝 Use more keywords from the job description throughout your resume.")

    if result['education_score'] < 60:
        suggestions.append("🎓 Highlight your educational qualifications more clearly.")

    if result['overall_score'] >= 80:
        suggestions.append("🌟 Excellent match! Your resume is well-aligned with this job.")
    elif result['overall_score'] >= 60:
        suggestions.append("✅ Good match. A few tweaks can make your resume even stronger.")

    return suggestions


def get_rating(score: float) -> dict:
    """Return a label and color class for a given score."""
    if score >= 80:
        return {'label': 'Excellent', 'cls': 'excellent'}
    elif score >= 60:
        return {'label': 'Good', 'cls': 'good'}
    elif score >= 40:
        return {'label': 'Fair', 'cls': 'fair'}
    else:
        return {'label': 'Poor', 'cls': 'poor'}


def analyze_match(resume_text: str, jd_text: str) -> dict:
    """Main entry point: analyze resume vs job description."""
    result = compute_ats_score(resume_text, jd_text)
    suggestions = generate_suggestions(result)
    rating = get_rating(result['overall_score'])

    return {
        **result,
        'suggestions': suggestions,
        'rating': rating,
    }