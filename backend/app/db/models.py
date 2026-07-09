from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    Text,
)

from app.db.session import Base


class ProviderPagePostModel(Base):
    __tablename__ = "provider_page_posts"
    id = Column(Integer, primary_key=True)
    provider = Column(String, nullable=False)
    city = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    post_date = Column(DateTime, nullable=True)
    post_url = Column(String, nullable=True)

    def __repr__(self):
        return f"<ProviderPagePost {self.provider} {self.city} {self.id}>"

    def __str__(self):
        return f"<ProviderPagePost {self.provider} {self.city} {self.id}>"
