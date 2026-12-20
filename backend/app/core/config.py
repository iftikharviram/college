from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "College Management System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PORT: int = 8000
    # Google Gemini (AI assistant). Set GOOGLE_API_KEY in .env (gitignored) or the environment.
    GOOGLE_API_KEY: str = ""
    GOOGLE_GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    # AI assistant guardrails / limits.
    AI_ENABLED: bool = True
    AI_MAX_INPUT_CHARS: int = 2000          # longest question accepted
    AI_MAX_HISTORY_MESSAGES: int = 12       # prior turns replayed to the model
    AI_MAX_TOOL_ROWS: int = 50              # rows any tool may return
    AI_MAX_ANSWER_CHARS: int = 8000         # final answer length cap
    AI_RATE_LIMIT_PER_MINUTE: int = 30      # per-user request budget
    AI_MAX_TOOL_CALLS_PER_RUN: int = 6      # tool-call budget for one question
    AI_REQUEST_TIMEOUT_SECONDS: int = 90    # hard cap on a single assistant run

    # Student risk prediction (AI attendance & risk alerts).
    RISK_WINDOW_DAYS: int = 30                  # analysis window (vs. the prior window)
    RISK_ABSENCE_THRESHOLD: int = 4             # unexcused absences in window
    RISK_CONSECUTIVE_ABSENCE_THRESHOLD: int = 3  # consecutive absent college days
    RISK_LATE_THRESHOLD: int = 3                # late arrivals in window
    RISK_ATTENDANCE_DROP_POINTS: float = 15.0   # recent vs previous attendance % drop
    RISK_LOW_ATTENDANCE_PERCENT: float = 75.0   # overall attendance below this
    RISK_GRADE_DROP_POINTS: float = 10.0        # latest vs previous exam % drop
    RISK_HIGH_SCORE: float = 70.0               # score >= this -> high risk
    RISK_MEDIUM_SCORE: float = 40.0             # score >= this -> medium risk
    RISK_AI_SUMMARY_LIMIT: int = 20             # max AI narratives generated per scan
    DATABASE_URL: str = "postgresql+psycopg://postgres:Kviram$123@localhost:5432/college_db"
    ASYNC_DATABASE_URL: str = "postgresql+asyncpg://postgres:Kviram$123@localhost:5432/college_db"

    SECRET_KEY: str = "change-this-to-a-very-long-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    UPLOAD_DIR: str = "uploads"

    # Fee payment gateway (1Link / 1Bill).
    # PAYMENT_GATEWAY = "mock"   -> built-in in-process simulator (default, used by tests/dev)
    # PAYMENT_GATEWAY = "onebill"-> real 1Link/1Bill API using the ONEBILL_* vars below
    PAYMENT_GATEWAY: str = "mock"
    PAYMENTS_SIMULATOR: bool = True  # exposes POST /1bill/simulate-payment (disable in production)
    ONEBILL_BASE_URL: str = ""
    ONEBILL_MERCHANT_ID: str = ""
    ONEBILL_USERNAME: str = ""
    ONEBILL_PASSWORD: str = ""
    ONEBILL_CALLBACK_SECRET: str = ""

    # Public QR codes (student / invoice / receipt).
    # PUBLIC_BASE_URL is the address parents type into a browser when they scan
    # a printed QR code - point it at the frontend in production.
    PUBLIC_BASE_URL: str = "http://localhost:3000"
    # Secret used to MAC the printed QR token. Falls back to SECRET_KEY when unset.
    QR_SECRET: str = ""

    model_config = {"env_file": ".env", "case_sensitive": True}

    @property
    def qr_secret(self) -> str:
        return self.QR_SECRET or self.SECRET_KEY


settings = Settings()
