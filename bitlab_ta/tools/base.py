from abc import ABC, abstractmethod

READ = "read"
WRITE = "write"


class Tool(ABC):
    name: str = ""
    description: str = ""
    permission: str = READ

    @abstractmethod
    def schema(self) -> dict:
        ...

    @abstractmethod
    def validate(self, args: dict) -> dict:
        ...

    @abstractmethod
    def run(self, args: dict) -> dict:
        ...
