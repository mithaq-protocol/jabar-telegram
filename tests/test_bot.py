import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
from bot import app, brain, mithaq, store

class FakeResp:
    def __init__(self,body): self.body=body
    def read(self): return json.dumps(self.body).encode()
    def __enter__(self): return self
    def __exit__(self,*a): pass

class BotTest(unittest.TestCase):
    def setUp(self):
        self.conn=store.db(":memory:"); self.sent=[]
        def opener(req,timeout=30):
            self.sent.append(json.loads(req.data.decode()))
            return FakeResp({"ok":True,"result":{}})
        self.opener=opener
    def upd(self,text,uid=1):
        return {"message":{"chat":{"id":99},"from":{"id":uid,"username":"mohf"},"text":text}}
    def run_cmd(self,text,uid=1,env=None):
        self.sent.clear()
        app.handle_update(self.upd(text,uid),conn=self.conn,token="TEST",opener=self.opener,env=env or {})
        return self.sent[-1]["text"] if self.sent else ""
    def test_start_help(self):
        self.assertIn("جبّار",self.run_cmd("/start"))
        self.assertIn("/mithaq",self.run_cmd("/help"))
    def test_ask_mock_honest(self):
        self.assertIn("غير موصول",self.run_cmd("/ask من أنت؟"))
    def test_mithaq_block_review_allow(self):
        self.assertIn("حظر",self.run_cmd("/mithaq 900 500 data 90"))
        self.assertIn("مراجعة",self.run_cmd("/mithaq 250 500 data"))
        self.assertIn("سماح",self.run_cmd("/mithaq 250 500 data 90"))
    def test_personas(self):
        self.assertIn("ليبي",self.run_cmd("/personas"))
        self.assertIn("✅",self.run_cmd("/persona_libyan"))
    def test_points_referral(self):
        self.run_cmd("/start",uid=1)
        self.run_cmd("/start 1",uid=2)
        p1=self.conn.execute("SELECT points FROM users WHERE id=1").fetchone()[0]
        p2=self.conn.execute("SELECT points FROM users WHERE id=2").fetchone()[0]
        self.assertGreaterEqual(p1,60); self.assertEqual(p2,30)
        self.assertIn("نقاطك",self.run_cmd("/points",uid=1))
    def test_vip_honest(self):
        self.assertIn("غير مفعّل",self.run_cmd("/vip"))
    def test_swarm_mock_breaks(self):
        self.assertIn("سرب",self.run_cmd("/swarm خطة"))
    def test_brain_configured(self):
        self.assertEqual(brain.configured({"GEMINI_API_KEY":"x"}),["gemini"])
        self.assertEqual(brain.configured({}),[])
    def test_risk_rules(self):
        self.assertEqual(mithaq.risk_check(10,5)["decision"],"block")
        self.assertEqual(mithaq.risk_check(10,50,trust=90)["decision"],"allow")
if __name__=="__main__": unittest.main()
