"""Chặn và ghi lại mọi kết nối mạng ra ngoài máy trong lúc chạy kiểm thử (bất biến 6 và 7).

Kiểm thử phải chạy được khi rút mạng, và chế độ OFFLINE không được mở kết nối nào ra ngoài máy, kể cả khi máy
đang có mạng. Bộ chặn thay ``socket.getaddrinfo``, ``socket.create_connection``, ``socket.socket.connect`` và
``socket.socket.connect_ex``: địa chỉ ngoài máy (không phải loopback) bị ghi lại rồi ném ``OutboundBlockedError``
trước khi có gói tin nào rời máy. Kết nối loopback (``127.0.0.1``, ``::1``, ``localhost``, cặp socket nội bộ của
asyncio) vẫn đi bình thường.

Thư viện hay nuốt lỗi mạng (``_safe`` trong ``geo/admin.py`` bắt mọi ``Exception``), nên chỉ ném lỗi thì không đủ:
kiểm thử phải xem danh sách ``attempts``.
"""

from __future__ import annotations

import ipaddress
import socket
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


@dataclass
class NetworkGuard:
    attempts: list[str] = field(default_factory=list)

    def _check(self, how: str, host: object, port: object = None) -> None:
        if is_local_host(host):
            return
        self.attempts.append(f"{how} {host!r}:{port!r}")
        raise OutboundBlockedError(f"kiểm thử chặn kết nối ra ngoài máy: {how} {host!r}:{port!r}")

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
