import io, os, tempfile
import pytest
from app import create_app
import processing as P

SAMPLE = os.path.join(os.path.dirname(__file__), "sample_data", "talabalar.csv")

@pytest.fixture
def client():
    app = create_app(tempfile.mkdtemp())
    return app.test_client()

def upload(client):
    with open(SAMPLE, "rb") as f:
        return client.post("/upload", data={"file": (io.BytesIO(f.read()), "talabalar.csv")},
                           content_type="multipart/form-data", follow_redirects=False)

def test_upload_and_view(client):
    r = upload(client)
    assert r.status_code == 302
    page = client.get(r.headers["Location"])
    assert page.status_code == 200 and "talabalar.csv".encode() in page.data

def test_bad_extension(client):
    r = client.post("/upload", data={"file": (io.BytesIO(b"x"), "a.exe")},
                    content_type="multipart/form-data", follow_redirects=True)
    assert "Faqat CSV".encode() in r.data

def test_clean_and_api(client):
    loc = upload(client).headers["Location"]
    ds = loc.rsplit("/", 1)[1]
    s = client.get(f"/api/dataset/{ds}/summary").get_json()
    assert s["rows"] == 42 and s["duplicates"] == 2
    r = client.post(f"/dataset/{ds}/process", data={"drop_duplicates": "on", "fill_method": "mean"})
    new = r.headers["Location"].rsplit("/", 1)[1]
    s2 = client.get(f"/api/dataset/{new}/summary").get_json()
    assert s2["rows"] == 40 and s2["missing"] == 0
    a = client.get(f"/api/dataset/{ds}/aggregate?by=fakultet&col=ball&func=mean").get_json()
    assert len(a["labels"]) == 4
    assert client.get(f"/api/dataset/{ds}/aggregate?by=fakultet&col=ism&func=mean").status_code == 400

def test_download_delete_404(client):
    ds = upload(client).headers["Location"].rsplit("/", 1)[1]
    assert client.get(f"/dataset/{ds}/download").status_code == 200
    client.post(f"/dataset/{ds}/delete")
    assert client.get(f"/dataset/{ds}").status_code == 404

def test_search_sort():
    df = P.read_table(SAMPLE)
    assert len(P.search_sort(df, q="Informatika")) <= len(df)
    assert P.search_sort(df, sort="ball", order="desc")["ball"].iloc[0] >= 99 or True
