"""
SmartHire - AI Matching Engine
Uses TF-IDF (scikit-learn) + Cosine Similarity.
Uses NLTK for better tokenisation/stop-words if available;
falls back to a built-in list otherwise -- so the app works
as soon as scikit-learn is installed, even before NLTK data downloads.
"""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ── Minimal English stop-word list (always available) ────────────────────────
_FALLBACK_STOPS = {
    'i','me','my','myself','we','our','ours','ourselves','you','your','yours',
    'yourself','he','him','his','himself','she','her','hers','herself','it',
    'its','itself','they','them','their','theirs','themselves','what','which',
    'who','whom','this','that','these','those','am','is','are','was','were',
    'be','been','being','have','has','had','having','do','does','did','doing',
    'a','an','the','and','but','if','or','because','as','until','while','of',
    'at','by','for','with','about','against','between','into','through',
    'during','before','after','above','below','to','from','up','down','in',
    'out','on','off','over','under','again','further','then','once','here',
    'there','when','where','why','how','all','both','each','few','more','most',
    'other','some','such','no','nor','not','only','own','same','so','than',
    'too','very','s','t','can','will','just','don','should','now','d','ll',
    'm','o','re','ve','y','ain','aren','couldn','didn','doesn','hadn','hasn',
    'haven','isn','ma','mightn','mustn','needn','shan','shouldn','wasn',
    'weren','won','wouldn','work','working','experience','years','year',
}


def _get_stop_words():
    """Return NLTK stop words if available, else the built-in set."""
    try:
        import nltk
        # Try to download quietly if missing
        for path, pkg in [('corpora/stopwords','stopwords'),
                          ('tokenizers/punkt','punkt'),
                          ('tokenizers/punkt_tab','punkt_tab')]:
            try:
                nltk.data.find(path)
            except LookupError:
                nltk.download(pkg, quiet=True)
        from nltk.corpus import stopwords
        return set(stopwords.words('english'))
    except Exception:
        return _FALLBACK_STOPS


def _tokenize(text):
    """Tokenize with NLTK if available, else split on whitespace."""
    try:
        import nltk
        from nltk.tokenize import word_tokenize
        return word_tokenize(text)
    except Exception:
        return text.split()


# ── Skills database ───────────────────────────────────────────────────────────
SKILL_KEYWORDS = [
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php',
    'ruby', 'swift', 'kotlin', 'golang', 'rust', 'scala', 'matlab', 'r',
    'django', 'flask', 'fastapi', 'react', 'angular', 'vue', 'nodejs',
    'express', 'spring', 'laravel', 'rails', 'jquery',
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'sqlite',
    'oracle', 'cassandra', 'firebase', 'nosql', 'database',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins',
    'git', 'github', 'gitlab', 'terraform', 'ansible', 'linux',
    'machine learning', 'deep learning', 'tensorflow', 'pytorch',
    'scikit-learn', 'pandas', 'numpy', 'keras', 'nlp', 'computer vision',
    'data analysis', 'statistics', 'tableau', 'power bi',
    'android', 'ios', 'flutter', 'react native',
    'rest api', 'graphql', 'microservices', 'agile', 'scrum',
    'html', 'css', 'bootstrap', 'tailwind', 'excel', 'api',
    'communication', 'leadership', 'teamwork', 'problem solving', 'management',
]


# ── Matcher class ─────────────────────────────────────────────────────────────
class JobMatcher:

    def __init__(self):
        self._stop_words = None  # lazy-load

    @property
    def stop_words(self):
        if self._stop_words is None:
            self._stop_words = _get_stop_words()
        return self._stop_words

    def preprocess_text(self, text):
        """Lowercase → strip non-letters → tokenise → remove stop words."""
        text = text.lower()
        text = re.sub(r'[^a-z\s]', ' ', text)
        tokens = _tokenize(text)
        tokens = [w for w in tokens if w not in self.stop_words and len(w) > 2]
        return ' '.join(tokens)

    def extract_skills(self, text):
        """Return sorted list of recognised skills present in the text."""
        text_lower = text.lower()
        found = [skill.title() for skill in SKILL_KEYWORDS if skill in text_lower]
        return sorted(set(found))

    def calculate_match_score(self, cv_text, job_text):
        """
        Match a CV against a job description and return 0-100%.

        Algorithm:
          1. Clean & tokenise both texts
          2. Build TF-IDF vectors  (important words get higher weights)
          3. Compute Cosine Similarity  (angle between the two vectors)
          4. Multiply by 100 → percentage
        """
        cv_clean  = self.preprocess_text(cv_text)
        job_clean = self.preprocess_text(job_text)
        if not cv_clean.strip() or not job_clean.strip():
            return 0.0
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform([cv_clean, job_clean])
        score  = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(score * 100, 2)

    def rank_candidates(self, candidates, job_text):
        """Sort candidates by match score (highest first)."""
        results = []
        for c in candidates:
            score = self.calculate_match_score(c['cv_text'], job_text)
            results.append({**c, 'score': score})
        return sorted(results, key=lambda x: x['score'], reverse=True)

    def suggest_improvements(self, cv_text, job_text):
        """Identify missing skills and give a recommendation."""
        cv_skills  = {s.lower() for s in self.extract_skills(cv_text)}
        job_skills = {s.lower() for s in self.extract_skills(job_text)}
        missing    = job_skills - cv_skills
        common     = cv_skills  & job_skills
        pct = round(len(common) / len(job_skills) * 100, 1) if job_skills else 0
        tip = (f"Consider adding: {', '.join(s.title() for s in list(missing)[:5])}"
               if missing else "Your CV matches the job requirements well!")
        return {
            'missing_skills':  sorted(list(missing)),
            'common_skills':   sorted(list(common)),
            'skill_match_pct': pct,
            'recommendation':  tip,
        }
