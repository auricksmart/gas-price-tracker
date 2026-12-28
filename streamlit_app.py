"""Public demo entry point. Run app.py instead for personal use."""

import os

from app import main

# Apply these defaults to the demo server before any page imports settings.
# This keeps a local preview isolated even on a machine with a configured .env.
os.environ.update(PUBLIC_DEMO="true", PYTHON_DOTENV_DISABLED="1", EIA_API_KEY="")
main()
