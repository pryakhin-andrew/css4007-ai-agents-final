from .base import READ, WRITE, Tool

ALL_PERMISSIONS = frozenset({READ, WRITE})
READ_ONLY = frozenset({READ})


class UnknownToolError(LookupError):
    pass


class ToolRegistry:
    def __init__(self, allowed_permissions: frozenset[str] = ALL_PERMISSIONS) -> None:
        self._tools: dict[str, Tool] = {}
        self._allowed = allowed_permissions

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise UnknownToolError(f"Unknown tool: {name}")
        return self._tools[name]

    def names(self) -> list[str]:
        return list(self._tools)

    def schemas(self, allowed: frozenset[str] | None = None) -> list[dict]:
        permitted = self._permitted(allowed)
        return [tool.schema() for tool in self._tools.values() if tool.permission in permitted]

    def dispatch(
        self, name: str, args: dict, allowed: frozenset[str] | None = None, approved: bool = False
    ) -> dict:
        tool = self.get(name)
        if tool.permission not in self._permitted(allowed):
            raise PermissionError(f"Tool {name} needs '{tool.permission}' permission")
        validated = tool.validate(args)
        if tool.permission == WRITE and not approved:
            return {"pending_approval": True, "args": validated}
        return tool.run(validated)

    def _permitted(self, allowed: frozenset[str] | None) -> frozenset[str]:
        return self._allowed if allowed is None else self._allowed & allowed
