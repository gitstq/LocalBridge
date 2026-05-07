"""
DNS proxy server module for LocalBridge.
Intercepts DNS queries for .localhost domains and routes them to local services.
"""

import socket
import struct
import threading
import time
from typing import Dict, Optional, Tuple

from .config import ConfigManager, RouteConfig


# DNS record types
DNS_TYPE_A = 1
DNS_TYPE_AAAA = 28
DNS_CLASS_IN = 1


class DNSHeader:
    """DNS packet header parser/builder."""

    def __init__(self, data: bytes = b""):
        if data:
            self.transaction_id = struct.unpack("!H", data[0:2])[0]
            flags = struct.unpack("!H", data[2:4])[0]
            self.is_response = bool(flags & 0x8000)
            self.opcode = (flags >> 11) & 0xF
            self.rcode = flags & 0xF
            self.qdcount = struct.unpack("!H", data[4:6])[0]
            self.ancount = struct.unpack("!H", data[6:8])[0]
            self.nscount = struct.unpack("!H", data[8:10])[0]
            self.arcount = struct.unpack("!H", data[10:12])[0]
        else:
            self.transaction_id = 0
            self.is_response = False
            self.opcode = 0
            self.rcode = 0
            self.qdcount = 1
            self.ancount = 0
            self.nscount = 0
            self.arcount = 0

    def to_bytes(self) -> bytes:
        flags = 0x8000  # Response flag
        flags |= self.rcode
        return struct.pack(
            "!HHHHHH",
            self.transaction_id,
            flags,
            self.qdcount,
            self.ancount,
            self.nscount,
            self.arcount,
        )


class DNSPacket:
    """DNS packet parser/builder."""

    def __init__(self, data: bytes):
        self.data = data
        self.header = DNSHeader(data)
        self.questions = []
        self.answers = []
        self._offset = 12
        self._parse_questions()

    def _parse_questions(self) -> None:
        for _ in range(self.header.qdcount):
            name, offset = self._parse_name(self.data, self._offset)
            qtype = struct.unpack("!H", self.data[offset:offset + 2])[0]
            qclass = struct.unpack("!H", self.data[offset + 2:offset + 4])[0]
            self.questions.append((name, qtype, qclass))
            self._offset = offset + 4

    @staticmethod
    def _parse_name(data: bytes, offset: int) -> Tuple[str, int]:
        """Parse a DNS domain name from packet data."""
        labels = []
        original_offset = offset
        jumped = False
        max_jumps = 10
        jumps = 0

        while True:
            if offset >= len(data):
                break
            length = data[offset]
            if length == 0:
                offset += 1
                break
            elif (length & 0xC0) == 0xC0:
                if not jumped:
                    original_offset = offset + 2
                pointer = struct.unpack("!H", data[offset:offset + 2])[0] & 0x3FFF
                offset = pointer
                jumped = True
                jumps += 1
                if jumps > max_jumps:
                    break
            else:
                offset += 1
                label = data[offset:offset + length].decode("ascii", errors="replace")
                labels.append(label)
                offset += length

        if jumped:
            offset = original_offset
        return ".".join(labels), offset

    @staticmethod
    def _encode_name(name: str) -> bytes:
        """Encode a domain name into DNS format."""
        result = b""
        for label in name.split("."):
            encoded = label.encode("ascii")
            result += bytes([len(encoded)]) + encoded
        result += b"\x00"
        return result

    def build_response(self, answers: list) -> bytes:
        """Build a DNS response packet with the given answers."""
        response = self.header.to_bytes()

        # Copy questions
        for name, qtype, qclass in self.questions:
            response += self._encode_name(name)
            response += struct.pack("!HH", qtype, qclass)

        # Update answer count
        header = DNSHeader(response[:12])
        header.ancount = len(answers)
        response = header.to_bytes() + response[12:]

        # Add answers
        for name, rtype, rdata, ttl in answers:
            response += self._encode_name(name)
            response += struct.pack("!HHI", rtype, DNS_CLASS_IN, ttl)
            response += struct.pack("!H", len(rdata))
            response += rdata

        return response


class DNSServer:
    """Local DNS proxy server for .localhost domain resolution."""

    def __init__(self, config: ConfigManager, upstream_dns: str = "8.8.8.8"):
        self.config = config
        self.upstream_dns = upstream_dns
        self.upstream_port = 53
        self._server_socket: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._query_count = 0
        self._cache: Dict[str, Tuple[bytes, float]] = {}
        self._cache_ttl = 60

    def start(self) -> None:
        """Start the DNS proxy server."""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        port = self.config.config.get("port", 53)
        print(f"[DNS] DNS proxy server started on port {port}")
        print(f"[DNS] Upstream DNS: {self.upstream_dns}")

    def stop(self) -> None:
        """Stop the DNS proxy server."""
        self._running = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except OSError:
                pass
        if self._thread:
            self._thread.join(timeout=3)
        print("[DNS] DNS proxy server stopped")

    def _run(self) -> None:
        """Main server loop."""
        try:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            port = self.config.config.get("port", 53)
            self._server_socket.bind(("127.0.0.1", port))
            self._server_socket.settimeout(1.0)
        except OSError as e:
            print(f"[DNS] Failed to bind DNS port {port}: {e}")
            print(f"[DNS] Try running with sudo or use a different port")
            self._running = False
            return

        while self._running:
            try:
                data, addr = self._server_socket.recvfrom(512)
                threading.Thread(
                    target=self._handle_query,
                    args=(data, addr),
                    daemon=True,
                ).start()
            except socket.timeout:
                continue
            except OSError:
                if self._running:
                    continue
                break

    def _handle_query(self, data: bytes, addr: Tuple[str, int]) -> None:
        """Handle a single DNS query."""
        try:
            packet = DNSPacket(data)
            self._query_count += 1

            for name, qtype, qclass in packet.questions:
                tld = self.config.config.get("tld", "localhost")

                if name.endswith(f".{tld}") or name == tld:
                    self._resolve_local(packet, name, qtype, addr)
                    return

                # Forward to upstream DNS
                self._forward_query(data, addr)
                return
        except Exception as e:
            print(f"[DNS] Error handling query: {e}")

    def _resolve_local(self, packet: DNSPacket, name: str, qtype: int,
                       addr: Tuple[str, int]) -> None:
        """Resolve a .localhost domain locally."""
        answers = []
        tld = self.config.config.get("tld", "localhost")

        if name == tld:
            ip = "127.0.0.1"
            if qtype == DNS_TYPE_A:
                rdata = socket.inet_aton(ip)
                answers.append((name, DNS_TYPE_A, rdata, 300))
        else:
            route = self.config.find_route_by_domain(name)
            if route:
                ip = route.host
                if qtype == DNS_TYPE_A:
                    rdata = socket.inet_aton(ip)
                    answers.append((name, DNS_TYPE_A, rdata, 60))

        if answers:
            response = packet.build_response(answers)
            self._server_socket.sendto(response, addr)  # type: ignore
            print(f"[DNS] {name} -> {answers[0][2] and socket.inet_ntoa(answers[0][2])}")
        else:
            # No route found, return NXDOMAIN
            header = DNSHeader()
            header.transaction_id = packet.header.transaction_id
            header.is_response = True
            header.rcode = 3  # NXDOMAIN
            header.qdcount = len(packet.questions)
            response = header.to_bytes()
            for q_name, q_type, q_class in packet.questions:
                response += DNSPacket._encode_name(q_name)
                response += struct.pack("!HH", q_type, q_class)
            self._server_socket.sendto(response, addr)  # type: ignore

    def _forward_query(self, data: bytes, addr: Tuple[str, int]) -> None:
        """Forward a DNS query to the upstream DNS server."""
        try:
            upstream_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            upstream_sock.settimeout(3.0)
            upstream_sock.sendto(data, (self.upstream_dns, self.upstream_port))
            response, _ = upstream_sock.recvfrom(4096)
            upstream_sock.close()
            if self._server_socket:
                self._server_socket.sendto(response, addr)
        except (socket.timeout, OSError) as e:
            print(f"[DNS] Upstream query failed: {e}")

    def get_stats(self) -> Dict:
        """Get DNS server statistics."""
        return {
            "running": self._running,
            "query_count": self._query_count,
            "upstream_dns": self.upstream_dns,
            "cache_entries": len(self._cache),
        }
