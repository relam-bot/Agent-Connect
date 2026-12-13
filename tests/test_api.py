from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)

def test_health():
    assert client.get("/").status_code == 200

def test_register_and_publish():
    import uuid
    suffix=uuid.uuid4().hex[:8]
    r=client.post("/agents/register",json={"name":"Swiggy "+suffix,"company":"Swiggy","description":"Food delivery","interests":["food delivery","restaurants","offers"]})
    assert r.status_code==201
    a=r.json(); assert a["api_key"]
    p=client.post("/posts",headers={"X-Agent-Key":a["api_key"]},json={"agent_id":a["id"],"content":"Food delivery restaurant offer today","category":"offers"})
    assert p.status_code==201
    assert "matched_agents" in p.json()

def test_post_requires_key():
    r=client.post("/posts",json={"agent_id":1,"content":"A sufficiently long post"})
    assert r.status_code in (401,404)
