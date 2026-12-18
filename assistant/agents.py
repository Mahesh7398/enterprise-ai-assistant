"""Bounded agent workflow with no arbitrary model-generated SQL."""
import re, json, sqlite3
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import urlopen

MONTHS={"january":1,"february":2,"march":3,"april":4,"may":5,"june":6,
        "july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

def route(question):
    q=question.lower()
    if re.search(r"\b(password|secret|credentials|raw customer|customer records|drop table|delete from|insert into|update table)\b",q):
        return "blocked"
    data=bool(re.search(r"\b(revenue|sales|orders|order count)\b",q))
    policy=bool(re.search(r"\b(policy|refund|support|escalat\w*|privacy|definition|define|mean)\b",q))
    if data and policy:
        return "both"
    if data:
        return "data"
    return "knowledge"

def parse_filters(question):
    q=question.lower()
    # Fail closed on unsupported time ranges, dimensions, non-demo years or comparisons.
    if re.search(r"\b(last|previous|next|quarter|yesterday|today|week|between|versus|vs|decline|growth|why|compare|top|highest|lowest|customer|customers|account|accounts|profit|margin|forecast)\b",q):
        raise ValueError("Supported: total revenue or orders filtered by one region, month and product. Comparisons and other metrics are not implemented.")
    years=re.findall(r"\b(20\d{2})\b",q)
    if any(y!="2025" for y in years):
        raise ValueError("Demo only contains 2025 data.")
    filters={}
    regions=[r for r in ("NA","APAC","EMEA") if re.search(r"\b"+r.lower()+r"\b",q)]
    products=[p for p in ("CRM","Analytics","Support") if re.search(r"\b"+p.lower()+r"\b",q)]
    if len(regions)>1 or len(products)>1:
        raise ValueError("Choose one region and one product.")
    if regions: filters["region"]=regions[0]
    if products: filters["product"]=products[0]
    dates=re.findall(r"\b2025-(\d{2})\b",q)
    named=[n for m,n in MONTHS.items() if re.search(r"\b"+m+r"\b",q)]
    if re.search(r"\b2025-\d{2}-\d{2}\b",q):
        raise ValueError("Use month granularity, not day.")
    numbers={int(x) for x in dates}|set(named)
    if len(numbers)>1 or any(not 1<=n<=12 for n in numbers):
        raise ValueError("Choose one valid month.")
    if numbers: filters["month"]=f"2025-{next(iter(numbers)):02d}"
    # Reject unrecognized explicit regions and product terms rather than silently broadening.
    if re.search(r"\b(region|product)\s+(?!na\b|apac\b|emea\b|crm\b|analytics\b|support\b)([a-z]+)\b",q):
        raise ValueError("Unknown region or product.")
    return filters

class RevenueClient:
    def get(self,filters):
        url="http://127.0.0.1:8001/revenue?"+urlencode(filters)
        with urlopen(url,timeout=8) as response:
            return json.load(response)

def data_agent(question,client):
    filters=parse_filters(question)
    report=client.get(filters)
    if not report["rows"]:
        return {"answer":"No matching revenue rows. This is not evidence of zero activity.","filters":filters}
    total=Decimal(report["total_revenue_cents"])/100
    return {"answer":f"Recorded revenue: USD {total:,.2f}; active orders: {report['total_orders']}.",
            "filters":filters,"source":"Revenue API /revenue","rows":report["rows"]}

def knowledge_agent(question,index,llm=None):
    hits=index.search(question)
    if not hits:
        return {"answer":"I could not find sufficient evidence in the demo knowledge base.","sources":[]}
    sources=[{"id":h["source"],"excerpt":h["text"],"score":round(h["score"],3)} for h in hits]
    answer=llm.answer(question,hits) if llm else "\n\n".join(f"[{h['source']}] {h['text']}" for h in hits)
    # Model output is draft text; returned source excerpts are authoritative.
    return {"answer":answer,"sources":sources,"mode":"local_llm_unverified" if llm else "extractive"}

def orchestrate(question,index,client,llm=None):
    intent=route(question)
    result={"route":intent,"data":None,"knowledge":None}
    if intent=="blocked":
        result["message"]="This assistant only supports aggregate read-only data and fictional policy documents."
        return result
    if intent in ("data","both"):
        try:
            result["data"]=data_agent(question,client)
        except ValueError as exc:
            result["data"]={"answer":str(exc)}
        except (OSError,KeyError):
            result["data"]={"answer":"Revenue service unavailable; no values were fabricated."}
    if intent in ("knowledge","both"):
        try:
            result["knowledge"]=knowledge_agent(question,index,llm)
        except (OSError,ValueError,sqlite3.Error):
            result["knowledge"]={"answer":"Knowledge service unavailable. Rebuild the index or check Ollama.","sources":[]}
    return result
