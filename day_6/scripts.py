Other habits
•	Keep it simple: the shortest design that meets the requirement.
•	You are not going to need it: do not build for imaginary needs; record them instead.
•	Fail early: a wrong setting stops the app at start, not during a user's request.
•	Settings in the environment (twelve-factor): the same code runs everywhere.
Code from app/domain.py
class AppError(Exception):
    """An error that is safe to show to the user."""

    status = 400
    code = "bad_request"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class RateLimited(AppError):
    status, code = 429, "rate_limited"

    def __init__(self, message: str, retry_after: int = 60):
        super().__init__(message)
        self.retry_after = retry_after
2. Drill (30 minutes)
1.	Find one class in your old college project with two reasons to change. Split it on paper.
2.	Where would you add an email notification without editing the ticket rules?
3. Build (75 minutes)
1.	Start the lab: python -m scripts.lab start 6.
2.	Rebuild app/config.py and app/ports.py with your assistant.
3.	Make production refuse a weak secret, and a real provider refuse a missing key.
4.	Run the check, compare, and read the differences.
Lab files and check
python -m scripts.lab start 6     # removes: the files listed below
python -m scripts.lab check 6     # runs: tests/test_domain.py
Removed: app/config.py, app/ports.py
Names the rest of the app expects
# app/config.py
DEV_ONLY_SECRET = 'dev-only-secret-change-me-before-production'
@dataclass(frozen=True)
class Settings:
    env: str = 'dev'
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = 'var/policydesk.db'
    llm_provider: str = 'offline'
    llm_api_key: str = ''
    llm_model: str = 'gemini-3.5-flash-lite'
    llm_api_url: str = ''
    embedding_provider: str = 'offline'
    embedding_model: str = 'gemini-embedding-2'
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5
    monthly_token_budget: int = 2000000
    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30
    max_question_chars: int = 500
    max_body_bytes: int = 64000
    cache_ttl_seconds: int = 300
    metrics_token: str = ''
    offline_delay_ms: int = 0
    @property
    def is_prod(self) -> bool
def load_settings(env: Mapping[str, str] | None=None) -> Settings

# app/ports.py
class ChatModel(Protocol):
    name: str
    def complete(self, system: str, user: str) -> Completion
class Embedder(Protocol):
    name: str
    min_similarity: float
    def embed(self, texts: list[str], kind: str) -> list[list[float]]
Prompt for your AI assistant
Rebuild app/config.py and app/ports.py so tests/test_domain.py passes. Read the test and
app/providers.py first. Settings is a frozen dataclass read from environment variables.
Production must refuse a missing or short SECRET_KEY. Ports are typing.Protocol classes.
Show the plan and wait.
Prove it
python -m scripts.lab check 6, with the reference files in place
4 passed
Save your work first: git add . then git commit -m "Day 6"
Break it on purpose
In app/config.py replace the production secret condition with if False:.
Then run python -m pytest tests/test_domain.py. On the reference code: 1 failed, 3 passed.
Failing test: test_production_refuses_a_weak_secret. Undo the change afterwards: git checkout -- app/config.py
4. Defend (30 minutes)
Interviewer: Show me dependency inversion in your project.
A strong answer: RagService takes a ChatModel in its constructor. It never imports Gemini. The factory in providers.py picks the adapter from settings, and tests pass a fake model, so I can test failures without a network.
Say it in your own words, then give one piece of proof from today.
You are done when
•	Domain tests pass with your files.
•	You can give one SOLID example per letter from the code.
•	No secret is written in code.
DAY 7  |  Mon 07 Dec 2026  |  Construction
Day 7 (Mon 07 Dec): Data model, tenant isolation and audit
Today's aim
Design tables so that one organisation or department can never read another's data.	Requirements covered
FR-02, FR-10, NFR-SEC-02, NFR-REL-01
Watch or read before class
•	Reading: PostgreSQL Row Level Security *
https://www.postgresql.org/docs/current/ddl-rowsecurity.html
•	Reading: Python sqlite3 documentation *
https://docs.python.org/3/library/sqlite3.html
•	Video: Hussein Nasser channel: backend and databases *
https://www.youtube.com/@hnasr
1. Learn (45 minutes)
The tables
Table	Holds	Important rule
tenants, users	Organisations and people	Role and departments live here
documents, chunks	Policies and their searchable pieces	Both carry tenant_id
interactions, feedback	Questions, tokens, cost, ratings	Question stored masked
tickets, pending_actions	Requests and approvals	Unique idempotency key
audit_log	Who did what	Each row stores the previous row's hash
jobs	Background work	Unique key stops duplicates
Filter before you rank
Access is part of the database query. Text a user may not read is never loaded, so it cannot appear in search, prompt, answer or cache.
Code from app/repo.py
def _access_filter(user: User) -> tuple[str, list[str]]:
    """SQL condition that limits documents to what this user may read."""
    if user.role == "admin":
        return "d.tenant_id = ?", [user.tenant_id]
    departments = sorted(user.readable_departments())
    marks = ",".join("?" for _ in departments)  # only question marks go into SQL
    return f"d.tenant_id = ? AND d.department IN ({marks})", [user.tenant_id, *departments]
