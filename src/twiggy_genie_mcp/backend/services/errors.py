class ServiceError(Exception):
    """A business rule was broken. REST and MCP both translate this into a response."""

    def __init__(self,code:str,message:str,hint:str="",status:int=400):
        super().__init__(message)
        self.code=code
        self.message=message
        self.hint=hint
        self.status=status


def not_found(what:str)->ServiceError:
    return ServiceError("NOT_FOUND",f"{what} not found",status=404)
