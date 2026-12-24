"""F17 T025 (US5, research R7): văn báo cáo nhanh do mô hình viết lại, chỉ khi an toàn và số liệu khớp.

Chỉ chạy khi bật ``sitrep_rewrite_enabled`` và ở ONLINE hoặc DEGRADED. Mô hình chỉ nhận bảng số tổng hợp và phần thân văn
mẫu đã điền (không mã phiếu, tọa độ, tên người, số điện thoại). Bộ kiểm số so mọi số trong phần thân với bảng số: lệch một
số là bỏ cả văn, dùng mẫu và ghi lý do. Văn được nhận có nhãn "văn do mô hình viết". Phần đầu (thời điểm, chế độ, nguồn),
chân trang và neo nhật ký luôn do hệ thống ghi.
"""

from __future__ import annotations

import dataclasses
import re
import threading

import pytest

from cuunan.config import OperatingMode
from cuunan.domain.enums import Channel
from cuunan.domain.models import DRILL_LINE_VI
from cuunan.extraction.llm import LlmError
from cuunan.nlp.normalize import PHONE
from tests.test_center_flow import MSG_A, MSG_B, MSG_OTHER_P1


class FakeWriter:
    provider = "fake"
    model = "fake-writer-1"

    def __init__(self, reply=None, *, cloud: bool = False, error: bool = False) -> None:
        self.reply = reply
        self.cloud = cloud
        self.error = error
        self.calls: list[tuple[str, str]] = []

    def write(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.error:
            raise LlmError("fake: hết thời gian chờ")
        return self.reply(user) if callable(self.reply) else self.reply


def _center(settings, clock, writer, *, mode=OperatingMode.ONLINE, enabled=True):
    from cuunan.service import CommandCenter

    s = settings.model_copy(update={"mode": mode, "sitrep_rewrite_enabled": enabled})
    center = CommandCenter(s, use_configured_client=False, clock=clock, text_writer=writer)
    center.ingest(MSG_A, Channel.ZALO)
    center.ingest(MSG_B, Channel.SMS)
    return center


def _in_another_thread(work) -> None:
    """Chạy ``work`` ở luồng khác trong lúc mô hình viết; kẹt khóa kho thì thôi chờ và báo lỗi."""
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(timeout=5)
    if thread.is_alive():
        raise TimeoutError("khóa kho đang bị giữ")


def _nhap(center):
    return next(e for e in center.ledger if e.action == "REPORT:NHAP")


def _valid_reply(user: str) -> str:
    """Viết lại bằng đúng các số của bản mẫu: lấy phần thân mẫu và đổi câu chữ, giữ số."""
    body = user.split("BẢN MẪU ĐÃ ĐIỀN:", 1)[1].strip()
    return body.replace("Tiếp nhận:", "Hệ thống đã tiếp nhận").replace("Lực lượng:", "Về lực lượng,")


def test_new_message_is_handled_while_the_model_writes_the_report(settings, clock, operator):
    """Mô hình viết báo cáo có thể mất cả phút: tin kêu cứu tới trong lúc đó không phải chờ. Bảng số vẫn là của lúc lập."""
    arrived: list[str | None] = []

    def reply(user: str) -> str:
        _in_another_thread(lambda: arrived.append(center.ingest(MSG_OTHER_P1, Channel.ZALO).priority))
        return _valid_reply(user)

    center = _center(settings, clock, writer := FakeWriter(None))
    before = center.create_report(operator).numbers
    writer.reply = reply
    report = center.create_report(operator)
    assert arrived == ["P1"]
    assert report.text_source == "mo_hinh"
    assert report.numbers == before


def test_report_is_dropped_when_the_demo_data_is_reset_meanwhile(settings, clock, operator, commander):
    def reply(user: str) -> str:
        _in_another_thread(lambda: center.reset_demo(commander))
        return _valid_reply(user)

    center = _center(settings, clock, FakeWriter(reply))
    with pytest.raises(ValueError, match="làm mới"):
        center.create_report(operator)
    assert not center.store.reports


def test_offline_uses_template(settings, clock, operator):
    writer = FakeWriter(_valid_reply)
    center = _center(settings, clock, writer, mode=OperatingMode.OFFLINE)
    report = center.create_report(operator)
    assert not writer.calls  # OFFLINE: không gọi mô hình nào
    assert report.text_source == "mau"
    assert "OFFLINE" in _nhap(center).payload["rewrite_reason"]


def test_disabled_by_default(settings, clock, operator):
    writer = FakeWriter(_valid_reply)
    assert settings.sitrep_rewrite_enabled is False
    center = _center(settings, clock, writer, enabled=False)
    assert center.create_report(operator).text_source == "mau"
    assert not writer.calls


def test_wrong_number_rejected(settings, clock, operator):
    writer = FakeWriter(lambda user: _valid_reply(user) + "\nƯớc tính còn 999 người mắc kẹt.")
    center = _center(settings, clock, writer)
    report = center.create_report(operator)
    assert len(writer.calls) == 1
    assert report.text_source == "mau"
    assert "999" not in report.text_vi
    assert "999" in _nhap(center).payload["rewrite_reason"]


def test_the_drill_line_is_written_by_the_system_only(settings, clock, operator):
    """F17 FR-016: văn viết lại vẫn mang dòng đầu DIỄN TẬP; mô hình tự chép dòng đó thì bỏ văn của nó, nếu không bản in
    của dữ liệu thật có thể mang chữ diễn tập."""
    kept = _center(settings, clock, FakeWriter(_valid_reply)).create_report(operator)
    assert kept.text_source == "mo_hinh"
    assert kept.text_vi.splitlines()[0] == DRILL_LINE_VI
    copied = _center(settings, clock, FakeWriter(lambda u: f"{DRILL_LINE_VI}\n{_valid_reply(u)}"))
    report = copied.create_report(operator)
    assert report.text_source == "mau"
    assert report.text_vi.count("DIỄN TẬP") == 1


def test_model_error_falls_back_to_template(settings, clock, operator):
    center = _center(settings, clock, FakeWriter(error=True))
    report = center.create_report(operator)
    assert report.text_source == "mau"
    assert "lỗi" in _nhap(center).payload["rewrite_reason"]


def test_rewrite_labelled(settings, clock, operator):
    writer = FakeWriter(_valid_reply)
    center = _center(settings, clock, writer)
    report = center.create_report(operator)
    assert report.text_source == "mo_hinh"
    assert "Hệ thống đã tiếp nhận" in report.text_vi
    assert "Văn do mô hình viết lại từ bảng số (fake-writer-1)" in report.text_vi
    assert report.text_vi.splitlines()[2].startswith("Thời điểm: ")  # phần đầu vẫn do hệ thống ghi
    assert report.ledger_anchor is not None
    assert report.text_vi.splitlines()[-1].startswith("Neo nhật ký: #")
    entry = _nhap(center).payload
    assert entry["text_source"] == "mo_hinh"
    assert entry["text_model"] == "fake-writer-1"


def test_model_sees_only_aggregates(settings, clock, operator):
    writer = FakeWriter(_valid_reply)
    center = _center(settings, clock, writer)
    center.create_report(operator)
    system, user = writer.calls[0]
    tickets = [i.ticket_code for i in center.store.incidents.values() if i.ticket_code]
    assert tickets
    for t in tickets:
        assert t not in user
    assert not PHONE.search(user)
    assert not re.search(r"\b1[0-9]\.\d{3,}", user)  # không tọa độ
    for msg in center.store.messages.values():
        assert msg.text[:20] not in user
    assert "Neo nhật ký" not in user
    assert "chỉ dùng" in system.lower()


def test_cloud_writer_goes_through_pol_003(settings, clock, operator, monkeypatch):
    """Mô hình đám mây: lời gọi qua POL-003 (GOI_LLM_DAM_MAY); bị chặn thì dùng mẫu và ghi lý do."""
    from cuunan.domain.enums import Verdict

    writer = FakeWriter(_valid_reply, cloud=True)
    center = _center(settings, clock, writer)
    seen = []
    real_check = center.policy.check

    def spy(action):
        seen.append(action.action)
        return real_check(action)

    monkeypatch.setattr(center.policy, "check", spy)
    assert center.create_report(operator).text_source == "mo_hinh"
    assert "GOI_LLM_DAM_MAY" in seen

    def deny(action):
        decision = real_check(action)
        if action.action == "GOI_LLM_DAM_MAY":
            return dataclasses.replace(decision, verdict=Verdict.CHAN)
        return decision

    monkeypatch.setattr(center.policy, "check", deny)
    calls = len(writer.calls)
    report = center.create_report(operator)
    assert report.text_source == "mau"
    assert len(writer.calls) == calls  # bị chặn thì không gửi
    assert "POL" in [e for e in center.ledger if e.action == "REPORT:NHAP"][-1].payload["rewrite_reason"]


@pytest.mark.parametrize("bad", ["", "   ", "x" * 6000])
def test_empty_or_oversized_reply_rejected(settings, clock, operator, bad):
    center = _center(settings, clock, FakeWriter(bad))
    assert center.create_report(operator).text_source == "mau"


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import httpx

            raise httpx.HTTPStatusError("lỗi", request=httpx.Request("POST", "http://x"), response=None)  # type: ignore[arg-type]

    def json(self):
        return self._data


def test_ollama_writer_plain_text(monkeypatch):
    """Bộ viết Ollama gửi /api/chat không kèm lược đồ (văn tự do), nhiệt độ 0; máy chủ ngoài máy này là đám mây."""
    import httpx

    from cuunan.reports.rewrite import OllamaWriter

    sent = {}

    def post(url, json, timeout, **kw):
        sent.update(url=url, body=json)
        return _Resp({"message": {"content": "1. Văn mới."}})

    monkeypatch.setattr(httpx, "post", post)
    w = OllamaWriter("http://localhost:11434", "qwen3:1.7b")
    assert w.cloud is False
    assert w.write("hệ thống", "người dùng") == "1. Văn mới."
    assert sent["url"].endswith("/api/chat")
    assert "format" not in sent["body"]
    assert sent["body"]["options"] == {"temperature": 0}
    assert OllamaWriter("http://gpu-box:11434", "qwen3:1.7b").cloud is True
    assert OllamaWriter("http://localhost:11434", "glm-4.6:cloud").cloud is True


def test_openai_writer_errors_hide_details(monkeypatch):
    import httpx

    from cuunan.reports.rewrite import OpenAICompatibleWriter

    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp({"choices": []}))
    w = OpenAICompatibleWriter("https://api.example.test/v1", "sk-bi-mat", "m-nho")
    assert w.cloud is True
    with pytest.raises(LlmError) as err:
        w.write("s", "u")
    assert "sk-bi-mat" not in str(err.value)
    assert "example" not in str(err.value)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp({"choices": [{"message": {"content": "Văn."}}]}))
    assert w.write("s", "u") == "Văn."


def test_writer_built_only_when_enabled(settings):
    from cuunan.config import LlmProvider
    from cuunan.reports.rewrite import OllamaWriter, make_text_writer
    from cuunan.service import CommandCenter

    assert make_text_writer(settings) is None  # llm_provider = none
    ollama = settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA})
    assert isinstance(make_text_writer(ollama), OllamaWriter)
    assert CommandCenter(ollama).text_writer is None  # chưa bật viết lại: không tạo bộ viết
    on = ollama.model_copy(update={"sitrep_rewrite_enabled": True})
    assert isinstance(CommandCenter(on).text_writer, OllamaWriter)
