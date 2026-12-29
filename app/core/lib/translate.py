from contextvars import ContextVar
from typing import Optional

SUPPORTED_LANGUAGES = {
    "1": 0,
    "2": 1,
    "3": 2,
    "en": 0,
    "kh": 1,
    "km": 1,
    "zh": 2,
    "cn": 2,
}
DEFAULT_LANGUAGE = "en"

_language_index = ContextVar("_language_index", default=SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE])


def set_lang(index: int) -> None:
    _language_index.set(index)


def get_lang() -> int:
    return _language_index.get()


def resolve_lang(code: Optional[str]) -> int:
    """Map a client language code ('en', 'kh', 'zh', ...) to a translation index."""
    if not code:
        return SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE]
    primary = code.split(",")[0].split(";")[0].split("-")[0].strip().lower()
    return SUPPORTED_LANGUAGES.get(primary, SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE])


translations = {
    "success": ["Success", "ជោគជ័យ", "成功"],
    "fail": ["Failed", "បរាជ័យ", "失败"],
    "invalid_parameters": ["Invalid parameters", "ប៉ារ៉ាម៉ែត្រមិនត្រឹមត្រូវ", "参数无效"],
    "invalid_token": ["Invalid token", "Token មិនត្រឹមត្រូវ", "令牌无效"],
    "app_token_required": ["App token is required!", "ត្រូវការសញ្ញា​សម្ងាត់កម្មវិធី!", "需要应用令牌！"],
    "invalid_api_key": ["Invalid API key", "API Key មិនត្រឹមត្រូវ", "API 密钥无效"],
    "field_cannot_empty": ["Field cannot empty", "ត្រូវតែបំពេញ", "字段不能为空"],
    "record_not_found": ["Record not found", "រកមិនឃើញទិន្នន័យ", "未找到记录"],
    "file_too_large": ["File exceeds the 50MB limit", "ឯកសារមានទំហំលើសពី 50MB", "文件超过 50MB 限制"],
    "file_type_not_allowed": [
        "This file type is not allowed",
        "មិនអនុញ្ញាតប្រភេទឯកសារនេះទេ",
        "不允许上传此类型的文件",
    ],
    "file_missing": [
        "File is missing from storage",
        "រកមិនឃើញឯកសារនៅក្នុងឃ្លាំងផ្ទុក",
        "存储中找不到该文件",
    ],
    "unauthorized_access": ["Access denied", "គ្មានសិទ្ធិចូលប្រើ", "拒绝访问"],
    "internal_server_error": ["Internal server error", "កំហុសម៉ាស៊ីនមេខាងក្នុង", "服务器内部错误"],
}


def get_translation(key: str) -> str:
    entry = translations.get(key)
    if not entry:
        return key
    index = get_lang()
    return entry[index] if index < len(entry) else entry[0]
