from bibcheck import crossref
from bibcheck.parser import parse_bib

API = crossref.API

RESPONSES = {
    API + "10.1038/nature14539": (200, {"message": {"title": ["Deep learning"]}}),
    API + "10.48550/arxiv.1706.03762": (404, None),
    API + "10.48550/arxiv.1706.03762/agency": (
        200,
        {"message": {"agency": {"id": "datacite", "label": "DataCite"}}},
    ),
    API + "10.9999/fake": (404, None),
    API + "10.9999/fake/agency": (404, None),
}


def fake_get(url):
    return RESPONSES[url]


BIB = """
@article{lecun2015, title={Deep Learning}, doi={10.1038/nature14539}}
@article{wrongtitle, title={Attention is all you need}, doi={10.1038/nature14539}}
@misc{vaswani2017, title={Attention Is All You Need}, doi={10.48550/arXiv.1706.03762}}
@misc{fake, title={Nothing}, doi={https://doi.org/10.9999/FAKE}}
@misc{nodoi, title={No DOI here}}
"""


def test_online_check_codes():
    bib = parse_bib(BIB)
    issues = crossref.check([bib], crossref.Lookup(fake_get))
    assert sorted((i.code, i.key) for i in issues) == [("O501", "fake"), ("O502", "wrongtitle")]


def test_lookup_uses_and_writes_cache(tmp_path):
    calls = []

    def counting_get(url):
        calls.append(url)
        return fake_get(url)

    cache = tmp_path / "c.json"
    lk = crossref.Lookup(counting_get, cache)
    lk("10.1038/nature14539")
    lk("10.1038/nature14539")
    lk.save()
    assert len(calls) == 1
    lk2 = crossref.Lookup(lambda url: (_ for _ in ()).throw(AssertionError("no network")), cache)
    assert lk2("10.1038/nature14539")["title"] == "Deep learning"


def test_network_error_becomes_warning():
    def broken(url):
        raise OSError("offline")

    bib = parse_bib("@misc{a, title={T}, doi={10.1000/x}}")
    (issue,) = crossref.check([bib], crossref.Lookup(broken))
    assert issue.code == "O503" and "offline" in issue.message
