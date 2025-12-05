# User Scenarios

These scenarios illustrate end-to-end journeys through the platform from a user perspective.

## Scenario 1: Job Seeker Researches a Company and Logs Learnings
1. Open the Next.js app and browse companies (calls `GET /companies`).
2. Click a company to view its dossier with insights, founder profile, and hiring signals (calls `GET /companies/{id}`).
3. Ask a question about the company via the chat widget (calls `POST /chat` with filters to scope context).
4. Capture personal notes and tags about the company (calls `POST /learning-logs`).
5. Save interest state and notes for follow-up (calls `POST /companies/{id}/application`).

## Scenario 2: Preparing a Founder Outreach Email
1. While viewing a company dossier, choose **Generate Founder Email**.
2. Provide personal background and why you are interested.
3. Backend builds company context and generates a tailored draft through OpenAI (calls `POST /companies/{id}/generate-founder-email`).
4. Review, edit, and save the draft; optionally mark when the email was sent (updates via `POST /companies/{id}/application`).

## Scenario 3: Building a Public Personal Space
1. Navigate to profile settings and update public space (calls `POST /users/space/update`).
2. Upload a resume file (calls `POST /users/upload-resume`).
3. Provide portfolio URL to scrape recent work; backend stores extracted highlights (calls `POST /users/scrape-portfolio`).
4. Share the public link (served via `GET /users/public/{email}`) with recruiters.

## Scenario 4: Company-Side Recruiter Signup
1. A recruiter selects **Company Signup** and enters company + contact details (calls `POST /companies/signup`).
2. Recruiter’s account is associated with the company record via `CompanyUser`.
3. Recruiter can view applicants and their statuses once matches/applications exist.

## Scenario 5: Generating Matches for a Seeker
1. A signed-in seeker maintains a profile with skills and preferences (calls `POST /users/profile`).
2. Trigger match generation (calls `POST /matches/generate`), which scores companies and writes `Match` records.
3. Review matches (calls `GET /matches`), then drill into dossiers or start an application.
