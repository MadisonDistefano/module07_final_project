# ollama_model.py
# Author: Madison DiStefano

import json

from ollama import ResponseError, chat

MAX_MESSAGES = 20


class OllamaModel:
    """A real AI model that runs locally through Ollama."""

    def __init__(self, model_name):
        """Remember which model to ask."""
        self.model_name = model_name

    def reply(self, instructions, history):
        """Send instructions and recent conversation to Ollama."""
        messages = [{"role": "system", "content": instructions}]
        messages.extend(history[-MAX_MESSAGES:])

        try:
            response = chat(model=self.model_name, messages=messages)
        except (ConnectionError, ResponseError) as error:
            print(f"Ollama error: {error}")
            return None

        return response.message.content

    def decide(self, instructions, history, tools):
        """Ask Ollama whether to reply or use a tool."""
        messages = [{"role": "system", "content": instructions}]
        messages.extend(self.tool_messages(history[-MAX_MESSAGES:]))

        ollama_tools = self.format_tools(tools)

        try:
            response = chat(
                model=self.model_name,
                messages=messages,
                tools=ollama_tools,
            )
        except (ConnectionError, ResponseError) as error:
            print(f"Ollama error: {error}")
            return None

        tool_calls = response.message.tool_calls

        if tool_calls:
            tool_call = tool_calls[0]
            return {
                "tool": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            }

        return {"text": response.message.content}

    def format_tools(self, tools):
        """Convert the project tool descriptions to Ollama format."""
        formatted = []

        for tool in tools:
            properties = {
                name: {"type": "string", "description": description}
                for name, description in tool["arguments"].items()
            }

            formatted.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": {
                            "type": "object",
                            "properties": properties,
                            "required": list(properties),
                        },
                    },
                }
            )

        return formatted

    def tool_messages(self, history):
        """Convert chatbot history into Ollama-compatible messages."""
        messages = []

        for message in history:
            if message["role"] == "tool":
                messages.append(
                    {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "function": {
                                    "name": message["tool_name"],
                                    "arguments": message["arguments"],
                                }
                            }
                        ],
                    }
                )

                content = message["content"]
                if not isinstance(content, str):
                    content = json.dumps(content, default=str)

                messages.append(
                    {
                        "role": "tool",
                        "content": content,
                    }
                )
            else:
                messages.append(
                    {
                        "role": message["role"],
                        "content": message["content"],
                    }
                )

        return messages
