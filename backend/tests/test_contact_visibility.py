"""F15 T015 (khóa hành vi, AC-F15-03, FR-006 GĐ0): không màn nào ngoài bàn trực lộ số điện thoại hay nguyên văn tin.

Ở GĐ0 số chỉ nằm trong kho dữ liệu cá nhân; các điểm đọc trả khóa liên lạc hoặc cờ ``has_contact``. Kiểm với mọi vai, kể
cả đội không được giao.
"""

import pytest

from cuunan.domain.enums import Role
from tests.test_api import client  # noqa: F401  (fixture)
from tests.test_center_flow import MSG_A

PHONE_DIGITS = "900000123"  # số trong MSG_A, dạng bỏ số 0 đầu để bắt cả +84
RAW_ADDRESS = "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"  # địa chỉ thô nguyên văn trong tin
DESK_ROLES = {Role.TRUC_XA.value, Role.CHI_HUY.value}  # "bàn trực" của FR-006


@pytest.mark.parametrize("role", [r.value for r in Role])
def test_other_team_never_sees_contact(client, role):  # noqa: F811
    posted = client.post("/api/messages", json={"text": MSG_A, "channel": "zalo"}).json()
    cmd = {"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
    plan = client.post(
        "/api/dispatch/propose", headers={"X-Actor-Id": "truc-xa-b", "X-Actor-Role": "truc_xa"}
    ).json()
    client.post(
        f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [posted["incident_id"]]}, headers=cmd
    )

    h = {"X-Actor-Id": f"nguoi-xem-{role}", "X-Actor-Role": role}
    reads = {
        "danh sách sự vụ": client.get("/api/incidents", headers=h),
        "chi tiết sự vụ": client.get(f"/api/incidents/{posted['incident_id']}", headers=h),
        "danh sách đội và nhiệm vụ": client.get("/api/teams", headers=h),
        "phương án điều động": client.get("/api/dispatch/plans", headers=h),
    }
    for name, r in reads.items():
        assert r.status_code == 200, name
        assert PHONE_DIGITS not in r.text, f"{name} lộ số điện thoại cho vai {role}"
        if name == "chi tiết sự vụ" and role in DESK_ROLES:
            continue  # bàn trực đọc nguyên văn tin đã che số (F12 T026); địa chỉ thô là thông tin nghiệp vụ của họ
        assert RAW_ADDRESS not in r.text, f"{name} lộ địa chỉ thô cho vai {role}"
