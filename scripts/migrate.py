from app.db import engine
from models.base import Base
from models import entities  # noqa: F401


def main():
    Base.metadata.create_all(bind=engine)
    print("Schema migration/bootstrap completed.")


if __name__ == "__main__":
    main()
