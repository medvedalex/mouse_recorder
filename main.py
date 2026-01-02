import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
from pathlib import Path

SEQUENCES_DIR = Path("sequences")
SEQUENCES_DIR.mkdir(exist_ok=True)
PLAYLIST_FILE = "playlist.json"

class MouseRecorderUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Mouse Recorder / AutoClicker")
        self.root.geometry("780x520")
        self.root.resizable(False, False)
        self.is_recording = False
        self.is_playing = False
        self.selected_sequence = tk.StringVar()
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
        left_frame = ttk.LabelFrame(main_frame, text="Current sequences", padding=8)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.sequence_listbox = tk.Listbox(left_frame, width=35, height=18, selectmode=tk.SINGLE)
        self.sequence_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        seq_btn_frame = ttk.Frame(left_frame)
        seq_btn_frame.pack(fill=tk.X)
        ttk.Button(seq_btn_frame, text="Record new sequence", command=self.start_recording).pack(side=tk.LEFT, padx=4)
        ttk.Button(seq_btn_frame, text="Delete", command=self.delete_sequence).pack(side=tk.LEFT, padx=4)
        ttk.Button(seq_btn_frame, text="Rename", command=self.rename_sequence).pack(side=tk.LEFT, padx=4)

        # Right frame — Playlist
        right_frame = ttk.LabelFrame(main_frame, text="Playlist", padding=8)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.playlist_listbox = tk.Listbox(right_frame, width=45, height=18, selectmode=tk.SINGLE)
        self.playlist_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        # Playlist buttons
        playlist_btn_frame = ttk.Frame(right_frame)
        playlist_btn_frame.pack(fill=tk.X)
        ttk.Button(playlist_btn_frame, text="Add →", command=self.add_to_playlist).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="← Remove", command=self.remove_from_playlist).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="↑ Up", command=self.move_up).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="↓ Down", command=self.move_down).pack(side=tk.LEFT, padx=4)
        ttk.Button(playlist_btn_frame, text="Clear", command=self.clear_playlist).pack(side=tk.RIGHT, padx=4)

        # Bottom frame - playback controls
        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill=tk.X)
        self.btn_record = ttk.Button(bottom_frame, text="Start recording (Ctrl+R)", command=self.toggle_recording)
        self.btn_record.pack(side=tk.LEFT, padx=6)
        self.btn_play = ttk.Button(bottom_frame, text="Play", command=self.start_playback)
        self.btn_play.pack(side=tk.LEFT, padx=6)
        ttk.Button(bottom_frame, text="Stop", command=self.stop_all).pack(side=tk.LEFT, padx=6)

        # hot keys
        self.root.bind("<Control-r>", lambda e: self.toggle_recording())
        self.root.bind("<Control-p>", lambda e: self.start_playback())
        self.root.bind("<Control-s>", lambda e: self.stop_all())
        self.refresh_sequence_list()
           
           
    def refresh_sequence_list(self):
        self.sequence_listbox.delete(0, tk.END)
        for file in SEQUENCES_DIR.glob("*.json"):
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

    # ------------------- Sequences actions -------------------
    def start_recording(self):
        if self.is_recording or self.is_playing:
            messagebox.showwarning("Attention!", "Clicker is busy")
            return
        name = self.ask_sequence_name("New sequence")
        if not name:
            return
        self.current_sequence_name = name
        self.is_recording = True
        self.status_label.config(text="Recording...", foreground="red")
        self.btn_record.config(text="Stop the recording")
        # record_sequence(self.current_sequence_name) # TDB
        print(f"[UI] Start the recording → {name}")

    def toggle_recording(self):
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def stop_recording(self):
        self.is_recording = False
        self.status_label.config(text="Ready", foreground="gray")
        self.btn_record.config(text="Начать запись (Ctrl+R)")
        # save_recorded_sequence(self.current_sequence_name) # TBD
        self.refresh_sequence_list()
        print("[UI] Recording stopped")

    def delete_sequence(self):
        sel = self.sequence_listbox.curselection()
        if not sel:
            return
        name = self.sequence_listbox.get(sel[0])
        if messagebox.askyesno("Delete?", f"Delete the sequence '{name}'?"):
            (SEQUENCES_DIR / f"{name}.json").unlink(missing_ok=True)
            self.refresh_sequence_list()

    def rename_sequence(self):
        sel = self.sequence_listbox.curselection()
        if not sel:
            return
        old_name = self.sequence_listbox.get(sel[0])
        new_name = self.ask_sequence_name("New name", old_name)
        if not new_name or new_name == old_name:
            return
        old_path = SEQUENCES_DIR / f"{old_name}.json"
        new_path = SEQUENCES_DIR / f"{new_name}.json"
        if new_path.exists():
            messagebox.showerror("Error", "This name is already exists")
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
        if name not in self.playlist:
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
        if messagebox.askyesno("Clear playlist?", "Delete all sequences from playlist?"):
            self.playlist.clear()
            self.save_playlist()

    # ------------------- Playback -------------------
    def start_playback(self):
        if not self.playlist:
            messagebox.showwarning("Playlist is empty", "Add at least one sequence")
            return
        if self.is_recording or self.is_playing:
            messagebox.showwarning("Busy", "Wait until playback ends")
            return 
            
        self.is_playing = True
        self.status_label.config(text="Play...",
                                 foreground="darkgreen")
        self.btn_play.config(state="disabled")
        print("[UI] Запуск воспроизведения плейлиста:", self.playlist)
        # play_playlist(self.playlist) # TBD
        # self.playback_finished() # TBD callback / threading

    def stop_all(self):
        if self.is_recording:
            self.stop_recording()
        if self.is_playing:
            # stop_playback()
            self.is_playing = False
            self.status_label.config(text="Stopped", foreground="orange")
            self.btn_play.config(state="normal")
            print("[UI] Stop playback")

    def playback_finished(self):
        self.is_playing = False
        self.status_label.config(text="Ready", foreground="gray")
        self.btn_play.config(state="normal")
        
        
if __name__ == "__main__":
    root = tk.Tk()
    app = MouseRecorderUI(root)
    root.mainloop()

