from agent_core.models.attachment import Attachment
from agent_core.repositories.base import Repository


class AttachmentRepository(Repository[Attachment]):
    model = Attachment
