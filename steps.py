import sys
import requests
import os
import subprocess
import shutil

# --- Decorator and Registry ---
# This list will hold all our registered installation step functions.
INSTALL_STEPS = []

def installStep(name):
    """
    Decorator to register a function as an installation step.
    'name' is the user-friendly name that will be displayed in the installer UI.
    """
    def decorator(func):
        INSTALL_STEPS.append({"name": name, "func": func})
        return func
    return decorator

# --- Installation Step Definitions ---
# The installer will execute these functions in the order they are defined.

@installStep(name="Creating Directories")
def create_directories(installer_instance):
    """
    This step creates the main installation directory.
    The 'installer_instance' argument is passed by the main installer script
    so we can access its config, log messages, and update progress.
    """
    install_path = installer_instance.config['install_path']
    installer_instance.log(f"Creating installation directory at {install_path}...")
    os.makedirs(install_path, exist_ok=True)
    installer_instance.log("Directory created successfully.\n")

@installStep(name="Downloading Node.js")
def download_nodejs(installer_instance):
    """
    This step downloads a file (e.g., Node.js installer) and shows progress.
    """
    # Example URL for Node.js 64-bit installer
    url = "https://nodejs.org/dist/v22.18.0/node-v22.18.0-x64.msi"
    install_path = installer_instance.config['install_path']
    file_name = os.path.join(install_path, "node_installer.msi")

    installer_instance.log(f"Starting download of Node.js from {url}...")

    try:
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            total_size = int(r.headers.get('content-length', 0))
            installer_instance.set_download_progress(0, total_size) # Reset download bar

            downloaded_size = 0
            with open(file_name, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
                    downloaded_size += len(chunk)
                    # Update the download progress bar from the main thread
                    installer_instance.set_download_progress(downloaded_size)

        installer_instance.log("Download complete.\n")
        # Store the path for the next step
        installer_instance.temp_data['node_installer_path'] = file_name
    except requests.exceptions.RequestException as e:
        installer_instance.log(f"ERROR: Download failed: {e}\n")
        raise  # Stop the installation

"""
@installStep(name="Installing Node.js")
def install_nodejs(installer_instance):
    installer_path = installer_instance.temp_data.get('node_installer_path')
    if not installer_path:
        installer_instance.log("Node.js installer not found, skipping installation.\n")
        return

    installer_instance.log("Installing Node.js silently...")
    # The command for a silent MSI install
    command = ['msiexec', '/i', installer_path, '/quiet', '/norestart']

    # Use subprocess.run to execute the command
    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        installer_instance.log("Node.js installed successfully.\n")
    else:
        installer_instance.log(f"ERROR: Node.js installation failed.\n")
        installer_instance.log(f"Stderr: {result.stderr}\n")
        raise Exception("Node.js installation failed")
"""