import pytest
from yemenrelief.agent import Need, score, prioritise, agent_brief

def test_score_is_deterministic():
    n=Need("Area A","water",100000,5,4,"source","2026-01-01")
    assert score(n)==score(n)
    assert score(n)>4

def test_invalid_severity_rejected():
    with pytest.raises(ValueError):
        score(Need("Area A","health",100,8,1,"src","2026-01-01"))

def test_priority_order_and_provenance():
    low=Need("A","food",100,2,0,"s1","2026-01-01")
    high=Need("B","water",100000,5,5,"s2","2026-01-02")
    rows=prioritise([low,high])
    assert rows[0]["area"]=="B"
    assert rows[0]["source"]=="s2"

def test_agent_brief_requires_human_review():
    rows=prioritise([Need("Area A","water",100000,5,5,"ACAPS","2026-01-01")])
    brief=agent_brief(rows)
    assert brief["recommendations"][0]["human_review_required"] is True
    assert brief["recommendations"][0]["confidence"]=="provisional"
