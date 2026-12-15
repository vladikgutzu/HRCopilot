from app.api.routes.demo import CV_TEXT, INCOMING_FIXTURES, demo_pdf
from app.services.recruitment import extract_pdf_text


def test_demo_cv_is_a_readable_text_pdf() -> None:
    content = demo_pdf()

    assert content.startswith(b"%PDF-")
    assert "Playwright" in extract_pdf_text(content)
    assert "Ioana Rusu" in CV_TEXT


def test_demo_inbox_contains_distinct_sources_and_profiles() -> None:
    sources = {fixture["source"] for fixture in INCOMING_FIXTURES.values()}
    names = {fixture["name"] for fixture in INCOMING_FIXTURES.values()}

    assert sources == {"rabota_md_demo", "linkedin_demo", "email_demo"}
    assert names == {"Ioana Rusu", "Andrei Ceban", "Natalia Moraru"}
