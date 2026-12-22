import json, sys, unittest
sys.path.insert(0, "app")
import server

class FakeResp:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def read(self):
        return json.dumps({"model":"glm-4.7-flash",
          "choices":[{"message":{"content":"It worked."}}],
          "lightchain":{"job_id":"1","tx_hash":"0xabc","worker":"0xdef"}}).encode()

class T(unittest.TestCase):
    def test_modes(self):
        for m in ("transaction","error","contract"):
            msgs = server.build_prompt(m, "sample input")
            self.assertIn("sample input", msgs[1]["content"])
    def test_bad_mode(self):
        with self.assertRaises(ValueError): server.build_prompt("nope", "x")
    def test_empty(self):
        with self.assertRaises(ValueError): server.build_prompt("error", "  ")
    def test_too_long(self):
        with self.assertRaises(ValueError): server.build_prompt("error", "x"*12001)
    def test_contract_not_audit(self):
        self.assertIn("not an official audit", server.MODES["contract"])
    def test_wallet_mode(self):
        addr = "0x" + "11" * 20
        msgs = server.build_prompt("wallet", addr + " received 2 LCAI")
        self.assertIn(addr, msgs[1]["content"])
        self.assertIn("Never invent a balance", server.MODES["wallet"])
    def test_wallet_needs_address(self):
        with self.assertRaises(ValueError): server.build_prompt("wallet", "my wallet is empty")
        with self.assertRaises(ValueError): server.build_prompt("wallet", "0x1234")
    def test_call_api_proof(self):
        r = server.call_api(server.build_prompt("error","boom"), api_key="test", opener=lambda req,timeout: FakeResp())
        self.assertEqual(r["job_id"], "1"); self.assertEqual(r["tx_hash"], "0xabc")
    def test_no_key(self):
        with self.assertRaises(RuntimeError):
            server.call_api(server.build_prompt("error","boom"), api_key="")
if __name__ == "__main__": unittest.main()
