import asyncio
import unittest
from types import SimpleNamespace

from lumolift.client import LumoLiftClient
from lumolift.protocol import encode_json_command, encode_packet

STARTUP = encode_packet(0x8000, b'{"type":"STARTUP"}\x00')
ACTIVE = encode_packet(2, bytes((6, 0x06)))
IDLE = encode_packet(2, bytes((6, 0x02)))
REPLY = encode_json_command("STARTUP_RSP")


class FakeClient:
    is_connected = True

    async def disconnect(self):
        self.is_connected = False


class FakeTransport:
    def __init__(self):
        self.sent = []

    async def send_oneway(self, packet):
        self.sent.append(packet)

    async def close(self):
        pass


def connected_client():
    client = LumoLiftClient()
    client._client = FakeClient()
    client._transport = FakeTransport()
    client._original_communication = 0
    return client


class StartupReplyTests(unittest.IsolatedAsyncioTestCase):
    async def test_startup_is_answered_in_an_active_session(self):
        client = connected_client()
        client._handle_packet(STARTUP)
        await client._startup_reply_task
        self.assertEqual(client._transport.sent, [ACTIVE, REPLY, IDLE])

    async def test_repeated_startup_sends_one_reply_at_a_time(self):
        client = connected_client()
        client._handle_packet(STARTUP)
        client._handle_packet(STARTUP)
        await client._startup_reply_task
        self.assertEqual(client._transport.sent.count(REPLY), 1)

    async def test_no_reply_before_the_original_flags_are_known(self):
        client = connected_client()
        client._original_communication = None
        client._handle_packet(STARTUP)
        self.assertIsNone(client._startup_reply_task)

    async def test_disconnect_restores_flags_after_a_pending_reply(self):
        client = connected_client()
        transport = client._transport
        client._handle_packet(STARTUP)
        await asyncio.sleep(0)
        await client.disconnect()
        self.assertEqual(transport.sent[-1], encode_packet(2, bytes((6, 0))))
        self.assertIn(REPLY, transport.sent)

    async def test_overlapping_operations_stay_active_until_the_last_ends(self):
        client = connected_client()
        release = asyncio.Event()

        async def long_operation():
            async with client._active_session():
                await release.wait()

        task = asyncio.create_task(long_operation())
        await asyncio.sleep(0)
        client._handle_packet(STARTUP)
        await client._startup_reply_task
        self.assertNotIn(IDLE, client._transport.sent)
        release.set()
        await task
        self.assertEqual(client._transport.sent, [ACTIVE, REPLY, IDLE])


class BundledResponseTests(unittest.IsolatedAsyncioTestCase):
    async def test_query_reply_bundled_with_events_is_read(self):
        reply = encode_packet(0x8000, b'{"type":"CHTOG","val":"1"}\x00')
        client = connected_client()
        events = []
        client.add_event_handler(events.append)

        async def execute(packet, timeout=10.0, response_filter=None):
            response = STARTUP * 4 + reply
            self.assertTrue(response_filter(response))
            self.assertFalse(response_filter(STARTUP * 4))
            return SimpleNamespace(response_packet=response)

        client._transport.execute = execute
        self.assertTrue(await client.get_coaching_enabled())
        await client._startup_reply_task
        self.assertEqual([event.kind for event in events].count("STARTUP"), 4)
        self.assertEqual(client._transport.sent.count(REPLY), 1)


if __name__ == "__main__":
    unittest.main()
