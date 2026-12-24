from fastapi import Request


def get_db(request: Request):
    """The database opened at startup. Tests replace this with a fake."""
    return request.app.state.db