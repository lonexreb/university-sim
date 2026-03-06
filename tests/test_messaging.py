"""Tests for the inter-agent messaging system."""

from src.core.messaging import AgentMessage, MessageRouter, MessageType


class TestMessageRouter:
    def setup_method(self):
        self.router = MessageRouter()
        self.router.register_agent("prof_1", "professor", "CS")
        self.router.register_agent("prof_2", "professor", "Math")
        self.router.register_agent("stu_1", "student", "CS")
        self.router.register_agent("staff_1", "staff")

    def test_direct_message(self):
        msg = AgentMessage(
            sender_id="prof_1",
            recipient_id="stu_1",
            message_type=MessageType.DIRECT,
            content="Please review the paper.",
        )
        recipients = self.router.send(msg)
        assert recipients == ["stu_1"]
        inbox = self.router.get_inbox("stu_1")
        assert len(inbox) == 1
        assert inbox[0].content == "Please review the paper."

    def test_broadcast_to_all(self):
        msg = AgentMessage(
            sender_id="staff_1",
            message_type=MessageType.BROADCAST,
            content="Campus closed tomorrow.",
        )
        recipients = self.router.send(msg)
        assert "staff_1" not in recipients  # Sender excluded
        assert len(recipients) == 3

    def test_broadcast_filtered_by_role(self):
        msg = AgentMessage(
            sender_id="staff_1",
            message_type=MessageType.BROADCAST,
            content="Faculty meeting at 3pm.",
            target_role="professor",
        )
        recipients = self.router.send(msg)
        assert set(recipients) == {"prof_1", "prof_2"}

    def test_broadcast_filtered_by_department(self):
        msg = AgentMessage(
            sender_id="prof_1",
            message_type=MessageType.BROADCAST,
            content="CS department update.",
            target_department="CS",
        )
        recipients = self.router.send(msg)
        assert recipients == ["stu_1"]  # Only other CS agent

    def test_unread_filtering(self):
        msg = AgentMessage(
            sender_id="prof_1",
            recipient_id="stu_1",
            content="Hello",
        )
        self.router.send(msg)
        unread = self.router.get_inbox("stu_1", unread_only=True)
        assert len(unread) == 1

        self.router.mark_read("stu_1")
        unread = self.router.get_inbox("stu_1", unread_only=True)
        assert len(unread) == 0

    def test_request_response_threading(self):
        req = AgentMessage(
            sender_id="stu_1",
            recipient_id="prof_1",
            message_type=MessageType.REQUEST,
            content="Can you review my thesis?",
        )
        self.router.send(req)

        resp = AgentMessage(
            sender_id="prof_1",
            recipient_id="stu_1",
            message_type=MessageType.RESPONSE,
            content="Sure, send it over.",
            reply_to=req.id,
        )
        self.router.send(resp)

        inbox = self.router.get_inbox("stu_1")
        assert len(inbox) == 1
        assert inbox[0].reply_to == req.id

    def test_stats(self):
        for _ in range(5):
            self.router.send(AgentMessage(
                sender_id="prof_1",
                recipient_id="stu_1",
                content="msg",
            ))
        stats = self.router.get_stats()
        assert stats["total_messages"] == 5
        assert stats["unique_senders"] == 1
        assert stats["busiest_sender"] == "prof_1"

    def test_communication_graph_edges(self):
        self.router.send(AgentMessage(
            sender_id="prof_1", recipient_id="stu_1", content="a",
        ))
        self.router.send(AgentMessage(
            sender_id="stu_1", recipient_id="prof_1", content="b",
        ))
        edges = self.router.get_communication_graph_edges()
        assert ("prof_1", "stu_1") in edges
        assert ("stu_1", "prof_1") in edges

    def test_unregister_agent(self):
        self.router.unregister_agent("stu_1")
        msg = AgentMessage(
            sender_id="prof_1",
            recipient_id="stu_1",
            content="Hello?",
        )
        recipients = self.router.send(msg)
        assert recipients == []
