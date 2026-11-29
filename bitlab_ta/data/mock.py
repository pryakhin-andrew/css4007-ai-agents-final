MOCK_STUDENTS = {
    "arman": {
        "name": "Arman S.",
        "discord": "arman.dev",
        "group": "BE-2",
        "current_task": "task-07-auth",
        "completed": 6,
        "total": 12,
    },
    "dana": {
        "name": "Dana K.",
        "discord": "dana_k",
        "group": "BE-1",
        "current_task": "task-05-rest",
        "completed": 4,
        "total": 12,
    },
}

MOCK_TASKS = {
    "task-05-rest": {
        "title": "Build a REST controller",
        "requirements": [
            "Expose GET and POST endpoints for a Note resource",
            "Validate the request body",
            "Return proper HTTP status codes",
        ],
        "deadline": "2026-11-20",
    },
    "task-07-auth": {
        "title": "JWT authentication",
        "requirements": [
            "Issue a JWT on login",
            "Protect endpoints with a security filter",
            "Reject expired or invalid tokens",
        ],
        "deadline": "2026-11-27",
    },
}
