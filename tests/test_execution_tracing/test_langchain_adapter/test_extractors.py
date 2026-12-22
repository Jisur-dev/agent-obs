from agent_obs.integrations.langchain_tracing_adapter.extractors import (
    extract_prompt_hash,
    extract_model_config,
    extract_tool_data,
    extract_prompt,
)

class MockMessage:
    def __init__(self, role, content):
        self.type = role
        self.content = content

class MockTool:
    def __init__(self, name):
        self.name = name

class MockModelRequest:
    def __init__(self, messages, tools, model_name="gpt-4o", temperature=0.7):
        self.messages = messages
        self.tools = tools
        self.model_name = model_name
        self.model_kwargs = {"temperature": temperature}

    def __getattr__(self, name):
        # Simulate LangChain's getattr fallback
        if name == "model": return self.model_name
        raise AttributeError

class MockToolRequest:
    def __init__(self, name, args):
        self.tool_call = {"name": name, "args": args}


def test_extract_prompt_hash_is_stable():
    req1 = MockModelRequest(
        messages=[MockMessage("human", "Hello")],
        tools=[MockTool("search"), MockTool("calculator")]
    )
    req2 = MockModelRequest(
        messages=[MockMessage("human", "Hello")],
        tools=[MockTool("calculator"), MockTool("search")] # reversed order
    )
    # Hash should be identical regardless of tool order
    assert extract_prompt_hash(req1) == extract_prompt_hash(req2)

def test_extract_prompt_hash_changes_on_content():
    req1 = MockModelRequest(messages=[MockMessage("human", "Hello")], tools=[])
    req2 = MockModelRequest(messages=[MockMessage("human", "Hi there")], tools=[])
    assert extract_prompt_hash(req1) != extract_prompt_hash(req2)

def test_extract_model_config():
    req = MockModelRequest(messages=[], tools=[], model_name="claude-3", temperature=0.2)
    config = extract_model_config(req)
    assert config["model"] == "claude-3"
    assert config["temperature"] == 0.2

def test_extract_tool_data():
    req = MockToolRequest("search", {"query": "weather"})
    data = extract_tool_data(req)
    assert data["tool_name"] == "search"
    assert data["tool_parameters"] == {"query": "weather"}
    
    
def test_extract_prompt():
    class FakeMessage:
        def __init__(self, message_type, content):
            self.type = message_type
            self.content = content

    class FakeRequest:
        messages = [
            FakeMessage("system", "You are a math assistant."),
            FakeMessage("human", "Calculate 25 * 40."),
        ]

    result = extract_prompt(FakeRequest())

    assert result == [
        {
            "role": "system",
            "content": "You are a math assistant.",
        },
        {
            "role": "human",
            "content": "Calculate 25 * 40.",
        },
    ]
