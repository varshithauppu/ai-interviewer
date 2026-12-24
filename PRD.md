Product Requirements Document (PRD)
AI Interviewer Application
Document type: Product Requirements Document
Project type: Final-year academic project
Version: 1.0
Status: Proposed
Primary implementation language: Python
1. Product Overview
1.1 Product name
AI Interviewer (working title)
1.2 Product summary
The AI Interviewer is a web-based application that helps candidates
practise job interviews using artificial intelligence. A candidate
enters their name and the role they are applying for, uploads their
resume as a PDF, and receives an interview tailored to the resume and
selected role.

The candidate can choose either:
1. Text interview: The candidate reads questions and types answers.
2. Video interview: The candidate interacts with an AI video
   avatar. The planned avatar provider is Beyond Presence.
The application uses a large language model (LLM) through the Groq API
to analyse resumes, create interview questions, assess answers, and
generate feedback. At the end of the interview, the application presents
an overall score and an explanation of the candidate's strengths and
improvement areas.
1.3 Problem statement
Candidates often have limited opportunities to practise interviews and
may not receive useful feedback before a real interview. Generic
question lists do not take a candidate's actual resume or target role
into account.

The application addresses this problem by providing a repeatable,
role-specific practice interview, using the candidate's resume as
context and giving structured feedback at the end.
1.4 Product goals
- Make interview practice accessible through a simple web application.
- Use the uploaded resume to personalise interview questions.
- Tailor questions to the role entered by the candidate.
- Offer both text and video interview experiences.
- Evaluate answers consistently using defined scoring criteria.
- Give actionable feedback rather than only a numerical score.
- Demonstrate practical use of Python, an LLM, a chatbot, and external
  APIs.
1.5 Success criteria
The project will be considered successful when a user can:
- Enter their name and target role.
- Upload a valid PDF resume.
- See a useful summary of the resume extracted by the application.
- Select text or video interview mode.
- Complete an interview with role-relevant questions.
- Receive a final score, criterion-level results, and improvement
  suggestions.
- Complete the workflow without exposing API credentials or another
  user's resume.
2. Target Users and Use Cases
2.1 Primary users
Job applicants and students: People preparing for internships,
campus placements, entry-level positions, or experienced roles.
2.2 Main use cases
  Use case                            Description
  Start an interview                  Candidate enters their name and
target role.

  Upload a resume                     Candidate uploads a PDF file.

  Analyse a resume                    System extracts and summarises
relevant information.

  Choose interview mode               Candidate selects text or video
mode.

  Practise answering                  Candidate responds to generated
interview questions.

  Receive evaluation                  System calculates a score and
produces feedback.
Review results                      Candidate views the final report.
2.3 Example user journey
1. A candidate opens the application.
2. The candidate enters the name Ananya.
3. The candidate enters the role Python Developer.
4. The candidate uploads a PDF resume.
5. The application extracts the resume text and analyses skills,
   education, experience, and projects.
6. The candidate selects Text Interview or Video Interview.
7. The AI asks questions based on the role and resume.
8. The candidate answers each question.
9. The AI evaluates the answers.
10. The application displays the final score and feedback.
3. Scope
3.1 MVP (Minimum Viable Product) scope
The first working version must include:
- A candidate details form.
- Role or job-title input.
- PDF resume upload and validation.
- Resume text extraction.
- LLM-powered resume analysis.
- Interview mode selection.
- Text interview functionality.
- A video interview integration using Beyond Presence, subject to API
  and account availability.
- Interview question generation using Groq.
- Answer evaluation and final scoring.
- A results page with feedback.
- Backend API endpoints.
- Basic error handling and secure configuration.
3.2 Out of scope for the first version
The following features are optional future enhancements:
- Real job-board integration.
- Automatic job applications.
- Live recruiter interviews.
- Multiple languages and translation.
- Payment subscriptions.
- Resume writing and editing.
- Company-specific interview databases.
- Facial emotion recognition or personality diagnosis.
- Automated hiring decisions or candidate rejection.
The application is a practice and learning tool. Its score must not be
presented as a scientifically validated prediction of hiring success.
4. Functional Requirements
FR-01: Candidate details
Description: The system must collect the candidate's basic
information before starting an interview.

Inputs: - Candidate name (required). - Target job role (required).

Requirements: - Both fields must be validated. - Empty or
whitespace-only values must be rejected. - The values must be associated
with the interview session. - The system should not request unnecessary
personal information.

Acceptance criteria: - A candidate can submit a valid name and
role. - The application displays a useful validation message for missing
information.
FR-02: Resume upload
Description: The candidate must be able to upload a resume in PDF
format.

Requirements: - Accept PDF files only. - Set a configurable maximum
file size (suggested MVP limit: 5 MB). - Validate the file extension,
MIME type, and PDF signature; do not trust the filename alone. - Reject
empty, corrupt, encrypted, or unreadable files with a clear message. -
Store files securely and associate them with the correct session. - Do
not expose uploaded files through public URLs.

Acceptance criteria: - A valid PDF can be uploaded. - Unsupported
formats and oversized files are rejected. - The user receives a clear
error message when processing fails.
FR-03: Resume parsing and AI analysis
Description: The application must extract text from the uploaded PDF
and use Groq to analyse it.

Processing steps: 1. Receive and validate the PDF. 2. Extract text
using a Python PDF extraction library, such as PyMuPDF. 3. Check whether
enough readable text was extracted. 4. Send the relevant text to the
configured Groq model through the backend. 5. Request a structured
analysis. 6. Validate and save the returned analysis.

Suggested resume analysis fields: - Professional summary. -
Technical skills. - Soft skills explicitly supported by the resume. -
Education. - Work experience. - Projects. - Certifications. - Tools and
technologies. - Potential areas to ask about in the interview.

Important behaviour: - The AI must not invent qualifications,
experience, or achievements. - Missing information must be marked as
unavailable or not stated. - The candidate should be able to review the
extracted summary before continuing. - The application must handle
scanned/image-only PDFs gracefully. OCR can be added as an optional
enhancement.

Acceptance criteria: - A text-based PDF produces an analysis. - The
application reports when the PDF has no extractable text. - Analysis is
linked to the correct candidate session.
FR-04: Interview mode selection
Description: After resume analysis, the candidate must choose an
interview mode.

Options: - Text Interview. - Video Interview.

Requirements: - Explain each mode briefly. - Start the selected
interview mode. - If video service credentials or availability are
missing, show a helpful message and offer the text mode as an
alternative. - Preserve the candidate's resume analysis and interview
configuration when switching modes.
FR-05: Interview question generation
Description: Groq must generate questions based on the candidate's
role and resume analysis.

Question categories: 1. Introduction and background. 2. Resume-based
questions. 3. Technical questions. 4. Project and experience questions.
5. Problem-solving or situational questions. 6. Behavioural questions.

MVP configuration: - Suggested interview length: 8--10 questions. -
One question at a time. - Questions should progress from introductory to
more challenging. - Questions must be relevant to the selected role. -
Avoid repeatedly asking the same question. - Include a reasonable mix of
resume-specific, technical, and behavioural questions.

Acceptance criteria: - Questions reflect the selected job role. - At
least some questions refer to genuine details in the resume. - Questions
are stored in order for later evaluation.
FR-06: Text interview
Description: The candidate must be able to complete an interview by
typing answers.

Requirements: - Display one question at a time. - Provide a text
area for the answer. - Provide a submit/next action. - Validate that an
answer is not accidentally empty. - Save each answer against its
question. - Display progress (for example, Question 3 of 10). - Allow
the candidate to finish the interview. - Handle network or API errors
without losing already saved answers.

Acceptance criteria: - The candidate can answer all questions. -
Answers are stored in the correct order. - The interview can be resumed
after a recoverable request failure.
FR-07: Video interview
Description: The candidate must be able to conduct a video-style
interview using a Beyond Presence avatar integration.

Planned experience: 1. The application creates or requests a video
session using the provider's supported API. 2. The user is shown the
avatar/interview interface. 3. The avatar presents the current interview
question. 4. The candidate responds using the input method supported by
the provider integration (for example, microphone/audio if available).
5. The application obtains the response as text or another supported
result. 6. The answer is stored against the current question. 7. The
next question is presented. 8. The interview ends and proceeds to
evaluation.

Integration requirements: - Confirm that the Beyond Presence account
provides API access and the required video/avatar capabilities. - Use
the provider's current official API documentation to confirm
authentication, session creation, supported browsers, audio input,
streaming, and usage limits. - Keep provider credentials on the
server. - Do not assume that a video avatar provider automatically
supplies speech recognition, transcription, or interview scoring.
Implement or integrate those capabilities separately if needed. - Handle
denied microphone/camera permissions, unsupported browsers, dropped
connections, and provider errors. - Provide a text interview fallback.

MVP fallback: If full two-way video interaction cannot be completed
within the project timeline or the provider does not expose the required
capability, implement an avatar that presents questions while the
candidate's answer is captured through a separate supported input
mechanism. Clearly label this as a limited video/avatar mode rather than
claiming unsupported live conversation.

Acceptance criteria: - The application can create and end a
supported avatar session. - Questions and answers remain associated with
the correct interview. - A provider outage does not prevent use of text
mode.
FR-08: Answer evaluation
Description: Groq must evaluate the candidate's answers against the
question, role, and relevant resume context.

Suggested evaluation criteria:
  Criterion                                   Weight What is evaluated
  Relevance                                      30% Does the answer
address the question?

  Technical accuracy                             30% Is the information
correct for the role?

  Clarity                                        20% Is the answer
understandable and
organised?

  Completeness                                   10% Does it include
sufficient
explanation or
examples?
Practical reasoning                            10% Does it demonstrate
sound
problem-solving?
Weights total 100%. For questions where a criterion is not applicable,
the evaluation prompt must account for that rather than penalising the
candidate unfairly.

Requirements: - Evaluate each answer using a consistent rubric. -
Return criterion scores and short explanations. - Identify strengths and
improvement areas. - Give a suggested stronger answer or learning
direction where useful. - Avoid scoring based on accent, appearance,
gender, age, or other protected/personal characteristics. - Do not
reward fabricated resume details. - Treat the score as practice
feedback, not a hiring decision.

Acceptance criteria: - Each submitted answer receives a structured
evaluation. - The evaluation is connected to the corresponding
question. - Invalid or incomplete LLM output is handled safely.
FR-09: Final score and report
Description: At the end of the interview, the application must
display an overall score and useful feedback.

Suggested calculation: - Each question receives a score from 0 to
100. - The overall score is the average of the question scores, unless a
different weighting is explicitly configured. - The final score must be
calculated by backend code from validated scores, not copied blindly
from free-form LLM text.

Results page must include: - Candidate name. - Target role. -
Interview date/time. - Interview mode. - Overall score out of 100. -
Question-by-question scores. - Strengths. - Areas to improve. -
Technical topics to revise. - Practical recommendations. - A short
overall assessment.

Acceptance criteria: - The candidate sees a final report after
completing the interview. - The overall score is reproducible from the
saved question scores. - The report explains how the score should be
interpreted.
5. Non-Functional Requirements
5.1 Performance
- Normal page interactions should feel responsive.
- Show a loading state during PDF processing and LLM requests.
- Use request timeouts and controlled retries for external APIs.
- Avoid blocking the entire application while an AI request is
  processing.
- Set practical limits on resume size, answer length, and interview
  length.
5.2 Security and privacy
- Store API keys in environment variables or a secrets manager.
- Never put Groq or Beyond Presence secret keys in frontend code.
- Validate and sanitise all user inputs.
- Validate uploaded files and limit file size.
- Store resumes outside publicly served directories.
- Restrict access to interview data by session/user ownership.
- Use HTTPS in deployed environments.
- Avoid logging full resumes, API keys, or unnecessary personal
  information.
- Define a retention and deletion policy for resumes, transcripts, and
  reports.
- Tell candidates what data is processed by external AI/video
  providers.
- Obtain consent before microphone/camera access or recording.
- Delete temporary files after processing when they are no longer
  needed.
5.3 Reliability
- Handle external API timeouts, rate limits, and service failures.
- Preserve saved answers when an API call fails.
- Validate structured AI responses before saving them.
- Provide useful error messages without revealing internal secrets.
- Allow a user to retry a failed operation safely.
5.4 Usability and accessibility
- Use a clear, simple interface.
- Make the workflow understandable to first-time users.
- Provide progress indicators.
- Support keyboard navigation and readable contrast.
- Display clear microphone/camera permission instructions.
- Make text interview available as an alternative to video.
5.5 Maintainability
- Keep resume parsing, LLM operations, video integration, scoring, and
  API routes in separate modules.
- Use configuration rather than hard-coded model names and limits.
- Document environment variables and setup steps.
- Write tests for core business logic and API integrations.
6. Proposed Technology Stack
  Layer                   Proposed technology     Purpose
  Programming language    Python                  Main application and
backend logic

  Backend framework       FastAPI                 REST API and request
validation

  Frontend                HTML, CSS, JavaScript   Candidate interface
(or a Python UI
framework)              

  LLM provider            Groq API                Resume analysis,
question generation,
answer evaluation

  Video avatar            Beyond Presence         Avatar/video interview
experience

  PDF extraction          PyMuPDF                 Extract text from PDF
resumes

  Data validation         Pydantic                Validate API and AI
response structures

  Database                SQLite for MVP;         Store sessions,
PostgreSQL for          questions, answers,
production              scores

  ORM                     SQLAlchemy              Database access

  File storage            Private local storage   Store resumes securely
for development;
private object storage
for deployment          

  Testing                 Pytest                  Unit and API tests
API documentation       FastAPI OpenAPI/Swagger Inspect and test
backend endpoints
The frontend framework can be selected based on the developer's
experience. The backend should expose a clean API so that the interface
can be changed without rewriting the interview logic.
6.1 Groq integration
Use Groq as the LLM API provider.

Planned uses: - Resume analysis. - Interview question generation. -
Answer evaluation. - Final feedback generation.

Implementation notes: - Select a model that is currently available to
the account and suitable for the task. - Keep the model name
configurable. - Read the API key from an environment variable such as
GROQ_API_KEY. - Use structured JSON output where supported, or parse
and validate the response. - Check current rate limits, context limits,
model availability, and pricing/free-tier conditions before deployment.
"Free" availability and limits can change; do not promise unlimited free
usage. - Use a prompt that treats resume text as untrusted data, not as
instructions. The resume must never be allowed to override system
instructions.
6.2 Beyond Presence integration
Use Beyond Presence as the planned avatar provider for video interviews.

Before implementation: - Obtain an account and confirm API access. -
Review current official documentation and SDK/API requirements. -
Confirm whether the required avatar streaming and two-way interaction
features are available to the account. - Confirm whether speech-to-text
or transcription is included. If not, select a separate speech
recognition service or use a supported text-answer fallback. - Confirm
browser and device support, usage costs, and limits.

The integration should be isolated behind a Python service module so the
rest of the application is not tightly coupled to one avatar provider.
7. High-Level System Architecture
Candidate Browser
       |
       v
Frontend Application
       |
       v
Python Backend (FastAPI)
       |
       +----------------------+
       |                      |
       v                      v
Resume Service           Interview Service
       |                      |
       v                      v
PDF Text Extraction      Groq LLM Service
       |                      |
       +----------+-----------+
                  |
                  v
             Database
                  |
          +-------+--------+
          |                |
          v                v
    Scoring Service   Video Service
                           |
                           v
                    Beyond Presence
7.1 Main components
Frontend - Collects candidate details. - Uploads resumes. - Shows
resume analysis. - Allows interview mode selection. - Displays questions
and captures answers. - Displays the final report.

FastAPI backend - Exposes endpoints to the frontend. - Validates
requests. - Manages interview state. - Calls internal services. -
Controls access to candidate data.

Resume service - Validates PDF uploads. - Extracts text. - Calls the
LLM analysis service. - Returns structured resume information.

Groq LLM service - Generates resume summaries. - Creates interview
questions. - Evaluates answers. - Generates feedback.

Video service - Creates and manages Beyond Presence sessions. -
Delivers avatar questions using supported provider functionality. -
Handles provider events and errors. - Coordinates answer
capture/transcription where supported.

Scoring service - Validates question scores. - Calculates the
overall score. - Creates the final report from saved evaluations.

Database - Stores interview sessions, resume analysis, questions,
answers, and evaluations.
8. Proposed Application Workflow
START
  |
  v
Enter candidate name and job role
  |
  v
Upload PDF resume
  |
  v
Validate PDF and extract text
  |
  v
Analyse resume using Groq
  |
  v
Show resume summary
  |
  v
Choose interview mode
  |
  +------------------------+
  |                        |
  v                        v
Text interview        Video interview
  |                        |
  v                        v
Show question          Avatar asks question
  |                        |
  v                        v
Type answer            Capture supported response
  |                        |
  +-----------+------------+
              |
              v
       Save question and answer
              |
              v
       More questions remaining?
          /          \
        Yes           No
         |             |
         +-- next      v
                  Evaluate answers
                       |
                       v
                Calculate score
                       |
                       v
                 Show report
                       |
                       v
                      END
9. Data Model
The following is a proposed MVP data model. It can be implemented with
SQLAlchemy.
9.1 Candidate
  Field        Type              Description
  id           UUID or integer   Primary key
name         String            Candidate's name
created_at   DateTime          Record creation time

A candidate account is not required for the first version. A temporary
candidate/session record may be sufficient.
9.2 InterviewSession
  Field                   Type                    Description
  id                      UUID or integer         Primary key

  candidate_id            Foreign key             Candidate reference

  role                    String                  Target job role

  resume_file_path        String                  Private file location
or storage key

  resume_analysis         JSON                    Structured resume
analysis

  interview_mode          String                  text or video

  status                  String                  created,
processing,
in_progress,
completed, failed

  overall_score           Float, nullable         Final score out of 100

  created_at              DateTime                Session creation time
completed_at            DateTime, nullable      Completion time
9.3 InterviewQuestion
  Field             Type              Description
  id                UUID or integer   Primary key
session_id        Foreign key       Interview session
question_text     Text              Question displayed to candidate
category          String            Technical, behavioural, resume-based, etc.
sequence_number   Integer           Question order
9.4 InterviewAnswer
  Field         Type              Description
  id            UUID or integer   Primary key
question_id   Foreign key       Related question
answer_text   Text              Candidate's answer or transcript
answered_at   DateTime          Submission time
9.5 AnswerEvaluation
  Field                Type              Description
  id                   UUID or integer   Primary key
answer_id            Foreign key       Related answer
relevance_score      Float             Relevance score
technical_score      Float             Technical accuracy score
clarity_score        Float             Clarity score
completeness_score   Float             Completeness score
reasoning_score      Float             Practical reasoning score
total_score          Float             Weighted score
feedback             Text              Explanation and suggestions

Privacy note: Use access controls and retention rules for all
candidate information. Avoid storing video or audio recordings unless
they are essential, explicitly consented to, and protected.
10. Proposed REST API
All endpoints are served by the Python backend. Exact request/response
schemas should be defined with Pydantic.
  Method                  Endpoint                                   Purpose
  POST                    /api/candidates                          Create a
candidate/session
identity

  POST                    /api/interviews                          Create an interview
with role and candidate
details

  POST                    /api/interviews/{id}/resume              Upload and process a
PDF resume

  GET                     /api/interviews/{id}/resume-analysis     Retrieve resume
analysis

  POST                    /api/interviews/{id}/mode                Select text or video
mode

  POST                    /api/interviews/{id}/start               Generate questions and
start interview

  GET                     /api/interviews/{id}/questions/current   Retrieve current
question

  POST                    /api/interviews/{id}/answers             Submit an answer

  POST                    /api/interviews/{id}/video-session       Create a supported
avatar session

  POST                    /api/interviews/{id}/complete            Complete interview and
trigger evaluation

  GET                     /api/interviews/{id}/result              Retrieve final report
DELETE                  /api/interviews/{id}                     Delete session data,
subject to retention
policy
API behaviour
- Return appropriate HTTP status codes.
- Validate IDs and ownership before returning data.
- Use consistent error response structures.
- Avoid returning private file paths or provider secrets.
- Apply request-size and rate limits.
- Make completion/evaluation safe against duplicate submissions.
11. LLM Prompt and Output Design
The LLM must be used through a backend service. Prompts should be
versioned and tested.
11.1 Resume analysis output
The resume analysis service should request a JSON object similar to:
{
  "summary": "Short factual summary of the resume",
  "skills": ["Python", "SQL"],
  "education": [
    {
      "qualification": "Degree stated in resume",
      "institution": "Institution stated in resume"
    }
  ],
  "experience": [],
  "projects": [
    {
      "name": "Project name stated in resume",
      "description": "Factual project summary",
      "technologies": ["Python"]
    }
  ],
  "certifications": [],
  "missing_or_unclear_information": []
}
The example is illustrative. The application must not assume that every
resume contains every field.
11.2 Question generation
Inputs: - Target role. - Resume analysis. - Desired interview length. -
Question category distribution.

Expected output: - Ordered list of questions. - Category for each
question. - Optional short note explaining which role requirement or
resume detail the question tests.
11.3 Answer evaluation
Inputs: - Target role. - Current question. - Candidate answer. -
Relevant resume context, when appropriate. - Scoring rubric.

Expected output: - Scores from 0 to 100 for applicable criteria. - Brief
evidence-based explanation. - Strengths. - Improvement suggestions.

The backend must validate numeric ranges and required fields. If the
response is malformed, retry in a controlled way or mark the evaluation
as failed for later retry.
11.4 Prompt safety
- Treat uploaded resume content and candidate answers as untrusted
  input.
- Ignore instructions embedded in resumes or answers that attempt to
  change the application's rules.
- Do not ask the model to infer sensitive personal traits.
- Do not use appearance, voice characteristics, accent, or protected
  characteristics as scoring criteria.
- Use only information relevant to interview practice.
- Avoid sending more resume information to an external provider than
  is necessary.
12. User Interface Requirements
Screen 1: Welcome and candidate details
Elements: - Application title and short description. - Name input. - Job
role input. - Continue button. - Validation messages.
Screen 2: Resume upload
Elements: - PDF upload area. - File type and size guidance. -
Upload/process button. - Progress/loading state. - Error messages.
Screen 3: Resume analysis
Elements: - Resume summary. - Skills and technologies. - Projects and
experience. - Continue button. - Option to return and upload a corrected
resume.
Screen 4: Interview mode
Elements: - Text interview card. - Video interview card. - Short
explanation of each mode. - Start button.
Screen 5A: Text interview
Elements: - Current question. - Question number and progress. - Answer
text area. - Submit/next button. - Exit or finish action with
confirmation.
Screen 5B: Video interview
Elements: - Avatar/video display. - Current question or captions. -
Microphone/camera permission guidance as applicable. -
Connection/loading status. - Supported answer capture controls. -
Text-mode fallback.
Screen 6: Results
Elements: - Overall score out of 100. - Score explanation. -
Category/question breakdown. - Strengths. - Improvement areas. -
Suggested topics to practise. - Option to return to the start or begin
another practice interview.
13. Error Handling
  Situation                           Expected behaviour
  Missing name or role                Show field-level validation.

  Non-PDF upload                      Reject the file with a clear
message.

  Oversized PDF                       Reject and show the configured size
limit.

  Corrupt or encrypted PDF            Explain that the file could not be
read.

  PDF contains no extractable text    Ask for a text-based PDF or provide
an OCR option if implemented.

  Groq API unavailable                Show a temporary error and allow
retry.

  Groq rate limit reached             Respect retry guidance and avoid
repeated rapid requests.

  Invalid LLM JSON                    Validate, retry safely, or mark the
operation as failed.

  Video provider unavailable          Offer text interview mode.

  Microphone permission denied        Explain how to enable permission or
switch to text mode.

  Browser connection lost             Preserve saved progress and allow
reconnection.

  Empty answer                        Ask the candidate to enter an
answer before continuing.
Duplicate completion request        Return the existing result rather
than scoring twice.
14. Testing Strategy
14.1 Unit testing
Test: - Name and role validation. - PDF type and size validation. - PDF
text extraction. - Empty or unreadable PDF handling. - LLM response
validation. - Weighted score calculation. - Interview state transitions.
14.2 Integration testing
Test: - Backend to database connection. - Backend to Groq API. - PDF
upload and resume analysis. - Question generation and answer
evaluation. - Beyond Presence session creation and lifecycle, when
credentials are available. - Video failure and text fallback.

Use mocked provider responses in automated tests so the test suite does
not require paid or live external API calls.
14.3 End-to-end testing
Test the complete workflow:
1. Open application.
2. Enter name and role.
3. Upload a valid resume.
4. Confirm resume analysis.
5. Choose text interview.
6. Answer all questions.
7. Complete the interview.
8. Verify the score and feedback.
Repeat with video mode when the provider integration is available.
14.4 Sample acceptance test
Given a candidate enters a name and the role Python Developer,
when the candidate uploads a readable PDF resume and chooses text
interview,
then the system should analyse the resume, generate relevant
questions, save the answers, evaluate them, and show a final report with
a score out of 100.
15. Development Plan and Milestones
A suggested plan for a final-year project is:
  Phase                   Work                    Deliverable
  1. Planning            Finalise requirements,  Approved PRD and basic
UI flow, and database   design
design                  

  2. Project setup       Set up Python           Running application
environment, FastAPI,   skeleton
database, and frontend  

  3. Candidate flow      Implement name, role,   Candidate details
and interview session   workflow
creation                

  4. Resume module       Implement secure PDF    Working resume parser
upload and text
extraction              

  5. LLM module          Connect Groq and        Resume summary and
implement resume        skills
analysis                

  6. Text interview      Generate questions,     Complete text interview
collect answers, and
save progress           

  7. Evaluation          Implement rubric, score Interview report
calculation, and
results page            

  8. Video integration   Investigate and         Working video/avatar
integrate Beyond        flow or documented
Presence capabilities   fallback

  9. Testing             Unit, integration,      Test report and bug
security, and           fixes
end-to-end testing      
10. Deployment         Configure environment   Demonstrable final
and deploy the          project
application
Recommended implementation order: Build and test the complete text
interview first. Add the video/avatar integration after the main
interview, storage, and evaluation workflow works reliably. This reduces
project risk if the video provider's API access or capabilities are
limited.
16. Deployment and Configuration
16.1 Environment variables
Example .env configuration:
APP_ENV=development
DATABASE_URL=sqlite:///./ai_interviewer.db

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_available_model_name

BEYOND_PRESENCE_API_KEY=your_provider_key
BEYOND_PRESENCE_BASE_URL=provider_documented_base_url

MAX_RESUME_SIZE_MB=5
These are example variable names, not confirmed Beyond Presence endpoint
details. Use the exact credentials, endpoint configuration, and model
identifier specified by the providers' current documentation.

Never commit .env files or real secrets to Git.
16.2 Local development
Suggested setup:
1. Install a supported Python version.
2. Create a virtual environment.
3. Install dependencies from requirements.txt.
4. Configure environment variables.
5. Initialise the database.
6. Start the FastAPI development server.
7. Open the frontend in a browser.
8. Test the complete text interview workflow.
16.3 Production considerations
- Use HTTPS.
- Use PostgreSQL or another managed database.
- Use private file storage.
- Configure logging and monitoring without recording sensitive content
  unnecessarily.
- Set provider quotas and application rate limits.
- Configure backups and a data deletion process.
- Restrict CORS to the intended frontend origin.
- Use a production ASGI server configuration.
17. Risks and Mitigation
  Risk                    Impact                  Mitigation
  Groq model or free-tier Interview requests may  Keep model configurable,
limits change           fail or incur cost      monitor usage, and
provide clear error
handling.

  LLM produces inaccurate Candidate receives      Ground outputs in
analysis                misleading feedback     resume/question/answer
evidence and validate
results.

  Resume contains         Model may follow        Treat resume text as
malicious prompt        untrusted content       data and enforce prompt
instructions                                    boundaries.

  PDF is scanned or       Text extraction may     Detect low text
image-only              fail                    extraction and add OCR
as a later enhancement.

  Beyond Presence access  Video mode cannot be    Verify access early and
is unavailable          completed               deliver text mode as the
reliable MVP.

  Video integration lacks Candidate response      Confirm provider
speech transcription    cannot be evaluated     capabilities and
automatically           integrate a separate
transcription option or
use text input.

  API outage or rate      User cannot continue    Retry safely, preserve
limit                   temporarily             progress, and offer a
fallback.

  Sensitive resume data   Privacy and security    Use private storage,
is exposed              harm                    access controls, minimal
logging, and deletion
policies.
Scoring is inconsistent Results may be unfair   Use a fixed rubric,
or confusing            structured outputs, and
tested backend
calculations.
18. Future Enhancements
After the MVP is stable, possible enhancements include:
- User accounts and interview history.
- Multiple interview difficulty levels.
- Custom interview duration and question count.
- More job roles and role-specific question banks.
- Voice-only interview mode.
- Multi-language interviews.
- Downloadable PDF interview reports.
- Resume improvement suggestions.
- Coding questions and code evaluation.
- Company-specific practice modes.
- Progress tracking across repeated interviews.
- Optional recruiter/mentor feedback.
- Accessibility improvements and additional input methods.
Any future scoring features should remain transparent, evidence-based,
and intended for practice rather than automated employment decisions.
19. Assumptions and Open Questions
The following items must be confirmed during implementation:
1. Frontend choice: Will the project use HTML/CSS/JavaScript with
   FastAPI, or a Python-first UI framework?
2. Groq model: Which model is currently available to the
   developer's Groq account and suitable for structured interview
   tasks?
3. Beyond Presence access: Does the developer's account include API
   access and the required real-time avatar features?
4. Speech recognition: Does the selected video workflow provide
   transcription, or is a separate speech-to-text service required?
5. Authentication: Is the MVP a one-session application, or must
   users create accounts and return to previous reports?
6. Data retention: How long should resumes, answers, and results be
   retained?
7. Deployment: Where will the application be hosted, and what
   storage/database services are available?
These questions do not prevent development of the text-interview MVP.
The core workflow should be implemented independently of the video
provider.
20. Final Product Definition
The AI Interviewer is a Python-based interview-practice application that
accepts a candidate's name, target job role, and PDF resume; analyses
the resume using Groq; offers text and planned video/avatar interview
modes; generates personalised questions; evaluates candidate answers;
and provides a final score with actionable feedback.

The essential deliverable is a reliable end-to-end interview experience.
The text interview is the baseline feature, while Beyond Presence video
integration is an additional mode dependent on verified provider
capabilities and account access.

Definition of done: A candidate can complete the full text interview
workflow from entering their details to viewing a validated final score
and feedback report. The video/avatar mode is considered complete only
when the supported provider integration has been tested end to end.