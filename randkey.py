"""
Author: Blake Kenworthy
Desc: A program that randomizes your keyboard output.
Ai help: I had ai help me with the UI and it helped me understand the keyboard and tkinter library 
"""

import secrets
import keyboard
import string
import tkinter as tk


# Initialize Tkinter Window
root = tk.Tk()
root.title("Scrambler")
root.geometry("350x250")

# --- Global States & Maps ---
active = False
injecting = False
cipher_map = {}
mode = "random"  # Can be "random" or "cipher"

# Character Pools
ascii_chars = [chr(i) for i in range(32, 127)]

SAFE_KEYS = {
    "shift", "left shift", "right shift",
    "ctrl", "left ctrl", "right ctrl",
    "alt", "left alt", "right alt",
    "windows", "fn", "caps lock", 
    "tab", "enter", "backspace", 
    "esc", "delete", "command", "space"
}

# --- Core Logic Functions ---

def generate_cipher_map():
    """Generates a fixed cipher map for the session"""
    global cipher_map
    alphabet = list(string.ascii_lowercase)
    shuffled = list(alphabet)
    secrets.SystemRandom().shuffle(shuffled)
    cipher_map = dict(zip(alphabet, shuffled))

def keyboard_handler(event):
    """Single handler that routes typing based on chosen mode"""
    global injecting
    
    if injecting:
        return True
    
    if event.name == "esc":
        shutoff()
        return True
        
    if event.name in SAFE_KEYS:
        return True

    # MODE 1: Pure Random Scramble
    if mode == "random":
        injecting = True
        keyboard.write(secrets.choice(ascii_chars))
        injecting = False
        return False

    # MODE 2: Cipher
    elif mode == "cipher":
        # Check lowercase version of the key pressed
        key_pressed = event.name.lower()
        if key_pressed in cipher_map:
            injecting = True
            
            # Preserve capitalization
            fake_letter = cipher_map[key_pressed]
            if event.name.isupper():
                fake_letter = fake_letter.upper()
                
            keyboard.write(fake_letter)
            injecting = False
            return False
            
    return True

# --- UI Button Functions ---

def shutoff():
    global active
    keyboard.unhook_all()
    active = False

    status_label.config(text="Status: INACTIVE", fg="red")
    btn_activate_random.config(state=tk.NORMAL, bg="#FFDD55")
    btn_activate_cipher.config(state=tk.NORMAL, bg="#d4edda")
    btn_panic.config(state=tk.DISABLED)

def toggle_scrambler(chosen_mode):
    global active, mode

    if not active:
        mode = chosen_mode
        active = True
        
        if mode == "cipher":
            generate_cipher_map()
            status_label.config(text="Status: ACTIVE (Cipher Mode)", fg="green")
            btn_activate_random.config(state=tk.DISABLED)
        else:
            status_label.config(text="Status: ACTIVE (True Random)", fg="green")
            btn_activate_cipher.config(state=tk.DISABLED)

        btn_panic.config(state=tk.NORMAL)
        
        # Start OS listener
        keyboard.on_press(keyboard_handler, suppress=True)
    else:
        shutoff()

# --- UI Layout Elements ---

status_label = tk.Label(root, text="Status: INACTIVE", fg="red", font=("Arial", 14, "bold"))
status_label.pack(pady=15)

btn_activate_random = tk.Button(root, text="Activate True Random", bg="#FFDD55", command=lambda: toggle_scrambler("random"))
btn_activate_random.pack(pady=5, fill=tk.X, padx=40)

btn_activate_cipher = tk.Button(root, text="Activate Cipher Mode", bg="#d4edda", command=lambda: toggle_scrambler("cipher"))
btn_activate_cipher.pack(pady=5, fill=tk.X, padx=40)

btn_panic = tk.Button(root, text="SHUTOFF", bg="#f8d7da", fg="#721c24", state=tk.DISABLED, command=shutoff)
btn_panic.pack(pady=15, fill=tk.X, padx=40)

# Make sure closing the window safely unhooks keyboard
root.protocol("WM_DELETE_WINDOW", lambda: [shutoff(), root.destroy()])

# Start Tkinter loop
root.mainloop()