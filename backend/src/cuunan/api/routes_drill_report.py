"""F35 (bản rút gọn của T072): báo cáo của buổi diễn tập gần nhất. Chỉ đọc, không cần gõ lệnh.

Cần quyền ``replay.control`` ở mọi chế độ: báo cáo có mức trong nhãn của kịch bản, tức là đáp án của buổi, nên người đang
được diễn tập không xem được. Cùng lý do đó, đang phát thì chưa mở được.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse

from cuunan.api.deps import CenterDep, RunnerDep, refuse_replay, require
from cuunan.domain.state_machine import Actor
from cuunan.drills.live import last_session, live_report
from cuunan.drills.report import to_markdown
from cuunan.replay.frozen import is_held_out
from cuunan.replay.scenario import load_scenario

router = APIRouter(tags=["dien-tap"])
ViewerDep = Annotated[Actor, Depends(require("replay.control", action_vi="xem báo cáo sau diễn tập"))]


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
    with center.store.lock:
        incidents = list(center.store.incidents.values())
    if waiting := sum(1 for inc in incidents if center.blind.hides(inc, actor.actor_id)):
        raise HTTPException(
            409,
            f"Còn {waiting} ca bạn chưa chốt mức độc lập; báo cáo sẽ cho thấy đề xuất của máy. "
            "Hãy chốt các ca đó hoặc tắt chế độ đánh giá độc lập rồi mở lại",
        )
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
