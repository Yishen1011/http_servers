import requests

from conftest import ML_URL

def post_score(text: str) -> requests.Response:
    return requests.post(f"{ML_URL}/score", json={"text": text}, timeout=2)

def score(text: str) -> float:
    r = post_score(text)
    assert r.status_code == 200, r.text
    return r.json()["spam"]
    
def test_ml_healthz():
    r = requests.get(f"{ML_URL}/healthz", timeout=2)
    assert r.status_code == 200, r.text
    assert r.json() == {"status": "ok"}

def test_spammy_scores_higher_than_normal():
    spam = score("Sign up with email in this website www.getfreecar.com to get free car!")
    ham = score("Today, I am feeling excited for my big job interview!")
    assert spam - ham > 0.2, f"model can't separate spam from ham: spam={spam} ham={ham}"

def test_score_is_a_probability():
    p = score("Sign up with email in this website www.getfreecar.com to get free car!")
    assert 0 <= p <= 1, f"score out of range: {p}"

def test_empty_text_rejected():
    r = post_score("")
    assert r.status_code == 422, r.text

def test_whitespace_text_rejected():
    r = post_score("     ")
    assert r.status_code == 422, r.text

def test_max_length_text_accepted():
    r = post_score("a" * 140)
    assert r.status_code == 200, r.text

def test_too_long_text_rejected():
    r = post_score("a" * 141)
    assert r.status_code == 422, r.text
