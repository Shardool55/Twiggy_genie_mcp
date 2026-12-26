from sqlalchemy import JSON,ForeignKey
from sqlalchemy.orm import Mapped,mapped_column

from ..db.base import Base

class Chat(Base):
    """One conversation per user."""
    __tablename__="chats"

    user_id: Mapped[str]=mapped_column(
        ForeignKey("users.id",ondelete="CASCADE"),
        primary_key=True
    )

    messages: Mapped[list]=mapped_column(JSON,nullable=False)

    #the preview waiting for a "yes": {"id","total","high_value","asked_again"}
    pending: Mapped[dict | None]=mapped_column(JSON(none_as_null=True),nullable=True)
