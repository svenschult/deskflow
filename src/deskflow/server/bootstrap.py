from getpass import getpass

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from .db import database
from .forms import Reset, Username
from .security import bootstrap


def main() -> None:
    try:
        name = TypeAdapter(Username).validate_python(input("Benutzername: "))
        password = Reset(
            password=getpass("Passwort (mindestens 15 Zeichen): ")
        ).password.get_secret_value()
        if password != getpass("Wiederholen: "):
            raise SystemExit("Passwörter stimmen nicht überein.")
        with database().begin() as conn:
            bootstrap(conn, name, password)
        print("Administratorkonto eingerichtet.")
    except ValidationError:
        raise SystemExit("Benutzername oder Passwort ungültig.") from None
    except SQLAlchemyError:
        raise SystemExit("Datenbank und Migrationen prüfen.") from None
    except ValueError as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
