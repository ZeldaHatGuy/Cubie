"""Allow running the CLI with: python -m src.cli"""

from .main import main
import sys
sys.exit(main())
