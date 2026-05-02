"""Entry point: starts the Streamlit app with a single word command."""
import os
import sys


def main():
    """Run the Streamlit app programmatically."""
    # Ensure we're in the project root
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    # Set up argv as if "streamlit run app.py" was called
    sys.argv = ["streamlit", "run", "app.py"]

    # Import and invoke streamlit CLI
    from streamlit.web import cli
    cli.main(standalone_mode=False)


if __name__ == "__main__":
    main()