"""Current team pipeline entry point for offline Role 1 replay."""
from .role1 import main

if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        sys.argv.append("profile")
    main()

