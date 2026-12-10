"""Chặn và ghi lại mọi kết nối mạng ra ngoài máy trong lúc chạy kiểm thử (bất biến 6 và 7).

Kiểm thử phải chạy được khi rút mạng, và chế độ OFFLINE không được mở kết nối nào ra ngoài máy, kể cả khi máy
đang có mạng. Bộ chặn có ba lớp, cùng ghi vào ``attempts`` rồi ném ``OutboundBlockedError`` trước khi gói tin rời máy:

1. Thay hàm Python: ``socket.getaddrinfo``, ``socket.create_connection``, ``socket.socket.connect``,
   ``socket.socket.connect_ex``.
2. Móc kiểm toán của Python (``sys.addaudithook``, PEP 578) cho các sự kiện ``socket.getaddrinfo``,
   ``socket.gethostbyname`` (cả ``gethostbyname_ex``), ``socket.gethostbyaddr``, ``socket.getnameinfo``,
   ``socket.connect`` (cả ``connect_ex``), ``socket.sendto``, ``socket.sendmsg``. Lớp này bắt cả lời gọi thẳng vào
   module C ``_socket``. Móc kiểm toán không gỡ được, nên chỉ cài một lần cho mỗi tiến trình.
3. Trên Windows, vòng lặp asyncio Proactor nối và gửi UDP bằng ``ConnectEx``/``WSASendTo``, không qua hai lớp trên:
   thay ``IocpProactor.connect`` và ``IocpProactor.sendto``.

Địa chỉ trên chính máy này (``127.0.0.1``, ``::1``, ``localhost``, cặp socket nội bộ của asyncio, socket AF_UNIX)
vẫn đi bình thường. Ngoài phạm vi: mã C của thư viện mở socket riêng không qua module ``socket`` của Python (dự án
không có phụ thuộc như vậy trên đường OFFLINE).

Thư viện hay nuốt lỗi mạng (``_safe`` trong ``geo/admin.py`` bắt mọi ``Exception``), nên chỉ ném lỗi thì không đủ:
kiểm thử phải xem danh sách ``attempts``.
"""

from __future__ import annotations

import ipaddress
import socket
import sys
from dataclasses import dataclass, field
from typing import Any

import pytest

_LOCAL_NAMES = frozenset({"localhost", "localhost.localdomain"})


class OutboundBlockedError(OSError):
    """Kết nối ra ngoài máy bị chặn trong kiểm thử."""


def is_local_host(host: object) -> bool:
    """Tên máy hoặc IP thuộc chính máy này. ``None``/rỗng là địa chỉ thụ động (bind), không đi đâu cả."""
    if host is None:
        return True
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if not isinstance(host, str):
        return False
    name = host.strip().strip("[]").lower()
    if name in ("", *_LOCAL_NAMES) or name.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(name.split("%", 1)[0])
    except ValueError:
        return False
    return ip.is_loopback or ip.is_unspecified


def _host_of(address: Any) -> object:
    if isinstance(address, tuple) and address:
        return address[0]
    if isinstance(address, str | bytes):  # AF_UNIX: đường dẫn tệp trên chính máy này
        return None
    return address


def _port_of(address: Any) -> object:
    return address[1] if isinstance(address, tuple) and len(address) > 1 else None


def _audit_target(event: str, args: tuple[Any, ...]) -> tuple[object, object] | None:
    """(máy đích, cổng) của một sự kiện kiểm toán socket có thể đưa gói tin ra khỏi máy; sự kiện khác thì ``None``."""
    match event:
        case "socket.getaddrinfo":  # (host, port, family, type, proto)
            return args[0], args[1]
        case "socket.gethostbyname" | "socket.gethostbyaddr":  # (tên máy,) hay (ip,)
            return args[0], None
        case "socket.getnameinfo":  # (sockaddr,)
            return _host_of(args[0]), _port_of(args[0])
        case (
            "socket.connect" | "socket.sendto" | "socket.sendmsg"
        ):  # (sock, address); sendmsg đã nối thì address None
            return _host_of(args[1]), _port_of(args[1])
    return None


@dataclass
class NetworkGuard:
    attempts: list[str] = field(default_factory=list)
    _audit_hooked: bool = field(default=False, repr=False)

    def _check(self, how: str, host: object, port: object = None) -> None:
        if is_local_host(host):
            return
        self.attempts.append(f"{how} {host!r}:{port!r}")
        raise OutboundBlockedError(f"kiểm thử chặn kết nối ra ngoài máy: {how} {host!r}:{port!r}")

    def take(self) -> list[str]:
        """Lấy và xóa danh sách lần thử đã ghi."""
        taken, self.attempts[:] = list(self.attempts), []
        return taken

    def check_before_test(self) -> None:
        """Lần thử ghi được trước khi kiểm thử này bắt đầu (lúc thu thập, hay luồng nền của thư viện chạy giữa hai
        kiểm thử) không bị xóa im lặng: báo lỗi ngay ở bước chuẩn bị."""
        stray = self.take()
        if stray:
            pytest.fail(
                "có lần thử kết nối ra ngoài máy ngoài khoảng chạy của một kiểm thử (lúc thu thập hay giữa hai kiểm "
                f"thử, thường do luồng nền của thư viện; bất biến 7): {stray}"
            )

    def check_after_test(self) -> None:
        attempts = self.take()
        if attempts:
            pytest.fail(f"kiểm thử đã thử kết nối ra ngoài máy (bất biến 7): {attempts}")

    def session_report(self, when: str = "sau kiểm thử cuối") -> str | None:
        """Câu báo cho các lần thử còn lại khi phiên kiểm thử hay tiến trình kết thúc; không có thì ``None``."""
        left = self.take()
        if not left:
            return None
        return f"bộ chặn mạng: {len(left)} lần thử kết nối ra ngoài máy {when} (đã chặn; bất biến 7): {left}"

    def audit(self, event: str, args: tuple[Any, ...]) -> None:
        """Móc kiểm toán (``sys.addaudithook``): bắt cả lời gọi không đi qua hàm Python đã thay."""
        if not event.startswith("socket."):
            return
        target = _audit_target(event, args)
        if target is not None:
            self._check(event.removeprefix("socket."), *target)

    def install(self, mp: pytest.MonkeyPatch) -> None:
        real_getaddrinfo = socket.getaddrinfo
        real_create_connection = socket.create_connection
        real_connect = socket.socket.connect
        real_connect_ex = socket.socket.connect_ex
        guard = self

        def getaddrinfo(host: Any, port: Any, *args: Any, **kwargs: Any) -> Any:
            guard._check("getaddrinfo", host, port)
            return real_getaddrinfo(host, port, *args, **kwargs)

        def create_connection(address: Any, *args: Any, **kwargs: Any) -> Any:
            guard._check("create_connection", *address[:2])
            return real_create_connection(address, *args, **kwargs)

        def connect(sock: socket.socket, address: Any) -> Any:
            guard._check("connect", _host_of(address), address[1] if isinstance(address, tuple) else None)
            return real_connect(sock, address)

        def connect_ex(sock: socket.socket, address: Any) -> Any:
            guard._check("connect_ex", _host_of(address), address[1] if isinstance(address, tuple) else None)
            return real_connect_ex(sock, address)

        mp.setattr(socket, "getaddrinfo", getaddrinfo)
        mp.setattr(socket, "create_connection", create_connection)
        mp.setattr(socket.socket, "connect", connect)
        mp.setattr(socket.socket, "connect_ex", connect_ex)

        if sys.platform == "win32":
            from asyncio import windows_events

            proactor = windows_events.IocpProactor
            real_iocp_connect = proactor.connect
            real_iocp_sendto = proactor.sendto

            def iocp_connect(self_: Any, conn: socket.socket, address: Any) -> Any:
                guard._check("asyncio connect", _host_of(address), _port_of(address))
                return real_iocp_connect(self_, conn, address)

            def iocp_sendto(
                self_: Any, conn: socket.socket, buf: Any, flags: int = 0, addr: Any = None
            ) -> Any:
                guard._check("asyncio sendto", _host_of(addr), _port_of(addr))
                return real_iocp_sendto(self_, conn, buf, flags, addr)

            mp.setattr(proactor, "connect", iocp_connect)
            mp.setattr(proactor, "sendto", iocp_sendto)

        if not self._audit_hooked:  # móc kiểm toán không gỡ được: một lần cho mỗi tiến trình
            sys.addaudithook(self.audit)
            self._audit_hooked = True
