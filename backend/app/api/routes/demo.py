from datetime import UTC, datetime
from typing import TypedDict
from uuid import uuid4

import pymupdf
from fastapi import APIRouter, HTTPException

from app.ai.provider import get_provider
from app.api.dependencies import AppSettings, CsrfAuth, CurrentAuth, Db
from app.api.routes.recruitment import ensure_recruiter, vacancy_query
from app.core.config import Settings
from app.models import (
    Application,
    ApplicationEvent,
    ApplicationStage,
    Candidate,
    Vacancy,
    VacancyStatus,
)
from app.schemas.demo import IncomingCV, ProcessIncomingCV, ProcessIncomingResult
from app.services.audit import record_audit
from app.services.notification import notify
from app.services.recruitment import store_cv

router = APIRouter(tags=["demo"])


class IncomingFixture(TypedDict):
    source: str
    sender: str
    subject: str
    filename: str
    name: str
    email_prefix: str
    cv_text: str


CV_TEXT = """Ioana Rusu
Senior QA Engineer
Email: ioana.rusu@example.com
Phone: +373 60 123 456
Location: Chisinau, Moldova

Professional summary
QA Engineer with 5 years of experience in web and API testing for SaaS products.

Experience: Senior QA Engineer | FinCloud Systems | 2023-present
Built Playwright regression suites for critical payment flows and reduced manual regression time.
Tested REST API integrations with Postman and documented defects in Jira.

Experience: QA Engineer | MarketSoft | 2020-2023
Created test plans, SQL data checks and release reports in an Agile product team.

Skills: QA, Playwright, REST API, Postman, SQL, Jira, Git, Agile.
Education: BSc Software Engineering, Technical University of Moldova, 2020
Languages: Romanian, English B2, Russian.
"""

INCOMING_FIXTURES: dict[str, IncomingFixture] = {
    "rabota-md-qa-001": {
        "source": "rabota_md_demo",
        "sender": "Rabota.md · profil candidat #48219",
        "subject": "Candidatură Senior QA Engineer — Ioana Rusu",
        "filename": "CV_Ioana_Rusu_QA.pdf",
        "name": "Ioana Rusu",
        "email_prefix": "ioana.rusu",
        "cv_text": CV_TEXT,
    },
    "linkedin-fe-002": {
        "source": "linkedin_demo",
        "sender": "LinkedIn Jobs · profil candidat #73904",
        "subject": "Candidatură Frontend Developer — Andrei Ceban",
        "filename": "CV_Andrei_Ceban_Frontend.pdf",
        "name": "Andrei Ceban",
        "email_prefix": "andrei.ceban",
        "cv_text": """Andrei Ceban
Frontend Developer
Email: andrei.ceban@example.com
Phone: +373 60 222 333
Location: Balti, Moldova

Professional summary
Frontend Developer with 4 years of experience building accessible web applications.

Experience: Frontend Developer | Commerce Lab | 2022-present
Built React and TypeScript interfaces, reusable component libraries and Playwright tests.

Experience: Junior Web Developer | Digital North | 2020-2022
Implemented responsive pages, REST API integrations and accessibility improvements.

Skills: React, TypeScript, JavaScript, HTML, CSS, REST API, Playwright, Git.
Education: BSc Computer Science, Alecu Russo University, 2020
Languages: Romanian, English B2, Russian.
""",
    },
    "career-data-003": {
        "source": "email_demo",
        "sender": "careers@company.example",
        "subject": "Aplicare Data Analyst — Natalia Moraru",
        "filename": "CV_Natalia_Moraru_Data.pdf",
        "name": "Natalia Moraru",
        "email_prefix": "natalia.moraru",
        "cv_text": """Natalia Moraru
Data Analyst
Email: natalia.moraru@example.com
Phone: +373 60 444 555
Location: Chisinau, Moldova

Professional summary
Data Analyst with 3 years of experience in operational reporting and product analytics.

Experience: Data Analyst | Retail Metrics | 2023-present
Built SQL reporting datasets and Power BI dashboards for sales and inventory teams.

Experience: Reporting Specialist | Logistics Group | 2021-2023
Automated Excel reports and validated monthly operational indicators.

Skills: SQL, Power BI, Excel, Python, Data visualization, Statistics.
Education: MSc Applied Economics, Academy of Economic Studies of Moldova, 2021
Languages: Romanian, English B2.
""",
    },
}


def ensure_demo(settings: Settings) -> None:
    if settings.app_env == "production":
        raise HTTPException(404, "Not found")


def demo_pdf(text: str = CV_TEXT) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_textbox((60, 60, 535, 780), text, fontsize=11, lineheight=1.4)
    content = document.tobytes()
    document.close()
    return content


@router.get("/demo/incoming-applications", response_model=list[IncomingCV])
def incoming(auth: CurrentAuth, settings: AppSettings) -> list[IncomingCV]:
    ensure_demo(settings)
    ensure_recruiter(auth)
    received_at = datetime.now(UTC)
    return [
        IncomingCV(
            id=incoming_id,
            source=fixture["source"],
            sender=fixture["sender"],
            subject=fixture["subject"],
            filename=fixture["filename"],
            received_at=received_at,
            status="unprocessed",
        )
        for incoming_id, fixture in INCOMING_FIXTURES.items()
    ]


@router.post(
    "/demo/incoming-applications/{incoming_id}/process",
    response_model=ProcessIncomingResult,
)
def process_incoming(
    incoming_id: str,
    payload: ProcessIncomingCV,
    auth: CsrfAuth,
    db: Db,
    settings: AppSettings,
) -> ProcessIncomingResult:
    ensure_demo(settings)
    ensure_recruiter(auth)
    fixture = INCOMING_FIXTURES.get(incoming_id)
    if not fixture:
        raise HTTPException(404, "Incoming application not found")
    if not payload.confirmed_notice:
        raise HTTPException(422, "Explicit demo processing confirmation is required")
    vacancy = db.scalar(vacancy_query(auth).where(Vacancy.id == payload.vacancy_id))
    if not vacancy or vacancy.status != VacancyStatus.OPEN:
        raise HTTPException(409, "Select an accessible open vacancy")
    provider = get_provider(settings)
    facts = provider.extract(fixture["cv_text"], vacancy.required_skills)
    token = uuid4().hex[:10]
    candidate = Candidate(
        name=f"{fixture['name']} {token[-4:].upper()}",
        contact_email=f"{fixture['email_prefix']}.{token}@example.com",
        created_by_id=auth.user.id,
        protected_cv_key=store_cv(demo_pdf(fixture["cv_text"]), settings.upload_dir),
        cv_filename=fixture["filename"],
        cv_text=fixture["cv_text"],
        professional_facts=facts.model_dump(),
        processing_notice_accepted_at=datetime.now(UTC),
    )
    db.add(candidate)
    db.flush()
    application = Application(
        candidate_id=candidate.id,
        vacancy_id=vacancy.id,
        stage=ApplicationStage.APPLIED,
        notes=f"Imported from simulated {fixture['source']} connector; requires human review.",
    )
    db.add(application)
    db.flush()
    db.add(
        ApplicationEvent(
            application_id=application.id,
            actor_id=auth.user.id,
            from_stage=None,
            to_stage=ApplicationStage.APPLIED,
            note=f"Demo {fixture['source']} import confirmed by recruiter",
            created_at=datetime.now(UTC),
        )
    )
    notify(
        db,
        vacancy.owner_id,
        "recruitment",
        "application.imported_from_demo_email",
        "application",
        application.id,
        f"demo-email-import:{application.id}",
    )
    record_audit(
        db,
        action="application.demo_email_imported",
        entity_type="application",
        actor_id=auth.user.id,
        entity_id=application.id,
        metadata={"source": fixture["source"], "ai_mode": provider.mode},
    )
    db.commit()
    db.refresh(candidate)
    db.refresh(application)
    return ProcessIncomingResult(
        candidate=candidate,
        application=application,
        ai_mode=provider.mode,
        extracted_fact_count=len(facts.skills) + len(facts.requirements),
    )
