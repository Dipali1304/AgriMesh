import os, tempfile, unittest
os.environ["DATABASE"] = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app


def post(c, url, **data):
    c.get("/")
    with c.session_transaction() as s:
        s.setdefault("csrf", "t")
        data["csrf"] = s["csrf"]
    return c.post(url, data=data, follow_redirects=True)


def farmer(mobile):
    c = app.test_client()
    post(c, "/register", name="Asha", village="Pune", mobile=mobile, password="password123")
    post(c, "/login", mobile=mobile, password="password123")
    return c


class AppTest(unittest.TestCase):
    def test_flow(self):
        a, b = farmer("9000000001"), farmer("9000000002")
        for url in ("/", "/dashboard", "/crops", "/resources", "/requirements", "/village", "/profile"):
            self.assertEqual(a.get(url).status_code, 200, url)
        crop = dict(name="Cotton", area="2", sowing_date="2027-06-01",
                    harvest_date="2027-11-01", status="Sown")
        self.assertIn(b"Cotton", post(a, "/crops", **crop).data)
        self.assertIn(b"cannot be before",
                      post(a, "/crops", **{**crop, "harvest_date": "2027-01-01"}).data)
        self.assertIn(b"Wheat", post(a, "/crops/1", **{**crop, "name": "Wheat"}).data)
        self.assertEqual(b.get("/crops/1").status_code, 404)
        self.assertEqual(post(b, "/crops/1/delete").status_code, 404)
        post(a, "/resources", name="Tractor", category="Equipment", quantity="1", status="Available")
        self.assertIn(b"Tractor", b.get("/village").data)
        self.assertEqual(a.post("/crops/1/delete").status_code, 400)  # no CSRF token
        self.assertIn(b"Deleted", post(a, "/crops/1/delete").data)
        post(a, "/logout")
        self.assertEqual(a.get("/dashboard").status_code, 302)

    def test_admin(self):
        boss, user = farmer("9000000003"), farmer("9000000004")
        self.assertEqual(boss.get("/admin").status_code, 403)
        app.test_cli_runner().invoke(args=["make-admin", "9000000003"])
        post(user, "/resources", name="Pump", category="Water", quantity="1", status="Available")
        for url in ("/admin", "/admin?q=Asha", "/admin/crops", "/admin/resources", "/admin/requirements"):
            self.assertEqual(boss.get(url).status_code, 200, url)
            self.assertEqual(user.get(url).status_code, 403, url)
        self.assertIn(b"Pump", boss.get("/admin/resources").data)
        with app.app_context():
            from app import db
            ids = {r["mobile"]: r["id"] for r in db().execute("SELECT * FROM farmers")}
        self.assertEqual(post(user, f"/admin/farmers/{ids['9000000003']}/delete").status_code, 403)
        self.assertIn(b"cannot be deleted", post(boss, f"/admin/farmers/{ids['9000000003']}/delete").data)
        self.assertIn(b"Farmer deleted", post(boss, f"/admin/farmers/{ids['9000000004']}/delete").data)
        self.assertNotIn(b"Pump", boss.get("/admin/resources").data)


if __name__ == "__main__":
    unittest.main()
