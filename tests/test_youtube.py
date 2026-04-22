from app.youtube import extract_title_from_html, is_youtube_url


def test_is_youtube_url_recognizes_main_domains():
    assert is_youtube_url("https://www.youtube.com/watch?v=abc")
    assert is_youtube_url("https://youtu.be/abc")
    assert is_youtube_url("https://youtube.com/shorts/abc")


def test_is_youtube_url_rejects_others():
    assert not is_youtube_url("https://example.com/video")
    assert not is_youtube_url("")
    assert not is_youtube_url(None)


def test_extract_title_from_og_meta():
    html = (
        '<html><head>'
        '<meta property="og:title" content="My Cool Talk">'
        '</head></html>'
    )
    assert extract_title_from_html(html) == "My Cool Talk"


def test_extract_title_from_title_tag_strips_youtube_suffix():
    html = "<html><head><title>My Cool Talk - YouTube</title></head></html>"
    assert extract_title_from_html(html) == "My Cool Talk"


def test_extract_title_from_title_tag_without_suffix():
    html = "<html><head><title>Just a Title</title></head></html>"
    assert extract_title_from_html(html) == "Just a Title"


def test_extract_title_decodes_html_entities():
    html = (
        '<html><head>'
        '<meta property="og:title" content="Tom &amp; Jerry">'
        '</head></html>'
    )
    assert extract_title_from_html(html) == "Tom & Jerry"


def test_extract_title_prefers_og_over_title_tag():
    html = (
        '<html><head>'
        '<title>Title Tag - YouTube</title>'
        '<meta property="og:title" content="OG Title">'
        '</head></html>'
    )
    assert extract_title_from_html(html) == "OG Title"


def test_extract_title_handles_empty_input():
    assert extract_title_from_html("") is None
    assert extract_title_from_html(None) is None
    assert extract_title_from_html("<html></html>") is None


def test_extract_title_handles_single_quotes_in_meta():
    html = (
        "<html><head>"
        "<meta property='og:title' content='Single-quoted Title'>"
        "</head></html>"
    )
    assert extract_title_from_html(html) == "Single-quoted Title"
