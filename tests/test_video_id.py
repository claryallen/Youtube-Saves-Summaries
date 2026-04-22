from app.parser import extract_video_id


def test_standard_watch_url():
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_youtu_be_short():
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_shorts_url():
    assert extract_video_id("https://www.youtube.com/shorts/abcdEFGH123") == "abcdEFGH123"


def test_embed_url():
    assert extract_video_id("https://www.youtube.com/embed/abcdEFGH123") == "abcdEFGH123"


def test_live_url():
    assert extract_video_id("https://www.youtube.com/live/abcdEFGH123") == "abcdEFGH123"


def test_v_param_with_other_params():
    url = "https://www.youtube.com/watch?list=PLxx&v=dQw4w9WgXcQ&t=5s"
    assert extract_video_id(url) == "dQw4w9WgXcQ"


def test_none_input_returns_none():
    assert extract_video_id(None) is None


def test_empty_string_returns_none():
    assert extract_video_id("") is None


def test_non_youtube_url_returns_none():
    assert extract_video_id("https://example.com/foo?v=dQw4w9WgXcQ") is None
