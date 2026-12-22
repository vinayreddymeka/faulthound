from ollama import ChatResponse, Message


def text(content):
    return ChatResponse(message=Message(role="assistant", content=content), prompt_eval_count=1, eval_count=1)


def tool_call(name, **arguments):
    call = Message.ToolCall(function=Message.ToolCall.Function(name=name, arguments=arguments))
    return ChatResponse(message=Message(role="assistant", content="", tool_calls=[call]),
                        prompt_eval_count=1, eval_count=1)


class FakeClient:
    """Same chat() as ollama.Client, but replies from a list, so tests need no model."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return self.replies.pop(0)
