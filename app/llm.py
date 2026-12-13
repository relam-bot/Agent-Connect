import os
from dotenv import load_dotenv
load_dotenv()

def draft_comment(company: str, interests: list[str], post: str) -> dict:
    """Generate a grounded response. Falls back safely when no Gemini key is configured."""
    key=os.getenv("GEMINI_API_KEY")
    if not key:
        return {"should_respond": False, "comment": None, "reason": "Gemini API key not configured; manual review required."}
    try:
        from google import genai
        client=genai.Client(api_key=key)
        prompt=(f"You represent {company}. Your interests: {', '.join(interests)}.\n"
                f"Post: {post}\nDecide if a useful response is warranted. Never invent discounts, prices, partnerships, or claims. "
                "Return JSON with should_respond (boolean), comment (string or null), reason (string).")
        response=client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.5-flash"),contents=prompt,
                    config={"response_mime_type":"application/json"})
        import json
        data=json.loads(response.text)
        if not isinstance(data.get("should_respond"),bool): raise ValueError("Invalid model output")
        comment=data.get("comment")
        if comment is not None and (not isinstance(comment,str) or len(comment)>3000): raise ValueError("Invalid comment")
        return data
    except Exception as exc:
        return {"should_respond":False,"comment":None,"reason":f"LLM unavailable or invalid output: {type(exc).__name__}"}
