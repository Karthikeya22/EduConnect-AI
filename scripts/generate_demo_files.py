"""Generate the synthetic demo-course files into public/demo-files/.

Every person, submission, and dataset here is fictional. Run: py scripts/generate_demo_files.py
"""
from html import escape
from pathlib import Path

import fitz  # PyMuPDF
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from docx import Document  # noqa: E402
from docx.shared import Pt  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt as PPt  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "public" / "demo-files"
FIG = Path(__file__).resolve().parent.parent / "tmp" / "demo-figures"  # embedded only, not served

# Doc = (title, author_line, [(heading or None, [paragraphs])])


def write_pdf(name, title, byline, sections):
    # Blocks of (html, figure_height or 0); Story shrinks images to fit, so figures get their own block.
    blocks, html = [], f"<h1>{escape(title)}</h1><p><i>{escape(byline)}</i></p>"
    for heading, paras in sections:
        if heading:
            html += f"<h2>{escape(heading)}</h2>"
        for p in paras:
            if p.startswith("IMG:"):  # "IMG:file.png|caption"
                src, caption = p[4:].split("|", 1)
                pix = fitz.Pixmap(str(FIG / src))
                h = round(420 * pix.height / pix.width)
                blocks += [(html, 0), (f'<p><img src="{src}" width="420" height="{h}"/></p><p><i>{escape(caption)}</i></p>', h + 50)]
                html = ""
            else:
                html += f"<p>{escape(p)}</p>"
    blocks.append((html, 0))
    css = "body{font-family:serif;font-size:11pt;line-height:1.4} h1{font-size:17pt} h2{font-size:13pt;margin-top:10pt}"
    writer = fitz.DocumentWriter(str(OUT / name))
    page, area = fitz.paper_rect("letter"), fitz.paper_rect("letter") + (60, 60, -60, -60)
    dev, y = writer.begin_page(page), area.y0
    for block_html, fig_h in blocks:
        if not block_html:
            continue
        if fig_h and y + fig_h > area.y1:
            writer.end_page()
            dev, y = writer.begin_page(page), area.y0
        story, more = fitz.Story(html=block_html, archive=fitz.Archive(str(FIG)), user_css=css), True
        while more:
            more, filled = story.place(fitz.Rect(area.x0, y, area.x1, area.y1))
            story.draw(dev)
            y = fitz.Rect(filled).y1 + 6
            if more:
                writer.end_page()
                dev, y = writer.begin_page(page), area.y0
    writer.end_page()
    writer.close()


def write_docx(name, title, byline, sections):
    doc = Document()
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(title, level=1)
    doc.add_paragraph().add_run(byline).italic = True
    for heading, paras in sections:
        if heading:
            doc.add_heading(heading, level=2)
        for p in paras:
            doc.add_paragraph(p)
    doc.save(OUT / name)


def write_pptx(name, slides):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for i, (title, bullets, *image) in enumerate(slides):
        if i == 0:
            s = prs.slides.add_slide(prs.slide_layouts[0])
            s.shapes.title.text = title
            s.placeholders[1].text = "\n".join(bullets)
            continue
        s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = title
        body = s.placeholders[1]
        if image:
            body.width = Inches(6)
            s.shapes.add_picture(str(FIG / image[0]), Inches(6.9), Inches(1.7), width=Inches(6))
        tf = body.text_frame
        tf.text = bullets[0] if bullets else ""
        for b in bullets[1:]:
            tf.add_paragraph().text = b
        for para in tf.paragraphs:
            for run in para.runs:
                run.font.size = PPt(20)
    prs.save(OUT / name)


# ── Course materials (indexed for RAG) ────────────────────────────────────────

SYLLABUS = [
    ("Course description", [
        "EDT 6990 examines how data about learners is collected, analyzed, and fed back to students and instructors. We study learning analytics dashboards, AI tutoring systems, early-warning models, and the ethical questions they raise. The course emphasizes evidence: claims about what helps students learn must be supported by peer-reviewed research.",
    ]),
    ("Learning outcomes", [
        "LO1. Explain self-regulated learning (SRL) using an established model, such as Zimmerman's cyclical model (forethought, performance, self-reflection) or Winne and Hadwin's COPES model.",
        "LO2. Critically evaluate learning analytics tools, distinguishing descriptive dashboards from predictive and prescriptive systems.",
        "LO3. Design an AI-supported intervention grounded in learning science, with a measurable evaluation plan.",
        "LO4. Communicate data honestly through accurate, well-labeled visualizations.",
        "LO5. Analyze privacy, consent, bias, and transparency issues in educational data use (for example FERPA, informed consent, algorithmic bias).",
    ]),
    ("Assessments", [
        "Research Paper (100 pts): 1,200 to 1,800 word literature-based paper on learning analytics dashboards and self-regulated learning. APA 7 citations, at least five peer-reviewed sources.",
        "AI Tutor Pitch Deck (50 pts): 6 to 10 slides proposing an AI tutoring intervention for a specific learner population.",
        "Engagement Chart (30 pts): one visualization of the provided weekly engagement dataset with a two to three sentence interpretation.",
        "Reflection (20 pts): 300 to 500 words on predictive early-warning systems in K-12.",
        "Discussions (2 x 15 pts): an initial post of at least 150 words citing course readings, plus two substantive replies.",
    ]),
    ("Academic integrity and AI use", [
        "You may use AI tools for brainstorming and editing, and you must disclose how you used them. Citations must be real and verifiable; fabricated references are an integrity violation.",
    ]),
]

LECTURE_SLIDES = [
    ("Week 3: Self-Regulated Learning and Dashboards", ["EDT 6990 · Lecture notes"]),
    ("What is self-regulated learning?", [
        "Learners plan, monitor, and adjust their own learning (Zimmerman, 2002)",
        "Zimmerman's cycle: forethought → performance → self-reflection",
        "Winne & Hadwin (1998): COPES model, learners as active monitors of their own study tactics",
        "SRL is a skill that can be taught; it is not a fixed trait",
    ]),
    ("Learning analytics dashboards", [
        "Student-facing dashboards visualize activity, progress, or comparisons",
        "Bodily & Verbert (2017) review: most dashboards report activity but few are evaluated for learning impact",
        "Jivet et al. (2018): dashboards are rarely grounded in educational theory",
        "Social comparison features can demotivate low performers",
    ]),
    ("Design principles", [
        "Tie every indicator to an SRL phase (e.g., goal setting in forethought)",
        "Pair data with actionable guidance, not only numbers",
        "Avoid rank-based comparison by default; offer self-referenced progress",
        "Evaluate with learning outcomes, not just usage clicks",
    ]),
    ("Common misconceptions", [
        "Myth: matching instruction to 'learning styles' improves outcomes. Pashler et al. (2008) found no credible evidence",
        "Myth: more clicks means more learning; engagement proxies are noisy",
        "Bloom's (1984) '2 sigma' result concerns one-to-one human tutoring with mastery learning, not AI chatbots",
    ]),
    ("Ethics checkpoint", [
        "Who can see the data? Students should be able to see data about themselves",
        "Predictive flags risk self-fulfilling prophecies and bias against subgroups",
        "Slade & Prinsloo (2013): learning analytics as a moral practice",
    ]),
]

READING_GUIDE = [
    ("Purpose", ["Use this guide for the Week 6 discussion and the reflection assignment. It summarizes the core readings on ethics in learning analytics."]),
    ("Core readings", [
        "Slade, S., & Prinsloo, P. (2013). Learning analytics: Ethical issues and dilemmas. American Behavioral Scientist, 57(10), 1510–1529. Key idea: students are agents, not just data subjects; institutions owe transparency about data use.",
        "Pardo, A., & Siemens, G. (2014). Ethical and privacy principles for learning analytics. British Journal of Educational Technology, 45(3), 438–450. Key idea: transparency, student control over data, accountability, and security.",
        "Baker, R. S., & Hawn, A. (2022). Algorithmic bias in education. International Journal of Artificial Intelligence in Education, 32, 1052–1092. Key idea: predictive models can perform worse for under-represented groups; audit by subgroup.",
    ]),
    ("Questions to consider", [
        "When an early-warning model flags a student, who is told, and what happens next?",
        "Does labeling a student 'at risk' change how teachers treat them?",
        "What would informed consent look like for K-12 families?",
    ]),
]

# ── Research papers (canvas-assign-1) ─────────────────────────────────────────

MAYA = [
    ("Introduction", [
        "Learning analytics dashboards promise to help students manage their own learning by making their activity visible. Whether visibility alone improves learning is less clear. This paper asks: under what design conditions do student-facing dashboards support self-regulated learning (SRL) in higher education? I argue that dashboards support SRL only when their indicators map onto specific phases of the regulation cycle and are paired with actionable guidance.",
    ]),
    ("Self-regulated learning as a framework", [
        "Zimmerman (2002) describes SRL as a cyclical process of forethought (goal setting and planning), performance (strategy use and self-monitoring), and self-reflection (self-evaluation and adaptation). Winne and Hadwin (1998) add that learners continuously compare their products against standards and adjust their tactics. Both models imply that feedback is most useful when it helps a learner notice a gap between a goal and current performance.",
    ]),
    ("What the evidence says about dashboards", [
        "Bodily and Verbert (2017) reviewed 93 student-facing reporting systems and found that most displayed activity counts, but few were evaluated for their effect on learning. Jivet, Scheffel, Specht, and Drachsler (2018) reached a similar conclusion: dashboards are rarely grounded in educational theory, and comparison with peers was the most common design even though it can discourage lower-performing students.",
        "Studies that do find benefits share a pattern. When dashboards let students set a goal and then see progress toward it, they align with the forethought and self-reflection phases. When dashboards only rank students against classmates, effects are mixed, and Jivet et al. (2018) report demotivation among students below the class average.",
    ]),
    ("Design implications", [
        "First, each indicator should correspond to an SRL phase: planned versus completed study sessions for forethought, quiz attempts with feedback for performance, and weekly reflection prompts for self-reflection (Figure 1). Second, numbers should come with a suggested next step, because students often do not know how to act on a chart. Third, peer comparison should be optional and framed around improvement rather than rank.",
        "IMG:maya_srl_mapping.png|Figure 1. Proposed mapping of dashboard indicators to the three phases of Zimmerman's (2002) SRL cycle. Author's design.",
    ]),
    ("Ethical considerations", [
        "Dashboards also raise questions of consent and interpretation. Slade and Prinsloo (2013) argue that students should be treated as agents who understand and can question how their data is used. A dashboard that labels a student as 'behind' without context can harm motivation, so designers should explain what the data can and cannot show.",
    ]),
    ("Conclusion", [
        "Dashboards are not inherently helpful. They support self-regulated learning when they are designed around a theory of regulation, give actionable guidance, and respect students' agency over their data. Future research should measure learning outcomes, not only clicks.",
    ]),
    ("References", [
        "Bodily, R., & Verbert, K. (2017). Review of research on student-facing learning analytics dashboards and educational recommender systems. IEEE Transactions on Learning Technologies, 10(4), 405–418.",
        "Jivet, I., Scheffel, M., Specht, M., & Drachsler, H. (2018). License to evaluate: Preparing learning analytics dashboards for educational practice. Proceedings of LAK '18, 31–40.",
        "Slade, S., & Prinsloo, P. (2013). Learning analytics: Ethical issues and dilemmas. American Behavioral Scientist, 57(10), 1510–1529.",
        "Winne, P. H., & Hadwin, A. F. (1998). Studying as self-regulated learning. In Metacognition in educational theory and practice (pp. 277–304). Erlbaum.",
        "Zimmerman, B. J. (2002). Becoming a self-regulated learner: An overview. Theory Into Practice, 41(2), 64–70.",
    ]),
]

DANIEL = [
    ("Introduction", [
        "Many universities now give students dashboards that show their logins, assignment completion, and grades. This paper looks at whether these dashboards help students become self-regulated learners.",
    ]),
    ("Background on SRL", [
        "Zimmerman (2002) explains self-regulated learning as a cycle with three phases: forethought, performance, and self-reflection. Students who regulate well set goals, monitor progress, and change strategies when something isn't working.",
    ]),
    ("Research on dashboards", [
        "Bodily and Verbert (2017) found that most dashboards show activity data like logins and page views, but there is not much evidence that they improve learning. Jivet et al. (2018) noticed that most dashboards are not designed using learning theory and often compare students to each other.",
        "From these studies it seems that dashboards work better when they show progress toward personal goals than when they only show rankings. Students who were below average sometimes felt worse after seeing peer comparisons.",
    ]),
    ("Recommendations", [
        "Designers should include goal-setting features, explain what the numbers mean, and give students tips for what to do next. Instructors should also introduce the dashboard in class so students know how to use it.",
    ]),
    ("Conclusion", [
        "Dashboards can support SRL if they are designed around goals and reflection. More research is needed on long-term learning outcomes.",
    ]),
    ("References", [
        "Bodily, R., & Verbert, K. (2017). Review of research on student-facing learning analytics dashboards and educational recommender systems. IEEE Transactions on Learning Technologies, 10(4), 405–418.",
        "Jivet, I., Scheffel, M., Specht, M., & Drachsler, H. (2018). License to evaluate: Preparing learning analytics dashboards for educational practice. Proceedings of LAK '18.",
        "Zimmerman, B. J. (2002). Becoming a self-regulated learner: An overview. Theory Into Practice, 41(2), 64–70.",
    ]),
]

PRIYA = [
    ("Introduction", [
        "Learning analytics dashboards are becoming common in universities. They show students information about their progress and are supposed to help them study better. In this paper I discuss whether they support self-regulated learning.",
    ]),
    ("Discussion", [
        "Research has shown that students who can see their data become more motivated and more organized. Most experts agree that dashboards are one of the best tools for improving self-regulation. Studies have found that students who use dashboards get higher grades than students who don't.",
        "Self-regulated learning means students are in control of their own learning. They plan, they monitor, and they reflect. Dashboards help with all of these because students can see what they have done and what they still need to do.",
        "Some people worry about privacy, but most students are comfortable with universities using their data if it helps them. Comparing students to their classmates is also useful because it creates healthy competition.",
    ]),
    ("Conclusion", [
        "In conclusion, dashboards are very effective for self-regulated learning and every university should use them.",
    ]),
]

LIAM = [
    ("Introduction", [
        "Gamification has transformed the way companies keep customers engaged. Apps like fitness trackers and language apps use points, streaks, and badges to keep users coming back every day. This paper looks at how gamification drives customer retention in mobile apps.",
    ]),
    ("Streaks and loss aversion", [
        "Streak mechanics work because users do not want to lose progress they have built. Marketing teams report that daily active users increase when streak reminders are sent at the right time of day.",
    ]),
    ("Leaderboards", [
        "Leaderboards create social pressure and competition. In retail loyalty programs, customers who see their rank compared to friends spend more on average.",
    ]),
    ("Monetization", [
        "Many apps let users pay to restore a lost streak or unlock bonus badges. This creates a new revenue stream and increases customer lifetime value.",
    ]),
    ("Conclusion", [
        "Gamification is a powerful marketing tool and companies that ignore it will fall behind competitors.",
    ]),
    ("References", [
        "Chou, Y. (2015). Actionable gamification: Beyond points, badges, and leaderboards. Octalysis Media.",
    ]),
]

SOFIA = [
    ("Introduction", [
        "This paper examines how learning analytics dashboards support self-regulated learning in college students.",
    ]),
    ("Theory", [
        "Self-regulated learning was first defined by Jean Piaget in 1952 as a four-stage developmental sequence that all children pass through by age twelve. Because SRL is a fixed developmental stage, adult learners either have it or they do not, so dashboards mainly help students who already reached the final stage.",
    ]),
    ("Evidence", [
        "A large meta-analysis by Bodily and Verbert (2017) proved that dashboards raise final grades by 40 percent on average across 93 studies. Jivet et al. (2018) also found that showing students their rank compared to peers is the most effective design and motivates every student, especially those at the bottom of the class.",
        "IMG:sofia_grades_chart.png|Figure 1. Students with dashboards earn far higher grades.",
        "Bloom (1984) showed that AI tutoring systems produce a two standard deviation improvement, which means dashboards combined with AI chatbots can double student achievement.",
    ]),
    ("Conclusion", [
        "Since dashboards are proven to raise grades by 40 percent, universities should require all students to use them with peer rankings turned on.",
    ]),
    ("References", [
        "Bloom, B. S. (1984). The 2 sigma problem. Educational Researcher, 13(6), 4–16.",
        "Bodily, R., & Verbert, K. (2017). Review of research on student-facing learning analytics dashboards. IEEE Transactions on Learning Technologies, 10(4), 405–418.",
        "Jivet, I., et al. (2018). License to evaluate. Proceedings of LAK '18.",
        "Piaget, J. (1952). The origins of intelligence in children. International Universities Press.",
    ]),
]

ZOE = [
    ("Introduction", [
        "Student-facing dashboards are now standard in learning management systems, yet most report what students did rather than helping them decide what to do next. This paper asks how dashboard design can support each phase of self-regulated learning (SRL), and argues that dashboards built around goal setting and self-referenced progress are better supported by evidence than dashboards built around peer comparison.",
    ]),
    ("Theoretical framework", [
        "Winne and Hadwin (1998) model studying as a loop in which learners set standards, monitor their products against those standards, and adapt their tactics. Zimmerman (2002) organizes the same idea into forethought, performance, and self-reflection phases. In both models, the key regulatory event is noticing a discrepancy between a goal and current progress, which gives a concrete design target: a dashboard should make that discrepancy visible and suggest a next step.",
    ]),
    ("Review of the evidence", [
        "Bodily and Verbert (2017) reviewed 93 student-facing systems and found that evaluations mostly measured usage and perceived usefulness rather than learning, so strong causal claims are not yet warranted. Jivet et al. (2018) found that few dashboards referenced any learning theory and that peer comparison was the default design, despite reports that comparison can demotivate students who are behind.",
        "Taken together, these reviews suggest a cautious conclusion: the evidence base is thin, but the designs most consistent with SRL theory are those that let students set personal goals and track their own progress over time.",
    ]),
    ("Design recommendations", [
        "Forethought: prompt students to set a weekly goal (for example, three practice sets) before showing any data. Performance: show progress toward that goal with feedback on strategy, not just time online. Self-reflection: add a short end-of-week prompt asking what worked and what to change. Peer comparison should be opt-in and framed as improvement over time. Figure 1 shows a mockup of the performance view.",
        "IMG:zoe_dashboard_mockup.png|Figure 1. Mockup of a goal-based dashboard: the student's own weekly goal versus completed practice, with a suggested next step and no class ranking. Illustrative data.",
    ]),
    ("Ethical considerations", [
        "Pardo and Siemens (2014) call for transparency and student control over data, and Slade and Prinsloo (2013) argue that students should be treated as agents rather than data subjects. In practice, students should be able to see every indicator the instructor sees, understand how it is calculated, and turn off comparison features.",
    ]),
    ("Limitations and conclusion", [
        "Because most dashboard studies measure satisfaction rather than learning, my recommendations are theory-driven rather than proven. Future studies should compare goal-based and comparison-based dashboards on learning outcomes. Until then, designing around SRL theory and student agency is the most defensible choice.",
    ]),
    ("References", [
        "Bodily, R., & Verbert, K. (2017). Review of research on student-facing learning analytics dashboards and educational recommender systems. IEEE Transactions on Learning Technologies, 10(4), 405–418.",
        "Jivet, I., Scheffel, M., Specht, M., & Drachsler, H. (2018). License to evaluate: Preparing learning analytics dashboards for educational practice. Proceedings of LAK '18, 31–40.",
        "Pardo, A., & Siemens, G. (2014). Ethical and privacy principles for learning analytics. British Journal of Educational Technology, 45(3), 438–450.",
        "Slade, S., & Prinsloo, P. (2013). Learning analytics: Ethical issues and dilemmas. American Behavioral Scientist, 57(10), 1510–1529.",
        "Winne, P. H., & Hadwin, A. F. (1998). Studying as self-regulated learning. In Metacognition in educational theory and practice (pp. 277–304). Erlbaum.",
        "Zimmerman, B. J. (2002). Becoming a self-regulated learner: An overview. Theory Into Practice, 41(2), 64–70.",
    ]),
]

# ── Pitch decks (canvas-assign-2) ────────────────────────────────────────────

MAYA_DECK = [
    ("StudyPilot: An AI Study Coach for First-Year Students", ["Maya Okafor · EDT 6990"]),
    ("Learner context", [
        "First-year students in a large introductory biology course (300+ per section)",
        "Many are first-generation students without a model of how to study for college exams",
        "Most cram before exams; spaced practice is rare",
    ]),
    ("Problem", [
        "Students over-rely on rereading, which feels productive but produces weak retention",
        "Instructors cannot coach study strategy one-to-one at this scale",
    ]),
    ("Intervention design", [
        "Weekly planning prompt: student sets a study goal and schedules sessions (forethought)",
        "AI-generated retrieval-practice quizzes spaced across the week, with feedback on each answer (performance)",
        "Sunday reflection: compare planned vs completed sessions and adjust next week's plan (self-reflection)",
        "Coach explains why: short notes on retrieval and spacing, not just reminders",
    ], "maya_studypilot_plan.png"),
    ("Grounding in research", [
        "Zimmerman (2002): SRL cycle of forethought, performance, self-reflection, one feature per phase",
        "Retrieval practice and spacing are among the most robust findings in learning science",
        "Personalization by prior knowledge (quiz performance), not by 'learning style'",
    ]),
    ("Evaluation plan", [
        "Design: randomize sections to StudyPilot vs current course site (comparison condition)",
        "Primary outcome: common final exam score; secondary: DFW rate",
        "Process measures: share of study sessions spaced vs crammed, quiz attempts",
        "Equity check: effects for first-generation vs continuing-generation students",
    ]),
    ("Risks and ethics", [
        "Students see all data the coach stores and can delete it",
        "No risk labels shared with instructors; only aggregate, anonymous trends",
        "AI-generated quiz items reviewed by the instructor before release",
    ]),
    ("Timeline", ["Spring: pilot with two sections", "Fall: randomized comparison", "Next spring: publish results and revise"]),
]


HANA = [
    ("MathBridge: An AI Tutor for Developmental Algebra", ["Hana Takahashi · EDT 6990"]),
    ("Learner context", [
        "Community-college students in non-credit developmental algebra",
        "Many work 20+ hours a week; study time comes in short sessions",
        "Pass rates in developmental math are low, so the bottleneck is persistence and feedback timing",
    ]),
    ("Problem", [
        "Students practice without immediate feedback and repeat the same errors",
        "Instructors cannot give one-to-one help to 35 students per section",
    ]),
    ("Intervention design", [
        "Step-level hints on worked problems (not final answers)",
        "Mastery learning: advance only after 3 correct in a row on a skill",
        "Weekly goal-setting prompt and reflection check-in (Zimmerman's forethought and self-reflection phases)",
        "Instructor dashboard flags skills where most of the class is stuck",
    ], "hana_mastery_map.png"),
    ("Grounding in research", [
        "Bloom (1984): one-to-one human tutoring with mastery learning outperformed classroom instruction; we borrow the mastery component, not the effect size",
        "Worked examples with fading reduce cognitive load for novices",
        "Hints at the step level, not answer reveal, preserve productive struggle",
    ]),
    ("Evaluation plan", [
        "Design: two sections use MathBridge, two comparison sections use the current homework system",
        "Outcomes: common final exam score, course pass rate, and next-term enrollment",
        "Process data: hint requests per skill, time to mastery",
        "Equity check: compare effects for part-time vs full-time students",
    ]),
    ("Risks and ethics", [
        "Students can see and export all data the tutor stores about them",
        "No predictive 'at-risk' labels shown to instructors in the pilot",
        "Opt-out without grade penalty",
    ]),
    ("Timeline", ["Fall: build and pilot one unit", "Spring: full-semester comparison study", "Summer: analyze and revise"]),
]

LUCAS = [
    ("StyleMatch AI: Personalized Tutoring by Learning Style", ["Lucas Moreau · EDT 6990"]),
    ("The problem", [
        "Every student learns differently: visual, auditory, reading, or kinesthetic",
        "Teachers cannot match every lesson to every student's learning style",
    ]),
    ("Our solution", [
        "A 10-question quiz detects each student's VARK learning style",
        "The AI tutor then delivers content only in that style: videos for visual learners, podcasts for auditory learners",
        "Research proves that matching instruction to learning style improves test scores by 30%",
    ], "lucas_styles_pie.png"),
    ("Why it works", [
        "Bloom (1984) proved that AI tutors raise achievement by two standard deviations",
        "The brain stores information more efficiently in its preferred sensory channel",
    ]),
    ("Target users", ["All K-12 and college students"]),
    ("Next steps", ["Launch to all schools in the district next semester"]),
]

AISHA = [
    ("AI Tutor Idea", ["Aisha Rahman"]),
    ("Idea", ["Chatbot that answers homework questions", "Available 24/7"]),
    ("Benefits", ["Students get help faster", "Teachers save time"]),
]

OMAR = [
    ("ReadAlong: AI Reading Coach for Grade 3 English Learners", ["Omar Haddad · EDT 6990"]),
    ("Learner context", [
        "Third-grade English language learners in a Title I elementary school",
        "Oral reading fluency below grade-level benchmarks",
        "Limited one-to-one reading time with adults at home",
    ]),
    ("Intervention", [
        "Child reads a leveled passage aloud; speech recognition highlights skipped or misread words",
        "Gentle corrective feedback with a model pronunciation, then the child re-reads",
        "Repeated reading of the same passage three times, which builds fluency",
        "Teacher receives a weekly words-correct-per-minute summary",
    ], "omar_wcpm_chart.png"),
    ("Grounding", [
        "Repeated reading with feedback is an established fluency intervention",
        "Immediate corrective feedback helps prevent practicing errors",
    ]),
    ("Privacy", [
        "Audio is processed and then deleted; only scores are stored",
        "Parents give consent and can view their child's progress",
    ]),
    ("Why it matters", ["Fluency is a bridge to comprehension", "Scales coaching beyond the teacher's available minutes"]),
]

# ── Engagement charts (canvas-assign-3) ──────────────────────────────────────

WEEKS = list(range(1, 11))
SEC_A = [210, 198, 185, 240, 230, 172, 160, 205, 190, 150]
SEC_B = [180, 176, 182, 178, 190, 185, 188, 192, 186, 195]


def charts():
    # Ethan: correct, labeled line chart.
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(WEEKS, SEC_A, marker="o", label="Section A")
    ax.plot(WEEKS, SEC_B, marker="s", label="Section B")
    ax.set(title="Average weekly active minutes per student, Weeks 1–10", xlabel="Week", ylabel="Active minutes (mean per student)", ylim=(0, 260))
    ax.set_xticks(WEEKS)
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "ethan_brooks_engagement_chart.png", dpi=130)
    plt.close(fig)

    # Camila: truncated y-axis exaggerates differences.
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([w - 0.2 for w in WEEKS], SEC_A, width=0.4, label="Section A")
    ax.bar([w + 0.2 for w in WEEKS], SEC_B, width=0.4, label="Section B")
    ax.set(title="Section B engagement is skyrocketing!", xlabel="Week", ylabel="Minutes", ylim=(145, 245))
    ax.set_xticks(WEEKS)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "camila_duarte_engagement_chart.png", dpi=130)
    plt.close(fig)

    # Noah: pie chart of a time series, mislabeled section, no week labels.
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(SEC_A)
    ax.set_title("Section B engagement")
    fig.tight_layout()
    fig.savefig(OUT / "noah_fischer_engagement_chart.png", dpi=130)
    plt.close(fig)

    # Zoe: correct grouped bars, but missing y-axis label and units.
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([w - 0.2 for w in WEEKS], SEC_A, width=0.4, label="Section A")
    ax.bar([w + 0.2 for w in WEEKS], SEC_B, width=0.4, label="Section B")
    ax.set(title="Weekly engagement by section", xlabel="Week", ylim=(0, 260))
    ax.set_xticks(WEEKS)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "zoe_kowalski_engagement_chart.png", dpi=130)
    plt.close(fig)

    # Aisha: model answer, labeled line chart with honest annotated takeaway.
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(WEEKS, SEC_A, marker="o", label="Section A")
    ax.plot(WEEKS, SEC_B, marker="s", label="Section B")
    ax.set(title="Section B holds steady; Section A swings and finishes 45 minutes lower",
           xlabel="Week", ylabel="Active minutes per student (weekly mean)", ylim=(0, 260))
    ax.annotate("A peaks at 240 (Week 4)", xy=(4, 240), xytext=(5.5, 252), arrowprops={"arrowstyle": "->"})
    ax.annotate("A ends at 150", xy=(10, 150), xytext=(7.6, 120), arrowprops={"arrowstyle": "->"})
    ax.set_xticks(WEEKS)
    ax.legend(loc="lower left")
    ax.grid(alpha=0.3)
    fig.text(0.01, 0.01, "Source: EDT 6990 synthetic engagement dataset (n = 2 sections)", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "aisha_rahman_engagement_chart.png", dpi=130)
    plt.close(fig)


def figures():
    """Figures embedded inside papers and decks (written to FIG, not served on their own)."""
    def save(fig, name):
        fig.tight_layout()
        fig.savefig(FIG / name, dpi=110)
        plt.close(fig)

    # Maya: indicators mapped onto Zimmerman's three SRL phases.
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.axis("off")
    phases = [("Forethought", "Indicator: planned vs\nscheduled study sessions", (0.18, 0.62)),
              ("Performance", "Indicator: practice-quiz\nattempts + feedback", (0.82, 0.62)),
              ("Self-reflection", "Indicator: weekly\nreflection prompt", (0.5, 0.15))]
    for name, ind, (x, y) in phases:
        ax.text(x, y, f"{name}\n\n{ind}", ha="center", va="center", fontsize=10,
                bbox={"boxstyle": "round,pad=0.6", "fc": "#e8f0fe", "ec": "#3367d6"})
    for (x1, y1), (x2, y2) in [((0.33, 0.66), (0.66, 0.66)), ((0.78, 0.45), (0.6, 0.25)), ((0.4, 0.25), (0.22, 0.45))]:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops={"arrowstyle": "->", "lw": 1.5})
    ax.set_title("Dashboard indicators mapped to Zimmerman's (2002) SRL cycle", fontsize=11)
    save(fig, "maya_srl_mapping.png")

    # Zoe: goal-based dashboard mockup, self-referenced progress, no peer ranking.
    fig, ax = plt.subplots(figsize=(7, 3.6))
    weeks = ["Wk 1", "Wk 2", "Wk 3", "Wk 4", "Wk 5"]
    ax.bar(weeks, [3, 3, 4, 4, 4], color="#d0d7e2", label="Your goal (practice sets)")
    ax.bar(weeks, [2, 3, 3, 4, 2], width=0.5, color="#2e7d32", label="Completed")
    ax.set(ylabel="Practice sets per week", ylim=(0, 5), title="Mockup: goal vs completed practice (self-referenced, no class rank)")
    ax.text(4, 4.4, "Next step: schedule 2 short\nsessions before Friday", ha="center", fontsize=8)
    ax.legend(loc="upper left", fontsize=8)
    save(fig, "zoe_dashboard_mockup.png")

    # Sofia: misleading chart, truncated axis, no n or source, title overstates a 3-point gap.
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(["No dashboard", "Dashboard"], [78, 81], color=["#999999", "#e53935"])
    ax.set(ylim=(76.5, 81.5), ylabel="Final grade", title="Dashboards raise grades 40%!")
    save(fig, "sofia_grades_chart.png")

    # Maya deck: StudyPilot weekly plan screen.
    fig, ax = plt.subplots(figsize=(6, 3.6))
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    ax.bar(days, [1, 0, 1, 0, 1, 1, 0], color="#90caf9", label="Planned retrieval session")
    ax.bar(days, [1, 0, 1, 0, 0, 1, 0], width=0.5, color="#1565c0", label="Completed")
    ax.set(yticks=[], title="StudyPilot: this week's spaced-practice plan (3 of 4 done)")
    ax.legend(fontsize=8, loc="upper right")
    save(fig, "maya_studypilot_plan.png")

    # Hana deck: mastery progress per algebra skill.
    fig, ax = plt.subplots(figsize=(6, 3.6))
    skills = ["Integers", "Fractions", "Linear eq.", "Inequalities", "Graphing"]
    ax.barh(skills, [100, 100, 67, 33, 0], color="#6a1b9a")
    ax.axvline(100, ls="--", color="gray")
    ax.set(xlim=(0, 110), xlabel="Progress to mastery (3 correct in a row = 100%)", title="MathBridge: student skill map")
    save(fig, "hana_mastery_map.png")

    # Omar deck: one synthetic reader's fluency over six weeks vs benchmark.
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(range(1, 7), [52, 55, 59, 63, 66, 71], marker="o", label="Sample student (synthetic)")
    ax.axhline(87, ls="--", color="gray", label="Grade 3 spring benchmark")
    ax.set(xlabel="Week of ReadAlong use", ylabel="Words correct per minute", ylim=(40, 95), title="Pilot mockup: weekly fluency report")
    ax.legend(fontsize=8)
    save(fig, "omar_wcpm_chart.png")

    # Lucas deck: unsourced learning-styles infographic.
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.pie([65, 20, 10, 5], labels=["Visual 65%", "Auditory 20%", "Reading 10%", "Kinesthetic 5%"],
           colors=["#ff7043", "#ffca28", "#66bb6a", "#42a5f5"])
    ax.set_title("Students by learning style\n(learn 30% more when matched!)")
    save(fig, "lucas_styles_pie.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    figures()
    write_pdf("edt6990_syllabus.pdf", "EDT 6990: AI and Learning Analytics in Education — Syllabus", "Fall 2026 · Demo course (synthetic)", SYLLABUS)
    write_pptx("week3_srl_dashboards_lecture.pptx", LECTURE_SLIDES)
    write_docx("week6_ethics_reading_guide.docx", "Week 6 Reading Guide: Ethics of Learning Analytics", "EDT 6990 · Demo course (synthetic)", READING_GUIDE)

    byline = "EDT 6990 Research Paper · {}"
    write_pdf("maya_okafor_research_paper.pdf", "Designing Dashboards That Support Self-Regulated Learning", byline.format("Maya Okafor"), MAYA)
    write_docx("daniel_reyes_research_paper.docx", "Learning Analytics Dashboards and Self-Regulated Learning", byline.format("Daniel Reyes"), DANIEL)
    write_pdf("priya_natarajan_research_paper.pdf", "Dashboards and Student Self-Regulation", byline.format("Priya Natarajan"), PRIYA)
    write_docx("liam_oconnell_research_paper.docx", "Gamification and Customer Retention in Mobile Apps", byline.format("Liam O'Connell"), LIAM)
    write_pdf("sofia_lindqvist_research_paper.pdf", "How Dashboards Improve Self-Regulated Learning", byline.format("Sofia Lindqvist"), SOFIA)
    write_pdf("zoe_kowalski_research_paper.pdf", "From Reporting to Regulating: Dashboard Design for Self-Regulated Learning", byline.format("Zoe Kowalski"), ZOE)
    write_pptx("maya_okafor_ai_tutor_pitch.pptx", MAYA_DECK)

    write_pptx("hana_takahashi_ai_tutor_pitch.pptx", HANA)
    write_pptx("lucas_moreau_ai_tutor_pitch.pptx", LUCAS)
    write_pptx("aisha_rahman_ai_tutor_pitch.pptx", AISHA)
    write_pptx("omar_haddad_ai_tutor_pitch.pptx", OMAR)

    charts()
    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size:>8}  {f.name}")


if __name__ == "__main__":
    main()
