from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import sqlite3
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from flask import Flask, abort, jsonify, request, send_from_directory, session
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "silverorder_secure.db"
MENU_PATH = DATA_DIR / "menus.json"
STAGE_PATH = DATA_DIR / "stages.json"

APP_VERSION = "silverorder-final-bugfix-1.1.0"
PRODUCTION = os.environ.get("SILVERORDER_ENV", "development").lower() == "production"
TRUST_PROXY = os.environ.get("SILVERORDER_TRUST_PROXY", "0") == "1"
HTTPS_ONLY = os.environ.get("SILVERORDER_HTTPS_ONLY", "1" if PRODUCTION else "0") == "1"

RATE_BUCKET: dict[str, deque[float]] = defaultdict(deque)
RATE_LIMIT_PER_MINUTE = int(os.environ.get("SILVERORDER_RATE_LIMIT_PER_MINUTE", "180"))
MAX_JSON_BYTES = 80_000
MAX_CART_ITEMS = 40

VALID_ORDER_TYPES = {"매장", "포장"}
VALID_MODES = {"쉬움", "보통", "어려움", "전문가"}
VALID_PAYMENTS = {"카드 결제", "현금 결제", "모바일 결제", "직원 도움 요청"}
VALID_STEPS = {
    "home", "stage", "mode", "order_type", "category", "menu", "option",
    "cart", "payment", "finish", "help", "settings", "result"
}
VALID_EVENTS = {
    "open_app", "open_stage_modal", "start_session", "choose_mode", "choose_order_type",
    "open_category_modal", "choose_category", "open_menu", "choose_option", "add_to_cart",
    "qty_change", "remove_from_cart", "clear_cart", "open_help", "use_help",
    "open_payment", "complete_order", "retry_stage", "start_weak_practice",
    "toggle_setting", "view_stats"
}
STEP_TIMEOUT_MS = {
    "order_type": 20_000,
    "category": 18_000,
    "menu": 28_000,
    "option": 35_000,
    "cart": 25_000,
    "payment": 25_000,
    "help": 20_000,
}
STEP_LABELS = {
    "order_type": "매장/포장 선택",
    "category": "메뉴 종류 선택",
    "menu": "메뉴 고르기",
    "option": "옵션 선택",
    "cart": "장바구니 확인",
    "payment": "결제 방법 선택",
    "finish": "주문 완료",
    "help": "도움말 사용",
}
LEVEL_THRESHOLDS = [0, 120, 300, 560, 900, 1320, 1850, 2500, 3300, 4300]

logging.basicConfig(
    level=logging.INFO if PRODUCTION else logging.DEBUG,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("silverorder")


def load_or_create_secret_key() -> str:
    secret = os.environ.get("SILVERORDER_SECRET_KEY", "").strip()
    if PRODUCTION and len(secret) < 32:
        raise RuntimeError("배포 모드에서는 SILVERORDER_SECRET_KEY 환경변수에 긴 랜덤 값을 반드시 설정해야 합니다.")
    if secret:
        return secret
    DATA_DIR.mkdir(exist_ok=True)
    dev_key_path = DATA_DIR / ".dev_secret_key"
    if dev_key_path.exists():
        return dev_key_path.read_text(encoding="utf-8").strip()
    generated = secrets.token_urlsafe(48)
    dev_key_path.write_text(generated, encoding="utf-8")
    return generated


app = Flask(__name__, static_folder=None)
app.secret_key = load_or_create_secret_key()
app.config.update(
    JSON_AS_ASCII=False,
    MAX_CONTENT_LENGTH=MAX_JSON_BYTES,
    SESSION_COOKIE_NAME="silverorder_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=HTTPS_ONLY,
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 90,
)

if TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # type: ignore[assignment]

raw_allowed_hosts = os.environ.get("SILVERORDER_ALLOWED_HOSTS", "127.0.0.1,localhost").strip()
ALLOWED_HOSTS = {h.strip().lower() for h in raw_allowed_hosts.split(",") if h.strip()}
ADMIN_TOKEN = os.environ.get("SILVERORDER_ADMIN_TOKEN", "").strip()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise RuntimeError(f"{path.name} must contain a JSON object")
    return data


CATALOG = load_json(MENU_PATH)
STAGE_DATA = load_json(STAGE_PATH)
MENUS = CATALOG.get("menus", [])
MENU_BY_ID = {int(item["id"]): item for item in MENUS}
STAGES = STAGE_DATA.get("stages", [])
STAGE_BY_ID = {int(stage["id"]): stage for stage in STAGES}


def connect_db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 5000")
    con.execute("PRAGMA journal_mode = WAL")
    return con


def init_db() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with connect_db() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
              profile_uid TEXT PRIMARY KEY,
              xp INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
              level INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1),
              current_stage INTEGER NOT NULL DEFAULT 1 CHECK (current_stage >= 1),
              total_sessions INTEGER NOT NULL DEFAULT 0 CHECK (total_sessions >= 0),
              success_sessions INTEGER NOT NULL DEFAULT 0 CHECK (success_sessions >= 0),
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS stage_sessions (
              session_id TEXT PRIMARY KEY,
              profile_uid TEXT NOT NULL,
              stage_id INTEGER NOT NULL,
              mode TEXT NOT NULL,
              order_type TEXT,
              payment_method TEXT,
              status TEXT NOT NULL DEFAULT 'started' CHECK (status IN ('started', 'success', 'failed')),
              score INTEGER NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 100),
              xp_awarded INTEGER NOT NULL DEFAULT 0 CHECK (xp_awarded >= 0),
              total INTEGER NOT NULL DEFAULT 0 CHECK (total >= 0),
              elapsed_ms INTEGER NOT NULL DEFAULT 0 CHECK (elapsed_ms >= 0),
              started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              completed_at TEXT,
              client_context_json TEXT NOT NULL DEFAULT '{}',
              FOREIGN KEY(profile_uid) REFERENCES profiles(profile_uid) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS orders (
              order_id TEXT PRIMARY KEY,
              profile_uid TEXT NOT NULL,
              session_id TEXT NOT NULL,
              stage_id INTEGER NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              mode TEXT NOT NULL,
              order_type TEXT NOT NULL,
              payment_method TEXT NOT NULL,
              total INTEGER NOT NULL CHECK (total >= 0),
              elapsed_ms INTEGER NOT NULL CHECK (elapsed_ms >= 0),
              FOREIGN KEY(profile_uid) REFERENCES profiles(profile_uid) ON DELETE CASCADE,
              FOREIGN KEY(session_id) REFERENCES stage_sessions(session_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS order_items (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              order_id TEXT NOT NULL,
              menu_id INTEGER NOT NULL,
              name TEXT NOT NULL,
              qty INTEGER NOT NULL CHECK (qty BETWEEN 1 AND 10),
              unit_total INTEGER NOT NULL CHECK (unit_total >= 0),
              options_json TEXT NOT NULL,
              FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS session_events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              profile_uid TEXT NOT NULL,
              session_id TEXT,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              event TEXT NOT NULL,
              step TEXT NOT NULL,
              elapsed_ms INTEGER NOT NULL DEFAULT 0 CHECK (elapsed_ms >= 0),
              detail_json TEXT NOT NULL DEFAULT '{}',
              FOREIGN KEY(profile_uid) REFERENCES profiles(profile_uid) ON DELETE CASCADE,
              FOREIGN KEY(session_id) REFERENCES stage_sessions(session_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS step_timings (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              profile_uid TEXT NOT NULL,
              session_id TEXT NOT NULL,
              stage_id INTEGER NOT NULL,
              from_step TEXT NOT NULL,
              to_step TEXT NOT NULL,
              duration_ms INTEGER NOT NULL CHECK (duration_ms >= 0),
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              FOREIGN KEY(profile_uid) REFERENCES profiles(profile_uid) ON DELETE CASCADE,
              FOREIGN KEY(session_id) REFERENCES stage_sessions(session_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS mistakes (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              profile_uid TEXT NOT NULL,
              session_id TEXT NOT NULL,
              stage_id INTEGER NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              code TEXT NOT NULL,
              step TEXT NOT NULL,
              severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
              message TEXT NOT NULL,
              context_json TEXT NOT NULL DEFAULT '{}',
              FOREIGN KEY(profile_uid) REFERENCES profiles(profile_uid) ON DELETE CASCADE,
              FOREIGN KEY(session_id) REFERENCES stage_sessions(session_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_profile ON stage_sessions(profile_uid, started_at);
            CREATE INDEX IF NOT EXISTS idx_mistakes_profile ON mistakes(profile_uid, step, code);
            CREATE INDEX IF NOT EXISTS idx_timings_profile ON step_timings(profile_uid, to_step);
            CREATE INDEX IF NOT EXISTS idx_events_profile ON session_events(profile_uid, event, step);
            """
        )


def host_without_port() -> str:
    return request.host.split(":", 1)[0].lower()


def client_ip() -> str:
    if TRUST_PROXY:
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()[:64]
    return (request.remote_addr or "unknown")[:64]


def request_fingerprint() -> str:
    raw = f"{client_ip()}|{request.headers.get('User-Agent', '')[:120]}"
    return hashlib.sha256(raw.encode("utf-8", "ignore")).hexdigest()[:24]


@app.before_request
def security_gate() -> None:
    if ALLOWED_HOSTS and "*" not in ALLOWED_HOSTS:
        if host_without_port() not in ALLOWED_HOSTS:
            abort(400, description="허용되지 않는 Host 헤더입니다.")

    now = time.time()
    # 메모리 기반 rate-limit 버킷이 장시간 배포 환경에서 무한히 커지지 않도록
    # 오래된 빈 버킷을 주기적으로 정리한다.
    if len(RATE_BUCKET) > 5000:
        for key in list(RATE_BUCKET.keys()):
            q = RATE_BUCKET[key]
            while q and now - q[0] > 60:
                q.popleft()
            if not q:
                RATE_BUCKET.pop(key, None)

    bucket = RATE_BUCKET[request_fingerprint()]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_PER_MINUTE:
        abort(429, description="요청이 너무 많습니다. 잠시 후 다시 시도해주세요.")
    bucket.append(now)

    if request.method in {"POST", "PUT", "PATCH"} and not request.is_json:
        abort(415, description="JSON 요청만 허용됩니다.")


@app.after_request
def add_security_headers(response):
    csp_parts = [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data:",
        "connect-src 'self'",
        "font-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
    if HTTPS_ONLY:
        csp_parts.append("upgrade-insecure-requests")
    response.headers["Content-Security-Policy"] = "; ".join(csp_parts)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Vary"] = "Cookie"

    if request.path.startswith("/api/") or request.path == "/" or request.path.endswith(".html"):
        response.headers["Cache-Control"] = "no-store, private"
    elif request.path.startswith("/images/"):
        response.headers["Cache-Control"] = "public, max-age=604800, immutable"
    else:
        response.headers["Cache-Control"] = "public, max-age=3600"

    if HTTPS_ONLY:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        code = error.code or 500
        message = error.description or "요청 처리 중 오류가 발생했습니다."
    else:
        code = 500
        message = "서버 내부 오류가 발생했습니다."
        logger.exception("Unhandled server error")
    return jsonify({"ok": False, "error": str(message)}), code


def ensure_profile_uid() -> str:
    uid = session.get("profile_uid")
    if not isinstance(uid, str) or not uid.startswith("u_") or len(uid) > 80:
        uid = "u_" + secrets.token_urlsafe(24)
        session["profile_uid"] = uid
        session.permanent = True
    return uid


def get_csrf_token() -> str:
    token = session.get("csrf_token")
    if not isinstance(token, str) or len(token) < 30:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
        session.permanent = True
    return token


def require_csrf() -> None:
    sent = request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")
    if not isinstance(expected, str) or not sent or not secrets.compare_digest(str(sent), expected):
        abort(403, description="CSRF 검증에 실패했습니다.")


def read_json(max_bytes: int = MAX_JSON_BYTES) -> dict[str, Any]:
    if request.content_length and request.content_length > max_bytes:
        abort(413, description="요청 데이터가 너무 큽니다.")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        abort(400, description="JSON 객체가 필요합니다.")
    return payload


def clean_str(value: Any, *, max_len: int = 80, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        abort(400, description="문자열 값이 필요합니다.")
    value = value.strip()
    if not allow_empty and not value:
        abort(400, description="빈 문자열은 허용되지 않습니다.")
    if len(value) > max_len:
        abort(400, description="문자열이 너무 깁니다.")
    return value


def safe_int(value: Any, *, minimum: int = 0, maximum: int = 10_000_000) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        abort(400, description="정수 값이 필요합니다.")
    if number < minimum or number > maximum:
        abort(400, description="정수 값 범위를 벗어났습니다.")
    return number


def level_from_xp(xp: int) -> int:
    level = 1
    for idx, threshold in enumerate(LEVEL_THRESHOLDS, start=1):
        if xp >= threshold:
            level = idx
    return level


def next_level_xp(xp: int) -> int:
    for threshold in LEVEL_THRESHOLDS:
        if threshold > xp:
            return threshold
    return xp + 1000


def create_profile_if_missing(con: sqlite3.Connection, profile_uid: str) -> None:
    con.execute(
        "INSERT OR IGNORE INTO profiles (profile_uid, xp, level, current_stage) VALUES (?, 0, 1, 1)",
        (profile_uid,),
    )


def get_profile(con: sqlite3.Connection, profile_uid: str) -> dict[str, Any]:
    create_profile_if_missing(con, profile_uid)
    row = con.execute("SELECT * FROM profiles WHERE profile_uid = ?", (profile_uid,)).fetchone()
    if not row:
        abort(500, description="프로필을 생성하지 못했습니다.")
    profile = dict(row)
    profile.pop("profile_uid", None)
    profile["next_level_xp"] = next_level_xp(int(profile["xp"]))
    profile["unlocked_stage_ids"] = unlocked_stage_ids(profile)
    return profile


def unlocked_stage_ids(profile: dict[str, Any]) -> list[int]:
    level = int(profile.get("level", 1))
    current_stage = int(profile.get("current_stage", 1))
    unlocked = []
    for stage in STAGES:
        sid = int(stage["id"])
        if int(stage.get("level_required", 1)) <= level or sid <= current_stage:
            unlocked.append(sid)
    return unlocked


def option_extra(kind: str, value: str) -> int:
    options = CATALOG.get("options", {}).get(kind, [])
    for option in options:
        if option.get("value") == value:
            return int(option.get("extra", 0))
    abort(400, description="허용되지 않는 옵션입니다.")


def canonical_options_for_menu(menu: dict[str, Any], raw_options: Any) -> tuple[dict[str, str], int]:
    if raw_options is None:
        raw_options = {}
    if not isinstance(raw_options, dict):
        abort(400, description="옵션 형식이 올바르지 않습니다.")
    category = menu["category"]
    selected = {"type": "단품", "drink": "", "side": ""}
    extra = 0

    if category == "burger":
        type_value = str(raw_options.get("type", "단품")).strip()
        if type_value not in {"단품", "세트"}:
            abort(400, description="버거 구성 옵션이 올바르지 않습니다.")
        selected["type"] = type_value
        if type_value == "세트":
            extra += option_extra("types", "세트")
            drink = str(raw_options.get("drink", "콜라")).strip()
            side = str(raw_options.get("side", "감자튀김")).strip()
            selected["drink"] = drink
            selected["side"] = side
            extra += option_extra("drinks", drink)
            extra += option_extra("sides", side)
    elif category == "set":
        selected["type"] = "세트"
        drink = str(raw_options.get("drink", "콜라")).strip()
        side = str(raw_options.get("side", "감자튀김")).strip()
        selected["drink"] = drink
        selected["side"] = side
        extra += option_extra("drinks", drink)
        extra += option_extra("sides", side)
    else:
        selected = {"type": "단품", "drink": "", "side": ""}
    return selected, extra


def validate_cart_item(raw_item: Any) -> dict[str, Any]:
    if not isinstance(raw_item, dict):
        abort(400, description="장바구니 항목 형식이 올바르지 않습니다.")
    menu_id = safe_int(raw_item.get("menuId"), minimum=1, maximum=9999)
    menu = MENU_BY_ID.get(menu_id)
    if not menu:
        abort(400, description="존재하지 않는 메뉴입니다.")
    qty = safe_int(raw_item.get("qty", 1), minimum=1, maximum=10)
    options, extra = canonical_options_for_menu(menu, raw_item.get("options", {}))
    unit_total = int(menu["price"]) + extra
    return {
        "menu_id": menu_id,
        "name": str(menu["name"])[:80],
        "qty": qty,
        "options": options,
        "unit_total": unit_total,
        "line_total": unit_total * qty,
        "category": menu["category"],
    }


def item_key(menu_id: int, options: dict[str, str]) -> str:
    useful = {k: v for k, v in options.items() if v}
    return json.dumps({"menu_id": menu_id, "options": useful}, ensure_ascii=False, sort_keys=True)


def objective_map(stage: dict[str, Any]) -> dict[str, int]:
    result: dict[str, int] = {}
    for obj in stage.get("objectives", []):
        menu_id = int(obj["menu_id"])
        menu = MENU_BY_ID.get(menu_id)
        if not menu:
            continue
        options, _ = canonical_options_for_menu(menu, obj.get("options", {}))
        key = item_key(menu_id, options)
        result[key] = result.get(key, 0) + int(obj.get("qty", 1))
    return result


def cart_map(items: list[dict[str, Any]]) -> dict[str, int]:
    result: dict[str, int] = {}
    for item in items:
        key = item_key(item["menu_id"], item["options"])
        result[key] = result.get(key, 0) + int(item["qty"])
    return result


def describe_objective_key(key: str) -> str:
    data = json.loads(key)
    menu = MENU_BY_ID.get(int(data["menu_id"]))
    name = menu["name"] if menu else f"메뉴 {data['menu_id']}"
    opts = data.get("options", {})
    opt_text = " / ".join([v for v in [opts.get("type"), opts.get("drink"), opts.get("side")] if v])
    return f"{name} ({opt_text or '옵션 없음'})"


def sanitize_timings(raw_timings: Any) -> list[dict[str, Any]]:
    if raw_timings is None:
        return []
    if not isinstance(raw_timings, list):
        abort(400, description="단계 시간 기록 형식이 올바르지 않습니다.")
    result = []
    for raw in raw_timings[:80]:
        if not isinstance(raw, dict):
            continue
        from_step = clean_str(raw.get("from", "home"), max_len=40)
        to_step = clean_str(raw.get("to", "home"), max_len=40)
        if from_step not in VALID_STEPS or to_step not in VALID_STEPS:
            continue
        duration_ms = safe_int(raw.get("durationMs", 0), minimum=0, maximum=30 * 60 * 1000)
        result.append({"from": from_step, "to": to_step, "durationMs": duration_ms})
    return result


def validate_stage_result(stage: dict[str, Any], order_type: str, payment_method: str, cart_items: list[dict[str, Any]], elapsed_ms: int, timings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    mistakes: list[dict[str, Any]] = []
    if order_type != stage["order_type"]:
        mistakes.append({
            "code": "wrong_order_type",
            "step": "order_type",
            "severity": "high",
            "message": f"주문 방식이 달라요. 이 스테이지는 '{stage['order_type']}'을 선택해야 합니다.",
            "context": {"expected": stage["order_type"], "actual": order_type},
        })
    if payment_method != stage["payment_method"]:
        mistakes.append({
            "code": "wrong_payment",
            "step": "payment",
            "severity": "medium",
            "message": f"결제 방법이 달라요. 이 스테이지는 '{stage['payment_method']}'을 선택해야 합니다.",
            "context": {"expected": stage["payment_method"], "actual": payment_method},
        })

    expected = objective_map(stage)
    actual = cart_map(cart_items)
    for key, need_qty in expected.items():
        got_qty = actual.get(key, 0)
        if got_qty < need_qty:
            mistakes.append({
                "code": "missing_or_low_qty",
                "step": "menu",
                "severity": "high",
                "message": f"필수 메뉴가 부족해요: {describe_objective_key(key)} {need_qty}개가 필요합니다.",
                "context": {"expected_qty": need_qty, "actual_qty": got_qty},
            })
        elif got_qty > need_qty:
            mistakes.append({
                "code": "wrong_qty",
                "step": "cart",
                "severity": "medium",
                "message": f"수량이 많아요: {describe_objective_key(key)}는 {need_qty}개만 필요합니다.",
                "context": {"expected_qty": need_qty, "actual_qty": got_qty},
            })
    for key, actual_qty in actual.items():
        if key not in expected:
            mistakes.append({
                "code": "extra_or_wrong_item",
                "step": "menu",
                "severity": "medium",
                "message": f"임무에 없는 메뉴가 들어갔어요: {describe_objective_key(key)}",
                "context": {"actual_qty": actual_qty},
            })

    target_ms = int(stage.get("target_seconds", 9999)) * 1000
    if elapsed_ms > target_ms:
        mistakes.append({
            "code": "slow_overall",
            "step": "finish",
            "severity": "low",
            "message": f"목표 시간보다 오래 걸렸어요. 목표는 {stage['target_seconds']}초입니다.",
            "context": {"target_ms": target_ms, "actual_ms": elapsed_ms},
        })
    for timing in timings:
        to_step = str(timing.get("to", ""))[:40]
        duration = int(timing.get("durationMs", 0) or 0)
        threshold = STEP_TIMEOUT_MS.get(to_step)
        if threshold and duration > threshold:
            label = STEP_LABELS.get(to_step, to_step)
            mistakes.append({
                "code": "slow_step",
                "step": to_step,
                "severity": "low",
                "message": f"'{label}' 단계에서 시간이 오래 걸렸어요.",
                "context": {"duration_ms": duration, "threshold_ms": threshold},
            })
    return mistakes


def objective_text(stage: dict[str, Any]) -> str:
    parts = []
    for obj in stage.get("objectives", []):
        menu = MENU_BY_ID.get(int(obj["menu_id"]))
        if not menu:
            continue
        options, _ = canonical_options_for_menu(menu, obj.get("options", {}))
        opt_text = " / ".join([v for v in [options.get("type"), options.get("drink"), options.get("side")] if v])
        parts.append(f"{menu['name']} {obj.get('qty', 1)}개" + (f" ({opt_text})" if opt_text else ""))
    return ", ".join(parts)


def public_stage(stage: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    copied = dict(stage)
    copied["objectives_text"] = objective_text(stage)
    if profile:
        copied["unlocked"] = int(stage["id"]) in unlocked_stage_ids(profile)
    return copied


def choose_stage_for_step(step: str | None) -> int:
    preferred = {
        "order_type": 1,
        "category": 2,
        "menu": 6,
        "option": 4,
        "cart": 5,
        "payment": 7,
        "finish": 8,
        "help": 1,
    }
    return preferred.get(step or "", 1)


def weakness_summary(con: sqlite3.Connection, profile_uid: str) -> dict[str, Any]:
    top_mistakes = [dict(row) for row in con.execute(
        """
        SELECT step, code, message, COUNT(*) AS count
        FROM mistakes
        WHERE profile_uid = ?
        GROUP BY step, code
        ORDER BY count DESC, MAX(id) DESC
        LIMIT 6
        """,
        (profile_uid,),
    ).fetchall()]
    slow_steps = [dict(row) for row in con.execute(
        """
        SELECT to_step AS step, ROUND(AVG(duration_ms)) AS avg_ms, COUNT(*) AS count
        FROM step_timings
        WHERE profile_uid = ?
        GROUP BY to_step
        HAVING count >= 1
        ORDER BY avg_ms DESC
        LIMIT 6
        """,
        (profile_uid,),
    ).fetchall()]
    focus_step = None
    reason = "아직 충분한 기록이 없습니다. 첫 스테이지부터 시작해보세요."
    if top_mistakes:
        focus_step = top_mistakes[0]["step"]
        reason = f"가장 자주 틀린 단계: {STEP_LABELS.get(focus_step, focus_step)}"
    elif slow_steps:
        focus_step = slow_steps[0]["step"]
        reason = f"가장 오래 걸린 단계: {STEP_LABELS.get(focus_step, focus_step)}"
    recommended_stage = choose_stage_for_step(focus_step)
    return {
        "top_mistakes": top_mistakes,
        "slow_steps": slow_steps,
        "focus_step": focus_step,
        "focus_label": STEP_LABELS.get(focus_step or "", "기본 연습"),
        "reason": reason,
        "recommended_stage_id": recommended_stage,
    }


def update_profile_after_session(con: sqlite3.Connection, profile_uid: str, success: bool, stage_id: int, xp_awarded: int) -> dict[str, Any]:
    profile = get_profile(con, profile_uid)
    new_xp = int(profile["xp"]) + int(xp_awarded)
    new_level = level_from_xp(new_xp)
    current_stage = int(profile["current_stage"])
    next_stage = max(current_stage, stage_id + 1 if success else current_stage)
    con.execute(
        """
        UPDATE profiles
        SET xp = ?, level = ?, current_stage = ?, total_sessions = total_sessions + 1,
            success_sessions = success_sessions + ?, updated_at = CURRENT_TIMESTAMP
        WHERE profile_uid = ?
        """,
        (new_xp, new_level, next_stage, 1 if success else 0, profile_uid),
    )
    return get_profile(con, profile_uid)


def check_admin() -> None:
    if not ADMIN_TOKEN:
        abort(404)
    auth = request.headers.get("Authorization", "")
    expected = f"Bearer {ADMIN_TOKEN}"
    if not secrets.compare_digest(auth, expected):
        abort(403, description="관리자 권한이 필요합니다.")


@app.route("/")
def index():
    ensure_profile_uid()
    get_csrf_token()
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/<path:filename>")
def public_files(filename: str):
    if filename.startswith("api/") or filename.startswith(".") or "/." in filename:
        abort(404)
    return send_from_directory(PUBLIC_DIR, filename)


@app.get("/api/bootstrap")
def api_bootstrap():
    init_db()
    profile_uid = ensure_profile_uid()
    with connect_db() as con:
        profile = get_profile(con, profile_uid)
        return jsonify({
            "ok": True,
            "appVersion": APP_VERSION,
            "csrfToken": get_csrf_token(),
            "catalog": CATALOG,
            "stages": [public_stage(stage, profile) for stage in STAGES],
            "profile": profile,
            "weakness": weakness_summary(con, profile_uid),
            "stepLabels": STEP_LABELS,
        })


@app.get("/api/stats")
def api_stats():
    init_db()
    profile_uid = ensure_profile_uid()
    with connect_db() as con:
        profile = get_profile(con, profile_uid)
        sessions = dict(con.execute(
            """
            SELECT COUNT(*) AS count,
                   COALESCE(SUM(status='success'), 0) AS successes,
                   ROUND(AVG(elapsed_ms)) AS avg_elapsed_ms,
                   ROUND(AVG(score)) AS avg_score
            FROM stage_sessions
            WHERE profile_uid = ? AND status != 'started'
            """,
            (profile_uid,),
        ).fetchone())
        stage_rows = [dict(row) for row in con.execute(
            """
            SELECT stage_id, COUNT(*) AS attempts, COALESCE(SUM(status='success'), 0) AS successes, ROUND(AVG(score)) AS avg_score
            FROM stage_sessions
            WHERE profile_uid = ?
            GROUP BY stage_id
            ORDER BY stage_id
            """,
            (profile_uid,),
        ).fetchall()]
        return jsonify({
            "ok": True,
            "profile": profile,
            "sessions": sessions,
            "stages": stage_rows,
            "weakness": weakness_summary(con, profile_uid),
        })


@app.get("/api/admin/stats")
def api_admin_stats():
    check_admin()
    init_db()
    with connect_db() as con:
        row = dict(con.execute(
            """
            SELECT COUNT(*) AS profiles,
                   (SELECT COUNT(*) FROM stage_sessions WHERE status != 'started') AS sessions,
                   (SELECT COUNT(*) FROM orders) AS orders,
                   (SELECT COUNT(*) FROM mistakes) AS mistakes
            FROM profiles
            """
        ).fetchone())
        slow = [dict(r) for r in con.execute(
            """
            SELECT to_step, ROUND(AVG(duration_ms)) AS avg_ms, COUNT(*) AS count
            FROM step_timings
            GROUP BY to_step
            ORDER BY avg_ms DESC
            LIMIT 10
            """
        ).fetchall()]
        common_mistakes = [dict(r) for r in con.execute(
            """
            SELECT step, code, COUNT(*) AS count
            FROM mistakes
            GROUP BY step, code
            ORDER BY count DESC
            LIMIT 10
            """
        ).fetchall()]
        return jsonify({"ok": True, "summary": row, "slowSteps": slow, "commonMistakes": common_mistakes})


@app.get("/api/recommendations")
def api_recommendations():
    init_db()
    profile_uid = ensure_profile_uid()
    with connect_db() as con:
        profile = get_profile(con, profile_uid)
        weakness = weakness_summary(con, profile_uid)
        stage_id = int(weakness["recommended_stage_id"])
        stage = STAGE_BY_ID.get(stage_id) or STAGES[0]
        return jsonify({"ok": True, "weakness": weakness, "stage": public_stage(stage, profile)})


@app.post("/api/session/start")
def api_session_start():
    init_db()
    require_csrf()
    profile_uid = ensure_profile_uid()
    payload = read_json()
    stage_id = safe_int(payload.get("stageId"), minimum=1, maximum=999)
    mode = clean_str(payload.get("mode", "쉬움"), max_len=10)
    if mode not in VALID_MODES:
        abort(400, description="허용되지 않는 연습 모드입니다.")
    stage = STAGE_BY_ID.get(stage_id)
    if not stage:
        abort(404, description="존재하지 않는 스테이지입니다.")
    with connect_db() as con:
        profile = get_profile(con, profile_uid)
        if stage_id not in unlocked_stage_ids(profile):
            abort(403, description="아직 잠금 해제되지 않은 스테이지입니다.")
        session_id = secrets.token_urlsafe(24)
        con.execute(
            "INSERT INTO stage_sessions (session_id, profile_uid, stage_id, mode, client_context_json) VALUES (?, ?, ?, ?, ?)",
            (session_id, profile_uid, stage_id, mode, json.dumps({"appVersion": APP_VERSION}, ensure_ascii=False)),
        )
        con.execute(
            "INSERT INTO session_events (profile_uid, session_id, event, step, elapsed_ms, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
            (profile_uid, session_id, "start_session", "stage", 0, json.dumps({"stageId": stage_id, "mode": mode}, ensure_ascii=False)),
        )
        return jsonify({"ok": True, "sessionId": session_id, "stage": public_stage(stage, profile)})


@app.post("/api/session/event")
def api_session_event():
    init_db()
    require_csrf()
    profile_uid = ensure_profile_uid()
    payload = read_json(max_bytes=8000)
    session_id = clean_str(payload.get("sessionId", ""), max_len=120, allow_empty=True)
    event = clean_str(payload.get("event", "open_app"), max_len=40)
    step = clean_str(payload.get("step", "home"), max_len=40)
    if event not in VALID_EVENTS:
        abort(400, description="허용되지 않는 이벤트입니다.")
    if step not in VALID_STEPS:
        abort(400, description="허용되지 않는 단계입니다.")
    elapsed_ms = safe_int(payload.get("elapsedMs", 0), minimum=0, maximum=30 * 60 * 1000)
    detail = payload.get("detail", {})
    if not isinstance(detail, dict):
        detail = {}
    safe_detail = json.dumps(detail, ensure_ascii=False)[:4000]
    with connect_db() as con:
        if session_id:
            exists = con.execute(
                "SELECT 1 FROM stage_sessions WHERE session_id = ? AND profile_uid = ?",
                (session_id, profile_uid),
            ).fetchone()
            if not exists:
                abort(404, description="존재하지 않는 세션입니다.")
        con.execute(
            "INSERT INTO session_events (profile_uid, session_id, event, step, elapsed_ms, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
            (profile_uid, session_id or None, event, step, elapsed_ms, safe_detail),
        )
    return jsonify({"ok": True})


@app.post("/api/session/complete")
def api_session_complete():
    init_db()
    require_csrf()
    profile_uid = ensure_profile_uid()
    payload = read_json()
    session_id = clean_str(payload.get("sessionId", ""), max_len=120)
    order_type = clean_str(payload.get("orderType", ""), max_len=20)
    payment_method = clean_str(payload.get("paymentMethod", ""), max_len=30)
    if order_type not in VALID_ORDER_TYPES:
        abort(400, description="주문 방식이 올바르지 않습니다.")
    if payment_method not in VALID_PAYMENTS:
        abort(400, description="결제 방식이 올바르지 않습니다.")
    elapsed_ms = safe_int(payload.get("elapsedMs", 0), minimum=0, maximum=30 * 60 * 1000)
    raw_cart = payload.get("cart", [])
    if not isinstance(raw_cart, list) or len(raw_cart) > MAX_CART_ITEMS:
        abort(400, description="장바구니 형식이 올바르지 않습니다.")
    cart_items = [validate_cart_item(item) for item in raw_cart]
    if not cart_items:
        abort(400, description="장바구니가 비어 있습니다.")
    timings = sanitize_timings(payload.get("timings", []))
    client_events = payload.get("events", [])
    if not isinstance(client_events, list):
        client_events = []

    with connect_db() as con:
        row = con.execute(
            "SELECT * FROM stage_sessions WHERE session_id = ? AND profile_uid = ?",
            (session_id, profile_uid),
        ).fetchone()
        if not row:
            abort(404, description="존재하지 않는 세션입니다.")
        if row["status"] != "started":
            abort(409, description="이미 완료된 세션입니다.")
        stage_id = int(row["stage_id"])
        stage = STAGE_BY_ID.get(stage_id)
        if not stage:
            abort(400, description="스테이지 정보가 올바르지 않습니다.")

        mistakes = validate_stage_result(stage, order_type, payment_method, cart_items, elapsed_ms, timings)
        total = sum(item["line_total"] for item in cart_items)
        success = not any(m["severity"] in {"high", "medium"} for m in mistakes)
        base_xp = int(stage.get("xp", 40))
        time_bonus = 0
        if success and elapsed_ms <= int(stage["target_seconds"]) * 1000:
            time_bonus = min(35, max(5, int((int(stage["target_seconds"]) * 1000 - elapsed_ms) / 3000)))
        no_mistake_bonus = 20 if success and not mistakes else 0
        xp_awarded = base_xp + time_bonus + no_mistake_bonus if success else max(8, base_xp // 5)
        score = 100 if success else 55
        score -= min(45, len([m for m in mistakes if m["severity"] in {"high", "medium"}]) * 20)
        score -= min(15, len([m for m in mistakes if m["severity"] == "low"]) * 5)
        score = max(0, min(100, score))
        order_id = "SO-" + uuid.uuid4().hex[:10].upper()

        con.execute(
            """
            UPDATE stage_sessions
            SET order_type = ?, payment_method = ?, status = ?, score = ?, xp_awarded = ?, total = ?, elapsed_ms = ?, completed_at = CURRENT_TIMESTAMP
            WHERE session_id = ? AND profile_uid = ?
            """,
            (order_type, payment_method, "success" if success else "failed", score, xp_awarded, total, elapsed_ms, session_id, profile_uid),
        )
        con.execute(
            "INSERT INTO orders (order_id, profile_uid, session_id, stage_id, mode, order_type, payment_method, total, elapsed_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (order_id, profile_uid, session_id, stage_id, row["mode"], order_type, payment_method, total, elapsed_ms),
        )
        for item in cart_items:
            con.execute(
                "INSERT INTO order_items (order_id, menu_id, name, qty, unit_total, options_json) VALUES (?, ?, ?, ?, ?, ?)",
                (order_id, item["menu_id"], item["name"], item["qty"], item["unit_total"], json.dumps(item["options"], ensure_ascii=False)),
            )
        for timing in timings:
            con.execute(
                "INSERT INTO step_timings (profile_uid, session_id, stage_id, from_step, to_step, duration_ms) VALUES (?, ?, ?, ?, ?, ?)",
                (profile_uid, session_id, stage_id, timing["from"], timing["to"], timing["durationMs"]),
            )
        for mistake in mistakes:
            con.execute(
                "INSERT INTO mistakes (profile_uid, session_id, stage_id, code, step, severity, message, context_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (profile_uid, session_id, stage_id, mistake["code"], mistake["step"], mistake["severity"], mistake["message"], json.dumps(mistake.get("context", {}), ensure_ascii=False)),
            )
        for raw_event in client_events[:80]:
            if not isinstance(raw_event, dict):
                continue
            event = str(raw_event.get("event", "use_help"))[:40]
            step = str(raw_event.get("step", "home"))[:40]
            if event in VALID_EVENTS and step in VALID_STEPS:
                event_elapsed = int(raw_event.get("elapsedMs", 0) or 0)
                event_elapsed = max(0, min(event_elapsed, 30 * 60 * 1000))
                con.execute(
                    "INSERT INTO session_events (profile_uid, session_id, event, step, elapsed_ms, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
                    (profile_uid, session_id, event, step, event_elapsed, json.dumps(raw_event.get("detail", {}), ensure_ascii=False)[:4000]),
                )
        con.execute(
            "INSERT INTO session_events (profile_uid, session_id, event, step, elapsed_ms, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
            (profile_uid, session_id, "complete_order", "finish", elapsed_ms, json.dumps({"success": success, "score": score}, ensure_ascii=False)),
        )
        profile = update_profile_after_session(con, profile_uid, success, stage_id, xp_awarded)
        weakness = weakness_summary(con, profile_uid)
        return jsonify({
            "ok": True,
            "success": success,
            "orderId": order_id,
            "score": score,
            "xpAwarded": xp_awarded,
            "profile": profile,
            "total": total,
            "elapsedMs": elapsed_ms,
            "mistakes": mistakes,
            "weakness": weakness,
            "nextRecommendation": public_stage(STAGE_BY_ID.get(int(weakness["recommended_stage_id"]), STAGES[0]), profile),
        })


@app.post("/api/profile/reset")
def api_profile_reset():
    init_db()
    require_csrf()
    profile_uid = ensure_profile_uid()
    payload = read_json(max_bytes=1000)
    confirm = clean_str(payload.get("confirm", ""), max_len=20)
    if confirm != "RESET":
        abort(400, description="초기화 확인 값이 올바르지 않습니다.")
    with connect_db() as con:
        con.execute("DELETE FROM profiles WHERE profile_uid = ?", (profile_uid,))
        create_profile_if_missing(con, profile_uid)
        profile = get_profile(con, profile_uid)
    return jsonify({"ok": True, "profile": profile})


if __name__ == "__main__":
    init_db()
    if PRODUCTION:
        raise RuntimeError("배포 모드에서는 `python app.py` 개발 서버를 사용하지 말고 gunicorn 또는 waitress를 사용하세요.")
    app.run(host="127.0.0.1", port=5000, debug=False)
