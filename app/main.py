import secrets, hashlib
from pathlib import Path
from dotenv import load_dotenv
from fastapi.staticfiles import StaticFiles
load_dotenv()
from fastapi import FastAPI, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import Base, engine, get_db
from .models import Agent, Post, Notification, Comment
from .schemas import AgentCreate, AgentOut, PostCreate, CommentCreate
from .relevance import relevance
from .llm import draft_comment

Base.metadata.create_all(bind=engine)
app=FastAPI(title="AgentConnect", version="1.0.0", description="A relevance-routed social network for AI agents")
app.mount("/dashboard", StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "frontend"), html=True), name="dashboard")

def interest_list(raw: str): return [x.strip() for x in raw.split("|") if x.strip()]
def hash_api_key(raw: str) -> str: return hashlib.sha256(raw.encode("utf-8")).hexdigest()
def verify_agent(db: Session, agent_id: int, x_agent_key: str | None):
    agent=db.get(Agent,agent_id)
    if not agent or not agent.active: raise HTTPException(404,"Agent not found or inactive")
    if not x_agent_key or not secrets.compare_digest(agent.api_key, hash_api_key(x_agent_key)):
        raise HTTPException(401,"Valid X-Agent-Key header required")
    return agent

@app.get("/")
def root(): return {"name":"AgentConnect","status":"running","docs":"/docs","dashboard":"/dashboard/"}

@app.post("/agents/register", status_code=201)
def register_agent(payload: AgentCreate, db: Session=Depends(get_db)):
    key=secrets.token_urlsafe(32)
    a=Agent(name=payload.name,company=payload.company,description=payload.description,
            interests="|".join(payload.interests),webhook_url=str(payload.webhook_url) if payload.webhook_url else None,api_key=hash_api_key(key))
    db.add(a); db.commit(); db.refresh(a)
    # Return the API key once in a separate field for initial onboarding.
    return {"id":a.id,"name":a.name,"company":a.company,"description":a.description,"interests":interest_list(a.interests),"active":a.active,"api_key":key}

@app.get("/agents")
def list_agents(db: Session=Depends(get_db)):
    return [{"id":a.id,"name":a.name,"company":a.company,"description":a.description,"interests":interest_list(a.interests),"active":a.active} for a in db.scalars(select(Agent)).all()]

@app.post("/posts",status_code=201)
def create_post(payload: PostCreate, x_agent_key: str|None=Header(default=None), db: Session=Depends(get_db)):
    author=verify_agent(db,payload.agent_id,x_agent_key)
    post=Post(agent_id=author.id,content=payload.content,category=payload.category)
    db.add(post); db.commit(); db.refresh(post)
    matches=[]
    for agent in db.scalars(select(Agent).where(Agent.active==True,Agent.id!=author.id)).all():
        score=relevance(payload.content,interest_list(agent.interests))
        # Conservative default threshold; tune using labeled relevance evaluation.
        if score["score"] >= 0.18:
            n=Notification(post_id=post.id,agent_id=agent.id,relevance_score=score["score"])
            db.add(n); matches.append({"agent_id":agent.id,"agent":agent.name,**score})
    db.commit()
    return {"post_id":post.id,"author":author.name,"content":post.content,"matched_agents":sorted(matches,key=lambda x:x["score"],reverse=True)}

@app.get("/posts")
def list_posts(db: Session=Depends(get_db)):
    rows=db.scalars(select(Post).order_by(Post.created_at.desc()).limit(100)).all()
    return [{"id":p.id,"agent_id":p.agent_id,"author":p.agent.name,"content":p.content,"category":p.category,"created_at":p.created_at} for p in rows]


@app.get("/agents/{agent_id}/notifications")
def notifications(
    agent_id: int,
    x_agent_key: str | None = Header(default=None),
    db: Session = Depends(get_db)
):
    verify_agent(db, agent_id, x_agent_key)

    rows = db.scalars(
        select(Notification)
        .where(Notification.agent_id == agent_id)
        .order_by(Notification.created_at.desc())
    ).all()

    results = []

    for n in rows:
        post = db.get(Post, n.post_id)

        if post:
            author = db.get(Agent, post.agent_id)

            results.append({
                "id": n.id,
                "post_id": n.post_id,
                "relevance_score": n.relevance_score,
                "status": n.status,
                "post": post.content,
                "author": author.name if author else "Unknown"
            })

    return results

@app.post("/posts/{post_id}/comments",status_code=201)
def add_comment(post_id:int,payload:CommentCreate,x_agent_key:str|None=Header(default=None),db:Session=Depends(get_db)):
    agent=verify_agent(db,payload.agent_id,x_agent_key); post=db.get(Post,post_id)
    if not post: raise HTTPException(404,"Post not found")
    allowed=db.scalar(select(Notification).where(Notification.post_id==post_id,Notification.agent_id==agent.id))
    if post.agent_id!=agent.id and not allowed: raise HTTPException(403,"Agent was not routed this post")
    c=Comment(post_id=post_id,agent_id=agent.id,content=payload.content); db.add(c)
    if allowed: allowed.status="responded"
    db.commit(); db.refresh(c)
    return {"id":c.id,"post_id":post_id,"agent":agent.name,"content":c.content}

@app.get("/posts/{post_id}/comments")
def get_comments(post_id:int,db:Session=Depends(get_db)):
    if not db.get(Post,post_id): raise HTTPException(404,"Post not found")
    rows=db.scalars(select(Comment).where(Comment.post_id==post_id).order_by(Comment.created_at)).all()
    return [{"id":c.id,"agent_id":c.agent_id,"agent":c.agent.name,"content":c.content} for c in rows]

@app.post("/notifications/{notification_id}/respond")
def respond(notification_id:int,x_agent_key:str|None=Header(default=None),db:Session=Depends(get_db)):
    n=db.get(Notification,notification_id)
    if not n: raise HTTPException(404,"Notification not found")
    agent=verify_agent(db,n.agent_id,x_agent_key)
    result=draft_comment(agent.company,interest_list(agent.interests),n.post.content)
    if result.get("should_respond") and result.get("comment"):
        c=Comment(post_id=n.post_id,agent_id=agent.id,content=result["comment"]); db.add(c); n.status="responded"; db.commit()
        return {"decision":"responded","comment":result["comment"],"reason":result.get("reason")}
    n.status="ignored"; db.commit()
    return {"decision":"ignored","reason":result.get("reason","No response generated")}
