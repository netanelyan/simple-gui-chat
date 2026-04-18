import socket
import threading
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

HOST = '127.0.0.1'
PORT = 12345

class ChatClient:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.username = None
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.setup_login()

    def setup_login(self):
        login_win = tk.Toplevel(self.root)
        login_win.title("Login | Python Chat")
        login_win.configure(bg="#1e1e1e")
        login_win.geometry("500x350")

        tk.Label(login_win, text="🔐 Login to Python Chat", bg="#1e1e1e", fg="white", font=("Arial", 16)).pack(pady=20)
        self.username_entry = tk.Entry(login_win, bg="#2e2e2e", fg="white", insertbackground="white")
        self.username_entry.pack(pady=10, ipadx=80, ipady=5)
        self.password_entry = tk.Entry(login_win, show='*', bg="#2e2e2e", fg="white", insertbackground="white")
        self.password_entry.pack(pady=10, ipadx=80, ipady=5)

        btn_frame = tk.Frame(login_win, bg="#1e1e1e")
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Login", command=lambda: self.authenticate(login_win, "login"), bg="#1e90ff", fg="white", relief="flat").pack(side="left", padx=10, ipadx=20)
        tk.Button(btn_frame, text="Signup", command=lambda: self.authenticate(login_win, "signup"), bg="#444", fg="white", relief="flat").pack(side="right", padx=10, ipadx=20)

    def authenticate(self, win, mode):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Input Error", "Enter both username and password.")
            return
        try:
            self.sock.connect((HOST, PORT))
            self.sock.send(f"{mode}|{username}:{password}".encode())
            res = self.sock.recv(1024).decode()
            if res in ["LOGIN_SUCCESS", "SIGNUP_SUCCESS"]:
                self.username = username
                win.destroy()
                self.setup_main_window()
                threading.Thread(target=self.receive_messages, daemon=True).start()
            else:
                messagebox.showerror("Auth Failed", "Invalid credentials or username.")
                self.reset_socket()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def reset_socket(self):
        try:
            self.sock.close()
        except:
            pass
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def setup_main_window(self):
        self.root.deiconify()
        self.root.title(f"Python Chat | {self.username}")
        self.root.configure(bg="#1e1e1e")
        self.root.geometry("900x600")

        container = tk.Frame(self.root, bg="#1e1e1e")
        container.pack(fill="both", expand=True)

        chat_frame = tk.Frame(container, bg="#1e1e1e")
        chat_frame.pack(side="left", fill="both", expand=True)

        users_frame = tk.Frame(container, bg="#1e1e1e", width=350)
        users_frame.pack(side="right", fill="y")
        users_frame.pack_propagate(False)

        self.chat_display = tk.Text(chat_frame, bg="#1e1e1e", fg="white", state="disabled", wrap="word", relief="flat")
        self.chat_display.pack(fill="both", expand=True, padx=10, pady=10)
        # Configure tags
        self.chat_display.tag_config("local", foreground="#00ff00")
        self.chat_display.tag_config("remote", foreground="#00bfff")
        self.chat_display.tag_config("text", foreground="white")
        self.chat_display.tag_config("event", foreground="white", font=("Arial", 14, "bold"))

        tk.Label(users_frame, text="🟢 Users Online", bg="#1e1e1e", fg="lightgreen").pack(pady=(10, 0))
        self.user_list = tk.Listbox(users_frame, bg="#2e2e2e", fg="violet", selectbackground="#3e3e3e")
        self.user_list.pack(fill="both", expand=True, padx=5, pady=(5, 10))

        entry_frame = tk.Frame(self.root, bg="#1e1e1e")
        entry_frame.pack(side="bottom", fill="x", padx=10, pady=10)

        self.entry = tk.Entry(entry_frame, bg="white", fg="black", insertbackground="black")
        self.entry.pack(side="left", fill="x", expand=True, ipady=5)
        self.entry.bind("<Return>", self.send_message)

        send_btn = tk.Button(entry_frame, text="Send", command=self.send_message, bg="#333", fg="white", relief="flat")
        send_btn.pack(side="right", padx=(10,0), ipadx=20)

    def receive_messages(self):
        while True:
            try:
                msg = self.sock.recv(1024).decode()
                if msg.startswith("__USERLIST__:"):
                    users = msg.replace("__USERLIST__:", "").split(",")
                    self.user_list.delete(0, tk.END)
                    for u in sorted(set(u.strip() for u in users if u.strip())):
                        self.user_list.insert(tk.END, u)
                else:
                    self.display_message(msg)
            except:
                break

    def display_message(self, message):
        timestamp = datetime.now().strftime("[%H:%M]")
        sender, content = (message.split(":", 1) + [""])[:2]
        content = content.strip()

        # Handle join/leave event
        if content.endswith("joined the chat.") or content.endswith("left the chat."):
            self.chat_display.configure(state="normal")
            # event tag only shows name + timestamp
            self.chat_display.insert(tk.END, f"{sender.strip()} {timestamp}\n", "event")
            self.chat_display.configure(state="disabled")
            self.chat_display.see("end")
            return

        self.chat_display.configure(state="normal")
        tag = "local" if sender.strip() == self.username else "remote"
        self.chat_display.insert(tk.END, "■ ", tag)
        self.chat_display.insert(tk.END, f"{sender.strip()}: {content} {timestamp}\n", "text")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def send_message(self, event=None):
        msg = self.entry.get().strip()
        if msg:
            try:
                self.sock.sendall(msg.encode())
                self.display_message(f"{self.username}: {msg}")
                self.entry.delete(0, tk.END)
            except:
                pass

if __name__ == "__main__":
    ChatClient().root.mainloop()