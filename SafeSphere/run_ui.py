"""Run the Streamlit UI. Usage: python run_ui.py [--port 8501]"""

import subprocess
import sys

if __name__ == "__main__":
    port = "8501"
    if len(sys.argv) > 2 and sys.argv[1] == "--port":
        port = sys.argv[2]
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "app/ui/streamlit_app.py", "--server.port", port],
        check=False,
    )