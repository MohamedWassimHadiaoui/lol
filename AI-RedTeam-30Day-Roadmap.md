# 30-Day AI + Red-Team Cybersecurity Roadmap — Month 1 of 2

*A hands-on, day-by-day sprint for a near-beginner. 4+ hours/day. Remote / global-first market.*

**Built for:** someone new to coding *and* Linux/networking who wants a real path into AI + offensive
security and, eventually, bug bounty income.
**Compiled:** July 2026. Links and prices verified around this date — re-check anything time-sensitive.

---

## 0. Read me first (5 minutes — do not skip)

**The honest premise.** You are starting from near-zero technical. That is completely fine, but it means
**Month 1 is a training month, not an earning month.** Anyone promising you bug bounty income in 30 days
from this starting point is selling something. This roadmap front-loads the boring-but-essential
foundations (Linux, networking, how the web works, a little Python) so that the offensive skills in
Weeks 3–4 actually stick. Bug hunting is deliberately introduced only at the very end, so Month 2 can go
bounty-heavy on solid ground.

**What you'll walk away with at Day 30:** a public GitHub portfolio of ~20+ writeups, comfort in a Linux
terminal and Burp Suite, ~15+ PortSwigger web-security labs solved, at least one Hack The Box machine
owned, the complete PortSwigger Web LLM labs done, one AI-security capstone writeup, and a first
*in-scope* recon session logged against a real bug bounty program. That portfolio — not a certificate —
is what gets a near-beginner noticed for remote junior/AI-red-team work.

**How to use the daily entries.** Each day is scoped to ~4 hours and has five parts:
- **Focus** — the topic.
- **Objective** — what you're actually trying to achieve.
- **Resource** — the exact room/module/lab with a direct link (not a homepage).
- **Exercise** — the hands-on thing you do.
- **Done when…** — a one-line checkpoint. If you can't tick it, don't move on; repeat the day.

**The single most important habit: document daily.** Before Day 1 ends, create a **public GitHub repo**
called `security-journey`. Every single day, add a short dated Markdown writeup: what you did, what you
learned, screenshots, and the commands you ran. This is non-negotiable — the writeups *are* your resume.
Employers and program triagers read GitHub. Ten mediocre-but-consistent writeups beat one perfect one.

**Time-box everything.** If you're stuck for more than ~30 minutes, read the official walkthrough/hint,
understand it, write down *why* you were stuck, and move on. Being stuck for 3 hours is not learning —
it's the #1 way beginners waste days.

---

## 1. Realistic expectations — income and hiring (read this honestly)

**Income (Month 1): expect ≈ $0.** This is the correct, healthy outcome. Here's the reality, from
current sources:

- A realistic time-to-first-*valid*-bounty for a disciplined near-beginner is roughly **3–9 months** of
  consistent effort. (No authoritative survey publishes an exact "time to first bounty" number — treat
  this as a synthesized community estimate, not a hard statistic.)
- Bug bounty earnings are extremely **top-heavy**. A small elite earns the headline six-figure sums; the
  median new hunter earns little or nothing for months. Platform-wide payouts are large in aggregate
  (HackerOne has reported tens of millions paid per year) but that money concentrates among experienced
  hunters. ([BleepingComputer — HackerOne paid $81M in bounties](https://www.bleepingcomputer.com/news/security/hackerone-paid-81-million-in-bug-bounties-over-the-past-year/))
- Competition for the *easy* bugs is intensifying: the 2025 HackerOne researcher survey found **~70% of
  hunters now use AI tools** in their workflow. Low-hanging fruit gets picked faster than ever.

**So why do this now?** Because the skills compound. Month 1 builds the base; Month 2 you hunt; income
(if it comes) trails skill by months. Do it for the portfolio and the employability first, and treat any
early bounty as a bonus.

**Hiring (remote / global-first).** The good news: **AI-security roles have the lowest barrier of the
new offensive roles** — demonstrated skill (CTF rankings, published research, OSS contributions, a strong
GitHub) is weighted over years of experience or expensive certs. Entry pay at some AI labs is modest
(cited around ~$60–70k), but mid-level jumps fast ($150k+). Classic entry offensive roles still tend to
want a mix of Security+/PenTest+ style credentials and, at mid-level, OSCP. For a remote-first
near-beginner, the fastest credible signal is: **a public portfolio + eJPT (Month 2) + a visible AI-red-team
project.** (Salary numbers vary wildly by source; vendor blogs inflate. Anchor on primary job postings,
not aggregator averages.)

---

## 2. Reference — certs, platforms, labs, and bounty (the "which and why")

### 2a. Certifications at a glance (budget ~$500, near-beginner)

| Cert | Approx. cost (2026) | Time | Honest ROI / when |
|---|---|---|---|
| **eJPT** (INE) | ~$199 (Starter Pass incl. voucher) | Weeks; 48-hr exam | **Best first cert.** Confirms fundamentals, hands-on, beginner-friendly. Start studying end of Month 1, sit it in Month 2. |
| **CompTIA Security+** | ~$439 | 1–2 months | Gets you past HR filters / gov contracts (DoD 8140). Broad + defensive, not offensive depth. Optional. |
| **CPTS** (HTB) | ~$210 voucher; ~$490 w/ subscription | 3–6 months (28 modules) | Deepest hands-on value-for-money; rising fast. Don't expect to finish in Month 1 — it's a Month 2–4 track. |
| **PNPT** (TCM) | ~$499 (incl. training + retake) | 1–3 months | Excellent real-world realism (AD + live debrief). Loved by practitioners; less recruiter name-recognition. |
| **OSCP / OSCP+** | ~$1,749+ | 3–6+ months | The mid-level recruiter keyword — but **over budget** and too advanced now. A Month 3+ goal. |
| **AI-security certs** (CAISP, COASP, OSAI) | ~$999–$1,199 | Weeks–months | Cover OWASP LLM Top 10 + MITRE ATLAS, but **all exceed budget and reputation is unproven.** Skip — build a free AI-red-team portfolio instead. |

**Budget-optimal Month-1 play:** spend almost nothing (TryHackMe ~$10–14/mo, PortSwigger free, HTB free
tier). Earmark ~$199 for **eJPT** as your Month-2 anchor. Do **not** buy OSCP or a $1k AI cert now.

Sources: [eJPT review 2026](https://redteamguide.com/certifications/ejpt-review-2026/) ·
[Security+ cost 2026](https://flashgenius.net/blog-article/comptia-security-exam-cost-2026-voucher-price-retake-fees-renewal-cost-total-investment) ·
[HTB CPTS](https://academy.hackthebox.com/preview/certifications/htb-certified-penetration-testing-specialist/) ·
[PNPT 2026](https://hackerdna.com/blog/pnpt-certification) ·
[OffSec pricing (OSCP)](https://www.offsec.com/pricing/) ·
[Practical DevSecOps — AI security certs 2026](https://www.practical-devsecops.com/best-ai-security-certifications-2026/)

### 2b. What entry-level 2026 job postings actually ask for

- **Foundations (table stakes):** TCP/IP, DNS, HTTP/S, ports & protocols; Linux **and** Windows basics;
  scripting in **Python** + **Bash**; some SQL.
- **Tools that recur:** Kali Linux, **Nmap, Burp Suite, Metasploit**, plus Active Directory attack tooling.
- **Certs that recur:** Security+ (HR/gov filter), PenTest+/PNPT (entry), **OSCP** (mid-level filter).
- **AI-security roles specifically:** strong Python; understanding of **LLM architecture, agentic/tool-use
  workflows, and RAG**; the AI vuln classes — **prompt injection (direct + indirect), jailbreaks, model
  extraction, training-data leakage, tool-permission abuse**; familiarity with **OWASP LLM Top 10**,
  **MITRE ATLAS**, and tooling like **Microsoft PyRIT** and **NVIDIA Garak**.

Sources: [Coursera — become a pentester 2026](https://www.coursera.org/articles/how-to-become-a-penetration-tester) ·
[HTB Academy — AI Red Teamer path](https://academy.hackthebox.com/path/preview/ai-red-teamer) ·
[infosec.qa — hiring AI security engineers 2026](https://infosec.qa/blog/hire-ai-security-engineer-2026/) ·
[OWASP GenAI — LLM Top 10](https://genai.owasp.org/llm-top-10/) ·
[DeepMind — agentic red team posting](https://job-boards.greenhouse.io/deepmind/jobs/7596438)

### 2c. Platforms & labs (which to use each week)

- **TryHackMe** (browser-based, best true-beginner on-ramp — **Weeks 1–2, into 3**):
  [Pre Security path](https://tryhackme.com/path/outline/presecurity) →
  [Complete Beginner path](https://tryhackme.com/path/outline/beginner) →
  [Jr Penetration Tester path](https://tryhackme.com/path/outline/jrpenetrationtester)
  (rebuilt for 2026 — [note](https://tryhackme.com/resources/blog/jr-penetration-tester-learning-path-rebuilt-for-2026)).
  Confirm current slugs from the [paths index](https://tryhackme.com/paths). *(Note: the standalone
  "Web Fundamentals" path at `/path/outline/web` is now marked **Legacy** — prefer the individual current
  rooms linked in the daily plan, e.g. [How the Web Works](https://tryhackme.com/module/how-the-web-works).)*
- **Hack The Box** (harder, less hand-holdy — **Weeks 3–4**):
  [Starting Point](https://app.hackthebox.com/starting-point) (guided first machines, free tier) ·
  [HTB Academy paths catalogue](https://academy.hackthebox.com/catalogue/paths).
- **PortSwigger Web Security Academy** (FREE, the gold standard for web + web-LLM — **Weeks 2–4**):
  [all labs](https://portswigger.net/web-security/all-labs) ·
  [SQL injection path](https://portswigger.net/web-security/learning-paths/sql-injection) ·
  [XSS](https://portswigger.net/web-security/cross-site-scripting) ·
  [Access control / IDOR](https://portswigger.net/web-security/access-control) ·
  [SSRF](https://portswigger.net/web-security/ssrf) ·
  [Web LLM attacks](https://portswigger.net/web-security/llm-attacks).
- **AI/LLM security playgrounds** (free, do early for motivation — **all weeks**):
  [Gandalf by Lakera](https://gandalf.lakera.ai/) ·
  [HackAPrompt playground](https://huggingface.co/spaces/hackaprompt/playground) ·
  [OWASP Top 10 for LLMs 2025 (PDF)](https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf) ·
  [MITRE ATLAS](https://atlas.mitre.org/) ·
  [Prompt-Hacking Resources (GitHub)](https://github.com/PromptLabs/Prompt-Hacking-Resources).

### 2d. Bug bounty platforms & first-program selection (for Week 4 onward)

- **Platforms:** [Intigriti](https://app.intigriti.com/researcher/programs) (most beginner-friendly,
  smaller crowd) · [Bugcrowd](https://bugcrowd.com/programs) · [HackerOne](https://hackerone.com/directory/programs)
  (largest, most crowded) · [YesWeHack](https://yeswehack.com/programs) (EU-based).
- **Picking your first program:** choose a **VDP (no-pay) or small/newer program** with **wide scope**,
  fast response times, and an app you can understand as a normal user. Read the **entire** policy —
  especially *Out-of-Scope* and *Qualifying Vulnerabilities* — before touching anything.
- **Vuln classes that are learnable fast AND pay:** IDOR / broken access control (highest beginner ROI),
  XSS, security misconfiguration (default creds, exposed panels, permissive CORS), information disclosure
  (verbose errors, exposed secrets). Most $50–$500 bounties come from patient, repetitive, low-tech
  testing — not exotic 0-days.

Sources: [StationX — beginner bug bounty programs 2026](https://www.stationx.net/bug-bounty-programs-for-beginners/) ·
[Bugitrix — honest 90-day roadmap](https://www.bugitrix.com/blog/careers-roadmaps-9/bug-bounty-hunter-roadmap-beginners-2026-40) ·
[AceFortis — realistic beginner earnings](https://acefortis.com/2026/04/24/bug-bounty-payouts-explained-realistic-earnings-beginners/)

---

## ⚠️ Beginner traps that waste days (pin this)

1. **Jumping to bug bounties in Week 1.** You will find nothing and burn out. Hunt only from Week 4.
2. **Tool rabbit-holing.** Don't spend a day "perfecting" your Kali theme or collecting 50 tools. Learn
   Nmap and Burp well; ignore the rest for now.
3. **Tutorial hell.** Watching videos ≠ learning. If your hands aren't on the keyboard, it doesn't count.
4. **Skipping writeups.** No writeup = the day didn't happen (for hiring purposes). Always document.
5. **Getting stuck for hours.** Time-box to ~30 min, then read the walkthrough and note why you were stuck.
6. **Buying OSCP / a $1k AI cert now.** Too advanced, over budget. eJPT in Month 2 is the right first cert.
7. **Using AI to *cheat* instead of *learn*.** Getting the answer without understanding leaves you helpless
   in the exam and on real targets. Use AI to explain, never to skip the thinking.
8. **Testing out of scope (the legal one).** Only ever touch systems you're explicitly authorized to test
   (THM/HTB/PortSwigger labs, or a bug bounty program's in-scope assets). Out-of-scope testing is illegal.

---

## 🤖 Light AI-productivity layer (ethical, in-scope only)

Use AI as a **tutor and note-taker**, not an autopilot. Good uses across the month:
- **Concept explainer:** "Explain how a TCP three-way handshake works like I'm new," then verify against
  the official material. Great for unblocking without a full walkthrough.
- **Summarize dense docs:** paste an RFC/HTTP spec section or a long program policy and ask for the key
  points — then read the original for anything that matters.
- **Practice generation:** "Give me 10 quiz questions on Linux file permissions" to self-test.
- **Recon note organization (Week 4):** have AI structure *your own* recon notes (subdomains you found,
  endpoints, ideas to test) into a clean checklist.
- **Writeup polish:** draft your daily writeup, then ask AI to tighten wording — you write the substance.

**Hard rules:**
- **Never** point AI-driven tooling (automated scanners, agents, LLM "hackbots") at any target that isn't
  explicitly in scope and authorized. AI does not change the law or the program rules.
- **Never** paste secrets, credentials, or another party's private data into a public AI tool.
- If you don't understand the AI's answer well enough to explain it back, you haven't learned it. Slow down.

This is also *itself* a hireable skill — "uses AI to work faster, safely and in scope" is exactly what
2026 employers want. Document your AI workflow in your journal.

---

# WEEK 1 (Days 1–7) — Foundations

**Theme:** Get a working hacker's environment, learn to live in a Linux terminal, and understand how
computers and networks talk. Zero offense yet — just the ground everything else stands on.
**Milestone:** `security-journey` GitHub repo is live with 7 daily writeups; you can navigate Linux by
command line without googling every command; you've beaten at least 3 levels of Gandalf.

| Day | Focus | Objective | Resource (direct link) | Hands-on exercise | Done when… |
|---|---|---|---|---|---|
| **1** | Setup + orientation | Working lab environment + public journal | [TryHackMe: Pre Security path](https://tryhackme.com/path/outline/presecurity) (start "Intro to Cyber Security"); [GitHub — create repo](https://github.com/new) | Create free THM account; create public `security-journey` repo with a README; write Day 1 entry | Repo is public online and Day 1 writeup is committed |
| **2** | How the internet works | Understand DNS, IP, packets, the request/response model | THM Pre Security → ["Network Fundamentals" module](https://tryhackme.com/module/network-fundamentals) | Complete the module tasks; draw your own diagram of what happens when you load a website | You can explain, in your writeup, what DNS and an IP address do |
| **3** | How the web works | HTTP requests/responses, methods, status codes, headers | [THM: How the Web Works](https://tryhackme.com/module/how-the-web-works) | Use browser DevTools (Network tab) on 3 sites; log the request headers you see | You can read a raw HTTP request and name each part |
| **4** | Linux basics I | Move around the filesystem; core commands | [THM: Linux Fundamentals Part 1](https://tryhackme.com/room/linuxfundamentalspart1) | Do the room in-browser; then repeat every command from memory in a second pass | You can `cd`, `ls`, `cat`, `grep`, `find` without notes |
| **5** | Linux basics II | Permissions, users, packages, shell operators | [THM: Linux Fundamentals Part 2](https://tryhackme.com/room/linuxfundamentalspart2) + [Part 3](https://tryhackme.com/room/linuxfundamentalspart3) (start) | Practice `chmod`/`chown`; write a 5-line cheat-sheet of file-permission notation | You can read `-rwxr-xr--` and say who can do what |
| **6** | AI security — first taste | See prompt injection live; get motivated | [Gandalf by Lakera](https://gandalf.lakera.ai/) + skim [OWASP LLM Top 10 (2025) intro](https://genai.owasp.org/llm-top-10/) | Beat Gandalf levels 1–4; write up the exact prompts that worked and *why* | You've extracted the password on ≥4 levels and explained one technique |
| **7** | Consolidate + Python intro | Review the week; first Python | [THM: Python Basics](https://tryhackme.com/room/pythonbasics) | Redo any shaky module; write "Week 1 in review" post; run your first `.py` script | Week-1 review post is committed; you ran a Python script yourself |

**Beginner traps this week:** don't install a heavy Kali VM yet if it slows you down — THM's browser
machines are enough for Week 1. Don't skip the Linux repetition; muscle memory here pays off all month.

---

# WEEK 2 (Days 8–14) — How the web really works + your first offense

**Theme:** Turn "I know HTTP exists" into "I can intercept, read, and tamper with web traffic," and solve
your first real vulnerabilities on PortSwigger. Meet Burp Suite. Begin the AI-security theory track.
**Milestone:** Burp Suite intercepting traffic; **5+ PortSwigger Apprentice labs** solved, each with a
writeup; you can explain SQL injection and reflected XSS in your own words.

| Day | Focus | Objective | Resource (direct link) | Hands-on exercise | Done when… |
|---|---|---|---|---|---|
| **8** | Complete Beginner path + web app basics | Broaden fundamentals; understand web app structure | [THM: Complete Beginner path](https://tryhackme.com/path/outline/beginner); [THM: Web Application Basics](https://tryhackme.com/room/webapplicationbasics) | Work through Web Application Basics; note how requests map to server actions | You can label the parts of a URL and an HTTP request from memory |
| **9** | Burp Suite | Intercept and modify a request | [PortSwigger: Getting started with Burp](https://portswigger.net/burp/documentation/desktop/getting-started); [Web Security Academy home](https://portswigger.net/web-security) | Install Burp Community; intercept a request to a lab site and change a value | You've intercepted, edited, and forwarded a request in Burp |
| **10** | SQL injection I | Understand + exploit basic SQLi | [PortSwigger SQLi path](https://portswigger.net/web-security/learning-paths/sql-injection); [first lab: retrieve hidden data](https://portswigger.net/web-security/sql-injection/lab-retrieve-hidden-data) | Solve labs 1–2 of the SQLi path; write up the payload and why it works | Two SQLi Apprentice labs solved, with writeups |
| **11** | SQL injection II | Login bypass + a UNION basic | [PortSwigger: SQLi login bypass lab](https://portswigger.net/web-security/sql-injection/lab-login-bypass); [SQLi cheat sheet](https://portswigger.net/web-security/sql-injection/cheat-sheet) | Solve the login-bypass lab; start one UNION-based lab | You bypassed a login via SQLi and documented the payload |
| **12** | Cross-site scripting (XSS) I | Reflected XSS end to end | [PortSwigger XSS](https://portswigger.net/web-security/cross-site-scripting); [reflected XSS lab](https://portswigger.net/web-security/cross-site-scripting/reflected/lab-html-context-nothing-encoded) | Solve the basic reflected XSS lab; explain the injection point | Reflected XSS lab solved + writeup with the working payload |
| **13** | XSS II + stored XSS | Stored XSS + why it's more dangerous | [PortSwigger: stored XSS lab](https://portswigger.net/web-security/cross-site-scripting/stored/lab-html-context-nothing-encoded) | Solve the stored XSS lab; note the difference from reflected in your writeup | Stored XSS lab solved; you can explain reflected vs stored |
| **14** | AI security theory + review | Know the OWASP LLM Top 10 categories | [OWASP LLM Top 10 (2025) PDF](https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf); [LLM01: Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) | Write a one-paragraph summary of each of the 10 categories in your repo | A "OWASP LLM Top 10 in my words" note is committed; Week-2 review posted |

**Beginner traps this week:** don't memorize payloads — understand *why* each works, or you'll be lost the
moment a target differs. Do the labs yourself before reading PortSwigger's solution; only peek after ~30 min.

---

# WEEK 3 (Days 15–21) — Web vuln depth + the AI-security track

**Theme:** Go deeper into the vuln classes that actually pay (access control/IDOR, SSRF), then pivot into
**attacking LLM integrations** — where PortSwigger's key insight is that *attacking an LLM integration is
often just SSRF/excessive-agency in disguise*. Meet real machines on Hack The Box.
**Milestone:** own **1 HTB Starting Point box**; complete the **PortSwigger Web LLM labs**; each with a
writeup. You can explain IDOR and indirect prompt injection clearly.

| Day | Focus | Objective | Resource (direct link) | Hands-on exercise | Done when… |
|---|---|---|---|---|---|
| **15** | Access control / IDOR | Exploit broken access control (top beginner ROI) | [PortSwigger: Access control](https://portswigger.net/web-security/access-control); [IDOR lab](https://portswigger.net/web-security/access-control/lab-insecure-direct-object-references) | Solve the IDOR lab + one more access-control lab | IDOR lab solved; you can define IDOR in one sentence |
| **16** | SSRF | Understand server-side request forgery | [PortSwigger: SSRF](https://portswigger.net/web-security/ssrf); [basic SSRF lab](https://portswigger.net/web-security/ssrf/lab-basic-ssrf-against-localhost) | Solve the basic SSRF lab; diagram how the server is tricked into making requests | SSRF lab solved; you understand why it matters for LLM attacks |
| **17** | Hack The Box — first machine | Own a guided real machine | [HTB Starting Point](https://app.hackthebox.com/starting-point) (Tier 0, "Meow"/"Fawn") | Follow the guided path to root your first box; screenshot the flag | You've submitted a flag on an HTB Starting Point box |
| **18** | HTB — second machine | Reinforce enumeration → foothold | [HTB Starting Point](https://app.hackthebox.com/starting-point) (next Tier 0/1 box) | Root a second box; write a step-by-step methodology note (enumerate → exploit → loot) | Second box owned; a reusable "methodology" note is committed |
| **19** | Web LLM attacks I | Exploit an LLM API with excessive agency | [PortSwigger: Web LLM attacks](https://portswigger.net/web-security/llm-attacks); [excessive agency lab](https://portswigger.net/web-security/llm-attacks/lab-exploiting-llm-apis-with-excessive-agency) | Solve the excessive-agency lab; map it to an OWASP LLM Top 10 category | Excessive-agency lab solved; mapped to LLM06/LLM01 in writeup |
| **20** | Web LLM attacks II | Indirect prompt injection | [PortSwigger: indirect prompt injection lab](https://portswigger.net/web-security/llm-attacks/lab-indirect-prompt-injection) | Solve the indirect prompt injection lab; explain direct vs indirect injection | Indirect prompt-injection lab solved + writeup |
| **21** | AI red-team tooling + review | Meet the tools employers name | [Microsoft PyRIT (GitHub)](https://github.com/Azure/PyRIT); [NVIDIA Garak (GitHub)](https://github.com/NVIDIA/garak); [MITRE ATLAS](https://atlas.mitre.org/) | Read the PyRIT & Garak READMEs; run Garak's quick-start against a local/test model if you can | Week-3 review posted; you can say what PyRIT and Garak each do |

**Beginner traps this week:** HTB is harder than THM — it's normal to need the walkthrough. Read it,
understand it, redo it *without* the walkthrough the next day. For the LLM labs, resist "prompt-guessing" —
reason about what the model is allowed to do (its tools/agency), which is the actual vulnerability.

---

# WEEK 4 (Days 22–30) — Consolidation + bug bounty readiness

**Theme:** Tie it together into a methodology, learn recon, then do your **first real, in-scope** bug
bounty reconnaissance on a beginner-friendly program — plus an AI-security capstone. You are *getting
ready to hunt*, not expecting a payout. Month 2 is where hunting ramps.
**Milestone (Day 30):** a polished portfolio with ~20+ writeups, a reusable web-app testing checklist, one
**AI-security capstone** writeup, and a **first in-scope recon session** logged against a real program.

| Day | Focus | Objective | Resource (direct link) | Hands-on exercise | Done when… |
|---|---|---|---|---|---|
| **22** | Jr Pentester + methodology | Formalize a repeatable testing process | [THM: Jr Penetration Tester path](https://tryhackme.com/path/outline/jrpenetrationtester) (Web pentesting section) | Start the Jr Pentester web modules; draft your own "web app testing checklist" | A v1 testing checklist (recon → auth → access control → injection) is committed |
| **23** | Recon fundamentals | Learn how hunters map a target | [TCM Security: recon basics (YouTube, free)](https://www.youtube.com/c/TCMSecurityAcademy); [THM: Content Discovery](https://tryhackme.com/room/contentdiscovery) | Practice subdomain + content discovery **on a THM lab target only**; log findings | You can run content/subdomain discovery and record results systematically |
| **24** | More PortSwigger + fill gaps | Round out web vuln coverage | [PortSwigger: all labs](https://portswigger.net/web-security/all-labs) (pick CSRF + auth labs) | Solve one [CSRF lab](https://portswigger.net/web-security/csrf) and one [authentication lab](https://portswigger.net/web-security/authentication) | Two more Apprentice labs solved; running total ≥15 |
| **25** | Choose a bug bounty program | Pick a realistic first target, legally | [Intigriti programs](https://app.intigriti.com/researcher/programs); [Bugcrowd programs](https://bugcrowd.com/programs); [HackerOne directory](https://hackerone.com/directory/programs) | Shortlist 3 VDP/wide-scope beginner programs; read each policy in full | You've picked ONE program and can list its in-scope + out-of-scope assets |
| **26** | First in-scope recon | Apply recon to a real, authorized target | Your chosen program's scope; [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/) | Do passive + light recon **strictly within scope**; take structured notes | A recon writeup exists (assets, endpoints, ideas) — no out-of-scope testing |
| **27** | Hunt one class (IDOR) | Test your target for the highest-ROI beginner bug | [PortSwigger access control](https://portswigger.net/web-security/access-control) (revisit); your program scope | Systematically test in-scope endpoints for IDOR/access-control issues; log everything | You've tested for IDOR in scope and documented results (finding or not) |
| **28** | AI-security capstone | Produce a portfolio-grade AI red-team writeup | [HackAPrompt playground](https://huggingface.co/spaces/hackaprompt/playground); [Gandalf](https://gandalf.lakera.ai/) (finish all levels); [Prompt-Hacking Resources](https://github.com/PromptLabs/Prompt-Hacking-Resources) | Complete all Gandalf levels; write a capstone: techniques, defenses, mapped to OWASP LLM Top 10 | Capstone writeup committed; Gandalf fully beaten |
| **29** | Portfolio polish | Make the GitHub repo hire-ready | Your `security-journey` repo | Add a strong README (index of writeups, skills, tools); clean up formatting; pin the repo on your profile | Repo README indexes all writeups and reads like a portfolio |
| **30** | Review + Month-2 plan + eJPT prep | Assess, plan the bounty-heavy month, start eJPT | [INE eJPT / Starter Pass](https://security.ine.com/certifications/ejpt-certification/); this roadmap's "Month 2" section below | Write a Day-30 retrospective + a Month-2 plan; buy/schedule eJPT study | Day-30 retro + Month-2 plan committed; eJPT path chosen |

**Beginner traps this week:** the biggest legal risk is here — **only test assets explicitly in scope.**
When in doubt, it's out of scope. Also: don't be discouraged by zero findings on Day 27; that's the norm.
The deliverable is the *methodology and documentation*, not a bug.

---

## ✅ What success looks like at Day 30

You are not a bug bounty hunter yet — and that's exactly on track. By Day 30 you should have:

- A **public GitHub portfolio** (`security-journey`) with ~20+ dated writeups and a portfolio-grade README.
- **Comfort in a Linux terminal** and with **Burp Suite** intercepting/modifying traffic.
- **~15+ PortSwigger labs** solved across SQLi, XSS, access control/IDOR, SSRF, CSRF, auth — plus the
  **complete Web LLM attacks** labs.
- **≥2 Hack The Box Starting Point machines** owned with methodology notes.
- A solid grasp of the **OWASP LLM Top 10**, an **AI red-team capstone**, and awareness of **PyRIT / Garak /
  MITRE ATLAS** — the exact vocabulary AI-security employers use.
- A **reusable web-app testing checklist** and a **first in-scope recon session** on a real program.
- An **eJPT study plan** underway.

That combination — a documented portfolio plus a credible AI-security angle — is a genuinely strong
position for a near-beginner targeting remote junior / AI-red-team work. It's the signal that gets replies.

## → How this sets up a bounty-heavy Month 2

Month 1 built the base so Month 2 can be aggressive:

- **Weeks 5–6:** sit **eJPT** (your first credential), and start a **job-role path** (HTB CPTS modules or
  finish THM Jr Pentester) to deepen methodology.
- **Weeks 6–7:** shift to **daily hunting** on VDP/small-scope programs (Intigriti first), focusing on
  IDOR/access-control, then XSS and misconfig. Submit real (even if low/no-pay) reports to learn the
  reporting loop.
- **Week 8:** double down on the **AI-security niche** — indirect prompt injection in real LLM-integrated
  apps (in scope only), and publish a deeper AI red-team writeup. This niche is where a near-beginner can
  differentiate fastest in 2026.

Realistic Month-2 outcome: your **first valid submission(s)**, possibly your **first small bounty** (not
guaranteed — many take longer), and a portfolio strong enough to start applying for remote roles. Income
still trails skill by months; keep documenting and keep hunting.

---

## Full linked resource list

**Learning platforms**
- TryHackMe: [Pre Security](https://tryhackme.com/path/outline/presecurity) ·
  [Complete Beginner](https://tryhackme.com/path/outline/beginner) ·
  [Jr Penetration Tester](https://tryhackme.com/path/outline/jrpenetrationtester) ·
  [all paths](https://tryhackme.com/paths)
- Hack The Box: [Starting Point](https://app.hackthebox.com/starting-point) ·
  [Academy paths](https://academy.hackthebox.com/catalogue/paths) ·
  [CPTS](https://academy.hackthebox.com/preview/certifications/htb-certified-penetration-testing-specialist/) ·
  [AI Red Teamer path](https://academy.hackthebox.com/path/preview/ai-red-teamer)
- PortSwigger Web Security Academy: [home](https://portswigger.net/web-security) ·
  [all labs](https://portswigger.net/web-security/all-labs) ·
  [SQLi](https://portswigger.net/web-security/learning-paths/sql-injection) ·
  [XSS](https://portswigger.net/web-security/cross-site-scripting) ·
  [access control](https://portswigger.net/web-security/access-control) ·
  [SSRF](https://portswigger.net/web-security/ssrf) ·
  [Web LLM attacks](https://portswigger.net/web-security/llm-attacks)

**AI / LLM security**
- [Gandalf by Lakera](https://gandalf.lakera.ai/) ·
  [HackAPrompt playground](https://huggingface.co/spaces/hackaprompt/playground)
- [OWASP Top 10 for LLMs 2025 (PDF)](https://owasp.org/www-project-top-10-for-large-language-model-applications/assets/PDF/OWASP-Top-10-for-LLMs-v2025.pdf) ·
  [OWASP GenAI project](https://genai.owasp.org/llm-top-10/) ·
  [MITRE ATLAS](https://atlas.mitre.org/)
- [Microsoft PyRIT](https://github.com/Azure/PyRIT) ·
  [NVIDIA Garak](https://github.com/NVIDIA/garak) ·
  [Prompt-Hacking Resources](https://github.com/PromptLabs/Prompt-Hacking-Resources)

**Bug bounty**
- [Intigriti](https://app.intigriti.com/researcher/programs) · [Bugcrowd](https://bugcrowd.com/programs) ·
  [HackerOne directory](https://hackerone.com/directory/programs) · [YesWeHack](https://yeswehack.com/programs)
- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)

**Certs**
- [eJPT (INE)](https://security.ine.com/certifications/ejpt-certification/) ·
  [CompTIA Security+](https://www.comptia.org/certifications/security) ·
  [HTB CPTS](https://academy.hackthebox.com/preview/certifications/htb-certified-penetration-testing-specialist/) ·
  [TCM PNPT](https://certifications.tcm-sec.com/pnpt/) ·
  [OffSec OSCP](https://www.offsec.com/courses/pen-200/)

---

*Note on links: verified around July 2026. Platforms rename paths/rooms occasionally — if a TryHackMe
slug 404s, find the current one from the [paths index](https://tryhackme.com/paths). The standalone THM
"Web Fundamentals" path is legacy; use the individual current rooms cited above. Prices change; always
check the vendor page before buying.*
