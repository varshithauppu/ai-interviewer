const root = document.getElementById("screen-root");
const loading = document.getElementById("loading");
const loadingText = document.getElementById("loading-text");
const errorBanner = document.getElementById("error-banner");
let savedAccount = null;
try { savedAccount = JSON.parse(localStorage.getItem("ai_interviewer_account") || "null"); } catch (_) {}
const savedDemo = localStorage.getItem("ai_interviewer_demo") === "true";

const state = {
  candidateId: null,
  candidateName: savedAccount?.user?.name || null,
  interviewId: null,
  ownerToken: null,
  mode: "text",
  videoUrl: null,
  modeNotice: "",
  resumeFile: null,
  questionFallbackNotice: "",
  remainingSeconds: 300,
  timerId: null,
  auth: savedAccount,
  demo: savedDemo,
};

function setLoading(text, visible) {
  loadingText.textContent = text;
  loading.hidden = !visible;
}

function showError(message) {
  errorBanner.textContent = message || "";
  errorBanner.hidden = !message;
  if (message) window.scrollTo({ top: 0, behavior: "smooth" });
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const ownerToken = options.ownerToken || state.ownerToken;
  if (ownerToken) headers["X-Session-Token"] = ownerToken;
  if (state.auth?.access_token && !options.anonymous) {
    headers.Authorization = `Bearer ${state.auth.access_token}`;
  }
  const { ownerToken: _ownerToken, anonymous: _anonymous, ...fetchOptions } = options;
  const response = await fetch(path, { ...fetchOptions, headers });
  let data = {};
  try { data = await response.json(); } catch (_) {}
  if (!response.ok) throw new Error(data.detail || "The request could not be completed.");
  return data;
}

function escapeHtml(value) {
  const span = document.createElement("span");
  span.textContent = value == null ? "" : String(value);
  return span.innerHTML;
}

function icon(name) {
  const icons = {
    spark: '<svg viewBox="0 0 24 24"><path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3Z"/><path d="m18 16 .8 2.2L21 19l-2.2.8L18 22l-.8-2.2L15 19l2.2-.8L18 16Z"/></svg>',
    chart: '<svg viewBox="0 0 24 24"><path d="M4 20V10m5 10V4m6 16v-7m5 7V7"/></svg>',
    file: '<svg viewBox="0 0 24 24"><path d="M14 3H6v18h12V7l-4-4Z"/><path d="M14 3v5h5M9 13h6m-6 4h6"/></svg>',
    video: '<svg viewBox="0 0 24 24"><rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3"/></svg>',
    chat: '<svg viewBox="0 0 24 24"><path d="M21 12a8 8 0 0 1-8 8H8l-5 2 1.7-5A8 8 0 1 1 21 12Z"/><path d="M8 12h.01M12 12h.01M16 12h.01"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="M20 11.2V12a8 8 0 1 1-4.7-7.3"/><path d="m8.5 11.5 2.5 2.5L21 4"/></svg>',
    target: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/></svg>',
    user: '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
    upload: '<svg viewBox="0 0 24 24"><path d="M12 16V4m-4 4 4-4 4 4"/><path d="M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></svg>',
    trophy: '<svg viewBox="0 0 24 24"><path d="M8 21h8m-4-4v4m-4-17h8v5a4 4 0 0 1-8 0V4Z"/><path d="M8 6H4v2a4 4 0 0 0 4 4m8-6h4v2a4 4 0 0 1-4 4"/></svg>',
    book: '<svg viewBox="0 0 24 24"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21V5.5Z"/><path d="M4 17a2.5 2.5 0 0 1 2.5-2.5H20"/></svg>',
    history: '<svg viewBox="0 0 24 24"><path d="M3 12a9 9 0 1 0 2.6-6.4L3 8"/><path d="M3 3v5h5m4-1v5l3 2"/></svg>',
    lightbulb: '<svg viewBox="0 0 24 24"><path d="M9 18h6m-5 4h4m-2-21a7 7 0 0 0-4 12.7c.6.4 1 1 1 1.8h6c0-.8.4-1.4 1-1.8A7 7 0 0 0 12 1Z"/></svg>',
    shield: '<svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/><path d="m9 12 2 2 4-4"/></svg>',
  };
  return icons[name] || "";
}

function tagList(items) {
  if (!items?.length) return '<span class="tag muted-tag">Not stated</span>';
  return items.map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join("");
}

function navMarkup(current = "") {
  const accountActions = state.auth
    ? `<button class="text-button account-name" data-action="dashboard">${escapeHtml(state.auth.user.name)}</button><button class="button compact" data-action="logout">Log Out</button>`
    : `<button class="text-button" data-action="login">Log In</button><button class="button compact" data-action="signup">Create Account</button>`;
  return `
    <header class="site-header">
      <a class="brand" href="#" data-action="home" aria-label="AI Interviewer home">
        <span class="brand-mark">${icon("spark")}</span>
        <span>AI <strong>Interviewer</strong></span>
      </a>
      <nav class="main-nav" aria-label="Main navigation">
        <a href="#" data-action="home" class="${current === "home" ? "active" : ""}">Home</a>
        <a href="#features">Features</a>
        <a href="#how-it-works">How It Works</a>
        <a href="#about">About</a>
      </nav>
      <div class="nav-actions">
        ${accountActions}
        <button class="button compact button-outline" data-action="dashboard">Go to Dashboard</button>
      </div>
      <button class="menu-button" aria-label="Open menu" data-action="menu">${icon("chat")}</button>
    </header>`;
}

function bindNavigation() {
  root.querySelectorAll("[data-action]").forEach((element) => {
    element.addEventListener("click", (event) => {
      const action = element.dataset.action;
      if (action === "home") { event.preventDefault(); landingScreen(); }
      if (action === "dashboard") { event.preventDefault(); state.auth ? dashboardScreen() : loginScreen(); }
      if (action === "setup") { event.preventDefault(); state.auth || state.demo ? setupScreen() : loginScreen(); }
      if (action === "demo") { event.preventDefault(); startDemo(); }
      if (action === "login") { event.preventDefault(); loginScreen(); }
      if (action === "signup") { event.preventDefault(); signupScreen(); }
      if (action === "logout") { event.preventDefault(); logoutAccount(); }
      if (action === "menu") {
        event.preventDefault();
        document.querySelector(".main-nav")?.classList.toggle("open");
      }
    });
  });
}

function landingScreen() {
  showError("");
  stopTimer();
  root.innerHTML = `
    ${navMarkup("home")}
    <main>
      <section class="hero">
        <div class="hero-copy">
          <span class="hero-badge"><span></span> Your personal AI interview coach</span>
          <h1>Practice Smarter.<br><span>Interview Better.</span><br>Get Hired.</h1>
          <p>Your personal AI interviewer helps you prepare for real-world interviews, improve your answers, identify skill gaps, and build confidence.</p>
          <div class="hero-actions">
            <button class="button large" data-action="setup">Start Free Interview <span>→</span></button>
            <a class="button ghost large" href="#features">Explore Features</a>
          </div>
          <button class="demo-link" data-action="demo">Just looking? <strong>Try the demo</strong> — no account needed</button>
          <div class="trust-row">
            <span>${icon("check")} Role-specific questions</span>
            <span>${icon("check")} Detailed feedback</span>
            <span>${icon("check")} Resume analysis</span>
          </div>
        </div>
        <div class="hero-visual" aria-label="AI interview dashboard preview">
          <div class="preview-glow"></div>
          <div class="preview-card">
            <div class="preview-top">
              <div><span class="live-dot"></span><strong>AI Interview</strong></div>
              <span class="timer-chip">05:00</span>
            </div>
            <div class="video-preview">
              <div class="avatar-orb">
                <div class="avatar-face">AI</div>
                <div class="voice-bars"><i></i><i></i><i></i><i></i><i></i></div>
              </div>
              <span class="avatar-label">AI Interviewer</span>
            </div>
            <div class="question-preview">
              <span>QUESTION 3 OF 5</span>
              <p>Describe a challenging project and how you approached it.</p>
            </div>
          </div>
          <div class="floating-card score-card">
            <span class="floating-icon">${icon("chart")}</span>
            <div><small>Interview score</small><strong>84/100</strong></div>
          </div>
          <div class="floating-card skill-card">
            <span class="floating-icon purple">${icon("target")}</span>
            <div><small>Skills detected</small><strong>12 skills</strong></div>
          </div>
        </div>
      </section>

      <section class="features-section" id="features">
        <div class="section-heading">
          <span class="eyebrow">Everything you need</span>
          <h2>Prepare with confidence</h2>
          <p>A complete interview practice experience, built around your resume and target role.</p>
        </div>
        <div class="feature-grid">
          ${featureCard("spark", "AI-Powered Interviews", "Practise with questions generated around your resume, projects, and target role.")}
          ${featureCard("file", "Resume Analysis", "Extract your skills, experience, education, projects, tools, and improvement areas.")}
          ${featureCard("video", "Video Interview", "Talk with your configured Beyond Presence Managed Agent during interview practice.")}
          ${featureCard("chat", "Text Interview", "Answer questions in a focused chat-style experience and move at your own pace.")}
          ${featureCard("chart", "Instant Feedback", "Receive structured answer evaluation and actionable suggestions after every interview.")}
          ${featureCard("target", "Skill Gap Detection", "Compare your resume with the role's expected skills and identify what to learn next.")}
        </div>
      </section>

      <section class="steps-section" id="how-it-works">
        <div class="section-heading">
          <span class="eyebrow">How it works</span>
          <h2>Four steps to interview readiness</h2>
        </div>
        <div class="steps-grid">
          ${stepCard("01", "Enter Your Details", "Add your name and the job role you want to prepare for.")}
          ${stepCard("02", "Upload Your Resume", "Upload a PDF resume so the questions match your experience.")}
          ${stepCard("03", "Start Your Interview", "Choose text or video mode and practise with a five-minute session.")}
          ${stepCard("04", "Get Your Results", "Review your scorecard, answer feedback, and recommended improvements.")}
        </div>
      </section>

      <section class="why-section">
        <div class="why-copy">
          <span class="eyebrow">Why AI Interviewer</span>
          <h2>Practice the way real interviews work.</h2>
          <p>Build the confidence to communicate clearly, explain your thinking, and support every answer with real experience.</p>
          <div class="why-list">
            <span>${icon("check")} Personalized interview questions</span>
            <span>${icon("check")} Realistic interview flow</span>
            <span>${icon("check")} Resume-based question generation</span>
            <span>${icon("check")} AI-powered performance evaluation</span>
            <span>${icon("check")} Actionable answer feedback</span>
            <span>${icon("check")} Skill improvement recommendations</span>
          </div>
        </div>
        <div class="why-panel">
          <div class="panel-header"><span>Performance overview</span><strong>Practice report</strong></div>
          <div class="ring-row">
            <div class="mini-ring">84<small>%</small></div>
            <div><strong>Strong progress</strong><p>Clear, relevant examples and improving technical depth.</p></div>
          </div>
          <div class="skill-bars">
            <div><span>Communication</span><strong>86%</strong><i><b style="width:86%"></b></i></div>
            <div><span>Technical accuracy</span><strong>78%</strong><i><b style="width:78%"></b></i></div>
            <div><span>Problem solving</span><strong>82%</strong><i><b style="width:82%"></b></i></div>
          </div>
        </div>
      </section>

      <section class="about-section" id="about">
        <span class="eyebrow">About AI Interviewer</span>
        <p>AI Interviewer is an interview preparation platform that helps students and job seekers improve their skills through personalized practice and intelligent feedback.</p>
      </section>

      <section class="cta-section">
        <div>
          <span class="eyebrow light">Start practicing today</span>
          <h2>Ready to Ace Your Next Interview?</h2>
          <p>Take the next step toward your dream career.</p>
        </div>
        <button class="button white large" data-action="setup">Start Your Interview <span>→</span></button>
      </section>
    </main>
    ${footerMarkup()}`;
  bindNavigation();
}

function featureCard(iconName, title, text) {
  return `<article class="feature-card"><span class="feature-icon ${iconName}">${icon(iconName)}</span><h3>${title}</h3><p>${text}</p></article>`;
}

function stepCard(number, title, text) {
  const stepIcons = { "01": "user", "02": "upload", "03": "video", "04": "trophy" };
  return `<article class="step-card"><div class="step-icon">${icon(stepIcons[number] || "spark")}<span>${number}</span></div><h3>${title}</h3><p>${text}</p></article>`;
}

function footerMarkup() {
  return `
    <footer class="site-footer">
      <div class="footer-brand">
        <a class="brand footer-logo" href="#"><span class="brand-mark">${icon("spark")}</span><span>AI <strong>Interviewer</strong></span></a>
        <p>Personalized AI interview practice for students and job seekers.</p>
      </div>
      <div><h3>Quick links</h3><a href="#" data-action="home">Home</a><a href="#features">Features</a><a href="#how-it-works">How It Works</a><a href="#about">About</a></div>
      <div><h3>Features</h3><a href="#features">Resume Analysis</a><a href="#features">Text Interview</a><a href="#features">Video Interview</a><a href="#features">AI Feedback</a></div>
      <div><h3>Contact</h3><p>Project support</p><p>AI Interviewer</p><p>Final-year project platform</p></div>
    </footer>
    <div class="copyright">© ${new Date().getFullYear()} AI Interviewer. All rights reserved.</div>`;
}

function authPageMarkup(mode, content) {
  return `
    <main class="auth-page">
      <header class="auth-header"><a class="brand" href="#" data-action="home"><span class="brand-mark">${icon("spark")}</span><span>AI <strong>Interviewer</strong></span></a><button class="button ghost auth-demo-button" data-action="demo">Try Demo</button></header>
      <section class="auth-layout">
        <div class="auth-promo">
          <span class="eyebrow light">Your next opportunity starts here</span>
          <h1>Make every interview a little less intimidating.</h1>
          <p>Get personalized practice, thoughtful feedback, and a clearer path to your next role.</p>
          <div class="auth-benefits"><span>${icon("check")} Questions tailored to your resume</span><span>${icon("check")} Actionable AI feedback</span><span>${icon("check")} Practice on your schedule</span></div>
          <div class="auth-promo-card"><span class="floating-icon">${icon("chart")}</span><div><small>Your preparation journey</small><strong>Practice. Learn. Improve.</strong></div></div>
        </div>
        <section class="auth-card">
          <div class="auth-card-heading"><span class="eyebrow">${mode === "login" ? "Welcome back" : "Get started for free"}</span><h2>${mode === "login" ? "Log in to your account" : "Create your account"}</h2><p>${mode === "login" ? "Continue your interview preparation." : "Save your progress and keep your interview history."}</p></div>
          ${content}
          <div class="auth-switch">${mode === "login"
            ? `New to AI Interviewer? <button data-action="signup">Create an account</button>`
            : `Already have an account? <button data-action="login">Log in</button>`}</div>
          <div class="auth-divider"><span>OR</span></div>
          <button class="button ghost full demo-login" data-action="demo">${icon("chat")} Try the demo without an account</button>
        </section>
      </section>
      <p class="auth-footnote">Your account is used to save interview progress and results. You can try the demo without signing up.</p>
    </main>`;
}

function loginScreen() {
  showError("");
  stopTimer();
  root.innerHTML = authPageMarkup("login", `
    <form id="login-form" class="auth-form" novalidate>
      <div class="field"><label for="login-email">Email address</label><input id="login-email" type="email" autocomplete="email" placeholder="you@example.com" required></div>
      <div class="field"><label for="login-password">Password</label><input id="login-password" type="password" autocomplete="current-password" placeholder="Enter your password" required></div>
      <button class="button full large" type="submit">Log In <span>→</span></button>
    </form>`);
  bindNavigation();
  document.getElementById("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { showError("Enter a valid email address."); return; }
    if (!password) { showError("Enter your password."); return; }
    try {
      setLoading("Logging in...", true);
      acceptAccount(await api("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
        anonymous: true,
      }));
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

function signupScreen() {
  showError("");
  stopTimer();
  root.innerHTML = authPageMarkup("signup", `
    <form id="signup-form" class="auth-form" novalidate>
      <div class="field"><label for="signup-name">Full name</label><input id="signup-name" autocomplete="name" placeholder="Your name" required></div>
      <div class="field"><label for="signup-email">Email address</label><input id="signup-email" type="email" autocomplete="email" placeholder="you@example.com" required></div>
      <div class="field"><label for="signup-password">Password</label><input id="signup-password" type="password" autocomplete="new-password" placeholder="At least 8 characters" minlength="8" required></div>
      <div class="field"><label for="signup-confirm">Confirm password</label><input id="signup-confirm" type="password" autocomplete="new-password" placeholder="Enter your password again" required></div>
      <button class="button full large" type="submit">Create Account <span>→</span></button>
    </form>`);
  bindNavigation();
  document.getElementById("signup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = document.getElementById("signup-name").value.trim();
    const email = document.getElementById("signup-email").value.trim();
    const password = document.getElementById("signup-password").value;
    const confirmation = document.getElementById("signup-confirm").value;
    if (!name) { showError("Enter your full name."); return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { showError("Enter a valid email address."); return; }
    if (password.length < 8) { showError("Use a password with at least 8 characters."); return; }
    if (password !== confirmation) { showError("Your passwords do not match."); return; }
    try {
      setLoading("Creating your account...", true);
      acceptAccount(await api("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password }),
        anonymous: true,
      }));
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

function acceptAccount(account) {
  state.auth = account;
  state.candidateName = account.user.name;
  state.demo = false;
  localStorage.removeItem("ai_interviewer_demo");
  localStorage.setItem("ai_interviewer_account", JSON.stringify(account));
  dashboardScreen();
}

async function logoutAccount() {
  try {
    await api("/api/auth/logout", { method: "POST" });
    localStorage.removeItem("ai_interviewer_account");
    const history = JSON.parse(localStorage.getItem("ai_interviewer_history") || "[]");
    localStorage.setItem("ai_interviewer_history", JSON.stringify(history.filter((item) => !item.accountOwned)));
    state.auth = null;
    state.candidateName = null;
    state.candidateId = null;
    state.interviewId = null;
    state.ownerToken = null;
    state.demo = false;
    localStorage.removeItem("ai_interviewer_demo");
    landingScreen();
  } catch (error) { showError(error.message); }
}

function startDemo() {
  localStorage.setItem("ai_interviewer_demo", "true");
  Object.assign(state, {
    candidateId: null,
    candidateName: null,
    interviewId: null,
    ownerToken: null,
    mode: "text",
    resumeFile: null,
    demo: true,
  });
  setupScreen();
}

async function dashboardScreen() {
  if (!state.auth && !state.demo) {
    loginScreen();
    return;
  }
  showError("");
  stopTimer();
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="dashboard-shell">
      <section class="dashboard-head">
        <div><span class="eyebrow">Interview dashboard</span><h1>Welcome${state.candidateName ? `, ${escapeHtml(state.candidateName)}` : ""}</h1><p>Prepare, practise, and track your interview progress.</p></div>
        <button class="button" data-action="setup">New Interview</button>
      </section>
      <section class="dashboard-grid">
        <article class="dash-card latest-score"><div class="dash-card-heading"><span>Latest interview score</span><i class="metric-icon lavender">${icon("chart")}</i></div><strong id="latest-score">—</strong><small id="latest-score-label">Complete an interview to see results</small></article>
        <article class="dash-card"><div class="dash-card-heading"><span>Resume status</span><i class="metric-icon mint">${icon("file")}</i></div><strong id="resume-status">Not uploaded</strong><small id="resume-detail">Upload a PDF to begin analysis</small></article>
        <article class="dash-card"><div class="dash-card-heading"><span>Interview history</span><i class="metric-icon peach">${icon("history")}</i></div><strong id="history-count">0</strong><small>${state.auth ? "Saved to your account" : "Saved in this browser"}</small></article>
      </section>
      <section class="dashboard-content">
        <div class="dash-panel"><div class="panel-title"><h2>Recent interviews</h2></div><div id="history-list" class="history-list"><div class="empty-state"><span>${icon("chat")}</span><h3>No interviews yet</h3><p>Start your first AI interview to build your practice history.</p><button class="button" data-action="setup">Start an Interview</button></div></div></div>
        <aside class="dash-panel">
          <div class="panel-title"><h2>Preparation checklist</h2></div>
          <div class="checklist"><span>${icon("check")} Enter student details</span><span>${icon("check")} Upload your resume</span><span>${icon("check")} Choose a mode</span><span>${icon("check")} Complete your scorecard</span></div>
          <div class="role-tip"><strong>Interview tip</strong><p>Use specific examples and explain the reasoning behind every technical decision.</p></div>
        </aside>
      </section>
    </main>`;
  bindNavigation();
  await loadDashboardData();
}

async function loadDashboardData() {
  let history = JSON.parse(localStorage.getItem("ai_interviewer_history") || "[]");
  if (state.auth) {
    try {
      history = history.filter((item) => !item.accountOwned || item.accountId === state.auth.user.id);
      const accountHistory = (await api("/api/account/interviews"))
        .map((item) => ({ ...item, accountOwned: true, accountId: state.auth.user.id }));
      const merged = [...accountHistory, ...history.filter((entry) => !accountHistory.some((item) => item.id === entry.id))];
      history = merged;
      localStorage.setItem("ai_interviewer_history", JSON.stringify(history.slice(0, 50)));
    } catch (error) {
      showError(error.message);
      return;
    }
  }
  document.getElementById("history-count").textContent = history.length;
  const list = document.getElementById("history-list");
  if (!history.length) return;
  const items = await Promise.all(history.slice(0, 6).map(async (entry) => {
    try {
      const data = await api(`/api/interviews/${entry.id}`, { ownerToken: entry.ownerToken, headers: {} });
      return { ...entry, ...data };
    } catch (error) {
      if (state.auth) return entry;
      throw error;
    }
  }));
  const completed = items.filter((item) => item.status === "completed");
  if (completed.length) {
    document.getElementById("latest-score").textContent = `${Math.round(completed[0].overall_score || 0)}/100`;
    document.getElementById("latest-score-label").textContent = `${completed[0].role} interview`;
  }
  const resume = items.find((item) => item.resume_analysis);
  if (resume) {
    document.getElementById("resume-status").textContent = "Analyzed";
    document.getElementById("resume-detail").textContent = resume.resume_analysis.summary?.slice(0, 70) || "Resume information available";
  }
  list.innerHTML = items.map((item) => `
    <article class="history-item">
      <span class="history-icon">${icon("chat")}</span>
      <div><strong>${escapeHtml(item.role || "Interview")}</strong><small>${escapeHtml(item.mode || "Text")} mode · ${item.status === "completed" ? "Completed" : "In progress"}</small></div>
      <span class="history-score">${item.overall_score != null ? `${Math.round(item.overall_score)}%` : "—"}</span>
      <button class="icon-button" data-history-id="${escapeHtml(item.id)}" aria-label="Open interview">→</button>
    </article>`).join("");
  list.querySelectorAll("[data-history-id]").forEach((button) => button.addEventListener("click", () => openHistoryItem(button.dataset.historyId)));
}

async function openHistoryItem(id) {
  const history = JSON.parse(localStorage.getItem("ai_interviewer_history") || "[]");
  const entry = history.find((item) => item.id === id);
  if (!entry) return;
  state.interviewId = entry.id;
  state.ownerToken = entry.ownerToken;
  try {
    const interview = await api(`/api/interviews/${id}`);
    if (interview.status === "completed") {
      const result = await api(`/api/interviews/${id}/result`);
      resultScreen(result);
    } else {
      state.candidateName = entry.candidateName;
      resumeScreen();
    }
  } catch (error) { showError(error.message); }
}

function setupScreen() {
  if (!state.auth && !state.demo) {
    loginScreen();
    return;
  }
  showError("");
  stopTimer();
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="setup-shell">
      <div class="setup-progress"><span class="active">1. Details</span><i></i><span>2. Resume</span><i></i><span>3. Interview</span></div>
      <section class="setup-card">
        <div class="setup-copy"><span class="eyebrow">Get started</span><h1>Tell us about your next interview</h1><p>We’ll use these details to personalize questions and prepare a focused practice session.</p><div class="setup-visual">${icon("chat")}<span>Personalized practice</span></div></div>
        <form id="details-form" class="details-form" novalidate>
          <h2>Student details</h2>
          <div class="field"><label for="name">Full name *</label><input id="name" name="name" autocomplete="name" placeholder="Enter your full name" value="${escapeHtml(state.auth?.user.name || state.candidateName || "")}"><p id="name-error" class="field-error"></p></div>
          <div class="field"><label for="email">Email address</label><input id="email" name="email" type="email" autocomplete="email" placeholder="you@example.com" value="${escapeHtml(state.auth?.user.email || "")}"><p id="email-error" class="field-error"></p></div>
          <div class="field"><label for="role">Target job role *</label><input id="role" name="role" list="role-options" placeholder="Select or enter a role"><datalist id="role-options"><option value="AI Engineer"><option value="Python Developer"><option value="Java Developer"><option value="Data Analyst"><option value="Web Developer"><option value="Software Engineer"></datalist><p id="role-error" class="field-error"></p></div>
          <button class="button full large" type="submit">Continue to Resume <span>→</span></button>
        </form>
      </section>
    </main>`;
  bindNavigation();
  document.getElementById("details-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const role = document.getElementById("role").value.trim();
    document.getElementById("name-error").textContent = name ? "" : "Please enter your name.";
    document.getElementById("role-error").textContent = role ? "" : "Please enter a target role.";
    document.getElementById("email-error").textContent = email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? "Enter a valid email address." : "";
    if (!name || !role || (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))) return;
    try {
      setLoading("Creating your interview...", true);
      const candidate = await api("/api/candidates", { method: "POST", anonymous: state.demo, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, email: email || null }) });
      const interview = await api("/api/interviews", { method: "POST", anonymous: state.demo, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ candidate_id: candidate.id, role }) });
      state.candidateId = candidate.id;
      state.candidateName = candidate.name;
      state.interviewId = interview.id;
      state.ownerToken = interview.owner_token;
      saveHistoryEntry({
        id: interview.id,
        ownerToken: interview.owner_token,
        candidateName: candidate.name,
        role,
        status: "created",
        mode: "text",
        accountOwned: Boolean(state.auth && !state.demo),
        accountId: state.auth && !state.demo ? state.auth.user.id : null,
      });
      resumeScreen();
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

function saveHistoryEntry(entry) {
  const history = JSON.parse(localStorage.getItem("ai_interviewer_history") || "[]");
  const next = [entry, ...history.filter((item) => item.id !== entry.id)];
  localStorage.setItem("ai_interviewer_history", JSON.stringify(next.slice(0, 20)));
}

function updateHistoryEntry(update) {
  const history = JSON.parse(localStorage.getItem("ai_interviewer_history") || "[]");
  const next = history.map((item) => item.id === state.interviewId ? { ...item, ...update } : item);
  localStorage.setItem("ai_interviewer_history", JSON.stringify(next));
}

function resumeScreen() {
  showError("");
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="setup-shell">
      <div class="setup-progress"><span class="done">1. Details</span><i class="done"></i><span class="active">2. Resume</span><i></i><span>3. Interview</span></div>
      <section class="upload-card">
        <div class="upload-heading"><span class="eyebrow">Resume analysis</span><h1>Upload your resume</h1><p>Use a text-based PDF for the best extraction results.</p></div>
        <div id="upload-zone" class="upload-zone" tabindex="0" role="button">
          <input id="resume-file" type="file" accept=".pdf,application/pdf">
          <span class="upload-icon">${icon("file")}</span>
          <strong id="upload-name">Choose or drag a PDF here</strong>
          <small>PDF only · Maximum 5 MB</small>
        </div>
        <div class="button-row"><button id="back-button" class="button ghost">Back</button><button id="upload-button" class="button" disabled>Analyze Resume</button></div>
      </section>
    </main>`;
  bindNavigation();
  const zone = document.getElementById("upload-zone");
  const input = document.getElementById("resume-file");
  const button = document.getElementById("upload-button");
  function chooseFile(file) {
    if (!file) return;
    state.resumeFile = file;
    document.getElementById("upload-name").textContent = file.name;
    button.disabled = false;
  }
  zone.addEventListener("click", () => input.click());
  zone.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") input.click(); });
  input.addEventListener("change", () => chooseFile(input.files[0]));
  zone.addEventListener("dragover", (event) => { event.preventDefault(); zone.classList.add("dragging"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragging"));
  zone.addEventListener("drop", (event) => { event.preventDefault(); zone.classList.remove("dragging"); chooseFile(event.dataTransfer.files[0]); });
  document.getElementById("back-button").addEventListener("click", setupScreen);
  button.addEventListener("click", async () => {
    if (!state.resumeFile) return;
    try {
      setLoading("Extracting and analyzing your resume...", true);
      const form = new FormData();
      form.append("file", state.resumeFile);
      const response = await api(`/api/interviews/${state.interviewId}/resume`, { method: "POST", body: form });
      updateHistoryEntry({ status: "processing", resumeAnalysis: response.analysis });
      analysisScreen(response.analysis);
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

function analysisScreen(analysis) {
  showError("");
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="setup-shell wide">
      <div class="setup-progress"><span class="done">1. Details</span><i class="done"></i><span class="done">2. Resume</span><i class="done"></i><span class="active">3. Interview</span></div>
      <section class="analysis-card-large">
        <div class="analysis-heading"><div><span class="eyebrow">Resume review</span><h1>AI analysis complete</h1></div><span class="success-chip">${icon("check")} Resume processed</span></div>
        <div class="summary-box"><h3>Professional summary</h3><p>${escapeHtml(analysis.summary || "No summary could be extracted.")}</p></div>
        <div class="analysis-grid">
          <article><h3><i class="mini-icon lavender">${icon("target")}</i>Skills</h3><div class="tag-list">${tagList(analysis.skills)}</div></article>
          <article><h3><i class="mini-icon mint">${icon("file")}</i>Tools & technologies</h3><div class="tag-list">${tagList(analysis.tools)}</div></article>
          <article><h3><i class="mini-icon peach">${icon("lightbulb")}</i>Potential topics</h3><div class="tag-list">${tagList(analysis.potential_areas_to_ask)}</div></article>
        </div>
        <div class="button-row"><button id="correct-resume" class="button ghost">Upload another resume</button><button id="continue-mode" class="button">Choose Interview Mode</button></div>
      </section>
    </main>`;
  bindNavigation();
  document.getElementById("correct-resume").addEventListener("click", resumeScreen);
  document.getElementById("continue-mode").addEventListener("click", modeScreen);
}

function modeScreen() {
  showError("");
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="setup-shell">
      <div class="setup-progress"><span class="done">1. Details</span><i class="done"></i><span class="done">2. Resume</span><i class="done"></i><span class="active">3. Interview</span></div>
      <section class="mode-card-large">
        <div class="analysis-heading"><div><span class="eyebrow">Choose your format</span><h1>How would you like to interview?</h1></div><span class="time-chip">5-minute session</span></div>
        <div class="mode-grid">
          <article class="mode-option selected" data-mode="text" tabindex="0" role="radio" aria-checked="true"><span class="mode-icon">${icon("chat")}</span><span class="recommended">Recommended</span><h3>Text Interview</h3><p>Read questions and type structured answers. Ideal for practising clarity and technical depth.</p><span class="radio-mark"></span></article>
          <article class="mode-option" data-mode="video" tabindex="0" role="radio" aria-checked="false"><span class="mode-icon">${icon("video")}</span><h3>Video Interview</h3><p>Talk with your configured Beyond Presence Managed Agent. Text fallback is available.</p><span class="radio-mark"></span></article>
        </div>
        <div class="button-row"><button id="mode-back" class="button ghost">Back to Resume</button><button id="start-button" class="button">Start Interview</button></div>
      </section>
    </main>`;
  bindNavigation();
  let selectedMode = "text";
  const options = root.querySelectorAll(".mode-option");
  function select(option) {
    options.forEach((item) => { item.classList.remove("selected"); item.setAttribute("aria-checked", "false"); });
    option.classList.add("selected");
    option.setAttribute("aria-checked", "true");
    selectedMode = option.dataset.mode;
  }
  options.forEach((option) => {
    option.addEventListener("click", () => select(option));
    option.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") select(option); });
  });
  document.getElementById("mode-back").addEventListener("click", resumeScreen);
  document.getElementById("start-button").addEventListener("click", async () => {
    try {
      setLoading("Preparing questions...", true);
      await api(`/api/interviews/${state.interviewId}/mode`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode: selectedMode }) });
      state.mode = selectedMode;
      state.videoUrl = null;
      state.modeNotice = "";
      updateHistoryEntry({ mode: selectedMode, status: "in_progress" });
      const start = await api(`/api/interviews/${state.interviewId}/start`, { method: "POST" });
      state.questionFallbackNotice = start.question_source === "fallback" ? start.question_notice : "";
      if (selectedMode === "video") {
        const video = await api(`/api/interviews/${state.interviewId}/video-session`, { method: "POST" });
        if (!video.available) { state.modeNotice = `${video.message} Continuing in text mode.`; state.mode = "text"; }
        else state.videoUrl = video.embed_url;
      }
      startTimer();
      textInterviewScreen();
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

function startTimer() {
  stopTimer();
  state.remainingSeconds = 300;
  state.timerId = setInterval(() => {
    state.remainingSeconds -= 1;
    const timer = document.getElementById("interview-timer");
    if (timer) timer.textContent = formatTime(state.remainingSeconds);
    if (state.remainingSeconds <= 0) {
      stopTimer();
      completeInterview();
    }
  }, 1000);
}

function stopTimer() {
  if (state.timerId) clearInterval(state.timerId);
  state.timerId = null;
}

function formatTime(seconds) {
  const safe = Math.max(0, seconds);
  return `${String(Math.floor(safe / 60)).padStart(2, "0")}:${String(safe % 60).padStart(2, "0")}`;
}

async function textInterviewScreen() {
  showError("");
  try {
    setLoading("Loading the next question...", true);
    const question = await api(`/api/interviews/${state.interviewId}/questions/current`);
    if (question.complete) { completeInterview(); return; }
    renderQuestion(question);
  } catch (error) { showError(error.message); }
  finally { setLoading("", false); }
}

function renderQuestion(question) {
  const progress = ((question.sequence_number - 1) / question.total) * 100;
  const noticeMarkup = [
    state.questionFallbackNotice && question.sequence_number === 1
      ? `<p class="notice">${escapeHtml(state.questionFallbackNotice)}</p>`
      : "",
    state.modeNotice ? `<p class="notice">${escapeHtml(state.modeNotice)}</p>` : "",
  ].join("");
  const answerMarkup = `<span class="category">${escapeHtml(question.category)}</span><h1>${escapeHtml(question.text)}</h1><div class="field"><label for="answer">Your answer</label><textarea id="answer" maxlength="5000" placeholder="Structure your answer and include a concrete example..."></textarea><div class="answer-meta"><span id="answer-count">0</span>/5000</div></div><button id="submit-answer" class="button submit-answer">Submit Answer <span>→</span></button>`;
  const videoFrame = state.mode === "video" && document.getElementById("video-agent-frame");

  if (videoFrame) {
    document.getElementById("question-counter").textContent = `Question ${question.sequence_number} of ${question.total}`;
    document.getElementById("question-category").textContent = question.category;
    document.getElementById("interview-notices").innerHTML = noticeMarkup;
    document.getElementById("interview-progress").style.width = `${progress}%`;
    document.querySelector(".answer-area").innerHTML = answerMarkup;
  } else {
    root.innerHTML = `
      <main class="interview-shell">
        <header class="interview-header"><div class="brand"><span class="brand-mark">${icon("spark")}</span><span>AI <strong>Interviewer</strong></span></div><div class="interview-status"><span><i></i> Interview in progress</span><strong id="interview-timer">${formatTime(state.remainingSeconds)}</strong></div><button id="end-button" class="button ghost danger">End Interview</button></header>
        <section class="interview-panel">
          <div class="progress-head"><span id="question-counter">Question ${question.sequence_number} of ${question.total}</span><span id="question-category">${escapeHtml(question.category)}</span></div>
          <div id="interview-notices">${noticeMarkup}</div>
          <div class="progress-track"><div id="interview-progress" class="progress-bar" style="width:${progress}%"></div></div>
          ${state.mode === "video" && state.videoUrl ? `<section class="video-agent-panel"><div><strong>Beyond Presence video interviewer</strong><p>Talk with the avatar, then type your answer below to include it in your existing scorecard.</p></div><iframe id="video-agent-frame" class="video-agent-frame" src="${escapeHtml(state.videoUrl)}" title="Beyond Presence video interviewer" allow="camera; microphone; fullscreen" allowfullscreen></iframe></section>` : ""}
          <div class="question-layout${state.mode === "video" && state.videoUrl ? " video-question-layout" : ""}">
            ${state.mode === "video" && state.videoUrl ? "" : `<div class="interviewer-avatar"><div class="avatar-head">AI</div><span>AI Interviewer</span><div class="voice-bars large"><i></i><i></i><i></i><i></i><i></i></div></div>`}
            <div class="answer-area">${answerMarkup}</div>
          </div>
        </section>
      </main>`;
  }
  const answer = document.getElementById("answer");
  answer.addEventListener("input", () => document.getElementById("answer-count").textContent = answer.value.length);
  document.getElementById("end-button").onclick = () => completeInterview();
  document.getElementById("submit-answer").addEventListener("click", async () => {
    const text = answer.value.trim();
    if (!text) { showError("Please enter an answer before continuing."); answer.focus(); return; }
    try {
      setLoading("Saving your answer...", true);
      await api(`/api/interviews/${state.interviewId}/answers`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question_id: question.id, answer_text: text }) });
      showError("");
      await textInterviewScreen();
    } catch (error) { showError(error.message); }
    finally { setLoading("", false); }
  });
}

async function completeInterview() {
  stopTimer();
  try {
    setLoading("Evaluating answers and generating your scorecard...", true);
    await api(`/api/interviews/${state.interviewId}/complete`, { method: "POST" });
    const result = await api(`/api/interviews/${state.interviewId}/result`);
    updateHistoryEntry({ status: "completed", overall_score: result.overall_score });
    resultScreen(result);
  } catch (error) { showError(error.message); }
  finally { setLoading("", false); }
}

function resultScreen(result) {
  stopTimer();
  showError("");
  const evaluations = (result.question_evaluations || []).map((item, index) => `
    <article class="evaluation-row">
      <div class="evaluation-title"><span>0${index + 1}</span><h3>${escapeHtml(item.question)}</h3><strong>${Math.round(item.total_score)} / 100</strong></div>
      <div class="answer-review"><strong>Your answer</strong><p>${escapeHtml(item.answer)}</p></div>
      <div class="criteria">${item.criterion_scores.map((criterion) => `<div><span>${escapeHtml(criterion.name)}</span><strong>${Math.round(criterion.score)}</strong></div>`).join("")}</div>
      <div class="feedback-box"><strong>AI feedback</strong><p>${escapeHtml(item.feedback)}</p></div>
    </article>`).join("");
  root.innerHTML = `
    ${navMarkup("dashboard")}
    <main class="result-shell">
      <section class="result-hero">
        <div><span class="eyebrow">Interview scorecard</span><h1>${escapeHtml(result.candidate_name)}, here’s your performance</h1><p>${escapeHtml(result.role)} · ${escapeHtml(result.mode)} interview</p></div>
        <div class="score-ring"><strong>${Math.round(result.overall_score)}</strong><small>OUT OF 100</small></div>
      </section>
      ${result.score_notice ? `<p class="notice">${escapeHtml(result.score_notice)}</p>` : ""}
      <section class="result-summary">
        <article><i class="summary-icon mint">${icon("check")}</i><div><span>Strengths</span><ul>${(result.strengths || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div></article>
        <article><i class="summary-icon peach">${icon("target")}</i><div><span>Areas to improve</span><ul>${(result.improvement_areas || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div></article>
        <article><i class="summary-icon lavender">${icon("book")}</i><div><span>Topics to revise</span><ul>${(result.topics_to_revise || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div></article>
      </section>
      <section class="recommendation"><span>${icon("lightbulb")}</span><div><strong>Personalized recommendations</strong><p>${escapeHtml(result.assessment)}</p><ul>${(result.recommendations || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div></section>
      <section class="breakdown"><div class="section-heading left"><span class="eyebrow">Answer-by-answer</span><h2>Detailed evaluation</h2></div>${evaluations}</section>
      <div class="button-row result-actions"><button id="back-dashboard" class="button ghost">Back to Dashboard</button><button id="retake" class="button">Retake Interview</button></div>
    </main>`;
  bindNavigation();
  document.getElementById("back-dashboard").addEventListener("click", dashboardScreen);
  document.getElementById("retake").addEventListener("click", setupScreen);
}

landingScreen();
