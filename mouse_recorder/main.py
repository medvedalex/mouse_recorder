import tkinter as tk
from tkinter import ttk, messagebox
import json
from pathlib import Path
import time
import threading
from pynput import mouse
from pynput.keyboard import Listener as KeyboardListener, Key
import ctypes

SEQUENCES_DIR = Path("sequences")
SEQUENCES_DIR.mkdir(exist_ok=True)

PLAYLIST_FILE = "playlist.json"

# Global variables for recording
recorded_events = []
last_time = None

# Global flag for stopping playback
stop_playback = False
def record_sequence(name):
    """Function to record mouse click sequence."""
    global recorded_events, last_time
    recorded_events = []
    last_time = None

    def on_click(x, y, button, pressed):
        global last_time
        if pressed:  # Only on press (ignore release)
            current_time = time.time()
            delay = 0 if last_time is None else (current_time - last_time)
            event = {
                "x": x,
                "y": y,
                "button": str(button),  # Button.left, etc.
                "delay": delay
            }
            recorded_events.append(event)
            last_time = current_time
            print(f"Recorded click: {event}")
        return True  # Continue listening

    # Mouse listener
    listener = mouse.Listener(on_click=on_click)
    listener.start()
    return listener  # Return for stopping later

def save_recorded_sequence(name):
    """Save the recorded sequence to a file."""
    file_path = SEQUENCES_DIR / f"{name}.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(recorded_events, f, ensure_ascii=False, indent=2)
    print(f"Saved: {file_path}")

def play_sequence(name):
    """Playback one sequence."""
    global stop_playback
    file_path = SEQUENCES_DIR / f"{name}.json"
    if not file_path.exists():
        raise FileNotFoundError(f"Sequence {name} not found")

    with open(file_path, "r", encoding="utf-8") as f:
        events = json.load(f)

    mouse_ctrl = mouse.Controller()

    for event in events:
        if stop_playback:
            break
        # Split large delays into smaller ones to check for stop flag
        remaining_delay = event["delay"]
        while remaining_delay > 0:
            if stop_playback:
                break
            sleep_time = min(0.1, remaining_delay)
            time.sleep(sleep_time)
            remaining_delay -= sleep_time

        if stop_playback:
            break

        scale_coeff = 1.5
        mouse_ctrl.position = (event["x"]/scale_coeff, event["y"]/scale_coeff)  # Move mouse
        button = mouse.Button[event["button"].split('.')[-1]]  # Convert string to Button
        mouse_ctrl.click(button)  # Click
        print(f"Played click: {event}")

def play_playlist(playlist):
    """Playback the playlist."""
    global stop_playback
    for name in playlist:
        if stop_playback:
            break
        play_sequence(name)
        time.sleep(0.5)

class MouseRecorderUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Mouse Recorder / AutoClicker")
        self.root.geometry("780x540")
        self.root.resizable(False, False)

        self.is_recording = False
        self.is_playing = False
        self.listener = None
        self.play_thread = None
        self.keyboard_listener = None

        self.playlist = self.load_playlist()

        self.create_widgets()
        self.update_playlist_view()

    def create_widgets(self):
        # ------------------- Top frame -------------------
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Label(top_frame, text="Status:").pack(side=tk.LEFT, padx=(0, 8))
        self.status_label = ttk.Label(top_frame, text="Ready", foreground="gray")
        self.status_label.pack(side=tk.LEFT)

        # ------------------- Main frame -------------------
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left frame — Sequences
        left_frame = ttk.LabelFrame(main_frame, text="Recorded Sequences", padding=8)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        self.sequence_listbox = tk.Listbox(left_frame, width=35, height=18, selectmode=tk.SINGLE)
        self.sequence_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.sequence_listbox.bind("<Double-Button-1>", lambda e: self.add_to_playlist())

        seq_btn_frame = ttk.Frame(left_frame)
        seq_btn_frame.pack(fill=tk.X)

        ttk.Button(seq_btn_frame, text="Record New", command=self.start_recording).pack(side=tk.LEFT, padx=4)
        ttk.Button(seq_btn_frame, text="Delete", command=self.delete_sequence).pack(side=tk.LEFT, padx=4)
        ttk.Button(seq_btn_frame, text="Rename", command=self.rename_sequence).pack(side=tk.LEFT, padx=4)

        # Right frame — Playlist
        right_frame = ttk.LabelFrame(main_frame, text="Playlist", padding=8)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.playlist_listbox = tk.Listbox(right_frame, width=45, height=18, selectmode=tk.SINGLE)
        self.playlist_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.playlist_listbox.bind("<Double-Button-1>", lambda e: self.remove_from_playlist())

        # Playlist control buttons
        playlist_btn_frame = ttk.Frame(right_frame)
        playlist_btn_frame.pack(fill=tk.X)

        ttk.Button(playlist_btn_frame, text="Add →", command=self.add_to_playlist).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="← Remove", command=self.remove_from_playlist).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="↑ Up", command=self.move_up).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="↓ Down", command=self.move_down).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="Clear", command=self.clear_playlist).pack(side=tk.RIGHT, padx=4)

        # Bottom frame — playback Controls
        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill=tk.X)

        self.btn_record = ttk.Button(bottom_frame, text="Start recording (Ctrl+R)", command=self.toggle_recording)
        self.btn_record.pack(side=tk.LEFT, padx=6)

        self.btn_play = ttk.Button(bottom_frame, text="Play Playlist", command=self.start_playback)
        self.btn_play.pack(side=tk.LEFT, padx=6)

        ttk.Button(bottom_frame, text="Stop", command=self.stop_all).pack(side=tk.LEFT, padx=6)

        # Hotkeys
        self.root.bind("<Control-r>", lambda e: self.toggle_recording())
        self.root.bind("<Control-p>", lambda e: self.start_playback())
        self.root.bind("<Control-s>", lambda e: self.stop_all())

        self.refresh_sequence_list()

    def refresh_sequence_list(self):
        self.sequence_listbox.delete(0, tk.END)
        for file in sorted(SEQUENCES_DIR.glob("*.json")):
            name = file.stem
            self.sequence_listbox.insert(tk.END, name)

    def load_playlist(self):
        if Path(PLAYLIST_FILE).exists():
            try:
                with open(PLAYLIST_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_playlist(self):
        with open(PLAYLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(self.playlist, f, ensure_ascii=False, indent=2)
        self.update_playlist_view()

    def update_playlist_view(self):
        self.playlist_listbox.delete(0, tk.END)
        for item in self.playlist:
            self.playlist_listbox.insert(tk.END, item)

    # ------------------- Sequence Actions -------------------
    def start_recording(self):
        if self.is_recording or self.is_playing:
            messagebox.showwarning("Warning", "Another operation is in progress")
            return

        name = self.ask_sequence_name("New sequence")
        if not name:
            return

        self.current_sequence_name = name
        self.is_recording = True
        self.status_label.config(text="Recording... (Click with mouse)", foreground="red")
        self.btn_record.config(text="Stop Recording")

        # Start recording (listener runs in its own thread)
        self.listener = record_sequence(name)
        print(f"[UI] Starting recording → {name}")

    def toggle_recording(self):
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def stop_recording(self):
        if self.listener:
            self.listener.stop()
            self.listener = None

        save_recorded_sequence(self.current_sequence_name)

        self.is_recording = False
        self.status_label.config(text="Ready", foreground="gray")
        self.btn_record.config(text="Start Recording (Ctrl+R)")

        self.refresh_sequence_list()
        print("[UI] Recording stopped")

    def delete_sequence(self):
        sel = self.sequence_listbox.curselection()
        if not sel:
            return
        name = self.sequence_listbox.get(sel[0])
        if messagebox.askyesno("Delete?", f"Delete sequence '{name}'?"):
            (SEQUENCES_DIR / f"{name}.json").unlink(missing_ok=True)
            self.refresh_sequence_list()

    def rename_sequence(self):
        sel = self.sequence_listbox.curselection()
        if not sel:
            return
        old_name = self.sequence_listbox.get(sel[0])
        new_name = self.ask_sequence_name("New Name", old_name)
        if not new_name or new_name == old_name:
            return
        old_path = SEQUENCES_DIR / f"{old_name}.json"
        new_path = SEQUENCES_DIR / f"{new_name}.json"
        if new_path.exists():
            messagebox.showerror("Error", "Name already exists")
            return
        old_path.rename(new_path)
        self.refresh_sequence_list()

    def ask_sequence_name(self, title, default=""):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("340x140")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Sequence name:").pack(pady=10)
        entry = ttk.Entry(dialog, width=35)
        entry.insert(0, default)
        entry.pack(pady=5)
        entry.focus()

        result = [None]

        def ok():
            result[0] = entry.get().strip()
            dialog.destroy()

        def cancel():
            dialog.destroy()

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=15)
        ttk.Button(btn_frame, text="OK", command=ok).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Cancel", command=cancel).pack(side=tk.LEFT, padx=10)

        dialog.wait_window()
        return result[0]

    # ------------------- Playlist -------------------
    def add_to_playlist(self):
        sel = self.sequence_listbox.curselection()
        if not sel:
            return
        name = self.sequence_listbox.get(sel[0])
        self.playlist.append(name)
        self.save_playlist()

    def remove_from_playlist(self):
        sel = self.playlist_listbox.curselection()
        if not sel:
            return
        del self.playlist[sel[0]]
        self.save_playlist()

    def move_up(self):
        sel = self.playlist_listbox.curselection()
        if not sel or sel[0] == 0:
            return
        i = sel[0]
        self.playlist[i-1], self.playlist[i] = self.playlist[i], self.playlist[i-1]
        self.save_playlist()
        self.playlist_listbox.select_set(i-1)

    def move_down(self):
        sel = self.playlist_listbox.curselection()
        if not sel or sel[0] == len(self.playlist)-1:
            return
        i = sel[0]
        self.playlist[i+1], self.playlist[i] = self.playlist[i], self.playlist[i+1]
        self.save_playlist()
        self.playlist_listbox.select_set(i+1)

    def clear_playlist(self):
        if messagebox.askyesno("Clear Playlist?", "Remove all playback order?"):
            self.playlist.clear()
            self.save_playlist()

    # ------------------- Playback -------------------
    def start_playback(self):
        if not self.playlist:
            messagebox.showwarning("Playlist Empty", "Add at least one sequence")
            return
        if self.is_recording or self.is_playing:
            messagebox.showwarning("Busy", "Wait for the current operation to complete")
            return

        global stop_playback
        stop_playback = False

        # Determine starting point
        sel = self.playlist_listbox.curselection()
        start_index = sel[0] if sel else 0
        playlist_to_play = self.playlist[start_index:]

        self.is_playing = True
        self.status_label.config(text="Playing...", foreground="dark green")
        self.btn_play.config(state="disabled")

        # Start keyboard listener for Esc
        def on_press(key):
            if key == Key.esc:
                global stop_playback
                stop_playback = True
                return False  # Stop listener

        self.keyboard_listener = KeyboardListener(on_press=on_press)
        self.keyboard_listener.start()

        # Start playback in separate thread
        self.play_thread = threading.Thread(target=self._play_playlist_thread, args=(playlist_to_play,))
        self.play_thread.start()

    def _play_playlist_thread(self, playlist_to_play):
        try:
            play_playlist(playlist_to_play)
        except Exception as e:
            print(f"Playback error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            if self.keyboard_listener:
                self.keyboard_listener.stop()
                self.keyboard_listener = None
            self.root.after(0, self.playback_finished)

    def stop_all(self):
        if self.is_recording:
            self.stop_recording()
        if self.is_playing:
            global stop_playback
            stop_playback = True
            self.status_label.config(text="Stopped", foreground="orange")
            self.btn_play.config(state="normal")
            print("[UI] Stopping all actions (playback will finish after current)")

    def playback_finished(self):
        self.is_playing = False
        self.status_label.config(text="Ready", foreground="gray")
        self.btn_play.config(state="normal")
        self.play_thread = None

if __name__ == "__main__":
    root = tk.Tk()
    app = MouseRecorderUI(root)
    root.mainloop()
