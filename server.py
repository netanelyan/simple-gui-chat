
import socket
import threading
import json
import os
import hashlib

HOST = '127.0.0.1'
PORT = 12345
clients = []
usernames = {}
# Ensure the data directory exists and points to users.json
USER_DB = os.path.join(os.path.dirname(__file__), 'data', 'users.json')

def load_users():
    try:
        with open(USER_DB, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_users(users):
    with open(USER_DB, 'w') as f:
        json.dump(users, f)

def broadcast(message, sender=None):
    for client in clients:
        if client != sender:
            try:
                client.sendall(message)
            except:
                pass

def broadcast_userlist():
    # Send the updated online user list to all clients
    user_list = ",".join(usernames.values())
    msg = f"__USERLIST__:{user_list}".encode()
    broadcast(msg)

def handle_client(conn, addr):
    print(f"[+] New connection from {addr}")
    users = load_users()
    try:
        data = conn.recv(1024).decode()
        mode, creds = data.split("|", 1)
        username, password = creds.split(":", 1)
        hashed_pwd = hashlib.sha256(password.encode()).hexdigest()

        # Authentication handling
        if mode == 'login':
            if users.get(username) == hashed_pwd:
                conn.sendall("LOGIN_SUCCESS".encode())
            else:
                conn.sendall("LOGIN_FAILED".encode())
                conn.close()
                return
        elif mode == 'signup':
            if username in users:
                conn.sendall("SIGNUP_FAILED".encode())
                conn.close()
                return
            users[username] = hashed_pwd
            save_users(users)
            conn.sendall("SIGNUP_SUCCESS".encode())
        else:
            conn.sendall("AUTH_MODE_ERROR".encode())
            conn.close()
            return

        # Register active user and notify everyone
        clients.append(conn)
        usernames[conn] = username
        broadcast_userlist()

        # Main chat loop
        while True:
            msg = conn.recv(1024)
            if not msg:
                break
            broadcast(msg, conn)

    except Exception as e:
        print(f"[!] Error with {addr}: {e}")
    finally:
        print(f"[-] Connection closed: {addr}")
        if conn in clients:
            clients.remove(conn)
        if conn in usernames:
            del usernames[conn]
        broadcast_userlist()
        conn.close()

def main():
    # Start the chat server
    print("[*] Server starting...")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((HOST, PORT))
        server.listen()
        print(f"[*] Listening on {HOST}:{PORT}")
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()

if __name__ == "__main__":
    main()
