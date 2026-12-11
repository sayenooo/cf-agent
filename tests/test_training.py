import unittest
from unittest.mock import patch
from cf_agent.training import summarize,recommend,training_report,history

def p(cid,index="A",rating=800,tags=("math",)):
    return {"contestId":cid,"index":index,"rating":rating,"tags":list(tags),"name":f"Problem {cid}{index}"}

def s(i,problem,verdict):
    return {"id":i,"problem":problem,"verdict":verdict,"creationTimeSeconds":1700000000+i}

class TrainingTests(unittest.TestCase):
    def test_unique_and_pending(self):
        a=p(1)
        r,solved,attempted=summarize({"handle":"dearsaya"},[s(1,a,"WRONG_ANSWER"),s(2,a,"OK"),s(3,a,"OK"),s(4,p(2),"TESTING")],[],True)
        self.assertEqual((r["distinct_attempted"],r["distinct_solved"],r["accepted_submissions"]),(1,1,2))
        self.assertEqual(r["topics"][0]["unresolved"],0)
        self.assertIsNone(r["rating"])

    def test_topic_evidence(self):
        subs=[s(i,p(i),"WRONG_ANSWER") for i in range(1,4)]
        r,_,_=summarize({"handle":"dearsaya"},subs,[],True)
        self.assertEqual(r["focus_topics"],["math"])
        self.assertEqual(r["topics"][0]["unresolved"],3)

    def test_recommendation_exclusions(self):
        r,solved,attempted=summarize({"handle":"dearsaya"},[s(1,p(1),"OK"),s(2,p(2),"WRONG_ANSWER")],[],True)
        pool=[p(1),p(2),p(3),p(4,tags=("interactive",)),p(5,rating=2000),p(6),p(6)]
        target,items=recommend(r,solved,attempted,pool,{1,2,4,5,6})
        self.assertEqual(target,800)
        self.assertEqual([i["id"] for i in items],["2A","6A"])
        self.assertTrue(items[0]["previously_attempted"])

    def test_empty_account(self):
        def fetch(method,**params):
            return {"user.info":[{"handle":"dearsaya"}],"user.status":[],"user.rating":[]}[method]
        r=training_report(fetch=fetch,load_catalog=lambda:([p(1)],{1}))
        self.assertEqual(r["submissions"],0)
        self.assertEqual(r["target_rating"],800)
        self.assertEqual(r["focus_topics"],[])
        self.assertEqual(len(r["recommendations"]),1)

    def test_pagination_bound(self):
        with patch("cf_agent.training.PAGE",2),patch("cf_agent.training.MAX_PAGES",2):
            rows,complete=history("dearsaya",lambda *a,**kw:[s(kw["from"],p(1),"OK"),s(kw["from"]+1,p(2),"OK")])
            self.assertFalse(complete)
            self.assertEqual(len(rows),4)

    def test_invalid_handle(self):
        with self.assertRaises(ValueError):
            training_report("https://evil.test")

    def test_topic_filter(self):
        r,solved,attempted=summarize({"handle":"dearsaya"},[],[],True)
        _,items=recommend(r,solved,attempted,[p(1),p(2,tags=("graphs",))],{1,2},topic="graphs")
        self.assertEqual([x["id"] for x in items],["2A"])
