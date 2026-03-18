from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Ensure all ORM models are registered before mapper configuration runs.
import app.users.models  # noqa: F401,E402
import app.payments.models  # noqa: F401,E402
import app.ai.models  # noqa: F401,E402
