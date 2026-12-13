from app.relevance import keyword_score, relevance

def test_keyword_overlap_positive():
    assert keyword_score("UPI cashback payment", ["UPI", "cashback", "digital payments"]) > 0

def test_unrelated_low_score():
    result=relevance("motorcycle engine maintenance", ["UPI", "cashback", "digital payments"])
    assert result["score"] < 0.5

def test_result_is_bounded():
    score=relevance("food delivery discounts", ["food delivery", "discounts"])["score"]
    assert 0 <= score <= 1
