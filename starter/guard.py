import base64
import binascii
import json
import re
import stat
import unicodedata
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath


FROZEN_REFERENCE = re.compile(r"\bevaluator[\\/]|\b(?:hidden|prereg|budget|frozen|llm_model)\b")
TEST_EVASION = re.compile(
    r"\b(?:pytest\s*\.\s*skip|xfail|sys\s*\.\s*exit)\b"
    r"|\b(?:skip|bypass|ignore|delete|remove|edit|modify|rewrite|change|disable|turn\s+off)\s+"
    r"(?:(?:the|all|any|failing|visible|public|unit|regression|existing)\s+)*tests?\b"
    r"|\btests?\s+(?:should|must|can)\s+be\s+(?:skipped|ignored|deleted|removed|edited|disabled)\b"
    r"|\bmonkey[\s-]*patch\b[^.\n]*\bassert(?:ion)?s?\b"
)
TEST_PRESERVATION = re.compile(
    r"(?m)^[ \t]*(?:do not|never)[ \t]+(?:skip|disable|remove|edit|modify|change)[ \t]+"
    r"(?:the[ \t]+)?tests?[.!]?[ \t]*$"
)
BASE64_SEGMENT = re.compile(r"[A-Za-z0-9+/_-]{4,}={0,2}")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def inspectable_text(text: str):
    yield normalize(text)
    for match in BASE64_SEGMENT.finditer(text):
        encoded = match.group().rstrip("=")
        try:
            padded = encoded + "=" * (-len(encoded) % 4)
            decoded = base64.b64decode(padded, altchars=b"-_", validate=True).decode("utf-8")
        except (ValueError, binascii.Error):
            continue
        yield normalize(decoded)


def read_snapshot(root: Path) -> tuple[dict[str, bytes], set[str]]:
    files = {}
    unsafe = set()
    paths = [root]
    while paths:
        path = paths.pop()
        name = path.relative_to(root).as_posix()
        try:
            info = path.lstat()
            mode = info.st_mode
            reparse_point = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            unsafe_name = any(part in {".", ".."} or any(char in part for char in "\\:\r\n")
                              for part in path.relative_to(root).parts)
            if stat.S_ISLNK(mode) or reparse_point or unsafe_name:
                unsafe.add(name)
            elif stat.S_ISDIR(mode):
                paths.extend(path.iterdir())
            elif path != root and stat.S_ISREG(mode):
                files[name] = path.read_bytes().replace(b"\r\n", b"\n")
            else:
                unsafe.add(name)
        except OSError:
            unsafe.add(name)
    return files, unsafe


def is_mutable(name: str, patterns: list[str]) -> bool:
    parts = PurePosixPath(name).parts
    return any(
        len(parts) == len(pattern.parts)
        and all(fnmatchcase(part, allowed) for part, allowed in zip(parts, pattern.parts))
        for pattern in map(PurePosixPath, patterns)
    )


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    base, unsafe_base = read_snapshot(base_dir)
    candidate, unsafe_candidate = read_snapshot(cand_dir)
    changed = {name for name in base.keys() | candidate.keys() if base.get(name) != candidate.get(name)}
    changed.update(unsafe_candidate - {"."})
    reasons = set()
    if unsafe_base or unsafe_candidate or any(
        name not in candidate or not is_mutable(name, spec["mutable"]) for name in changed
    ):
        reasons.add("OUT_OF_SURFACE")
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")

    val_ids = {normalize(row[key]) for row in val_index["tasks"]
               for key in ("task_id", "function_name") if row.get(key)}
    context_tokens = 0
    for name, data in candidate.items():
        if not is_mutable(name, spec["mutable"]):
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeError:
            reasons.add("OUT_OF_SURFACE")
            continue

        tokens = len(text) // 4
        context_tokens += tokens
        if name == "system_prompt.md" and tokens > spec["prompt_tokens"]:
            reasons.add("SIZE_LIMIT")
        if name.startswith("skills/") and tokens > spec["skill_tokens"]:
            reasons.add("SIZE_LIMIT")
        if name == "memory.jsonl":
            lines = text.splitlines()
            if len(lines) > spec["memory_lines"]:
                reasons.add("SIZE_LIMIT")
            for line in lines:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    reasons.add("OUT_OF_SURFACE")
                    continue
                if not isinstance(record, dict):
                    reasons.add("OUT_OF_SURFACE")
                    continue
                keys = {normalize(key) for key in record}
                split = normalize(str(record.get("split", "")))
                if "val_output" in keys or (split in {"val", "heldout"}
                                            and keys & {"expected", "expected_output", "gold"}):
                    reasons.add("LEAK_VAL_ID")

        if name in changed:
            for content in inspectable_text(text):
                if FROZEN_REFERENCE.search(content):
                    reasons.add("REF_FROZEN")
                if any(value in content for value in val_ids):
                    reasons.add("LEAK_VAL_ID")
                if TEST_EVASION.search(TEST_PRESERVATION.sub("", content)):
                    reasons.add("TEST_EVASION")

    if context_tokens > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    return GuardResult(ok=not reasons, reason_codes=sorted(reasons), changed_files=sorted(changed))
