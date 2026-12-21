class ApiError(Exception):
    def __init__(self, status, message, error=None):
        self.status = status
        self.body = {"message": message}
        if error is not None:
            self.body.update(error=error, code=status)
        super().__init__(str(status))


def registration_error(errors):
    return ApiError(400, errors, "validation unsuccessful")


def field_error(path, message, code="1"):
    return {"path": path, "message": message, "code": code}


def denied():
    return ApiError(
        403, "No API token provided or is not valid", "Необходимо авторизоваться"
    )


def not_found():
    return ApiError(404, "Такого поста не существует", "critical")
