"""Per-study request budget; local conservative estimate, not provider billing."""
import json
from decimal import Decimal
from pathlib import Path

class BudgetExceeded(RuntimeError):
    pass

def money(x):
    try:
        d=Decimal(str(x))
    except Exception as e:
        raise ValueError("Invalid monetary amount") from e
    if not d.is_finite() or d<0:
        raise ValueError("Invalid monetary amount")
    return d

def positive(x,name):
    if type(x) is not int or x<=0:
        raise ValueError("Invalid "+name)
    return x

class Budget:
    def __init__(self,config,journal):
        self.max_calls=positive(config["max_calls"],"max_calls")
        self.max_tokens=positive(config["max_tokens"],"max_tokens")
        self.max_usd=money(config["max_usd"])
        self.input_cap=positive(config["reserve_input_tokens"],"reserve_input_tokens")
        self.output_cap=positive(config["max_output_tokens"],"max_output_tokens")
        self.rates={}
        for model,r in config["rates_per_million"].items():
            self.rates[model]=(money(r["input"]),money(r["output"]))
            if not all(self.rates[model]):
                raise ValueError("Supply positive verified rates")
        self.journal=Path(journal)
        self.calls=0
        self.tokens=0
        self.usd=Decimal(0)
        self.pending=None
        self.blocked=False
        # A fresh study is required: never reset a previous ledger.
        with self.journal.open("x",encoding="utf-8") as f:
            f.write(json.dumps({"event":"start","limits":config})+"\n")

    def cost(self,model,i,o):
        a,b=self.rates[model]
        return (a*i+b*o)/Decimal(1000000)

    def log(self,event):
        with self.journal.open("a",encoding="utf-8") as f:
            f.write(json.dumps(event)+"\n")
            f.flush()
            import os
            os.fsync(f.fileno())

    def reserve(self,model,request):
        if self.blocked or self.pending:
            raise BudgetExceeded("Previous request unresolved")
        if model not in self.rates:
            raise ValueError("No configured rate for model")
        # Bytes plus a margin are a conservative heuristic, not provider tokenization.
        size=len(json.dumps(request,ensure_ascii=False).encode("utf-8"))+1024
        if size>self.input_cap:
            raise BudgetExceeded("Request exceeds configured input reservation")
        tokens=self.input_cap+self.output_cap
        cost=self.cost(model,self.input_cap,self.output_cap)
        if self.calls+1>self.max_calls or self.tokens+tokens>self.max_tokens or self.usd+cost>self.max_usd:
            raise BudgetExceeded("Next reservation exceeds study budget")
        self.log({"event":"reserve","call":self.calls+1,"model":model,"tokens":tokens,"usd":str(cost)})
        self.calls+=1
        self.tokens+=tokens
        self.usd+=cost
        self.pending=(model,tokens,cost)

    def settle(self,usage):
        if not self.pending:
            raise RuntimeError("No pending request")
        model,reserved,cost=self.pending
        if usage is None:
            self.blocked=True
            self.log({"event":"unknown_usage","call":self.calls,"reserved_usd":str(cost)})
            raise BudgetExceeded("Missing usage: reservation retained; study stopped")
        i,o=usage["input_tokens"],usage["output_tokens"]
        total=usage["total_tokens"]
        if any(type(x) is not int or x<0 for x in (i,o,total)) or total!=i+o:
            self.blocked=True
            self.log({"event":"invalid_usage","call":self.calls})
            raise BudgetExceeded("Invalid usage: reservation retained")
        actual=self.cost(model,i,o)
        self.tokens+=total-reserved
        self.usd+=actual-cost
        self.log({"event":"settle","call":self.calls,"usage":usage,"usd":str(actual)})
        self.pending=None
        if i>self.input_cap or o>self.output_cap or self.tokens>self.max_tokens or self.usd>self.max_usd:
            self.blocked=True
            raise BudgetExceeded("Reported usage exceeded reservation; study stopped")

    def summary(self):
        return {"calls":self.calls,"accounted_tokens":self.tokens,"estimated_usd":str(self.usd),
                "unresolved_reservation":self.pending is not None,"blocked":self.blocked,
                "note":"Includes unresolved reservations. Configured standard token rates, not an invoice; no cache discounts."}
