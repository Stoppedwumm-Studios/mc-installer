import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import ctypes
import sys
import threading

# Import the steps and the registry from steps.py
from steps import INSTALL_STEPS

class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Advanced Installer")
        self.geometry("600x500")

        self.load_config()

        # temp_data can be used by steps to pass info to each other
        self.temp_data = {}

        self.current_frame = None
        self.show_frame("welcome")

    def load_config(self):
        # Use utf-8 for the config file as well, it's good practice
        with open("config.json", "r", encoding="utf-8") as f:
            self.config = json.load(f)
        self.title(f"{self.config['app_name']} Installer")

    def show_frame(self, frame_name):
        if self.current_frame:
            self.current_frame.destroy()
        frame_creators = {
            "welcome": self.create_welcome_frame,
            "eula": self.create_eula_frame,
            "install": self.create_install_frame,
            "finish": self.create_finish_frame,
        }
        self.current_frame = frame_creators[frame_name]()
        self.current_frame.pack(fill="both", expand=True)

    def create_welcome_frame(self):
        frame = ttk.Frame(self, padding=10)
        ttk.Label(frame, text=f"Welcome to the {self.config['app_name']} Installer", font=("Helvetica", 16)).pack(pady=20)
        ttk.Label(frame, text=f"Version: {self.config['app_version']}").pack(pady=10)
        ttk.Button(frame, text="Next", command=lambda: self.show_frame("eula")).pack(side="bottom", pady=20)
        return frame

    def create_eula_frame(self):
        frame = ttk.Frame(self, padding=10)
        ttk.Label(frame, text="End-User License Agreement", font=("Helvetica", 16)).pack(pady=20)
        eula_text = tk.Text(frame, wrap="word", height=15, width=70)
        try:
            # THE FIX IS HERE: Explicitly open the file with UTF-8 encoding
            with open("EULA.txt", "r", encoding="utf-8") as f:
                eula_text.insert("1.0", f.read())
        except FileNotFoundError:
            eula_text.insert("1.0", "EULA.txt not found.")
        eula_text.config(state="disabled")
        eula_text.pack(pady=10, padx=10, fill="both", expand=True)
        self.eula_accepted = tk.BooleanVar()
        ttk.Checkbutton(frame, text="I accept the terms of the License Agreement", variable=self.eula_accepted).pack(pady=10)
        ttk.Button(frame, text="Install", command=self.check_eula).pack(side="bottom", pady=20)
        return frame

    def check_eula(self):
        if self.eula_accepted.get():
            self.show_frame("install")
        else:
            messagebox.showwarning("Warning", "You must accept the license agreement to continue.")

    def create_install_frame(self):
        frame = ttk.Frame(self, padding=10)

        # Overall Progress
        self.step_label = ttk.Label(frame, text="Starting installation...", font=("Helvetica", 12))
        self.step_label.pack(pady=(20, 5), anchor="w")
        self.step_progress = ttk.Progressbar(frame, orient="horizontal", length=500, mode="determinate")
        self.step_progress.pack(fill="x", pady=5)

        # Download Progress
        self.download_label = ttk.Label(frame, text="")
        self.download_label.pack(pady=(10, 5), anchor="w")
        self.download_progress = ttk.Progressbar(frame, orient="horizontal", length=500, mode="determinate")
        self.download_progress.pack(fill="x", pady=5)

        # Log Box
        self.log_box = tk.Text(frame, wrap="word", height=15, state="disabled")
        self.log_box.pack(pady=20, fill="both", expand=True)

        # Start the installation process in a separate thread
        threading.Thread(target=self.run_install_steps, daemon=True).start()
        return frame

    def run_install_steps(self):
        self.step_progress["maximum"] = len(INSTALL_STEPS)
        try:
            for i, step in enumerate(INSTALL_STEPS):
                self.after(0, self.update_step_label, f"Step {i+1}/{len(INSTALL_STEPS)}: {step['name']}")
                step["func"](self)  # Pass the installer instance to the step function
                self.after(0, self.update_step_progress, i + 1)
            self.after(0, self.show_frame, "finish")
        except Exception as e:
            self.log(f"\nFATAL ERROR: {e}")
            messagebox.showerror("Installation Failed", "An error occurred during installation. Please check the log.")


    def log(self, message):
        """Thread-safe method to log messages to the text box."""
        def _log():
            self.log_box.config(state="normal")
            self.log_box.insert("end", message + "\n")
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.after(0, _log)

    def update_step_label(self, text):
        self.step_label.config(text=text)

    def update_step_progress(self, value):
        self.step_progress["value"] = value

    def set_download_progress(self, value, total=None):
        """Thread-safe method to update the download progress bar."""
        def _update():
            if total is not None:
                self.download_progress["maximum"] = total
                self.download_progress["value"] = 0
            self.download_progress["value"] = value
            if total and total > 0:
                percent = (value / total) * 100
                self.download_label.config(text=f"Downloading... {value/1024/1024:.2f}MB / {total/1024/1024:.2f}MB ({percent:.1f}%)")
            if value == total:
                 self.download_label.config(text="Download complete.")
        self.after(0, _update)


    def create_finish_frame(self):
        frame = ttk.Frame(self, padding=10)
        ttk.Label(frame, text="Installation Complete!", font=("Helvetica", 16)).pack(pady=20)
        ttk.Label(frame, text=f"{self.config['app_name']} has been successfully installed.").pack(pady=10)
        ttk.Button(frame, text="Finish", command=self.quit).pack(side="bottom", pady=20)
        return frame


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if __name__ == "__main__":
    if not is_admin():
        # Re-run the script with admin rights
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    else:
        app = Installer()
        app.mainloop()