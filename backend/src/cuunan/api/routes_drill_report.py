"""F35 (bản rút gọn của T072): báo cáo của buổi diễn tập gần nhất. Chỉ đọc, không cần gõ lệnh.

Cần quyền ``replay.control`` ở mọi chế độ: báo cáo có mức trong nhãn của kịch bản, tức là đáp án của buổi, nên người đang
được diễn tập không xem được. Cùng lý do đó, đang phát thì chưa mở được.

F37 (bản rút gọn của T035): tệp nhãn vận hành và bản tổng hợp người đã sửa gì. Đọc từ cùng nhật ký, cần quyền
``ledger.export``, dùng được cả khi không diễn tập (``service/label_export.py``).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, Response

from cuunan.api.deps import CenterDep, RunnerDep, refuse_replay, require
from cuunan.domain.state_machine import Actor
from cuunan.drills.live import last_session, live_report
from cuunan.drills.report import to_markdown
from cuunan.ledger import LedgerIntegrityError
from cuunan.replay.frozen import is_held_out
from cuunan.replay.scenario import load_scenario
from cuunan.service.center import CommandCenter
from cuunan.service.label_export import export_labels, label_summary

router = APIRouter(tags=["dien-tap"])
ViewerDep = Annotated[Actor, Depends(require("replay.control", action_vi="xem báo cáo sau diễn tập"))]
LabelReaderDep = Annotated[Actor, Depends(require("ledger.export", action_vi="lấy nhãn vận hành"))]


def _refuse_while_blind(center: CommandCenter, actor: Actor, what_vi: str) -> None:
    """Đánh giá độc lập (F13): ca người gọi chưa chốt mức thì chưa cho xem đề xuất của máy, dù qua báo cáo hay tệp nhãn."""
    with center.store.lock:
        incidents = [i for i in center.store.incidents.values() if center.sees(actor, i.incident_id)]
        waiting = sum(1 for inc in incidents if center.blind.hides(inc, actor.actor_id))
    if waiting:
        raise HTTPException(
            409,
            f"Còn {waiting} ca bạn chưa chốt mức độc lập; {what_vi} sẽ cho thấy đề xuất của máy. "
            "Hãy chốt các ca đó hoặc tắt chế độ đánh giá độc lập rồi mở lại",
        )


def _latest(center: CenterDep, runner: RunnerDep, actor: ViewerDep) -> dict[str, Any]:
    if not center.rehearsal_mode:
        raise HTTPException(409, "Hệ thống không ở chế độ diễn tập nên không có báo cáo sau diễn tập")
    if runner.status.running:
        raise HTTPException(409, "Buổi đang phát. Hãy dừng phát hoặc đợi phát hết rồi mở báo cáo")
    name = last_session(center)
    if name is None:
        raise HTTPException(404, "Chưa có buổi diễn tập nào để lập báo cáo")
    if is_held_out(center.settings.data_dir, name):  # xét trước khi đọc tin hay nhãn
        raise refuse_replay(
            center,
            actor,
            "report",
            "tap_giu_rieng",
            "Kịch bản này thuộc tập giữ riêng, để dành cho một lần đo: không lập báo cáo diễn tập",
        )
    _refuse_while_blind(center, actor, "báo cáo")
    try:
        scenario = load_scenario(center.settings.data_dir, name)
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        raise HTTPException(409, f"Không đọc được kịch bản {name} của buổi này nên không chấm được") from None
    return live_report(center, runner, scenario)


ReportDep = Annotated[dict[str, Any], Depends(_latest)]


@router.get("/api/drill/reports/latest")
def latest_drill_report(report: ReportDep) -> dict[str, Any]:
    """Báo cáo của lần phát lại gần nhất còn trong nhật ký: thời gian tới khi có người nhận, P1 bị xếp thấp, lỗi gộp,
    người đã sửa gì và dòng thời gian từng ca. 404 khi chưa phát lần nào, 409 khi đang phát."""
    return report


@router.get("/api/drill/reports/latest.md", response_class=PlainTextResponse)
def latest_drill_report_markdown(report: ReportDep) -> PlainTextResponse:
    """Bản đọc và in được của cùng báo cáo."""
    return PlainTextResponse(to_markdown(report), media_type="text/markdown; charset=utf-8")


def _broken(exc: LedgerIntegrityError) -> HTTPException:
    return HTTPException(409, f"Không lấy được nhãn: {exc}")


@router.get("/api/learning/labels/export")
def export_operating_labels(center: CenterDep, actor: LabelReaderDep) -> Response:
    """Tệp nhãn vận hành (JSONL, chỉ dùng nội bộ): dòng đầu là tóm tắt, mỗi dòng sau là một việc của người, theo thứ tự
    nhật ký. Mọi dòng ở trạng thái ``NHAN_VAN_HANH_CHUA_RA`` nên bộ đánh giá không nhận làm nhãn vàng. Ghi một ``EXPORT``;
    chuỗi nhật ký đứt thì 409 và không có tệp."""
    _refuse_while_blind(center, actor, "tệp nhãn")
    try:
        text, filename = export_labels(center, actor)
    except LedgerIntegrityError as exc:
        raise _broken(exc) from None
    return Response(
        text,
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/learning/labels/stats")
def operating_label_stats(center: CenterDep, actor: LabelReaderDep) -> dict[str, Any]:
    """Người đã sửa gì của máy: số lần theo loại, trường, phiên bản quy tắc và nguồn, kèm số bản ghi làm bằng chứng.

    Chỉ gợi ý chỗ nên xem lại; không đổi quy tắc, trọng số hay mức nào. 409 khi chuỗi nhật ký đứt."""
    _refuse_while_blind(center, actor, "bản tổng hợp")
    try:
        return label_summary(center, actor)
    except LedgerIntegrityError as exc:
        raise _broken(exc) from None
