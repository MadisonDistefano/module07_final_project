# ollama_model.py
# Author: Madison DiStefano

import json

from ollama import ResponseError, chat

MAX_MESSAGES = 10

MODEL_OPTIONS = {
    "temperature": 0.2,
    "num_predict": 180,
}


class OllamaModel:
    """A local AI model optimized for business assistance."""

    def __init__(self, model_name):
        self.model_name = model_name

    def reply(self, instructions, history):
        """Generate a concise conversational response."""

        messages = [{"role": "system", "content": instructions}]

        messages.extend(self.tool_messages(history[-MAX_MESSAGES:]))

        try:
            response = chat(
                model=self.model_name,
                messages=messages,
                options=MODEL_OPTIONS,
                keep_alive="30m",
            )

        except (ConnectionError, ResponseError) as error:
            print(f"Ollama error: {error}")
            return None

        return response.message.content

    def decide(self, instructions, history, tools):
        """Determine whether to respond or use a business tool."""

        messages = [{"role": "system", "content": instructions}]

        messages.extend(self.tool_messages(history[-MAX_MESSAGES:]))

        try:
            response = chat(
                model=self.model_name,
                messages=messages,
                tools=self.format_tools(tools),
                options=MODEL_OPTIONS,
                keep_alive="30m",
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
        """Convert business tools into Ollama format."""

        formatted = []

        for tool in tools:
            properties = {
                name: {
                    "type": "string",
                    "description": description,
                }
                for name, description in tool["arguments"].items()
            }

            required = list(properties)

            # IDs are optional when looking up records.
            if tool["name"] in (
                "look_up_clients",
                "look_up_appointments",
            ):
                required = []

            formatted.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": {
                            "type": "object",
                            "properties": properties,
                            "required": required,
                        },
                    },
                }
            )

        return formatted

    def tool_messages(self, history):
        """Convert chatbot history into Ollama messages."""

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
                        "tool_name": message["tool_name"],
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
