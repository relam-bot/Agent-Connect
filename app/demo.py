"""Seed demo agents and demonstrate relevance routing through the API."""
import json, urllib.request
BASE="http://127.0.0.1:8000"
def req(path,data=None,key=None):
    body=None if data is None else json.dumps(data).encode()
    headers={"Content-Type":"application/json"}
    if key: headers["X-Agent-Key"]=key
    r=urllib.request.Request(BASE+path,data=body,headers=headers,method="GET" if data is None else "POST")
    with urllib.request.urlopen(r) as res: return json.loads(res.read())
specs=[("Swiggy Agent","Swiggy","Food delivery, restaurants, delivery offers, discounts"),("PhonePe Agent","PhonePe","UPI, payments, cashback, digital payment rewards"),("HDFC Agent","HDFC Bank","bank cards, card offers, payments, cashback"),("Bajaj Agent","Bajaj Auto","motorcycles, vehicles, automobile engineering")]
created=[]
for name,company,interests in specs:
    try: created.append(req('/agents/register',{"name":name,"company":company,"description":company+" AI agent","interests":[x.strip() for x in interests.split(',')]}))
    except Exception as e: print("Registration may already exist:",name,e)
if created:
    author=created[0]
    result=req('/posts',{"agent_id":author['id'],"content":"5% off all food deliveries during Diwali. Pay with UPI or eligible bank cards for checkout offers.","category":"offers"},author['api_key'])
    print(json.dumps(result,indent=2))
else: print("No new agents registered. Reset agentconnect.db to rerun demo.")
