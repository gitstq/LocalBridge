"""Tests for LocalBridge DNS module."""

import struct
import unittest

from localbridge.dns import DNSHeader, DNSPacket, DNSServer
from localbridge.config import ConfigManager


class TestDNSHeader(unittest.TestCase):
    """Tests for DNSHeader class."""

    def test_create_empty(self):
        header = DNSHeader()
        self.assertEqual(header.qdcount, 1)
        self.assertEqual(header.ancount, 0)
        self.assertFalse(header.is_response)

    def test_parse_query(self):
        # Build a simple DNS query packet
        txn_id = 0x1234
        flags = 0x0100  # Standard query
        qdcount = 1
        data = struct.pack("!HHHHHH", txn_id, flags, qdcount, 0, 0, 0)
        # Add question: myapp.localhost, type A, class IN
        data += b"\x05myapp\x09localhost\x00"
        data += struct.pack("!HH", 1, 1)  # Type A, Class IN

        header = DNSHeader(data)
        self.assertEqual(header.transaction_id, txn_id)
        self.assertFalse(header.is_response)
        self.assertEqual(header.qdcount, 1)

    def test_to_bytes_response(self):
        header = DNSHeader()
        header.transaction_id = 0x5678
        header.ancount = 1
        data = header.to_bytes()
        self.assertEqual(len(data), 12)
        txn_id = struct.unpack("!H", data[0:2])[0]
        self.assertEqual(txn_id, 0x5678)


class TestDNSPacket(unittest.TestCase):
    """Tests for DNSPacket class."""

    def test_parse_simple_query(self):
        # Build query for myapp.localhost
        data = struct.pack("!HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
        data += b"\x05myapp\x09localhost\x00"
        data += struct.pack("!HH", 1, 1)

        packet = DNSPacket(data)
        self.assertEqual(len(packet.questions), 1)
        name, qtype, qclass = packet.questions[0]
        self.assertEqual(name, "myapp.localhost")
        self.assertEqual(qtype, 1)  # A record
        self.assertEqual(qclass, 1)  # IN

    def test_encode_name(self):
        encoded = DNSPacket._encode_name("myapp.localhost")
        self.assertEqual(encoded, b"\x05myapp\x09localhost\x00")

    def test_build_response(self):
        data = struct.pack("!HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
        data += b"\x05myapp\x09localhost\x00"
        data += struct.pack("!HH", 1, 1)

        packet = DNSPacket(data)
        # Build response with A record pointing to 127.0.0.1
        answers = [("myapp.localhost", 1, b"\x7f\x00\x00\x01", 60)]
        response = packet.build_response(answers)

        # Verify response
        self.assertGreater(len(response), len(data))
        # Transaction ID should match
        self.assertEqual(response[0:2], data[0:2])


class TestDNSServer(unittest.TestCase):
    """Tests for DNSServer class."""

    def test_init(self):
        config = ConfigManager()
        server = DNSServer(config)
        self.assertFalse(server._running)
        self.assertEqual(server._query_count, 0)

    def test_get_stats(self):
        config = ConfigManager()
        server = DNSServer(config)
        stats = server.get_stats()
        self.assertFalse(stats["running"])
        self.assertEqual(stats["query_count"], 0)


if __name__ == "__main__":
    unittest.main()
