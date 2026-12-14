import os, time, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import cv2, numpy as np
from fastapi.testclient import TestClient
with patch.dict(os.environ,THERMAL_DB=":memory:"):
    import app

class Integration(unittest.TestCase):
    client=TestClient(app.app)
    def post(self,path,**kw):
        return self.client.post("/api/"+path,**kw)
    def current(self):
        return self.client.get("/api/state").json()
    def tearDown(self):
        self.post("stop")
    def test_live(self):
        def send():
            return self.post("frame",content=b"30,40\n42,100",headers={"content-type":"text/csv"})
        self.assertEqual(send().status_code,409)
        self.post("live")
        self.assertEqual(send().status_code,200)
        before=self.current()["alerts"]
        send()
        self.assertEqual(before,self.current()["alerts"])
        self.assertEqual(before[-1]["status"],"Critical")
        self.post("ack/"+str(before[-1]["id"]))
        self.assertTrue(self.current()["alerts"][-1]["ack"])
    def test_inputs(self):
        self.assertEqual(self.post("settings",json=dict(warning=90,critical=60,rise=5)).status_code,422)
        for bad in (b"NaN,2\n1,1",b"a",b"1,2"):
            self.assertEqual(self.post("upload",files={"file":("x.csv",bad)}).status_code,422)
        self.post("upload",files={"file":("x.csv",b"42,43\n43,44")})
        self.assertEqual(self.current()["latest"]["mean"],43)
        self.assertIn(b"CSV",self.client.get("/api/history.csv").content)
        self.assertTrue(self.client.get("/api/report.pdf").content.startswith(b"%PDF"))
    def test_samples(self):
        for name in ("healthy","corroded"):
            self.post("example/"+name)
            r=self.current()["latest"]
            self.assertIsNone(r["peak"])
            self.assertGreaterEqual(r["confidence"],.5)
            self.assertEqual(r["status"],"Review")
    def test_radiometry(self):
        for name, peak in [("healthy",73.2),("corroded",99.35)]:
            self.post("grid/"+name)
            self.assertEqual(self.current()["latest"]["peak"],peak)
            data=(app.ROOT/"ml"/"examples"/(name+".jpg")).read_bytes()
            r=self.post("upload?radiometric=true",files={"file":("sample.jpg",data)})
            self.assertEqual(r.status_code,200)
            self.assertEqual(self.current()["latest"]["peak"],peak)
            self.assertIsNone(self.current()["latest"]["confidence"])
    def test_replay(self):
        self.post("replay/CML")
        for _ in range(60):
            r=self.current()["latest"]
            if r and r["source"].endswith("CML"):
                break
            time.sleep(.05)
        self.assertTrue(r["source"].endswith("CML"))
        self.assertIsNotNone(r["peak"])
    def test_video(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"clip.avi"
            out=cv2.VideoWriter(str(p),cv2.VideoWriter_fourcc(*"MJPG"),8,(80,60))
            for i in range(8):
                out.write(np.full((60,80,3),i*20,np.uint8))
            out.release()
            self.post("upload",files={"file":("clip.avi",p.read_bytes())})
            for i in range(50):
                if not self.current()["running"]:break
                time.sleep(.05)
            self.assertFalse(self.current()["error"])
            self.assertIn("Video",self.current()["latest"]["source"])
            self.assertIsNone(self.current()["latest"]["peak"])
    def test_demo(self):
        for mode,status in [("normal","Normal"),("hot","Critical")]:
            self.post("demo?mode="+mode)
            for i in range(40):
                r=self.current()["latest"]
                if r and r["source"].endswith(mode):break
                time.sleep(.05)
            self.assertEqual(r["status"],status)
            self.post("stop")

    def test_library_frame_modes(self):
        self.assertEqual(self.post("data/unknown/analyze").status_code, 404)
        for mode in ("visual", "thermal"):
            result=self.post("data/FLIR0730/analyze?mode="+mode)
            self.assertEqual(result.status_code, 200)
            reading=self.current()["latest"]
            self.assertEqual(reading["file_id"], "FLIR0730")
            self.assertEqual(reading["peak"] is None, mode=="visual")
            self.assertEqual(reading["confidence"] is None, mode=="thermal")

    def test_roi(self):
        original=self.current()["settings"]
        try:
            self.assertEqual(self.post("settings",json={**original,"roi":"west"}).status_code,422)
            for roi,peak in [("left",22),("center",44),("right",88),("full",88)]:
                self.post("settings",json={**original,"roi":roi})
                data=b"10,20,30,40,50,60\n11,22,33,44,55,88"
                self.post("upload",files={"file":("x.csv",data)})
                self.assertEqual(self.current()["latest"]["peak"],peak)
                if roi!="full":
                    self.assertEqual(self.post("upload",files={"file":("x.csv",b"1,2\n3,4")}).status_code,422)
        finally:
            self.post("settings",json=original)

    def test_session_boundaries(self):
        self.post("grid/corroded")
        prev=self.current()["latest"]
        self.post("grid/healthy")
        cur=self.current()["latest"]
        self.assertNotEqual(cur["session"],prev["session"])
        run=self.client.get("/api/sessions").json()[0]
        self.assertEqual(run["frames"],1)
        self.assertTrue(run["ended"])
        self.assertEqual(run["peak"],cur["peak"])
        csv=self.client.get(f"/api/history.csv?session={run['id']}").text
        self.assertIn(cur["source"],csv)
        self.assertNotIn(prev["source"],csv)
        self.assertEqual(self.client.get("/api/history.csv?session=-1").status_code,404)

    def test_stale_source(self):
        self.post("grid/healthy")
        self.post("live")
        self.assertIsNone(self.current()["latest"])
        self.post("frame",content=b"30,40\n42,100",headers={"content-type":"text/csv"})
        self.assertIsNotNone(self.current()["latest"])
        with patch.object(app,"last_frame",time.monotonic()-6):
            self.assertTrue(self.current()["stale"])
            self.assertIsNone(self.current()["latest"])
            self.assertEqual(self.client.get("/api/report.pdf").status_code,409)

    def test_cancelled_worker(self):
        self.post("live")
        token=app.cancel
        self.post("grid/healthy")
        current=self.current()["latest"]["id"]
        self.assertFalse(app.record(np.zeros((4,4)), "Cancelled", token))
        self.assertEqual(self.current()["latest"]["id"], current)

    def test_input_limits(self):
        self.assertEqual(self.post("upload",files={"file":("test.xyz",b"1")}).status_code,415)
        self.assertEqual(self.post("upload",files={"file":("test.jpg",b"corrupt")}).status_code,422)
        with patch.object(app, "MAX_IMAGE", 3):
            self.assertEqual(self.post("upload",files={"file":("x.png",b"abcd")}).status_code,413)
        self.assertEqual(self.post("camera?index=90").status_code,422)
        self.assertEqual(self.post("ack/-1").status_code,404)

    def test_local_dashboard(self):
        self.assertEqual(self.post("stop",headers={"origin":"http://testserver"}).status_code,200)
        self.assertEqual(self.post("stop",headers={"origin":"https://example.org"}).status_code,403)
        self.assertEqual(self.client.get("/api/state",headers={"host":"example.org"}).status_code,400)
        self.assertEqual(self.client.get("/api/state").headers.get("cache-control"),"no-store")

    def test_report_series(self):
        self.post("live")
        for raw in (b"1,2\n3,4",b"2,3\n4,5"):
            self.post("frame",content=raw,headers={"content-type":"text/csv"})
        self.assertTrue(self.client.get("/api/report.pdf").content.startswith(b"%PDF"))

