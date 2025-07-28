import json
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler.appsync import Router

import genai_core.chunks
from genai_core.auth import UserPermissions

logger = Logger()
tracer = Tracer()

router = Router()
permissions = UserPermissions(router)


@router.resolver(field_name="listChunkingStrategies")
@tracer.capture_method
@permissions.approved_roles([
    permissions.ADMIN_ROLE,
    permissions.WORKSPACES_MANAGER_ROLE,
])
def list_chunking_strategies():
    result = genai_core.chunks.list_chunking_strategies()
    return json.dumps(result)
