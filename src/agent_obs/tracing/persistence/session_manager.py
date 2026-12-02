from contextlib import contextmanager
from collections.abc import Iterator
from sqlalchemy.orm import Session


class SessionManager:

    def __init__(self, session: Session):
        self.session = session

    @contextmanager
    def transaction(self) -> Iterator[None]:
        try:
            yield
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise