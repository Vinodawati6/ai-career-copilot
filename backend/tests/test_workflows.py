from tests.test_auth_and_isolation import register_and_headers


def test_end_to_end_career_workflows(client):
    headers = register_and_headers(client, "workflow@example.com", "Rohan Verma")

    # 1. Paste Resume
    res_resp = client.post(
        "/api/v1/resumes/text",
        json={
            "title": "ML Fresher Resume",
            "raw_text": (
                "Rohan Verma\nrohan@example.com\nSUMMARY\nCS grad skilled in Python, SQL, FastAPI, Scikit-learn.\n"
                "SKILLS\nPython, SQL, FastAPI, Scikit-learn, Pandas, Git\n"
                "PROJECTS\nNLP Ticket Classifier - Built TF-IDF classifier in Scikit-learn with 89% F1.\n"
                "EDUCATION\nB.Tech Computer Science 2026"
            ),
        },
        headers=headers,
    )
    assert res_resp.status_code == 201, res_resp.text

    # 2. Match Job Description
    match_resp = client.post(
        "/api/v1/jobs/match",
        json={
            "job_title": "Junior Data Analyst",
            "company": "TestCorp",
            "job_description": (
                "Seeking Junior Data Analyst proficient in Python, SQL, Power BI, Statistics, and Excel "
                "to build dashboards and analyze customer cohorts."
            ),
        },
        headers=headers,
    )
    assert match_resp.status_code == 200, match_resp.text
    m = match_resp.json()
    assert 0 <= m["overall_match"] <= 100
    assert "Python" in m["matched_skills"]
    assert "Power BI" in m["missing_skills"]

    # 3. Discover Jobs
    disc_resp = client.post("/api/v1/jobs/discover", json={"target_role": "Data Analyst"}, headers=headers)
    assert disc_resp.status_code == 200
    assert len(disc_resp.json()["jobs"]) >= 1

    # 4. Skill Gap & Roadmap + Toggle Task
    sg_resp = client.post("/api/v1/skills/analyze-gap", json={"target_role": "Data Analyst"}, headers=headers)
    assert sg_resp.status_code == 201, sg_resp.text
    roadmap = sg_resp.json()
    assert len(roadmap["tasks"]) >= 6
    first_task_id = roadmap["tasks"][0]["id"]
    toggle_resp = client.patch(f"/api/v1/skills/tasks/{first_task_id}/toggle", headers=headers)
    assert toggle_resp.status_code == 200
    assert toggle_resp.json()["progress_percentage"] > 0

    # 5. AI Career Chat
    chat_resp = client.post("/api/v1/chat/message", json={"message": "How can I improve my resume?"}, headers=headers)
    assert chat_resp.status_code == 200
    assert len(chat_resp.json()["messages"]) == 2

    # 6. Mock Interview Start -> Answer -> Complete
    iv_start = client.post(
        "/api/v1/interviews/start",
        json={"job_role": "Data Analyst", "interview_type": "SQL", "difficulty_level": "Medium", "question_count": 3},
        headers=headers,
    )
    assert iv_start.status_code == 201
    session_id = iv_start.json()["id"]

    iv_ans = client.post(
        f"/api/v1/interviews/{session_id}/answer",
        json={
            "question_number": 1,
            "user_answer": "WHERE filters rows before aggregation while HAVING filters grouped rows after GROUP BY, for example filtering departments with COUNT(*) > 5.",
        },
        headers=headers,
    )
    assert iv_ans.status_code == 200
    assert iv_ans.json()["overall_question_score"] > 0

    iv_comp = client.post(f"/api/v1/interviews/{session_id}/complete", headers=headers)
    assert iv_comp.status_code == 200
    assert iv_comp.json()["status"] == "completed"

    # 7. Resume Builder + PDF & DOCX export
    bld_resp = client.post(
        "/api/v1/builder/resumes",
        json={
            "title": "Rohan ATS Resume",
            "target_role": "Data Analyst",
            "template_name": "modern_ats",
            "content_json": {
                "full_name": "Rohan Verma",
                "headline": "Aspiring Data Analyst",
                "email": "rohan@example.com",
                "skills": ["Python", "SQL", "FastAPI"],
                "projects": ["NLP Ticket Classifier"],
                "education": ["B.Tech CS 2026"],
            },
        },
        headers=headers,
    )
    assert bld_resp.status_code == 201
    bld_id = bld_resp.json()["id"]

    pdf_dl = client.get(f"/api/v1/builder/resumes/{bld_id}/export/pdf", headers=headers)
    assert pdf_dl.status_code == 200
    assert pdf_dl.headers["content-type"] == "application/pdf"
    assert pdf_dl.content.startswith(b"%PDF")

    docx_dl = client.get(f"/api/v1/builder/resumes/{bld_id}/export/docx", headers=headers)
    assert docx_dl.status_code == 200

    # 8. Dashboard metrics reflect live data including job match & interview trends
    dash = client.get("/api/v1/dashboard/metrics", headers=headers)
    assert dash.status_code == 200
    dash_json = dash.json()
    assert dash_json["total_resumes"] == 1
    assert dash_json["total_interviews"] == 1
    assert dash_json["career_readiness_score"] > 0
    assert len(dash_json["recent_job_matches"]) == 1
    assert len(dash_json["interview_score_trend"]) == 1

    # 9. Delete interview session & clear AI key settings
    del_iv = client.delete(f"/api/v1/interviews/{session_id}", headers=headers)
    assert del_iv.status_code == 200
    assert client.get(f"/api/v1/interviews/{session_id}", headers=headers).status_code == 404

    set_key = client.put(
        "/api/v1/profile/ai-settings",
        json={"gemini_api_key": "AIzaTestKey1234567890"},
        headers=headers,
    )
    assert set_key.status_code == 200
    assert set_key.json()["has_gemini_key"] is True

    clr_key = client.put(
        "/api/v1/profile/ai-settings",
        json={"clear_gemini_key": True},
        headers=headers,
    )
    assert clr_key.status_code == 200
    assert clr_key.json()["has_gemini_key"] is False

    # 10. LinkedIn & Apna Connect + Quick-Apply Prep
    prof_up = client.put(
        "/api/v1/profile",
        json={
            "linkedin_url": "https://www.linkedin.com/in/rohan-verma",
            "apna_url": "https://apna.co/profile/rohan-verma",
        },
        headers=headers,
    )
    assert prof_up.status_code == 200
    assert prof_up.json()["apna_url"] == "https://apna.co/profile/rohan-verma"

    portal_res = client.post(
        "/api/v1/jobs/portal-links",
        json={"target_role": "Data Analyst", "location": "Bengaluru", "work_preference": "Remote"},
        headers=headers,
    )
    assert portal_res.status_code == 200
    portals_json = portal_res.json()
    assert portals_json["linkedin_connected"] is True
    assert portals_json["apna_connected"] is True
    assert any("linkedin.com/jobs/search" in p["search_url"] for p in portals_json["portals"])
    assert any("apna.co/jobs" in p["search_url"] for p in portals_json["portals"])

    qa_res = client.post(
        "/api/v1/jobs/quick-apply-prep",
        json={
            "platform": "LinkedIn",
            "job_title": "Data Analyst",
            "company": "FinPulse",
            "job_url": "https://www.linkedin.com/jobs/view/12345",
            "job_description": "Looking for Data Analyst with Python, SQL, Pandas, and Excel to build KPI dashboards.",
            "log_application": True,
            "application_status": "Applied",
        },
        headers=headers,
    )
    assert qa_res.status_code == 200, qa_res.text
    qa_json = qa_res.json()
    assert qa_json["match"]["overall_match"] > 0
    assert "FinPulse" in qa_json["recruiter_note"]
    assert qa_json["application"]["status"] == "Applied"
