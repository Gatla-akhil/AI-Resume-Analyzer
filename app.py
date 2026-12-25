import re

import pandas as pd
import streamlit as st

from resume_parser import extract_text
from skill_extractor import extract_skills
from matcher import match_resume
from nlp_analyzer import analyze_resume
from semantic_matcher import semantic_match
from llm_analyzer import analyze_with_llm
from pdf_report import create_pdf_report


# =========================================
# 1. RESUME GRADING FUNCTION
# =========================================

def calculate_resume_grade(
    semantic_score,
    matched_skills,
    missing_skills
):
    """
    Calculate a heuristic resume grade using
    semantic similarity and skill matching.
    """

    total_skills = (
        len(matched_skills) + len(missing_skills)
    )

    if total_skills > 0:
        skill_score = (
            len(matched_skills) / total_skills
        ) * 100
    else:
        skill_score = 0

    semantic_score = max(
        0,
        min(100, float(semantic_score))
    )

    # Weighted overall score
    overall_score = (
        semantic_score * 0.60
        + skill_score * 0.40
    )

    overall_score = round(overall_score, 2)

    # Assign grade
    if overall_score >= 90:
        grade = "A+"
        feedback = "Excellent Match"

    elif overall_score >= 80:
        grade = "A"
        feedback = "Very Good Match"

    elif overall_score >= 70:
        grade = "B"
        feedback = "Good Match"

    elif overall_score >= 60:
        grade = "C"
        feedback = "Average Match"

    elif overall_score >= 50:
        grade = "D"
        feedback = "Needs Improvement"

    else:
        grade = "F"
        feedback = "Low Match"

    return {
        "grade": grade,
        "score": overall_score,
        "feedback": feedback
    }


def _grade_color(grade):
    if grade in ("A+", "A"):
        return "green"
    if grade == "B":
        return "blue"
    if grade == "C":
        return "orange"
    return "red"


def _render_badge_list(items, color="gray", icon=None, empty_text="None detected."):
    if not items:
        st.caption(empty_text)
        return
    with st.container(horizontal=True, gap="xsmall"):
        for item in items:
            st.badge(str(item), color=color, icon=icon)


def _clean_report_for_display(report_text):
    """Strip the embedded code block section from visual report output."""
    cleaned = re.sub(
        r"\n?# -+\s*\n# 13\. RESUME GRADING SYSTEM\s*\n# -+[\s\S]*?(?=\n## Important Note|\Z)",
        "\n",
        str(report_text),
    )
    return cleaned.strip()


# =========================================
# 2. PAGE CONFIGURATION & SESSION STATE
# =========================================

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon=":material/document_scanner:",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "analysis_results" not in st.session_state:
    st.session_state["analysis_results"] = None


# =========================================
# 3. SIDEBAR
# =========================================

with st.sidebar:
    st.markdown("### :material/document_scanner: AI Resume Analyzer")
    st.caption(
        "Match resumes against job descriptions with semantic similarity, "
        "skill-gap detection, and downloadable PDF reports."
    )

    st.space("small")

    with st.card("How scoring works", icon=":material/calculate:", height="content"):
        st.markdown(
            "- **60%** semantic similarity\n"
            "- **40%** skill overlap"
        )
        st.caption("Scores are heuristic estimates rather than validated hiring assessments.")

    with st.card("Grade scale", icon=":material/grading:", height="content"):
        grade_df = pd.DataFrame(
            {
                "Grade": ["A+", "A", "B", "C", "D", "F"],
                "Score": ["90–100%", "80–89%", "70–79%", "60–69%", "50–59%", "< 50%"],
                "Label": [
                    "Excellent",
                    "Very good",
                    "Good",
                    "Average",
                    "Needs work",
                    "Low match"
                ],
            }
        )
        st.dataframe(
            grade_df,
            hide_index=True,
            width="stretch",
            alt="Resume grade scale mapping score ranges from A plus to F"
        )

    st.space("small")
    st.caption(":material/shield: Review the original resume before making hiring decisions.")


# =========================================
# 4. HERO HEADER
# =========================================

with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
    with st.container(gap="xsmall"):
        st.title("AI Resume Analyzer", icon=":material/document_scanner:")
        st.caption(
            "Upload a resume and paste a job description to uncover skill gaps, "
            "semantic alignment, extracted candidate details, and an exportable AI report."
        )
    with st.container(horizontal=True, gap="xsmall", width="content"):
        st.badge("NLP parsing", icon=":material/psychology:", color="violet")
        st.badge("Semantic match", icon=":material/compare_arrows:", color="blue")
        st.badge("PDF export", icon=":material/picture_as_pdf:", color="green")

st.space("small")


# =========================================
# 5. INPUT WORKSPACE
# =========================================

input_left, input_right = st.columns(2, gap="medium")

with input_left.card(
    "Upload resume",
    icon=":material/upload_file:",
    caption="Accepted formats: PDF or DOCX",
    elevated=True
) as upload_card:
    uploaded_file = st.file_uploader(
        "Upload your resume",
        type=["pdf", "docx"],
        label_visibility="collapsed"
    )
    if uploaded_file is not None:
        size_kb = uploaded_file.size / 1024
        size_label = f"{size_kb:.1f} KB" if size_kb < 1024 else f"{size_kb / 1024:.2f} MB"
        upload_card.header_extras.badge("Ready", icon=":material/check_circle:", color="green")
        st.caption(f":material/attach_file: **{uploaded_file.name}** · {size_label}")
    else:
        upload_card.header_extras.badge("Required", color="gray")
        st.caption(":material/info: Drag and drop or browse to attach a candidate resume.")

with input_right.card(
    "Job description",
    icon=":material/description:",
    caption="Include key requirements, tools, and qualifications",
    elevated=True
) as jd_card:
    job_description = st.text_area(
        "Paste the job description here",
        height=175,
        placeholder="Enter job requirements, skills, responsibilities, and qualifications...",
        label_visibility="collapsed"
    )
    word_count = len(job_description.split()) if job_description.strip() else 0
    if word_count > 0:
        jd_card.header_extras.badge(f"{word_count} words", color="blue")
    else:
        jd_card.header_extras.badge("Required", color="gray")
    st.caption(
        f":material/text_fields: {word_count} words entered"
        if word_count > 0
        else ":material/lightbulb: Tip: More specific requirements yield sharper semantic matching."
    )

st.space("small")

with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
    analyze_clicked = st.button(
        "Analyze resume",
        type="primary",
        icon=":material/auto_awesome:",
        size="large",
        width="stretch" if st.session_state["analysis_results"] is None else "content"
    )
    if st.session_state["analysis_results"] is not None:
        st.button(
            "Clear results",
            icon=":material/restart_alt:",
            on_click=lambda: st.session_state.update(analysis_results=None)
        )
    if uploaded_file is None or not job_description.strip():
        st.caption("Attach a resume and paste a job description to begin analysis.")


# =========================================
# 6. RUN ANALYSIS PIPELINE
# =========================================

if analyze_clicked:
    if uploaded_file is None:
        st.error(
            "Please upload your resume before running the analysis.",
            title="Resume required",
            icon=":material/upload_file:"
        )
    elif not job_description.strip():
        st.error(
            "Please enter a job description before running the analysis.",
            title="Job description required",
            icon=":material/description:"
        )
    else:
        try:
            with st.status("Analyzing your resume...", expanded=True) as status:
                st.write(":material/article: Extracting text from resume...")
                resume_text = extract_text(uploaded_file)

                if not resume_text or not resume_text.strip():
                    status.update(
                        label="Unable to extract text",
                        state="error",
                        expanded=True
                    )
                    st.error("No text found in the resume.")
                    st.stop()

                st.write(":material/psychology: Extracting skills and running NLP analysis...")
                resume_skills = extract_skills(resume_text)
                nlp_result = analyze_resume(resume_text)

                st.write(":material/fact_check: Matching keywords against job description...")
                result = match_resume(resume_text, job_description)

                st.write(":material/compare_arrows: Computing semantic similarity...")
                semantic_result = semantic_match(resume_text, job_description)

                st.write(":material/auto_awesome: Generating AI analysis report...")
                ai_result = analyze_with_llm(resume_text, job_description)

                grade_result = calculate_resume_grade(
                    semantic_result["score"],
                    result["matched_skills"],
                    result["missing_skills"]
                )

                st.write(":material/picture_as_pdf: Packaging downloadable PDF report...")
                complete_report = (
                    _clean_report_for_display(ai_result)
                    + "\n\n# Resume Grade\n"
                    + f"\nGrade: {grade_result['grade']}"
                    + f"\nOverall Score: {grade_result['score']}%"
                    + f"\nEvaluation: {grade_result['feedback']}"
                    + "\n\nNote: This is a heuristic estimate, "
                    "not a validated hiring assessment."
                )

                pdf_file = create_pdf_report(complete_report)

                status.update(
                    label="Resume analysis completed successfully!",
                    state="complete",
                    expanded=False
                )

            st.session_state["analysis_results"] = {
                "file_name": uploaded_file.name,
                "resume_skills": resume_skills,
                "nlp_result": nlp_result,
                "result": result,
                "semantic_result": semantic_result,
                "ai_result": ai_result,
                "grade_result": grade_result,
                "pdf_file": pdf_file,
            }

        except Exception as error:
            st.error(
                f"An error occurred: {error}",
                title="Analysis failed",
                icon=":material/error:"
            )
            st.exception(error)
            st.info(
                "Check your Python files, function names and installed libraries.",
                title="Troubleshooting hint"
            )


# =========================================
# 7. ANALYSIS RESULTS DASHBOARD
# =========================================

data = st.session_state["analysis_results"]

if data is not None:
    file_name = data["file_name"]
    resume_skills = data["resume_skills"]
    nlp_result = data["nlp_result"]
    result = data["result"]
    semantic_result = data["semantic_result"]
    ai_result = data["ai_result"]
    grade_result = data["grade_result"]
    pdf_file = data["pdf_file"]

    matched_count = len(result["matched_skills"])
    missing_count = len(result["missing_skills"])
    total_required = matched_count + missing_count
    skill_pct = round((matched_count / total_required) * 100, 1) if total_required > 0 else 0.0
    grade_badge_color = _grade_color(grade_result["grade"])

    st.space("medium")

    # Results header bar with instant PDF download
    with st.container(
        horizontal=True,
        vertical_alignment="center",
        horizontal_alignment="distribute"
    ):
        with st.container(gap="xsmall"):
            st.header("Analysis overview", icon=":material/analytics:")
            with st.container(horizontal=True, gap="xsmall", vertical_alignment="center"):
                st.caption(f":material/description: {file_name}")
                st.badge(
                    f"Grade {grade_result['grade']} · {grade_result['feedback']}",
                    color=grade_badge_color,
                    icon=":material/verified:"
                )

        st.download_button(
            label="Download PDF report",
            data=pdf_file,
            file_name="AI_Resume_Analysis_Report.pdf",
            mime="application/pdf",
            type="primary",
            icon=":material/download:",
            key="top_pdf_download"
        )

    # Top KPI cards
    with st.grid(4, gap="medium"):
        st.metric(
            "Resume grade",
            grade_result["grade"],
            delta=grade_result["feedback"],
            delta_color="off",
            border=True,
            height="stretch"
        )
        st.metric(
            "Overall score",
            f"{grade_result['score']}%",
            delta="60% semantic · 40% skills",
            delta_color="off",
            border=True,
            height="stretch"
        )
        st.metric(
            "Semantic match",
            f"{semantic_result['score']}%",
            delta=f"{sum(1 for r in semantic_result['results'] if r['matched'])}/{len(semantic_result['results'])} requirements aligned",
            delta_color="off",
            border=True,
            height="stretch"
        )
        st.metric(
            "Skills matched",
            f"{matched_count}/{total_required}" if total_required > 0 else "0/0",
            delta=f"{skill_pct}% required skill overlap",
            delta_color="off",
            border=True,
            height="stretch"
        )

    st.space("small")

    # Visual charts row
    chart_left, chart_right = st.columns([2, 3], gap="medium")

    with chart_left.card(
        "Overall match score",
        icon=":material/speed:",
        caption="Weighted heuristic estimate",
        elevated=True
    ):
        st.echarts_chart(
            {
                "tooltip": {"formatter": "{b}: {c}%"},
                "series": [
                    {
                        "name": "Match score",
                        "type": "gauge",
                        "startAngle": 210,
                        "endAngle": -30,
                        "min": 0,
                        "max": 100,
                        "radius": "92%",
                        "progress": {"show": True, "width": 16, "roundCap": True},
                        "axisLine": {"roundCap": True, "lineStyle": {"width": 16}},
                        "pointer": {"show": False},
                        "axisTick": {"show": False},
                        "splitLine": {"show": False},
                        "axisLabel": {"show": False},
                        "title": {
                            "offsetCenter": [0, "26%"],
                            "fontSize": 13,
                        },
                        "detail": {
                            "valueAnimation": True,
                            "offsetCenter": [0, "-6%"],
                            "fontSize": 32,
                            "fontWeight": 700,
                            "formatter": "{value}%"
                        },
                        "data": [
                            {
                                "value": grade_result["score"],
                                "name": f"Grade {grade_result['grade']}"
                            }
                        ],
                    }
                ],
            },
            height=240,
            alt=(
                f"Overall resume match gauge showing {grade_result['score']} percent, "
                f"grade {grade_result['grade']} ({grade_result['feedback']})"
            )
        )

    with chart_right.card(
        "Score comparison",
        icon=":material/bar_chart:",
        caption="How semantic similarity and keyword skill overlap contribute",
        elevated=True
    ):
        scores_df = pd.DataFrame(
            {
                "Metric": ["Overall score", "Semantic match", "Keyword match"],
                "Score": [
                    float(grade_result["score"]),
                    float(semantic_result["score"]),
                    float(result["score"]),
                ],
            }
        )
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
                "grid": {"left": 115, "right": 48, "top": 18, "bottom": 28},
                "dataset": {"source": scores_df},
                "xAxis": {"type": "value", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}},
                "yAxis": {"type": "category", "inverse": True},
                "series": [
                    {
                        "type": "bar",
                        "barWidth": 26,
                        "encode": {"x": "Score", "y": "Metric"},
                        "label": {"show": True, "position": "right", "formatter": "{@Score}%"},
                    }
                ],
            },
            height=240,
            alt=(
                f"Score comparison: overall {grade_result['score']} percent, "
                f"semantic match {semantic_result['score']} percent, "
                f"keyword match {result['score']} percent"
            )
        )

    st.caption(
        ":material/info: The grade is a heuristic estimate based on semantic similarity "
        "and recognized skill overlap. It is not a validated hiring assessment."
    )

    st.space("small")

    # Organized multi-tab detail explorer
    tab_ai, tab_skills, tab_semantic, tab_profile, tab_summary = st.tabs(
        [
            ":material/auto_awesome: AI report",
            ":material/psychology: Skills",
            ":material/compare_arrows: Semantic match",
            ":material/person: Candidate profile",
            ":material/summarize: Summary & export",
        ]
    )

    # ---- TAB 1: AI ANALYSIS REPORT ----
    with tab_ai:
        with st.card(
            "AI resume analysis report",
            icon=":material/auto_awesome:",
            caption="Generated feedback comparing the resume against the job description",
            elevated=True
        ):
            st.markdown(_clean_report_for_display(ai_result))

    # ---- TAB 2: SKILLS ANALYSIS ----
    with tab_skills:
        skill_col1, skill_col2 = st.columns(2, gap="medium")

        with skill_col1.card(
            "Matched skills",
            icon=":material/check_circle:",
            caption=f"{matched_count} required skill(s) found in the resume",
            elevated=True
        ) as matched_card:
            matched_card.header_extras.badge(f"{matched_count}", color="green")
            _render_badge_list(
                result["matched_skills"],
                color="green",
                icon=":material/check:",
                empty_text="No matching skills found."
            )

        with skill_col2.card(
            "Missing skills",
            icon=":material/warning:",
            caption=f"{missing_count} required skill(s) not detected in the resume",
            elevated=True
        ) as missing_card:
            missing_card.header_extras.badge(f"{missing_count}", color="orange" if missing_count else "green")
            _render_badge_list(
                result["missing_skills"],
                color="orange",
                icon=":material/close:",
                empty_text="No missing identified skills."
            )

        st.space("small")

        with st.card(
            "Skill coverage",
            icon=":material/donut_large:",
            caption="Required job description skills detected in the candidate resume",
            elevated=True
        ):
            st.progress(
                max(0.0, min(1.0, skill_pct / 100)),
                text=f"{matched_count} of {total_required} identified skills matched ({skill_pct}%)"
            )

        st.space("small")

        with st.card(
            "All detected resume skills",
            icon=":material/list_alt:",
            caption=f"{len(resume_skills)} total skill(s) recognized across the resume",
            elevated=True
        ) as all_skills_card:
            all_skills_card.header_extras.badge(f"{len(resume_skills)}", color="violet")
            _render_badge_list(
                resume_skills,
                color="blue",
                empty_text="No skills detected."
            )

    # ---- TAB 3: SEMANTIC MATCH DETAILS ----
    with tab_semantic:
        semantic_items = semantic_result["results"]

        if semantic_items:
            sem_df = pd.DataFrame(
                [
                    {
                        "Requirement": f"Req {i}",
                        "Similarity": float(item["similarity"]),
                        "Status": "Aligned" if item["matched"] else "Review",
                    }
                    for i, item in enumerate(semantic_items, start=1)
                ]
            )
            chart_height = max(200, min(420, 60 + 26 * len(semantic_items)))

            with st.card(
                "Requirement similarity overview",
                icon=":material/insights:",
                caption="Cosine similarity between each job requirement and its closest resume statement",
                elevated=True
            ):
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
                        "grid": {"left": 70, "right": 42, "top": 16, "bottom": 28},
                        "dataset": {"source": sem_df},
                        "xAxis": {
                            "type": "value",
                            "min": 0,
                            "max": 100,
                            "axisLabel": {"formatter": "{value}%"}
                        },
                        "yAxis": {"type": "category", "inverse": True},
                        "series": [
                            {
                                "type": "bar",
                                "encode": {"x": "Similarity", "y": "Requirement"},
                                "label": {
                                    "show": True,
                                    "position": "right",
                                    "formatter": "{@Similarity}%"
                                },
                                "markLine": {
                                    "silent": True,
                                    "symbol": "none",
                                    "data": [{"xAxis": 45, "name": "Match threshold"}],
                                    "label": {"formatter": "45% threshold", "position": "end"}
                                },
                            }
                        ],
                    },
                    height=chart_height,
                    alt=(
                        f"Similarity percentages for {len(semantic_items)} job requirements "
                        "against a 45 percent alignment threshold"
                    )
                )

            st.space("small")

            with st.container(
                horizontal=True,
                vertical_alignment="center",
                horizontal_alignment="distribute"
            ):
                st.subheader("Requirement-by-requirement breakdown")
                sem_filter = st.segmented_control(
                    "Filter requirements",
                    options=["All", "Aligned", "Needs review"],
                    default="All",
                    label_visibility="collapsed",
                    key="semantic_filter"
                )

            filtered_items = [
                (idx, item)
                for idx, item in enumerate(semantic_items, start=1)
                if sem_filter == "All"
                or (sem_filter == "Aligned" and item["matched"])
                or (sem_filter == "Needs review" and not item["matched"])
            ]

            if not filtered_items:
                st.caption("No requirements match the selected filter.")
            else:
                for index, item in filtered_items:
                    status_label = "Aligned" if item["matched"] else "Review manually"
                    status_icon = ":material/check_circle:" if item["matched"] else ":material/warning:"
                    with st.expander(
                        f"Requirement {index} · {item['similarity']}% similarity · {status_label}",
                        icon=status_icon
                    ):
                        req_col, match_col = st.columns(2, gap="medium")
                        with req_col:
                            st.caption("JOB REQUIREMENT")
                            st.write(item["requirement"])
                        with match_col:
                            st.caption("CLOSEST RESUME STATEMENT")
                            st.write(item["resume_match"])

                        st.progress(
                            max(0.0, min(1.0, float(item["similarity"]) / 100)),
                            text=f"Similarity score: {item['similarity']}%"
                        )
                        if item["matched"]:
                            st.success(
                                "Related meaning detected.",
                                icon=":material/check_circle:"
                            )
                        else:
                            st.warning(
                                "Low semantic similarity. Review this requirement manually.",
                                icon=":material/warning:"
                            )
        else:
            st.caption("No semantic match details were returned for this input.")

    # ---- TAB 4: CANDIDATE PROFILE (NLP) ----
    with tab_profile:
        prof_col1, prof_col2 = st.columns(2, gap="medium")

        with prof_col1.card(
            "Personal information",
            icon=":material/badge:",
            caption="Contact details and entities extracted via NLP",
            elevated=True
        ):
            st.markdown("**Names**")
            _render_badge_list(nlp_result["names"], color="violet", icon=":material/person:", empty_text="Not detected")
            st.markdown("**Email addresses**")
            _render_badge_list(nlp_result["emails"], color="blue", icon=":material/mail:", empty_text="Not detected")
            st.markdown("**Phone numbers**")
            _render_badge_list(nlp_result["phones"], color="green", icon=":material/call:", empty_text="Not detected")
            st.markdown("**Locations**")
            _render_badge_list(nlp_result["locations"], color="orange", icon=":material/location_on:", empty_text="Not detected")

        with prof_col2.card(
            "Organizations & dates",
            icon=":material/corporate_fare:",
            caption="Companies, institutions, and timeline references",
            elevated=True
        ):
            st.markdown("**Organizations**")
            _render_badge_list(
                nlp_result["organizations"],
                color="blue",
                icon=":material/apartment:",
                empty_text="No organizations detected."
            )
            st.markdown("**Detected dates**")
            _render_badge_list(
                nlp_result["dates"],
                color="gray",
                icon=":material/calendar_today:",
                empty_text="No dates detected."
            )

        st.space("small")

        with st.card("Education details", icon=":material/school:", elevated=True):
            st.write(nlp_result["education"])

        st.space("small")

        with st.card("Work experience", icon=":material/work:", elevated=True):
            st.write(nlp_result["experience"])

        st.space("small")

        with st.card("Projects", icon=":material/code:", elevated=True):
            st.write(nlp_result["projects"])

    # ---- TAB 5: SUMMARY & PDF EXPORT ----
    with tab_summary:
        sum_left, sum_right = st.columns([3, 2], gap="medium")

        with sum_left.card(
            "Analysis summary",
            icon=":material/table_chart:",
            caption="Key counts and matching scores at a glance",
            elevated=True
        ):
            summary_df = pd.DataFrame(
                [
                    {"Metric": "Total resume skills", "Value": str(len(resume_skills))},
                    {"Metric": "Matched skills", "Value": str(matched_count)},
                    {"Metric": "Missing skills", "Value": str(missing_count)},
                    {"Metric": "Keyword match", "Value": f"{result['score']}%"},
                    {"Metric": "Semantic match", "Value": f"{semantic_result['score']}%"},
                    {"Metric": "Overall heuristic score", "Value": f"{grade_result['score']}%"},
                    {"Metric": "Resume grade", "Value": f"{grade_result['grade']} ({grade_result['feedback']})"},
                ]
            )
            st.table(
                summary_df,
                hide_index=True,
                width="stretch",
                alt="Summary table of resume skill counts, keyword match, semantic match, and grade"
            )

        with sum_right.card(
            "Export PDF report",
            icon=":material/picture_as_pdf:",
            caption="Ready to download and share",
            elevated=True
        ):
            st.write(
                "Download the complete AI analysis report, including the resume grade "
                "and evaluation summary, as a formatted PDF document."
            )
            st.badge("PDF ready", icon=":material/check_circle:", color="green")
            st.space("stretch")
            st.download_button(
                label="Download PDF report",
                data=pdf_file,
                file_name="AI_Resume_Analysis_Report.pdf",
                mime="application/pdf",
                type="primary",
                icon=":material/download:",
                width="stretch",
                key="bottom_pdf_download"
            )

        st.space("small")
        st.info(
            "All automated results are estimates. Missing evidence does not prove a candidate "
            "lacks a skill. Review the original resume before making recruitment decisions.",
            title="Evaluation disclaimer",
            icon=":material/info:"
        )
