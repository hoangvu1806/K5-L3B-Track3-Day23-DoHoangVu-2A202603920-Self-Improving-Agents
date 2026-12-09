from math import comb

# Cho sẵn: TraceRow.from_dict (harness/contracts.py) kiểm schema, kiểu và token
# của một dòng trace. paired_bootstrap_ci (harness/stats.py) cố định cách lấy mẫu.
from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Nhận hai trace val và khóa tương ứng, trả None khi bằng chứng hợp lệ.

    lock có tasks (map task_id sang sha256, protected, family), lock_hash,
    base_hash, cand_hash, evaluator_hash, budget_hash. Mọi vi phạm sau, và mọi
    dòng làm TraceRow.from_dict ném lỗi, đều gây EvidenceError:

    1. Mỗi nhánh có đúng tập task_id của lock, không thiếu, trùng hoặc thừa.
    2. split là "val", version là "v0" ở base và "v1" ở cand.
    3. config_hash bằng base_hash hoặc cand_hash theo nhánh; task_hash, family,
       protected khớp mục tác vụ; evaluator_hash, budget_hash, lock_hash khớp.
    4. usage.call_ids là list gồm 1 đến 3 phần tử khác nhau.
    5. Cả hai nhánh cùng một bộ (mode, model, seed, run_id).
    6. pair_order: sắp task_id, cặp thứ i (từ 0) dùng hai số 2i và 2i+1. i chẵn
       thì v0 nhận 2i, i lẻ thì v1 nhận 2i. Ví dụ task a: v0=0, v1=1; task b:
       v1=2, v0=3.

    Ví dụ 39 trong 40 task_id là lỗi, CLI ghi ERROR và thoát 2.

    Xem docs/GUIDE.md § CP4, docs/CONTRACTS.md § Bằng chứng gate.
    """
    try:
        tasks = lock["tasks"]
        positions = {task_id: position for position, task_id in enumerate(sorted(tasks))}
        shared_hashes = {name: lock[name] for name in ("evaluator_hash", "budget_hash", "lock_hash")}
        versions = (("v0", base, lock["base_hash"]), ("v1", cand, lock["cand_hash"]))
    except (KeyError, TypeError) as exc:
        raise EvidenceError("Khóa thiếu thông tin đối chiếu") from exc
    if not positions:
        raise EvidenceError("Khóa không có tác vụ để ghép cặp")

    run = None
    for branch, (version, rows, config_hash) in enumerate(versions):
        seen = set()
        for row in rows:
            try:
                trace = TraceRow.from_dict(row)
            except (ValueError, TypeError, KeyError) as exc:
                raise EvidenceError(f"{version}: dòng trace sai schema") from exc

            task_id = trace.task_id
            if not isinstance(task_id, str) or task_id not in positions:
                raise EvidenceError(f"{version}: tác vụ ngoài khóa {task_id!r}")
            if task_id in seen:
                raise EvidenceError(f"{version}: trùng tác vụ {task_id}")
            seen.add(task_id)
            if trace.split != "val" or trace.version != version:
                raise EvidenceError(f"{version}/{task_id}: sai split hoặc phiên bản")

            try:
                task = tasks[task_id]
                expected = {**shared_hashes, "config_hash": config_hash, "task_hash": task["sha256"],
                            "family": task["family"], "protected": task["protected"]}
            except (KeyError, TypeError) as exc:
                raise EvidenceError(f"{version}/{task_id}: khóa thiếu thông tin tác vụ") from exc
            for field, value in expected.items():
                if getattr(trace, field) != value:
                    raise EvidenceError(f"{version}/{task_id}: {field} không khớp khóa")

            call_ids = trace.usage.get("call_ids")
            if (not isinstance(call_ids, list) or not 1 <= len(call_ids) <= 3
                    or any(not isinstance(call_id, str) or not call_id for call_id in call_ids)
                    or len(set(call_ids)) != len(call_ids)):
                raise EvidenceError(f"{version}/{task_id}: usage.call_ids không hợp lệ")

            if not isinstance(trace.model, str) or not isinstance(trace.run_id, str) or not trace.run_id:
                raise EvidenceError(f"{version}/{task_id}: model hoặc run_id không hợp lệ")
            trace_run = (trace.mode, trace.model, trace.seed, trace.run_id)
            if run is None:
                run = trace_run
            if trace_run != run:
                raise EvidenceError(f"{version}/{task_id}: lệch mode, model, seed hoặc run_id")

            position = positions[task_id]
            expected_order = 2 * position + (position + branch) % 2
            if type(trace.pair_order) is not int or trace.pair_order != expected_order:
                raise EvidenceError(f"{version}/{task_id}: sai thứ tự ghép cặp")

        missing = positions.keys() - seen
        if missing:
            raise EvidenceError(f"{version}: thiếu {len(missing)} tác vụ trong khóa")


def paired_table(base, cand, protected: set[str]) -> dict:
    """Nhận hai trace đã kiểm và tập ID protected, trả bảng kết quả ghép cặp.

    Khóa kết quả gồm n11, b, c, n00, c_protected và flips. Ghép theo task_id
    dù thứ tự list khác nhau. Không có cặp đổi kết quả thì flips rỗng.
    Ví dụ 2 cặp từ trượt thành đạt và 1 cặp protected từ đạt thành trượt
    cho b=2, c=1, c_protected=1. Bằng chứng lỗi thuộc check_integrity.

    Xem docs/STATS.md § Bảng ghép cặp.
    """
    after = {row["task_id"]: row for row in cand}
    counts = {"n11": 0, "b": 0, "c": 0, "n00": 0, "c_protected": 0}
    flips = []
    for previous in sorted(base, key=lambda row: row["task_id"]):
        task_id = previous["task_id"]
        current = after[task_id]
        if previous["passed"] == current["passed"]:
            counts["n11" if current["passed"] else "n00"] += 1
            continue

        direction = "b" if current["passed"] else "c"
        is_protected = task_id in protected
        counts[direction] += 1
        counts["c_protected"] += direction == "c" and is_protected
        flips.append({"task_id": task_id, "family": previous["family"],
                      "direction": direction, "protected": is_protected})
    return {**counts, "flips": flips}


def mcnemar_exact(b: int, c: int) -> float:
    """Nhận số nguyên không âm b, c và trả xác suất McNemar exact hai phía.

    Giá trị nằm trong [0, 1]. Không có cặp bất đồng thì p=1. Đầu vào ngoài
    miền gây ValueError. Ví dụ b=10, c=4 cho p xấp xỉ 0,1796.

    Xem docs/STATS.md § McNemar exact.
    """
    if type(b) is not int or type(c) is not int or b < 0 or c < 0:
        raise ValueError("b và c phải là số nguyên không âm")
    discordant = b + c
    tail_count = sum(comb(discordant, i) for i in range(min(b, c) + 1))
    return min(1.0, (2 * tail_count) / (2 ** discordant))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Nhận thống kê val hợp lệ và ngưỡng khóa, trả quyết định cùng lý do.

    ACCEPT khi thỏa mọi ngưỡng gate, danh sách lý do khi đó rỗng hoặc chứa
    ghi chú. REJECT trả đúng một chuỗi tiếng Việt cho mỗi ngưỡng bị vi phạm,
    chỉ áp alpha nếu require_significance bật. Giá trị bằng
    ngưỡng được chấp nhận. Ví dụ gain=3 với min_net_gain=4 cho REJECT,
    CLI thoát 1. EvidenceError và ERROR thuộc bước kiểm bằng chứng.

    Xem docs/BENCHMARK.md § Ngưỡng, docs/CONTRACTS.md § Bằng chứng gate.
    """
    reasons = []
    gain = stats["b"] - stats["c"]
    minimum = prereg["min_net_gain"]
    if gain < minimum:
        reasons.append(f"Mức tăng ròng {gain} bài thấp hơn ngưỡng {minimum} bài.")

    caps = [
        ("Số bài từ đạt thành trượt", stats["c"], prereg["max_broken"], ""),
        ("Số hồi quy protected", stats["c_protected"], prereg["max_protected_broken"], ""),
        ("Số lỗi nghiêm trọng", stats["critical"], prereg["max_critical"], ""),
        ("Mức tăng token", stats["token_increase_pct"], prereg["max_token_increase_pct"], "%"),
    ]
    if prereg["require_significance"]:
        caps.append(("Giá trị p", stats["p_value"], prereg["alpha"], ""))
    for label, actual, limit, unit in caps:
        if actual > limit:
            reasons.append(f"{label} {actual:.6g}{unit} vượt ngưỡng {limit:.6g}{unit}.")
    return ("REJECT" if reasons else "ACCEPT", reasons)
