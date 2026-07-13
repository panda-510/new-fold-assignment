from fastapi import Depends, Request

from app.dependencies.container import ApplicationContainer


def get_container(request: Request) -> ApplicationContainer:
    return request.app.state.container


def get_support_service(
    container: ApplicationContainer = Depends(get_container),
):
    return container.support_service
