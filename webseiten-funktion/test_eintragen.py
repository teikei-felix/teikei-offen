from eintragen import zaehlen, zusammen


def ort(*b, **k):
    return dict(name="x", seiten=3, befunde={"u": [dict(art=a, was=w) for a, w in b]} if b else {}, **k)


def test_seit_bleibt_und_behobenes_faellt_weg():
    alt = zusammen({}, dict(von="1", orte=dict(wiki=ort(("link", "a"), ("bild", "b")))))
    neu = zusammen(alt, dict(von="2", orte=dict(wiki=ort(("link", "a"), ("link", "c")))))
    assert [(b["was"], b["seit"]) for b in neu["orte"]["wiki"]["befunde"]["u"]] == [("a", "1"), ("c", "2")]
    assert zaehlen(neu["orte"]["wiki"]) == [3, 2, 0]


def test_abbruch_loescht_den_alten_stand_nicht():
    alt = zusammen({}, dict(von="1", orte=dict(de=ort(("link", "a")))))
    neu = zusammen(alt, dict(von="2", orte=dict(de=ort(abgebrochen="Netz"))))
    assert neu["orte"]["de"]["befunde"] and neu["orte"]["de"]["abgebrochen"] == "Netz"
