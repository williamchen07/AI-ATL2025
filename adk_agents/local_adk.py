# local_adk.py — local simulation of ADK (fixed callable tools)

class FunctionTool:
    def __init__(self, func):
        self.func = func

    def __call__(self, *args, **kwargs):
        # Let the tool behave like the wrapped function
        return self.func(*args, **kwargs)

    def run(self, *args, **kwargs):
        # Optional alias for compatibility
        return self.func(*args, **kwargs)


class CodeExecutionAgent:
    def __init__(self, name, description="", tools=None):
        self.name = name
        self.description = description
        self.tools = tools or []

    def run(self, command_name, *args, **kwargs):
        # Find a matching tool by its function name
        for tool in self.tools:
            if tool.func.__name__ == command_name:
                print(f"Running {command_name} with {tool.func.__name__}")
                # ✅ Now the tool can be called directly
                return tool(*args, **kwargs)
        raise ValueError(f"Command '{command_name}' not found in agent {self.name}")
