from __future__ import annotations

import json
import os
import re
import secrets
import zipfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any, Literal
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
import requests
from dotenv import load_dotenv


FIELD_MAP = {
    "price": "price",
    "base_price": "price",
    "content": "content",
    "base_content": "content",
    "publish_time": "publish_time",
    "base_publish_time": "publish_time",
    "deliverables": "deliverables",
    "base_deliverables": "deliverables",
    "platform": "platform",
    "owner": "owner",
    "status": "status",
    "notes": "notes",
}

DEFAULT_COMPETITOR_VARIANTS = {
    "vsphone": ["vsphone", "vs phone", "vsphone cloud phone", "dien thoai cloud vsphone", "điện thoại cloud vsphone"],
    "redfinger": ["redfinger", "red finger", "redfinger cloud phone", "dien thoai cloud redfinger", "điện thoại cloud redfinger"],
    "ldcloud": ["ldcloud", "ld cloud", "ldcloud phone", "ld cloud phone", "dien thoai cloud ldcloud", "điện thoại cloud ldcloud"],
}

VIETNAMESE_MARKERS = [
    "điện thoại",
    "hướng dẫn",
    "kiếm tiền",
    "giả lập",
    "nuôi nick",
    "ứng dụng",
    "đăng ký",
    "tải",
    "review",
    "cách",
]

COUNTRY_NAMES = {
    "VN": "越南",
    "ID": "印度尼西亚",
    "TH": "泰国",
    "PH": "菲律宾",
    "MY": "马来西亚",
    "SG": "新加坡",
    "KH": "柬埔寨",
    "LA": "老挝",
    "MM": "缅甸",
    "US": "美国",
    "IN": "印度",
    "BR": "巴西",
    "RU": "俄罗斯",
    "TR": "土耳其",
    "CN": "中国",
    "TW": "中国台湾",
    "HK": "中国香港",
    "JP": "日本",
    "KR": "韩国",
    "MO": "中国澳门",
    "CA": "加拿大",
    "GB": "英国",
    "IE": "爱尔兰",
    "FR": "法国",
    "DE": "德国",
    "IT": "意大利",
    "ES": "西班牙",
    "PT": "葡萄牙",
    "NL": "荷兰",
    "BE": "比利时",
    "CH": "瑞士",
    "AT": "奥地利",
    "LU": "卢森堡",
    "MX": "墨西哥",
    "AR": "阿根廷",
    "CO": "哥伦比亚",
    "CL": "智利",
    "PE": "秘鲁",
    "VE": "委内瑞拉",
    "EC": "厄瓜多尔",
    "UY": "乌拉圭",
    "PY": "巴拉圭",
    "BO": "玻利维亚",
    "CR": "哥斯达黎加",
    "PA": "巴拿马",
    "DO": "多米尼加",
    "GT": "危地马拉",
    "HN": "洪都拉斯",
    "SV": "萨尔瓦多",
    "NI": "尼加拉瓜",
    "CU": "古巴",
    "PR": "波多黎各",
    "PL": "波兰",
    "CZ": "捷克",
    "SK": "斯洛伐克",
    "HU": "匈牙利",
    "RO": "罗马尼亚",
    "BG": "保加利亚",
    "UA": "乌克兰",
    "BY": "白俄罗斯",
    "MD": "摩尔多瓦",
    "LT": "立陶宛",
    "LV": "拉脱维亚",
    "EE": "爱沙尼亚",
    "SI": "斯洛文尼亚",
    "HR": "克罗地亚",
    "RS": "塞尔维亚",
    "SA": "沙特阿拉伯",
    "AE": "阿联酋",
    "EG": "埃及",
    "MA": "摩洛哥",
    "DZ": "阿尔及利亚",
    "TN": "突尼斯",
    "IQ": "伊拉克",
    "JO": "约旦",
    "LB": "黎巴嫩",
    "KW": "科威特",
    "QA": "卡塔尔",
    "BH": "巴林",
    "OM": "阿曼",
    "YE": "也门",
}

COUNTRY_FILTERS = {
    "ALL": {"label": "全部", "codes": set(), "language": ""},
    "BR": {"label": "巴西", "codes": {"BR"}, "language": "BR"},
    "KR": {"label": "韩国", "codes": {"KR"}, "language": "KR"},
    "JP": {"label": "日本", "codes": {"JP"}, "language": "JP"},
    "VN": {"label": "越南", "codes": {"VN"}, "language": "VN"},
    "PH": {"label": "菲律宾", "codes": {"PH"}, "language": ""},
    "TH": {"label": "泰国", "codes": {"TH"}, "language": "TH"},
    "IN": {"label": "印度", "codes": {"IN"}, "language": ""},
    "SG": {"label": "新加坡", "codes": {"SG"}, "language": ""},
    "MY": {"label": "马来西亚", "codes": {"MY"}, "language": "ID"},
    "ID": {"label": "印度尼西亚", "codes": {"ID"}, "language": "ID"},
    "GREATER_CHINA": {"label": "港台", "codes": {"TW", "HK", "MO"}, "language": "ZH"},
    "NORTH_AMERICA": {"label": "北美", "codes": {"US", "CA"}, "language": ""},
    "SPANISH": {"label": "西语区", "codes": {"ES", "MX", "AR", "CO", "CL", "PE", "VE", "EC", "UY", "PY", "BO", "CR", "PA", "DO", "GT", "HN", "SV", "NI", "CU", "PR"}, "language": "ES"},
    "WEST_EUROPE": {"label": "西欧", "codes": {"GB", "IE", "FR", "DE", "IT", "ES", "PT", "NL", "BE", "CH", "AT", "LU"}, "language": ""},
    "EAST_EUROPE": {"label": "东欧", "codes": {"PL", "CZ", "SK", "HU", "RO", "BG", "UA", "BY", "MD", "LT", "LV", "EE", "SI", "HR", "RS"}, "language": ""},
    "TR": {"label": "土耳其", "codes": {"TR"}, "language": "TR"},
    "DE": {"label": "德国", "codes": {"DE"}, "language": "DE"},
    "IT": {"label": "意大利", "codes": {"IT"}, "language": "IT"},
    "FR": {"label": "法国", "codes": {"FR"}, "language": "FR"},
    "PL": {"label": "波兰", "codes": {"PL"}, "language": "PL"},
    "ARABIC": {"label": "阿拉伯地区", "codes": {"SA", "AE", "EG", "MA", "DZ", "TN", "IQ", "JO", "LB", "KW", "QA", "BH", "OM", "YE"}, "language": "AR"},
    "RU": {"label": "俄罗斯", "codes": {"RU"}, "language": "RU"},
    "GB": {"label": "英国", "codes": {"GB"}, "language": ""},
}

LANGUAGE_LABELS = {
    "VN": "越南语信号",
    "BR": "葡语信号",
    "KR": "韩语信号",
    "JP": "日语信号",
    "TH": "泰语信号",
    "ID": "印尼/马来语信号",
    "ZH": "中文信号",
    "ES": "西语信号",
    "TR": "土耳其语信号",
    "DE": "德语信号",
    "IT": "意大利语信号",
    "FR": "法语信号",
    "PL": "波兰语信号",
    "AR": "阿拉伯语信号",
    "RU": "俄语信号",
}

AUTO_LANGUAGE_THRESHOLD = 0.2


class Settings(BaseModel):
    openai_api_key: str = ""
    use_ai_summary: bool = False
    openai_model: str = "gpt-4o-mini"
    allow_origins: list[str] = Field(default_factory=lambda: ["*"])
    youtube_api_key: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        origins = os.getenv("ALLOW_ORIGINS", "*")
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            use_ai_summary=os.getenv("USE_AI_SUMMARY", "false").lower() == "true",
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            allow_origins=[item.strip() for item in origins.split(",") if item.strip()],
            youtube_api_key=os.getenv("YOUTUBE_API_KEY", ""),
        )


class KolCreateRequest(BaseModel):
    name: str
    channel_url: str
    platform: str = "youtube"
    tags: list[str] = Field(default_factory=list)
    recent_days: int = Field(default=30, ge=7, le=90)

    @field_validator("name", "channel_url", "platform")
    @classmethod
    def strip_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("字段不能为空")
        return value


class KolBatchCreateRequest(BaseModel):
    channel_urls: list[str] = Field(default_factory=list)
    platform: str = "youtube"
    tags: list[str] = Field(default_factory=list)
    recent_days: int = Field(default=30, ge=7, le=90)

    @field_validator("channel_urls")
    @classmethod
    def normalize_urls(cls, value: list[str]) -> list[str]:
        urls = []
        seen = set()
        for item in value:
            url = item.strip()
            if not url or url in seen:
                continue
            seen.add(url)
            urls.append(url)
        if not urls:
            raise ValueError("请至少上传一个频道链接")
        return urls[:100]


class KolResponse(BaseModel):
    id: str
    owner_email: str
    name: str
    channel_url: str
    platform: str
    tags: list[str]
    created_at: str
    latest: dict[str, Any] | None = None
    history: list[dict[str, Any]] = Field(default_factory=list)


class DashboardResponse(BaseModel):
    kols: list[KolResponse]
    totals: dict[str, Any]
    updated_at: str


class BaseRow(BaseModel):
    model_config = ConfigDict(extra="allow")

    blogger: str
    platform: str = ""
    base_price: Any = 0
    base_content: str = ""
    base_publish_time: str = ""
    base_deliverables: str = ""
    owner: str = ""
    status: str = ""
    notes: str = ""


class ChangeRow(BaseModel):
    model_config = ConfigDict(extra="allow")

    month: str
    blogger: str
    field: str
    new_value: Any
    change_type: Literal["temporary", "permanent"] = "temporary"
    confirmed: bool = False
    old_value: Any = None
    updated_at: str = ""
    notes: str = ""

    @field_validator("confirmed", mode="before")
    @classmethod
    def parse_confirmed(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        if isinstance(value, (int, float)):
            return value != 0
        if isinstance(value, str):
            return value.strip().lower() in {"true", "yes", "y", "1", "confirmed", "\u5df2\u786e\u8ba4", "\u662f"}
        return bool(value)


class SummaryRequest(BaseModel):
    target_month: str
    include_unconfirmed: bool = False
    base_data: list[BaseRow] = Field(default_factory=list)
    changes: list[ChangeRow] = Field(default_factory=list)


class SummaryResponse(BaseModel):
    final_rows: list[dict[str, Any]]
    change_log: list[dict[str, Any]]
    permanent_changes_to_confirm: list[dict[str, Any]]
    summary_text: str
    metrics: dict[str, Any]


class CompetitorScanRequest(BaseModel):
    competitors: list[str] = Field(default_factory=lambda: ["vsphone", "redfinger", "ldcloud"])
    months: int = Field(default=6, ge=1, le=12)
    max_results_per_query: int = Field(default=50, ge=10, le=200)
    region_code: str = ""
    language: str = ""
    channel_country: str = "ALL"
    min_language_score: float = Field(default=0, ge=0, le=1)
    auto_language_filter: bool = True

    @field_validator("competitors")
    @classmethod
    def normalize_competitors(cls, value: list[str]) -> list[str]:
        competitors = [item.strip() for item in value if item.strip()]
        if not competitors:
            raise ValueError("请至少输入一个竞品关键词")
        return competitors[:12]


class CompetitorScanResponse(BaseModel):
    scanned_at: str
    date_from: str
    date_to: str
    competitor_count: int
    video_count: int
    channel_count: int
    country_summary: list[dict[str, Any]]
    quota_hint: str
    channels: list[dict[str, Any]]


class KeywordBloggerSearchRequest(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    match_mode: Literal["any", "all"] = "any"
    recent_days: int = Field(default=30, ge=1, le=365)
    max_results_per_keyword: int = Field(default=50, ge=10, le=200)
    subscriber_min: int = Field(default=1, ge=1, le=100000000)
    subscriber_max: int = Field(default=100000000, ge=1, le=100000000)
    min_play_count: int = Field(default=0, ge=0)
    region_code: str = ""
    language: str = ""

    @field_validator("keywords")
    @classmethod
    def normalize_keywords(cls, value: list[str]) -> list[str]:
        keywords = [item.strip() for item in value if item.strip()]
        if not keywords:
            raise ValueError("请至少输入一个关键词")
        return keywords[:20]


class KeywordBloggerSearchResponse(BaseModel):
    searched_at: str
    date_from: str
    date_to: str
    keyword_count: int
    video_count: int
    channel_count: int
    country_summary: list[dict[str, Any]]
    channels: list[dict[str, Any]]


class ChannelUrlExtractResponse(BaseModel):
    channel_urls: list[str]


load_dotenv()
settings = Settings.from_env()
app = FastAPI(title="Codex n8n Blogger Summary", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

APP_DIR = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(APP_DIR / "data")))
DATA_FILE = DATA_DIR / "kol_monitor.json"
STATIC_DIR = APP_DIR / "static"
LOCAL_OWNER_EMAIL = "local@workspace"


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/dashboard", response_model=DashboardResponse)
def dashboard(kol_id: str = "all") -> DashboardResponse:
    kols = get_user_kols()
    if kol_id != "all":
        kols = [kol for kol in kols if kol["id"] == kol_id]
    response_kols = [to_kol_response(kol) for kol in kols]
    return DashboardResponse(kols=response_kols, totals=build_kol_totals(response_kols), updated_at=utc_now())


@app.post("/api/kols", response_model=KolResponse)
def create_kol(payload: KolCreateRequest) -> KolResponse:
    now = utc_now()
    kol = {
        "id": secrets.token_hex(8),
        "owner_email": LOCAL_OWNER_EMAIL,
        "name": payload.name,
        "channel_url": payload.channel_url,
        "platform": payload.platform.lower(),
        "tags": payload.tags,
        "created_at": now,
        "history": [],
    }
    metric = fetch_kol_metric(kol, payload.recent_days)
    kol["history"].append(metric)

    store = load_store()
    store.setdefault("kols", []).append(kol)
    save_store(store)
    return to_kol_response(kol)


@app.post("/api/kols/batch", response_model=list[KolResponse])
def create_kols_batch(payload: KolBatchCreateRequest) -> list[KolResponse]:
    now = utc_now()
    store = load_store()
    store.setdefault("kols", [])
    created: list[dict[str, Any]] = []
    for channel_url in payload.channel_urls:
        kol = {
            "id": secrets.token_hex(8),
            "owner_email": LOCAL_OWNER_EMAIL,
            "name": channel_url,
            "channel_url": channel_url,
            "platform": payload.platform.lower(),
            "tags": payload.tags,
            "created_at": now,
            "history": [],
        }
        metric = fetch_kol_metric(kol, payload.recent_days)
        if metric.get("channel_title"):
            kol["name"] = metric["channel_title"]
        kol["history"].append(metric)
        store["kols"].append(kol)
        created.append(kol)
    save_store(store)
    return [to_kol_response(kol) for kol in created]


@app.post("/api/files/channel-urls", response_model=ChannelUrlExtractResponse)
async def extract_channel_urls_file(request: Request, filename: str = "") -> ChannelUrlExtractResponse:
    content = await request.body()
    if not content:
        return ChannelUrlExtractResponse(channel_urls=[])
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".xlsx":
        text = extract_text_from_xlsx(content)
    else:
        text = decode_uploaded_text(content)
    return ChannelUrlExtractResponse(channel_urls=extract_channel_urls(text))


@app.post("/api/kols/refresh-all", response_model=list[KolResponse])
def refresh_all_kols(recent_days: int = 7) -> list[KolResponse]:
    recent_days = min(max(int(recent_days), 1), 90)
    store = load_store()
    refreshed: list[dict[str, Any]] = []
    for kol in store.get("kols", []):
        metric = fetch_kol_metric(kol, recent_days)
        if metric.get("channel_title"):
            kol["name"] = metric["channel_title"]
        kol.setdefault("history", []).append(metric)
        refreshed.append(kol)
    save_store(store)
    return [to_kol_response(kol) for kol in refreshed]


@app.post("/api/kols/{kol_id}/refresh", response_model=KolResponse)
def refresh_kol(kol_id: str, recent_days: int = 30) -> KolResponse:
    store = load_store()
    for kol in store.get("kols", []):
        if kol["id"] == kol_id:
            history = kol.setdefault("history", [])
            history.append(fetch_kol_metric(kol, recent_days))
            save_store(store)
            return to_kol_response(kol)
    raise HTTPException(status_code=404, detail="未找到 KOL")


@app.delete("/api/kols/{kol_id}")
def delete_kol(kol_id: str) -> dict[str, str]:
    store = load_store()
    before = len(store.get("kols", []))
    store["kols"] = [kol for kol in store.get("kols", []) if kol["id"] != kol_id]
    if len(store["kols"]) == before:
        raise HTTPException(status_code=404, detail="未找到 KOL")
    save_store(store)
    return {"status": "deleted"}


@app.post("/api/competitor-scan", response_model=CompetitorScanResponse)
def competitor_scan(payload: CompetitorScanRequest) -> CompetitorScanResponse:
    if not settings.youtube_api_key:
        raise HTTPException(status_code=400, detail="请先在 .env 中配置 YOUTUBE_API_KEY")
    try:
        return scan_competitor_channels(payload)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"YouTube API 请求失败：{exc}") from exc


@app.post("/api/keyword-blogger-search", response_model=KeywordBloggerSearchResponse)
def keyword_blogger_search(payload: KeywordBloggerSearchRequest) -> KeywordBloggerSearchResponse:
    if not settings.youtube_api_key:
        raise HTTPException(status_code=400, detail="请先在 .env 中配置 YOUTUBE_API_KEY")
    try:
        return search_bloggers_by_keywords(payload)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"YouTube API 请求失败：{exc}") from exc


def load_store() -> dict[str, Any]:
    DATA_DIR.mkdir(exist_ok=True)
    if not DATA_FILE.exists():
        return {"users": {}, "kols": []}
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_store(store: dict[str, Any]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(store, handle, ensure_ascii=False, indent=2)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_user_kols() -> list[dict[str, Any]]:
    return load_store().get("kols", [])


def to_kol_response(kol: dict[str, Any]) -> KolResponse:
    history = kol.get("history", [])
    return KolResponse(
        id=kol["id"],
        owner_email=kol.get("owner_email", LOCAL_OWNER_EMAIL),
        name=kol["name"],
        channel_url=kol["channel_url"],
        platform=kol["platform"],
        tags=kol.get("tags", []),
        created_at=kol["created_at"],
        latest=history[-1] if history else None,
        history=history,
    )


def build_kol_totals(kols: list[KolResponse]) -> dict[str, Any]:
    latest = [kol.latest for kol in kols if kol.latest]
    recent_videos = [video for item in latest for video in item.get("recent_videos", [])]
    return {
        "kol_count": len(kols),
        "total_views": sum(int(item.get("view_count", 0)) for item in latest),
        "total_comments": sum(int(item.get("comment_count", 0)) for item in latest),
        "recent_video_count": len(recent_videos),
        "recent_video_views": sum(int(video.get("view_count", 0)) for video in recent_videos),
        "recent_video_comments": sum(int(video.get("comment_count", 0)) for video in recent_videos),
        "real_source_count": sum(1 for item in latest if item.get("source") == "youtube_api"),
        "demo_source_count": sum(1 for item in latest if item.get("source") == "demo_estimate"),
    }


def fetch_kol_metric(kol: dict[str, Any], recent_days: int = 30) -> dict[str, Any]:
    if kol["platform"].lower() == "youtube" and settings.youtube_api_key:
        try:
            return fetch_youtube_metric(kol["channel_url"], recent_days)
        except Exception as exc:
            return {
                **demo_metric(kol, recent_days),
                "warning": f"YouTube API 抓取失败，已使用演示数据：{exc}",
            }
    if kol["platform"].lower() == "youtube":
        return {
            **demo_metric(kol, recent_days),
            "warning": "未配置 YOUTUBE_API_KEY，当前为演示数据；配置后会抓取 YouTube 频道总播放量与近期视频评论数。",
        }
    return {
        **demo_metric(kol, recent_days),
        "warning": f"暂未接入 {kol['platform']} 的真实抓取适配器，当前为演示数据。",
    }


def demo_metric(kol: dict[str, Any], recent_days: int = 30) -> dict[str, Any]:
    digest = sha256(kol["channel_url"].encode("utf-8")).hexdigest()
    seed = int(digest[:10], 16)
    recent_videos = []
    for index in range(5):
        video_seed = seed + index * 7919
        video = {
            "video_id": f"demo-{kol['id']}-{index}",
            "title": f"{kol['name']} 近 30 天视频 {index + 1}",
            "url": kol["channel_url"],
            "published_at": (datetime.now(timezone.utc) - timedelta(days=index * 5 + 1)).isoformat(),
            "view_count": 1000 + video_seed % 180000,
            "comment_count": 20 + video_seed % 3000,
            "like_count": 50 + video_seed % 8000,
            "content_type": "video",
        }
        recent_videos.append(video)
    recent_videos = add_adjacent_video_trends(recent_videos)
    recent_live_streams: list[dict[str, Any]] = []
    return {
        "captured_at": utc_now(),
        "recent_days": recent_days,
        "view_count": 120000 + seed % 8800000,
        "comment_count": sum(video["comment_count"] for video in recent_videos),
        "like_count": sum(video["like_count"] for video in recent_videos),
        "comment_scope": f"recent_{recent_days}_days",
        "video_count": 80 + seed % 1200,
        "subscriber_count": 10000 + seed % 900000,
        "recent_videos": recent_videos,
        "recent_live_streams": recent_live_streams,
        "source": "demo_estimate",
    }


def fetch_youtube_metric(channel_url: str, recent_days: int = 30) -> dict[str, Any]:
    channel = resolve_youtube_channel(channel_url)
    snippet = channel.get("snippet", {})
    stats = channel.get("statistics", {})
    uploads_playlist = channel.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", "")
    recent_items = fetch_recent_youtube_videos(uploads_playlist, recent_days) if uploads_playlist else []
    recent_videos = [video for video in recent_items if video.get("content_type") == "video"]
    recent_live_streams = [video for video in recent_items if video.get("content_type") == "live"]
    counted_items = [*recent_videos, *recent_live_streams]
    return {
        "captured_at": utc_now(),
        "recent_days": recent_days,
        "view_count": int(stats.get("viewCount", 0)),
        "comment_count": sum(int(video.get("comment_count", 0)) for video in counted_items),
        "like_count": sum(int(video.get("like_count", 0)) for video in counted_items),
        "comment_scope": f"recent_{recent_days}_days",
        "video_count": int(stats.get("videoCount", 0)),
        "subscriber_count": int(stats.get("subscriberCount", 0)),
        "channel_id": channel.get("id", ""),
        "channel_title": snippet.get("title", ""),
        "recent_videos": recent_videos,
        "recent_live_streams": recent_live_streams,
        "source": "youtube_api",
    }


def resolve_youtube_channel(channel_url: str) -> dict[str, Any]:
    parsed = urlparse(channel_url)
    path = parsed.path.strip("/")
    params: dict[str, str] = {"part": "snippet,statistics,contentDetails", "key": settings.youtube_api_key}

    if path.startswith("channel/"):
        params["id"] = path.split("/", 1)[1]
    elif path.startswith("@"):
        params["forHandle"] = path.split("/", 1)[0]
    elif path.startswith("user/"):
        username = path.split("/", 1)[1].split("/", 1)[0]
        params["forUsername"] = username
    elif "youtube.com" in parsed.netloc and parsed.query:
        channel_id = parse_qs(parsed.query).get("channel_id", [""])[0]
        if channel_id:
            params["id"] = channel_id

    if "id" not in params and "forHandle" not in params:
        resolved_channel_id = resolve_youtube_channel_id_from_page(channel_url)
        if resolved_channel_id:
            params["id"] = resolved_channel_id

    if "id" not in params and "forHandle" not in params and "forUsername" not in params:
        raise ValueError("请提供 YouTube 频道主页链接，例如 /channel/UC...、/@handle、/c/... 或 /user/...")

    data = youtube_get("https://www.googleapis.com/youtube/v3/channels", params)
    items = data.get("items", [])
    if not items:
        raise ValueError("没有找到对应 YouTube 频道")
    return items[0]


def resolve_youtube_channel_id_from_page(channel_url: str) -> str:
    response = requests.get(channel_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    html = response.text
    patterns = [
        r'"channelId":"(UC[^"]+)"',
        r'"externalId":"(UC[^"]+)"',
        r'<meta itemprop="channelId" content="(UC[^"]+)">',
        r'https://www\.youtube\.com/channel/(UC[^"?/]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, html)
        if match:
            return match.group(1)
    return ""


def fetch_recent_youtube_videos(playlist_id: str, recent_days: int = 30, limit: int = 200) -> list[dict[str, Any]]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=recent_days)
    video_ids = list_recent_youtube_video_ids(playlist_id, cutoff, limit)
    if not video_ids:
        return []

    videos: list[dict[str, Any]] = []
    for batch in chunked(video_ids, 50):
        data = youtube_get(
            "https://www.googleapis.com/youtube/v3/videos",
            {
                "part": "snippet,statistics,contentDetails,liveStreamingDetails",
                "id": ",".join(batch),
                "key": settings.youtube_api_key,
            },
        )
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            published_at = snippet.get("publishedAt", "")
            if parse_youtube_datetime(published_at) < cutoff:
                continue
            content_details = item.get("contentDetails", {})
            duration_seconds = parse_iso8601_duration(content_details.get("duration", ""))
            is_live = bool(item.get("liveStreamingDetails"))
            if not is_live and is_short_video(snippet, duration_seconds):
                continue
            stats = item.get("statistics", {})
            video = {
                "video_id": item.get("id", ""),
                "title": snippet.get("title", ""),
                "url": f"https://www.youtube.com/watch?v={item.get('id', '')}",
                "published_at": published_at,
                "view_count": int(stats.get("viewCount", 0)),
                "comment_count": int(stats.get("commentCount", 0)),
                "like_count": int(stats.get("likeCount", 0)),
                "duration_seconds": duration_seconds,
                "content_type": "live" if is_live else "video",
            }
            videos.append(video)
    videos.sort(key=lambda video: video.get("published_at", ""), reverse=True)
    return add_adjacent_video_trends(videos)


def add_adjacent_video_trends(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for index, video in enumerate(videos):
        older_video = videos[index + 1] if index + 1 < len(videos) else None
        video["view_trend"] = build_trend(
            video.get("view_count", 0),
            older_video.get("view_count") if older_video else None,
        )
        video["comment_trend"] = build_trend(
            video.get("comment_count", 0),
            older_video.get("comment_count") if older_video else None,
        )
        video["trend_base_video_id"] = older_video.get("video_id") if older_video else None
        video["trend_base_title"] = older_video.get("title") if older_video else ""
    return videos


def build_trend(current: Any, previous: Any) -> dict[str, Any]:
    current_value = int(current or 0)
    if previous in (None, ""):
        return {"previous": None, "delta": None, "percent": None, "direction": "new"}
    previous_value = int(previous or 0)
    delta = current_value - previous_value
    percent = None if previous_value == 0 else round(delta / previous_value * 100, 2)
    if delta > 0:
        direction = "up"
    elif delta < 0:
        direction = "down"
    else:
        direction = "flat"
    return {"previous": previous_value, "delta": delta, "percent": percent, "direction": direction}


def parse_youtube_datetime(value: str) -> datetime:
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def list_recent_youtube_video_ids(playlist_id: str, cutoff: datetime, limit: int = 200) -> list[str]:
    video_ids: list[str] = []
    page_token = ""
    while len(video_ids) < limit:
        params: dict[str, Any] = {
            "part": "contentDetails",
            "playlistId": playlist_id,
            "maxResults": min(50, limit - len(video_ids)),
            "key": settings.youtube_api_key,
        }
        if page_token:
            params["pageToken"] = page_token
        data = youtube_get("https://www.googleapis.com/youtube/v3/playlistItems", params)
        should_stop = False
        for item in data.get("items", []):
            details = item.get("contentDetails", {})
            video_id = details.get("videoId", "")
            published_at = details.get("videoPublishedAt", "")
            if published_at and parse_youtube_datetime(published_at) < cutoff:
                should_stop = True
                break
            if video_id:
                video_ids.append(video_id)
        page_token = data.get("nextPageToken", "")
        if should_stop or not page_token:
            break
    return video_ids


def parse_iso8601_duration(value: str) -> int:
    if not value:
        return 0
    match = re.fullmatch(r"P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?", value)
    if not match:
        return 0
    days = int(match.group("days") or 0)
    hours = int(match.group("hours") or 0)
    minutes = int(match.group("minutes") or 0)
    seconds = int(match.group("seconds") or 0)
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def is_short_video(snippet: dict[str, Any], duration_seconds: int) -> bool:
    text = f"{snippet.get('title', '')} {snippet.get('description', '')}".lower()
    return duration_seconds <= 60 or "#shorts" in text or "youtube.com/shorts/" in text


def youtube_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def scan_competitor_channels(payload: CompetitorScanRequest) -> CompetitorScanResponse:
    date_to = datetime.now(timezone.utc)
    date_from = date_to - timedelta(days=payload.months * 30)
    query_map = build_competitor_queries(payload.competitors)
    videos_by_id: dict[str, dict[str, Any]] = {}

    for competitor, queries in query_map.items():
        for query in queries:
            for item in search_youtube_videos(
                query,
                date_from,
                payload.max_results_per_query,
                payload.region_code,
                payload.language,
            ):
                video_id = item.get("id", {}).get("videoId", "")
                if not video_id:
                    continue
                snippet = item.get("snippet", {})
                video = videos_by_id.setdefault(
                    video_id,
                    {
                        "video_id": video_id,
                        "title": snippet.get("title", ""),
                        "description": snippet.get("description", ""),
                        "published_at": snippet.get("publishedAt", ""),
                        "channel_id": snippet.get("channelId", ""),
                        "channel_title": snippet.get("channelTitle", ""),
                        "url": f"https://www.youtube.com/watch?v={video_id}",
                        "matched_competitors": set(),
                        "matched_queries": set(),
                    },
                )
                video["matched_queries"].add(query)

    language_profile = language_profile_for_country_filter(payload.channel_country)
    videos = filter_strict_competitor_videos(enrich_competitor_videos(list(videos_by_id.values()), language_profile), query_map)
    channels = filter_competitor_channels(aggregate_competitor_channels(videos, language_profile), payload)
    channels.sort(key=lambda item: item["score"], reverse=True)
    return CompetitorScanResponse(
        scanned_at=utc_now(),
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        competitor_count=len(payload.competitors),
        video_count=len(videos),
        channel_count=len(channels),
        country_summary=build_country_summary(channels),
        quota_hint=f"约使用 {len([query for queries in query_map.values() for query in queries]) * 100}+ quota units，另有 videos.list/channels.list 少量成本",
        channels=channels,
    )


def build_competitor_queries(competitors: list[str]) -> dict[str, list[str]]:
    query_map: dict[str, list[str]] = {}
    for competitor in competitors:
        key = competitor.strip().lower()
        variants = DEFAULT_COMPETITOR_VARIANTS.get(key, [competitor])
        seen: set[str] = set()
        query_map[competitor] = []
        for variant in [competitor, *variants]:
            normalized = " ".join(variant.split())
            if normalized.lower() in seen:
                continue
            seen.add(normalized.lower())
            query_map[competitor].append(normalized)
    return query_map


def search_youtube_videos(
    query: str,
    date_from: datetime,
    max_results: int,
    region_code: str = "",
    language: str = "",
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token = ""
    while len(items) < max_results:
        params: dict[str, Any] = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "order": "date",
            "publishedAfter": date_from.isoformat().replace("+00:00", "Z"),
            "maxResults": min(50, max_results - len(items)),
            "key": settings.youtube_api_key,
        }
        if region_code:
            params["regionCode"] = region_code
        if language:
            params["relevanceLanguage"] = language
        if page_token:
            params["pageToken"] = page_token
        data = youtube_get("https://www.googleapis.com/youtube/v3/search", params)
        items.extend(data.get("items", []))
        page_token = data.get("nextPageToken", "")
        if not page_token:
            break
    return items


def enrich_competitor_videos(videos: list[dict[str, Any]], language_profile: str = "") -> list[dict[str, Any]]:
    video_ids = [video["video_id"] for video in videos]
    details_by_id: dict[str, dict[str, Any]] = {}
    for batch in chunked(video_ids, 50):
        data = youtube_get(
            "https://www.googleapis.com/youtube/v3/videos",
            {
                "part": "snippet,statistics,contentDetails,liveStreamingDetails",
                "id": ",".join(batch),
                "key": settings.youtube_api_key,
            },
        )
        for item in data.get("items", []):
            details_by_id[item.get("id", "")] = item

    enriched: list[dict[str, Any]] = []
    for video in videos:
        item = details_by_id.get(video["video_id"], {})
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        title = snippet.get("title") or video["title"]
        description = snippet.get("description") or video["description"]
        text = f"{title} {description}"
        duration_seconds = parse_iso8601_duration(item.get("contentDetails", {}).get("duration", ""))
        is_live = bool(item.get("liveStreamingDetails"))
        content_type = "live" if is_live else "short" if is_short_video(snippet, duration_seconds) else "video"
        enriched.append(
            {
                **video,
                "title": title,
                "description": description,
                "published_at": snippet.get("publishedAt") or video["published_at"],
                "channel_id": snippet.get("channelId") or video["channel_id"],
                "channel_title": snippet.get("channelTitle") or video["channel_title"],
                "view_count": int(stats.get("viewCount", 0)),
                "comment_count": int(stats.get("commentCount", 0)),
                "like_count": int(stats.get("likeCount", 0)),
                "duration_seconds": duration_seconds,
                "content_type": content_type,
                "language_score": score_language_text(text, language_profile),
                "matched_competitors": sorted(video["matched_competitors"]),
                "matched_queries": sorted(video["matched_queries"]),
            }
        )
    return enriched


def aggregate_competitor_channels(videos: list[dict[str, Any]], language_profile: str = "") -> list[dict[str, Any]]:
    channels: dict[str, dict[str, Any]] = {}
    channel_ids = sorted({video["channel_id"] for video in videos if video.get("channel_id")})
    channel_details = fetch_channel_details(channel_ids)
    for video in videos:
        if video.get("content_type") != "video":
            continue
        channel_id = video.get("channel_id", "")
        if not channel_id:
            continue
        channel = channels.setdefault(
            channel_id,
            {
                "channel_id": channel_id,
                "channel_title": video.get("channel_title", ""),
                "channel_url": f"https://www.youtube.com/channel/{channel_id}",
                "matched_competitors": set(),
                "matched_video_count": 0,
                "latest_matched_video_date": "",
                "total_matched_views": 0,
                "avg_language_score": 0,
                "sample_videos": [],
            },
        )
        channel["matched_video_count"] += 1
        channel["matched_competitors"].update(video.get("matched_competitors", []))
        channel.setdefault("matched_keywords", set()).update(video.get("matched_queries", []))
        channel["latest_matched_video_date"] = max(channel["latest_matched_video_date"], video.get("published_at", ""))
        channel["total_matched_views"] += int(video.get("view_count", 0))
        channel["avg_language_score"] += float(video.get("language_score", 0))
        channel["sample_videos"].append(
            {
                "video_id": video["video_id"],
                "title": video["title"],
                "url": video["url"],
                "published_at": video["published_at"],
                "view_count": video["view_count"],
                "matched_competitors": video["matched_competitors"],
                "matched_queries": video["matched_queries"][:3],
                "match_details": video.get("match_details", [])[:5],
            }
        )

    results: list[dict[str, Any]] = []
    for channel_id, channel in channels.items():
        details = channel_details.get(channel_id, {})
        stats = details.get("statistics", {})
        snippet = details.get("snippet", {})
        samples = sorted(channel["sample_videos"], key=lambda item: item["published_at"], reverse=True)
        matched_video_count = channel["matched_video_count"]
        avg_language_score = round(channel["avg_language_score"] / max(matched_video_count, 1), 2)
        subscriber_count = int(stats.get("subscriberCount", 0))
        channel["channel_title"] = snippet.get("title") or channel["channel_title"]
        country_code = (snippet.get("country") or "").upper()
        channel["country_code"] = country_code or "UNSPECIFIED"
        channel["country_name"] = country_name(country_code)
        channel["subscriber_count"] = subscriber_count
        channel["view_count"] = int(stats.get("viewCount", 0))
        channel["video_count"] = int(stats.get("videoCount", 0))
        channel["matched_competitors"] = sorted(channel["matched_competitors"])
        channel["matched_keywords"] = sorted(channel.get("matched_keywords", set()))
        channel["avg_language_score"] = avg_language_score
        channel["language_label"] = LANGUAGE_LABELS.get(language_profile, "")
        channel["sample_videos"] = samples[:5]
        channel["score"] = score_competitor_channel(channel, subscriber_count, avg_language_score)
        results.append(channel)
    return results


def filter_competitor_channels(channels: list[dict[str, Any]], payload: CompetitorScanRequest) -> list[dict[str, Any]]:
    target_country = payload.channel_country.strip().upper()
    target_codes = country_codes_for_filter(target_country)
    language_profile = language_profile_for_country_filter(target_country)
    min_language_score = max(
        payload.min_language_score,
        AUTO_LANGUAGE_THRESHOLD if payload.auto_language_filter and language_profile else 0,
    )
    filtered: list[dict[str, Any]] = []
    for channel in channels:
        if float(channel.get("avg_language_score", 0)) < min_language_score:
            continue
        if target_codes and channel.get("country_code") not in target_codes:
            continue
        filtered.append(channel)
    return filtered


def filter_strict_competitor_videos(videos: list[dict[str, Any]], query_map: dict[str, list[str]]) -> list[dict[str, Any]]:
    strict_videos: list[dict[str, Any]] = []
    for video in videos:
        matches = find_competitor_matches(video, query_map)
        if not matches:
            continue
        video["matched_competitors"] = sorted({match["competitor"] for match in matches})
        video["matched_queries"] = sorted({match["term"] for match in matches})
        video["match_details"] = matches
        strict_videos.append(video)
    return strict_videos


def find_competitor_matches(video: dict[str, Any], query_map: dict[str, list[str]]) -> list[dict[str, str]]:
    fields = {
        "标题": video.get("title", ""),
        "描述": video.get("description", ""),
        "频道名": video.get("channel_title", ""),
    }
    matches: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for competitor, variants in query_map.items():
        for variant in variants:
            term = variant.strip()
            if not term:
                continue
            for field_name, field_value in fields.items():
                if strict_text_contains(field_value, term):
                    key = (competitor, term, field_name)
                    if key in seen:
                        continue
                    seen.add(key)
                    matches.append({"competitor": competitor, "term": term, "field": field_name})
    return matches


def strict_text_contains(text: str, term: str) -> bool:
    normalized_text = normalize_search_text(text)
    normalized_term = normalize_search_text(term)
    if not normalized_text or not normalized_term:
        return False
    escaped = re.escape(normalized_term)
    return re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", normalized_text) is not None


def search_bloggers_by_keywords(payload: KeywordBloggerSearchRequest) -> KeywordBloggerSearchResponse:
    date_to = datetime.now(timezone.utc)
    date_from = date_to - timedelta(days=payload.recent_days)
    videos_by_id: dict[str, dict[str, Any]] = {}

    for keyword in payload.keywords:
        for item in search_youtube_videos(
            keyword,
            date_from,
            payload.max_results_per_keyword,
            payload.region_code,
            payload.language,
        ):
            video_id = item.get("id", {}).get("videoId", "")
            if not video_id:
                continue
            snippet = item.get("snippet", {})
            video = videos_by_id.setdefault(
                video_id,
                {
                    "video_id": video_id,
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "channel_id": snippet.get("channelId", ""),
                    "channel_title": snippet.get("channelTitle", ""),
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "matched_competitors": set(),
                    "matched_queries": set(),
                },
            )
            video["matched_competitors"].add(keyword)
            video["matched_queries"].add(keyword)

    videos = enrich_competitor_videos(list(videos_by_id.values()))
    videos = [video for video in videos if video.get("content_type") == "video"]
    channels = aggregate_competitor_channels(videos)
    channels = filter_keyword_channels(channels, payload)
    for channel in channels:
        channel["matched_keywords"] = channel.get("matched_keywords", channel.get("matched_competitors", []))
    channels.sort(
        key=lambda item: (
            item.get("latest_matched_video_date", ""),
            int(item.get("total_matched_views", 0)),
            int(item.get("subscriber_count", 0)),
        ),
        reverse=True,
    )
    return KeywordBloggerSearchResponse(
        searched_at=utc_now(),
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        keyword_count=len(payload.keywords),
        video_count=len(videos),
        channel_count=len(channels),
        country_summary=build_country_summary(channels),
        channels=channels,
    )


def filter_keyword_channels(channels: list[dict[str, Any]], payload: KeywordBloggerSearchRequest) -> list[dict[str, Any]]:
    filtered: list[dict[str, Any]] = []
    required_keywords = {keyword.lower() for keyword in payload.keywords}
    for channel in channels:
        subscribers = int(channel.get("subscriber_count", 0))
        matched_views = int(channel.get("total_matched_views", 0))
        matched_keywords = {keyword.lower() for keyword in channel.get("matched_keywords", [])}
        if payload.match_mode == "all" and not required_keywords.issubset(matched_keywords):
            continue
        if subscribers < payload.subscriber_min:
            continue
        if subscribers > payload.subscriber_max:
            continue
        if matched_views < payload.min_play_count:
            continue
        filtered.append(channel)
    return filtered


def build_country_summary(channels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary: dict[str, dict[str, Any]] = {}
    for channel in channels:
        code = channel.get("country_code") or "UNSPECIFIED"
        item = summary.setdefault(
            code,
            {
                "country_code": code,
                "country_name": channel.get("country_name") or country_name(code),
                "channel_count": 0,
                "matched_video_count": 0,
            },
        )
        item["channel_count"] += 1
        item["matched_video_count"] += int(channel.get("matched_video_count", 0))
    return sorted(summary.values(), key=lambda item: item["channel_count"], reverse=True)


def fetch_channel_details(channel_ids: list[str]) -> dict[str, dict[str, Any]]:
    details: dict[str, dict[str, Any]] = {}
    for batch in chunked(channel_ids, 50):
        data = youtube_get(
            "https://www.googleapis.com/youtube/v3/channels",
            {
                "part": "snippet,statistics",
                "id": ",".join(batch),
                "key": settings.youtube_api_key,
            },
        )
        for item in data.get("items", []):
            details[item.get("id", "")] = item
    return details


def country_name(country_code: str) -> str:
    code = (country_code or "").upper()
    if not code or code == "UNSPECIFIED":
        return "未填写"
    return COUNTRY_NAMES.get(code, code)


def decode_uploaded_text(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="ignore")


def extract_channel_urls(text: str) -> list[str]:
    matches = re.findall(r"https?://(?:www\.)?youtube\.com/[^\s,;\"'<>]+", text or "", flags=re.IGNORECASE)
    urls: list[str] = []
    seen: set[str] = set()
    for match in matches:
        url = re.sub(r"[\)\]\.，。]+$", "", match.strip())
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def extract_text_from_xlsx(content: bytes) -> str:
    pieces: list[str] = []
    try:
        with zipfile.ZipFile(BytesIO(content)) as workbook:
            for name in workbook.namelist():
                if not name.startswith("xl/") or not name.endswith((".xml", ".rels")):
                    continue
                raw = workbook.read(name)
                text = decode_uploaded_text(raw)
                pieces.append(text)
                if name.endswith(".xml"):
                    pieces.extend(extract_xml_text_nodes(text))
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=400, detail="无法读取这个 xlsx 文件，请确认文件格式正确") from exc
    return "\n".join(pieces)


def extract_xml_text_nodes(text: str) -> list[str]:
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        return []
    values: list[str] = []
    for node in root.iter():
        if node.text and node.text.strip():
            values.append(node.text.strip())
        if node.tail and node.tail.strip():
            values.append(node.tail.strip())
    return values


def country_filter_config(value: str) -> dict[str, Any]:
    key = (value or "ALL").strip().upper()
    return COUNTRY_FILTERS.get(key, {"label": key, "codes": {key}, "language": ""})


def country_codes_for_filter(value: str) -> set[str]:
    key = (value or "ALL").strip().upper()
    if key in {"", "ALL", "*"}:
        return set()
    return set(country_filter_config(key).get("codes", set()))


def language_profile_for_country_filter(value: str) -> str:
    key = (value or "ALL").strip().upper()
    if key in {"", "ALL", "*"}:
        return ""
    return str(country_filter_config(key).get("language", ""))


def detect_competitors(text: str, query_map: dict[str, list[str]]) -> set[str]:
    normalized = normalize_search_text(text)
    matches: set[str] = set()
    for competitor, variants in query_map.items():
        if any(normalize_search_text(variant) in normalized for variant in variants):
            matches.add(competitor)
    return matches


def score_language_text(text: str, language_profile: str = "VN") -> float:
    profile = (language_profile or "").upper()
    if not profile:
        return 0
    lowered = text.lower()
    if profile == "VN":
        return score_vietnamese_text(text)
    if profile == "TH":
        return score_script_and_markers(lowered, r"[ก-๙]", [])
    if profile == "KR":
        return score_script_and_markers(lowered, r"[가-힣]", [])
    if profile == "JP":
        return score_script_and_markers(lowered, r"[ぁ-んァ-ン]", [])
    if profile == "ZH":
        return score_script_and_markers(lowered, r"[\u4e00-\u9fff]", ["香港", "台湾", "台灣", "繁體", "中文"])
    if profile == "AR":
        return score_script_and_markers(lowered, r"[\u0600-\u06ff]", [])
    if profile == "RU":
        return score_script_and_markers(lowered, r"[а-яё]", ["обзор", "как", "для", "телефон", "приложение"])
    if profile == "TR":
        return score_script_and_markers(lowered, r"[çğıöşü]", ["telefon", "uygulama", "nasıl", "için", "inceleme"])
    if profile == "PL":
        return score_script_and_markers(lowered, r"[ąćęłńóśźż]", ["telefon", "aplikacja", "jak", "dla", "recenzja"])
    marker_map = {
        "BR": ["para", "com", "voce", "você", "como", "celular", "aplicativo", "tutorial"],
        "ES": ["para", "con", "como", "cómo", "telefono", "teléfono", "aplicacion", "aplicación", "tutorial"],
        "ID": ["cara", "untuk", "dengan", "aplikasi", "terbaru", "daftar", "download", "hp"],
        "DE": ["und", "der", "die", "das", "mit", "für", "telefon", "app", "anleitung"],
        "FR": ["avec", "pour", "comment", "telephone", "téléphone", "application", "avis", "tutoriel"],
        "IT": ["per", "con", "come", "telefono", "applicazione", "recensione", "tutorial"],
    }
    accent_map = {
        "BR": r"[ãõçáéíóúâêô]",
        "ES": r"[ñáéíóúü]",
        "DE": r"[äöüß]",
        "FR": r"[éèêàçùôîï]",
        "IT": r"[àèéìòù]",
    }
    return score_script_and_markers(lowered, accent_map.get(profile, ""), marker_map.get(profile, []))


def score_script_and_markers(text: str, pattern: str, markers: list[str]) -> float:
    script_hits = len(re.findall(pattern, text)) if pattern else 0
    marker_hits = sum(1 for marker in markers if re.search(rf"\b{re.escape(marker)}\b", text))
    return min(1.0, min(script_hits, 18) * 0.04 + marker_hits * 0.12)


def score_vietnamese_text(text: str) -> float:
    lowered = text.lower()
    marker_hits = sum(1 for marker in VIETNAMESE_MARKERS if marker in lowered)
    diacritic_hits = len(re.findall(r"[ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", lowered))
    return min(1.0, marker_hits * 0.18 + min(diacritic_hits, 12) * 0.04)


def score_competitor_channel(channel: dict[str, Any], subscriber_count: int, language_score: float) -> int:
    latest = parse_youtube_datetime(channel.get("latest_matched_video_date", ""))
    age_days = max((datetime.now(timezone.utc) - latest).days, 0) if latest.year > 1 else 365
    recency_score = max(0, 30 - min(age_days, 180) / 6)
    competitor_score = len(channel.get("matched_competitors", [])) * 12
    video_score = min(channel.get("matched_video_count", 0) * 14, 70)
    subscriber_score = min(subscriber_count // 10000, 25)
    language_points = int(language_score * 25)
    return int(video_score + competitor_score + recency_score + subscriber_score + language_points)


def normalize_search_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def chunked(items: list[str], size: int) -> list[list[str]]:
    return [items[index : index + size] for index in range(0, len(items), size)]


@app.post("/summary", response_model=SummaryResponse)
async def summary(payload: SummaryRequest) -> SummaryResponse:
    generated_at = datetime.now(timezone.utc).isoformat()
    final_rows = [normalize_base_row(row, payload.target_month, generated_at) for row in payload.base_data]
    row_index = {normalize_key(row["blogger"]): row for row in final_rows}

    change_log: list[dict[str, Any]] = []
    permanent_changes_to_confirm: list[dict[str, Any]] = []

    for change in payload.changes:
        if change.month != payload.target_month:
            continue

        field_name = FIELD_MAP.get(change.field.strip(), change.field.strip())
        is_confirmed = change.change_type == "temporary" or change.confirmed or payload.include_unconfirmed

        if change.change_type == "permanent" and not change.confirmed:
            permanent_changes_to_confirm.append(change.model_dump())

        if not is_confirmed:
            continue

        row = row_index.get(normalize_key(change.blogger))
        if row is None:
            row = create_change_only_row(change.blogger, payload.target_month, generated_at)
            final_rows.append(row)
            row_index[normalize_key(change.blogger)] = row

        old_value = row.get(field_name)
        row[field_name] = change.new_value
        row["source"] = merge_source(row["source"], change.change_type)
        applied_item = {
            "field": field_name,
            "old_value": change.old_value if change.old_value not in (None, "") else old_value,
            "new_value": change.new_value,
            "change_type": change.change_type,
            "confirmed": change.confirmed,
            "notes": change.notes,
            "updated_at": change.updated_at,
        }
        row["applied_changes"].append(applied_item)
        change_log.append({"blogger": change.blogger, **applied_item})

    for row in final_rows:
        row["applied_changes"] = json.dumps(row["applied_changes"], ensure_ascii=False)

    metrics = build_metrics(final_rows, change_log, permanent_changes_to_confirm)
    summary_text = await build_summary_text(final_rows, change_log, permanent_changes_to_confirm, metrics)

    return SummaryResponse(
        final_rows=final_rows,
        change_log=change_log,
        permanent_changes_to_confirm=permanent_changes_to_confirm,
        summary_text=summary_text,
        metrics=metrics,
    )


def normalize_base_row(row: BaseRow, target_month: str, generated_at: str) -> dict[str, Any]:
    return {
        "target_month": target_month,
        "blogger": row.blogger,
        "platform": row.platform,
        "price": row.base_price,
        "content": row.base_content,
        "publish_time": row.base_publish_time,
        "deliverables": row.base_deliverables,
        "owner": row.owner,
        "status": row.status,
        "notes": row.notes,
        "source": "base",
        "applied_changes": [],
        "generated_at": generated_at,
    }


def create_change_only_row(blogger: str, target_month: str, generated_at: str) -> dict[str, Any]:
    return {
        "target_month": target_month,
        "blogger": blogger,
        "platform": "",
        "price": 0,
        "content": "",
        "publish_time": "",
        "deliverables": "",
        "owner": "",
        "status": "",
        "notes": "",
        "source": "change_only",
        "applied_changes": [],
        "generated_at": generated_at,
    }


def merge_source(current: str, change_type: str) -> str:
    sources = {item for item in current.split("+") if item}
    sources.add(change_type)
    if "base" in sources:
        ordered = ["base", *sorted(sources - {"base"})]
    else:
        ordered = sorted(sources)
    return "+".join(ordered)


def normalize_key(value: str) -> str:
    return value.strip().lower()


def build_metrics(
    final_rows: list[dict[str, Any]],
    change_log: list[dict[str, Any]],
    permanent_changes_to_confirm: list[dict[str, Any]],
) -> dict[str, Any]:
    total_budget = sum(to_decimal(row.get("price")) for row in final_rows)
    changed_bloggers = sorted({item["blogger"] for item in change_log})
    return {
        "blogger_count": len(final_rows),
        "total_budget": float(total_budget),
        "changed_blogger_count": len(changed_bloggers),
        "applied_change_count": len(change_log),
        "pending_permanent_change_count": len(permanent_changes_to_confirm),
        "changed_bloggers": changed_bloggers,
    }


def to_decimal(value: Any) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return Decimal("0")


async def build_summary_text(
    final_rows: list[dict[str, Any]],
    change_log: list[dict[str, Any]],
    permanent_changes_to_confirm: list[dict[str, Any]],
    metrics: dict[str, Any],
) -> str:
    if settings.use_ai_summary and settings.openai_api_key:
        ai_text = await try_ai_summary(final_rows, change_log, permanent_changes_to_confirm, metrics)
        if ai_text:
            return ai_text

    lines = [
        f"\u672c\u6708\u5171 {metrics['blogger_count']} \u4f4d\u535a\u4e3b\u53c2\u4e0e\u5408\u4f5c\uff0c\u9884\u7b97\u5408\u8ba1 {metrics['total_budget']:.2f}\u3002",
        f"\u5df2\u5e94\u7528 {metrics['applied_change_count']} \u6761\u53d8\u66f4\uff0c\u6d89\u53ca {metrics['changed_blogger_count']} \u4f4d\u535a\u4e3b\u3002",
    ]
    if change_log:
        lines.append("\u4e3b\u8981\u53d8\u66f4\uff1a" + "\uff1b".join(format_change(item) for item in change_log[:8]) + "\u3002")
    if permanent_changes_to_confirm:
        bloggers = "\u3001".join(item["blogger"] for item in permanent_changes_to_confirm[:8])
        lines.append(f"\u6709 {len(permanent_changes_to_confirm)} \u6761\u957f\u671f\u53d8\u66f4\u5f85\u786e\u8ba4\uff0c\u6d89\u53ca\uff1a{bloggers}\u3002")
    else:
        lines.append("\u6682\u65e0\u5f85\u786e\u8ba4\u7684\u957f\u671f\u53d8\u66f4\u3002")
    return "\n".join(lines)


async def try_ai_summary(
    final_rows: list[dict[str, Any]],
    change_log: list[dict[str, Any]],
    permanent_changes_to_confirm: list[dict[str, Any]],
    metrics: dict[str, Any],
) -> str:
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": "\u4f60\u662f\u54c1\u724c\u5408\u4f5c\u8fd0\u8425\u52a9\u7406\u3002\u8bf7\u7528\u7b80\u6d01\u4e2d\u6587\u603b\u7ed3\u5f53\u6708\u535a\u4e3b\u5408\u4f5c\u6392\u671f\u3001\u9884\u7b97\u3001\u53d8\u66f4\u548c\u5f85\u786e\u8ba4\u4e8b\u9879\u3002",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "metrics": metrics,
                            "final_rows": final_rows,
                            "change_log": change_log,
                            "permanent_changes_to_confirm": permanent_changes_to_confirm,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def format_change(item: dict[str, Any]) -> str:
    return f"{item['blogger']} \u7684 {item['field']} \u8c03\u6574\u4e3a {item['new_value']}"
