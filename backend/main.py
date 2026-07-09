import uvicorn

from app.api import app
from app.settings import PORT


def main():
    uvicorn.run(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
