# ---------------- TARA Assistant Full Code ----------------
# ---------------- TARA Assistant Full Code ----------------

import re        # <--- MOVED TO TOP
assert hasattr(re, "search")
import json      # <--- MOVED TO TOP
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import collections
import time
from datetime import datetime, timedelta
import psutil
import quran_brain
import pyautogui
import pvporcupine
import struct 
import threading
import os
import tempfile
os.environ["PATH"] = os.path.dirname(__file__) + os.pathsep + os.environ["PATH"]
import mpv
import cv2
from tensorflow.keras.models import load_model
from tensorflow.keras.utils import img_to_array
from collections import deque
import webbrowser
import subprocess
import memory_brain  # <--- Add this to connect the new memory system
import torch
import torchaudio
import pyttsx3
from state import LOCKED, INTRO_RUNNING, SILENT_MODE, PROACTIVE_MODE
from collections import deque
import comm_brain
import creator_brain
import runner_brain
import automation_brain
import system_brain
from playsound import playsound
import email_brain
import contacts_brain
from gtts import gTTS
from email_brain import LAST_READ_EMAIL
import os
import uuid
import tkinter as tk
from tkinter import filedialog
from collections import deque
import cloud_brain
import pygame
import study_brain
# --- GUI INTEGRATION GLOBALS ---
import multiprocessing
import tkinter as tk
from tkinter import simpledialog
import sys
import time
import atexit
import time




from PyQt5.QtWidgets import QApplication
LAST_INPUT_MODE = "voice"   # or "text"
CAMERA_REF = None


# --- PERSONA CONFIGURATION ---
ASSISTANT_NAME = "Tara"   # Defaults to Tara
VOICE_INDEX = 1           # 0 = Male (Bolt), 1 = Female (Tara)
VOICE_RATE = 1            # Speed: 1 (Natural/Fast), 0 (Robotic/Slow)


def clean_text_for_speech(text):
    """Removes emojis and special characters that crash Windows Voice."""
    # Encode to ASCII and decode back to ignore unreadable characters
    return text.encode('ascii', 'ignore').decode('ascii').strip()
# ❌ DELETE THIS BLOCK
# --- AUDIO SETUP (FIXED) ---
import pygame

try:
    pygame.mixer.quit()
    # Initialize with STANDARD settings (44.1kHz is safer for most PCs)
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
    pygame.mixer.music.set_volume(1.0)
    print("[AUDIO] Mixer initialized successfully")
except Exception as e:
    print(f"[AUDIO CRITICAL ERROR] {e}")
# ❌ END DELETE


# --- INITIALIZE TARA'S VOICE ---
engine = pyttsx3.init()
voices = engine.getProperty('voices')

# Attempt to set to Female Voice (usually index 1 on Windows)


# Import your modules
import tara_gui
UI_QUEUE = None     # Sends status to GUI
INPUT_QUEUE = None  # Receives typing from GUI


# ---------------- HYBRID INPUT (VOICE + TEXT) ----------------
def get_hybrid_input(prompt_text, timeout=60):
    """
    True Simultaneous Input:
    - Waits for Typing (Priority) OR Voice.
    - Does NOT lock the screen.
    - Does NOT turn the UI red (stays IDLE/Blue).
    """
    speak(prompt_text)
    print(f"WAITING FOR INPUT: {prompt_text}")
    
    # Keep UI in IDLE mode so user feels free to type
    update_ui("IDLE", f"Waiting: {prompt_text}")
    
    # Clear old buffer
    if INPUT_QUEUE:
        while not INPUT_QUEUE.empty():
            try: INPUT_QUEUE.get_nowait()
            except: pass
    
    start_time = time.time()
    
    while (time.time() - start_time) < timeout:
        # 1. CHECK TYPING (Instant)
        if INPUT_QUEUE and not INPUT_QUEUE.empty():
            try:
                text = INPUT_QUEUE.get_nowait()
                if text:
                    print(f"⌨️ GUI INPUT RECEIVED: {text}")
                    return text.strip()
            except: pass

        # 2. CHECK VOICE (Short 1-second burst)
        # We listen for just 1 second. If silence, we loop back to check typing.
        # This keeps the UI responsive.
        try:
            # We use a very short timeout so we can return to check typing quickly
            audio = sd.rec(int(1.0 * 16000), samplerate=16000, channels=1, dtype='float32')
            sd.wait()
            
            # Simple energy check (Is anyone speaking?)
            volume = np.linalg.norm(audio) * 10
            
            if volume > 2.0: # If loud enough, record longer
                print("🎤 Detecting speech...")
                # Record 4 more seconds to catch the sentence
                more_audio = sd.rec(int(4.0 * 16000), samplerate=16000, channels=1, dtype='float32')
                sd.wait()
                audio = np.concatenate((audio, more_audio))
                
                # Transcribe
                segments, _ = model.transcribe(audio.flatten(), language='en')
                text = "".join(seg.text for seg in segments).strip()
                
                if len(text) > 2:
                    print(f"🎤 VOICE INPUT RECEIVED: {text}")
                    return text
        except Exception as e:
            pass
            
        # Small sleep to save CPU
        time.sleep(0.1)

    speak("Timed out.")
    return None

import re # Ensure re is imported

def get_text_input(prompt_text, timeout=60):
    """
    Waits STRICTLY for Typing (No Voice).
    Used for complex inputs like Email Addresses to prevent the 'Red Screen' block.
    """
    speak(prompt_text)
    print(f"WAITING FOR TEXT: {prompt_text}")
    
    # Update UI to blue/idle color (NOT Red/Listening)
    update_ui("IDLE", f"Waiting: {prompt_text}")
    
    # Clear old buffer
    if INPUT_QUEUE:
        while not INPUT_QUEUE.empty():
            try: INPUT_QUEUE.get_nowait()
            except: pass
    
    start_time = time.time()
    
    while (time.time() - start_time) < timeout:
        # Check Typing Queue
        if INPUT_QUEUE and not INPUT_QUEUE.empty():
            try:
                text = INPUT_QUEUE.get_nowait()
                if text:
                    print(f"⌨️ GUI INPUT RECEIVED: {text}")
                    return text.strip()
            except: pass
            
        time.sleep(0.1) # Wait efficiently

    speak("Timed out.")
    return None

def is_valid_email(email):
    """Checks if the text looks like a real email address."""
    if not email: return False
    # Must have @ and . and no spaces
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None

def clean_email_text(raw_html):
    """
    Nuclear option to strip CSS, HTML, and weird Google formatting.
    """
    if not raw_html: return ""
    
    text = raw_html
    
    # 1. Remove HEAD, STYLE, and SCRIPT blocks (Standard HTML)
    # (?si) = Dot matches newline, Case Insensitive
    text = re.sub(r'(?si)<head.*?>.*?</head>', '', text)
    text = re.sub(r'(?si)<style.*?>.*?</style>', '', text)
    text = re.sub(r'(?si)<script.*?>.*?</script>', '', text)
    
    # 2. 🔥 KILL GOOGLE CSS (The specific fix for your error)
    # Removes "@media ... { ... }" blocks
    text = re.sub(r'(?si)@media.*?\{.*?\}\s*\}', '', text)
    
    # Removes standard CSS rules like ".awl { color: #FFF; }"
    # Matches: dot, letters, space, brace, content, brace
    text = re.sub(r'\.[a-zA-Z0-9_-]+\s*\{.*?\}', '', text)
    
    # 3. Remove standard HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    
    # 4. Clean up whitespace & entities
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = " ".join(text.split())
    
    return text.strip()

def update_ui(status, text=None):
    """Helper to send data to the Hologram."""
    if UI_QUEUE:
        try:
            UI_QUEUE.put((status, text))
        except: pass
    
# --- ADD THIS LINE ---
CONVERSATION_HISTORY = deque(maxlen=10) 

# --- HELPER: SAFE FILE SELECTOR (Put this at the top of thouseef.py) ---
# --- HELPER: SAFE FILE SELECTOR (Upgraded for Multi-Select) ---
# --- HELPER: SAFE FILE SELECTOR (Ghost Window Fix) ---
# ---------------- GUI INPUT HELPER ----------------
def get_gui_input(prompt_text):
    """Opens a small pop-up window to type text safely."""
    try:
        # Create a temporary hidden window
        root = tk.Tk()
        root.withdraw() # Hide the main window
        root.attributes("-topmost", True) # Force popup to be on top
        
        # Ask for input
        user_input = simpledialog.askstring("Tara Input", prompt_text, parent=root)
        
        root.destroy()
        return user_input.strip() if user_input else None
    except Exception as e:
        print(f"GUI Input Error: {e}")
        return None
def select_file_safe(allow_multiple=False):
    import subprocess
    
    # Set the Multiselect flag for PowerShell
    multi_flag = "$true" if allow_multiple else "$false"
    
    # 🔥 FIX: We create an invisible "Ghost Window" ($ghost) that is Always On Top.
    # We then tell the File Dialog to open INSIDE that ghost window.
    # This forces the popup to appear above your Tara GUI.
    cmd = f"""
    Add-Type -AssemblyName System.Windows.Forms
    
    # 1. Create the Ghost Window
    $ghost = New-Object System.Windows.Forms.Form
    $ghost.TopMost = $true
    $ghost.StartPosition = "Manual"
    $ghost.ShowInTaskbar = $false
    $ghost.Opacity = 0  # Invisible
    $ghost.Show()       # Activate it
    
    # 2. Create the File Dialog
    $f = New-Object System.Windows.Forms.OpenFileDialog
    $f.Multiselect = {multi_flag}
    $f.Title = "Select File (Look here!)"
    
    # 3. Show Dialog owned by the Ghost Window (Forces it to front)
    $f.ShowDialog($ghost) | Out-Null
    
    # 4. Cleanup
    $ghost.Close()
    $f.FileNames
    """
    
    try:
        result = subprocess.run(["powershell", "-Command", cmd], capture_output=True, text=True)
        # PowerShell returns paths separated by newlines
        files = [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
        
        if not files: return None
        
        # If single mode was requested, return just the string (compatibility)
        if not allow_multiple: return files[0]
        
        # If multi mode, return the LIST
        return files
        
    except Exception as e:
        print(f"File selection error: {e}")
        return None

# ---------------- TARA'S TOOL BELT ----------------
# This registry tells the LLM what functions are available in Python.
TARA_TOOLS = [

    {
        "name": "load_study_material",
        "description": "Loads a PDF, Word, or Image file for Deep Education Mode.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "ask_tutor",
        "description": "Asks the AI Tutor a question about the loaded material.",
        "parameters": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"]
        }
    },
    {
        "name": "save_class_notes",
        "description": "Ends the study session and saves a summary file to Desktop.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "run_textbook_code",
        "description": "Extracts and runs any code found in the current study material.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "check_system_health",
        "description": "Checks CPU, RAM, and Battery status.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "clean_system",
        "description": "Deletes temporary junk files to free up space.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    # ... existing tools ...
    {
        "name": "reply_email",
        "description": "Replies to the last email from a specific person.",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Name of the person to reply to"},
                "topic": {"type": "string", "description": "What the reply should be about"}
            },
            "required": ["keyword", "topic"]
        }
    },
    # ... existing tools ...
    {
        "name": "send_email",
        "description": "Drafts and sends an email based on a topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "What the email is about (e.g., 'Sick leave', 'Project update')"}
            },
            "required": ["topic"]
        }
    },
    {
        "name": "start_mock_interview",
        "description": "Starts a job interview roleplay based on a topic or the loaded book.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Topic to interview on (e.g., 'Java', 'Data Structures')"}
            },
            "required": ["topic"]
        }
    },
    {
        "name": "visualize_logic",
        "description": "Generates an ASCII flowchart diagram of the current study material.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "refactor_code",
        "description": "Converts or optimizes code (e.g., 'Convert to Java', 'Optimize this').",
        "parameters": {
            "type": "object",
            "properties": {
                "language": {"type": "string", "description": "Target language (e.g., 'C++', 'Java', 'Python')"}
            },
            "required": ["language"]
        }
    },
    {
        "name": "generate_exam",
        "description": "Creates a mock exam based on the study material.",
        "parameters": {
            "type": "object",
            "properties": {"difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]}},
            "required": ["difficulty"]
        }
    },
    {
        "name": "create_study_schedule",
        "description": "Creates a study plan based on a deadline.",
        "parameters": {
            "type": "object",
            "properties": {"days": {"type": "integer"}},
            "required": ["days"]
        }
    },
    {
        "name": "find_video_explanation",
        "description": "Finds a YouTube video explaining a specific concept.",
        "parameters": {
            "type": "object",
            "properties": {"concept": {"type": "string"}},
            "required": ["concept"]
        }
    },
    {
        "name": "generate_concept_map",
        "description": "Creates a visual flowchart/diagram of the study material.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "check_student_stats",
        "description": "Checks the user's XP, Level, and Rank.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "explain_feynman",
        "description": "Explains a concept using simple analogies (Feynman Technique).",
        "parameters": {
            "type": "object", 
            "properties": {"concept": {"type": "string"}}, 
            "required": ["concept"]
        }
    },
    {
        "name": "give_assignment",
        "description": "Generates a practical homework assignment or mini-project.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "grade_work",
        "description": "Grades the code or text provided by the user.",
        "parameters": {
            "type": "object", 
            "properties": {"submission": {"type": "string"}}, 
            "required": ["submission"]
        }
    },
    {
        "name": "organize_files",
        "description": "Moves generated study files into organized folders.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "start_pomodoro",
        "description": "Starts a focus timer for studying.",
        "parameters": {
            "type": "object", 
            "properties": {"minutes": {"type": "integer"}}, 
            "required": ["minutes"]
        }
    },
    {
        "name": "read_email",
        "description": "Reads the content of a specific email matching a keyword.",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Sender name or subject keyword (e.g., 'Google', 'Internshala')"}
            },
            "required": ["keyword"]
        }
    },
    {
        "name": "check_email",
        "description": "Checks for new unread emails.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "power_control",
        "description": "Controls computer power (shutdown, restart, lock).",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["shutdown", "restart", "lock"],
                    "description": "The power action to perform"
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "open_app",
        "description": "Opens a software application on the computer.",
        "parameters": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "The name of the application to open (e.g., 'chrome', 'notepad')"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "read_chat",
        "description": "Reads the actual text content of the last message from a specific person.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact_name": {
                    "type": "string",
                    "description": "The name of the contact to read from"
                }
            },
            "required": ["contact_name"]
        }
    },
    {
        "name": "close_app",
        "description": "Closes a running application.",
        "parameters": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "The name of the application to close"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "create_file",
        "description": "Creates a new file on the Desktop with specific content (code, text, poems).",
        "parameters": {
            "type": "object",
            "properties": {
                "file_name": {
                    "type": "string",
                    "description": "The name of the file including extension (e.g., 'hello.py', 'notes.txt')"
                },
                "content": {
                    "type": "string",
                    "description": "The actual text or code to write inside the file"
                }
            },
            "required": ["file_name", "content"]
        }
    },
    {
        "name": "run_code",
        "description": "Executes a Python file located on the Desktop and returns the output.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_name": {
                    "type": "string",
                    "description": "The name of the file to run (e.g., 'calculator.py')"
                }
            },
            "required": ["file_name"]
        }
    },
    {
        "name": "send_whatsapp",
        "description": "Sends a WhatsApp message to a specific contact.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact_name": {
                    "type": "string",
                    "description": "The name of the person exactly as saved in WhatsApp contacts"
                },
                "message": {
                    "type": "string",
                    "description": "The content of the message to send"
                }
            },
            "required": ["contact_name", "message"]
        }
    },
    {
        "name": "start_routine",
        "description": "Activates a preset workflow mode (e.g., 'work', 'relax', 'gaming').",
        "parameters": {
            "type": "object",
            "properties": {
                "mode_name": {
                    "type": "string",
                    "enum": ["work", "relax", "gaming"],
                    "description": "The name of the mode to start"
                }
            },
            "required": ["mode_name"]
        }
    },
    {
        "name": "set_volume",
        "description": "Sets the computer volume to a percentage (0-100).",
        "parameters": {
            "type": "object",
            "properties": {
                "level": {
                    "type": "integer",
                    "description": "Volume level from 0 to 100"
                }
            },
            "required": ["level"]
        }
    },
    {
        "name": "search_web",
        "description": "Searches the internet for information.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"]
        }
    },
    {
    "name": "check_messages",
    "description": "Checks for unread WhatsApp messages.",
    "parameters": {
        "type": "object",
        "properties": {}, 
        "required": []
    }
    },
    {
        "name": "introduce_person",
        "description": "Starts the face recognition sequence to meet a new person.",
        "parameters": {
            "type": "object",
            "properties": {}, # No parameters needed
            "required": []
        }
    },
    {
        "name": "whatsapp_media",
        "description": "Sends a file or location to a WhatsApp contact.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact_name": {"type": "string", "description": "Contact name"},
                "media_type": {"type": "string", "enum": ["file", "location"], "description": "Type of media"}
            },
            "required": ["contact_name", "media_type"]
        }
    },
    {
        "name": "whatsapp_call",
        "description": "Makes a WhatsApp call.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact_name": {"type": "string", "description": "Contact name"},
                "video": {"type": "boolean", "description": "True for video call, False for audio"}
            },
            "required": ["contact_name"]
        }
    },
    {
        "name": "summarize_chat",
        "description": "Summarizes the recent conversation with a contact.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact_name": {"type": "string", "description": "Contact name"}
            },
            "required": ["contact_name"]
        }
    },
    {
        "name": "get_time_date",
        "description": "Gets the current time or date.",
        "parameters": {
            "type": "object",
            "properties": {
                "info_type": {
                    "type": "string",
                    "enum": ["time", "date"],
                    "description": "Whether to return 'time' or 'date'"
                }
            },
            "required": ["info_type"]
        }
    }
]


def agent_think(user_command):
    # 🔥 LINK: Tell GUI we are thinking
    update_ui("THINKING", None)
    
    # Imports inside function to ensure they are available
    import study_brain 
    import automation_brain
    import runner_brain
    import cloud_brain
    import memory_brain
    import contacts_brain
    import comm_brain
    import email_brain
    import system_brain
    import creator_brain
    import re
    import json
    
    print(f"🧠 Thinking: '{user_command}'")
    cmd = user_command.lower()

    # ======================================================
    # ✅ 0. FAST TRACK AUTOMATION (The Missing Piece!)
    # ======================================================
    # 1. Open/Close Apps (Runs instantly)
    if cmd.startswith("open ") or cmd.startswith("launch ") or cmd.startswith("start "):
        # Filter out special modes so they don't get caught here
        if "mode" not in cmd and "class" not in cmd and "routine" not in cmd:
            app_name = cmd.replace("open ", "").replace("launch ", "").replace("start ", "").strip()
            # Remove trailing punctuation like "Open notepad." -> "notepad"
            app_name = app_name.rstrip(".")
            return json.dumps([["open_app", {"app_name": app_name}]])
            
    if cmd.startswith("close ") or cmd.startswith("kill ") or cmd.startswith("terminate "):
        app_name = cmd.replace("close ", "").replace("kill ", "").replace("terminate ", "").strip()
        app_name = app_name.rstrip(".")
        return json.dumps([["close_app", {"app_name": app_name}]])

    # 2. Smart File Creation (FIXED: Generates Content)
    create_match = re.search(r"create (?:a )?file (?:named |called )?([a-zA-Z0-9_\.]+) (?:with|containing|writing) (.+)", cmd)
    if create_match:
        fname = create_match.group(1) 
        raw_prompt = create_match.group(2) 
        
        print(f"✍️ Generating real content for {fname}...")
        try:
            # Step 1: Ask Cloud Brain to generate the answer
            gen_prompt = f"Write the full content for a file named '{fname}'.\nUser Request: '{raw_prompt}'.\nOutput ONLY the file content (code or text). Do not include markdown blocks."
            generated_content = cloud_brain.ask_chatgpt(gen_prompt)
            
            # Step 2: Clean up markdown if present
            if "```" in generated_content:
                generated_content = generated_content.split("```")[1]
                # Remove language tag if present (e.g. "python")
                first_line = generated_content.split('\n')[0].strip()
                if first_line in ["python", "java", "c++", "javascript", "html", "css", "text"]:
                    generated_content = "\n".join(generated_content.split('\n')[1:])
            
            # Step 3: Create the file with the GENERATED content
            return json.dumps([["create_file", {"file_name": fname, "content": generated_content.strip()}]])
            
        except Exception as e:
            print(f"Generation failed: {e}")
            # Fallback to raw text if generation fails
            return json.dumps([["create_file", {"file_name": fname, "content": raw_prompt}]])

    # 3. Smart Code Runner
    # Catches: "Run hello.py"
    run_match = re.search(r"run (?:the )?(?:python )?(?:code |program |script |file )?([a-zA-Z0-9_\.]+)", cmd)
    if run_match:
        fname = run_match.group(1)
        return json.dumps([["run_code", {"file_name": fname}]])

    # ======================================================
    # ✅ 1. QUIZ INTERCEPTOR
    # ======================================================
    if study_brain.QUIZ_MODE_ACTIVE:
        if "stop" in cmd or "quit" in cmd or "end quiz" in cmd:
            study_brain.QUIZ_MODE_ACTIVE = False
            return "Quiz stopped."
        # Treat input as an answer
        return json.dumps([["submit_quiz_answer", {"answer": user_command}]])

    # ======================================================
    # ✅ 2. ACTIVE STUDY CONTEXT (When a book is loaded)
    # ======================================================
    if study_brain.CURRENT_MATERIAL_TEXT:
        if "run" in cmd and ("code" in cmd or "example" in cmd):
            return json.dumps([["run_textbook_code", {}]])
        if "flashcard" in cmd or "flash card" in cmd or "flash" in cmd or "card" in cmd:
            return json.dumps([["generate_flashcards", {}]])
        if "logic" in cmd or "flowlogic" in cmd or "ascii" in cmd:
            return json.dumps([["visualize_logic", {}]])
        if "map" in cmd or "diagram" in cmd:
            return json.dumps([["generate_concept_map", {}]])
        if "interview" in cmd or "inter view" in cmd:
            topic = cmd.replace("interview", "").replace("me", "").replace("on", "").strip() or "this chapter"
            return json.dumps([["start_mock_interview", {"topic": topic}]])

        # Implicit Tutor Questions
        starters = ["what", "how", "why", "explain", "describe", "meaning"]
        if any(cmd.startswith(w) for w in starters) or "this" in cmd:
             return json.dumps([["ask_tutor", {"question": user_command}]])
             
        if any(w in cmd for w in ["stats", "xp", "level", "profile"]):
            return json.dumps([["check_student_stats", {}]])

    # ======================================================
    # ✅ 3. WORK MODE / AUTOMATION
    # ======================================================
    if "work mode" in cmd or "developer mode" in cmd or "start work" in cmd:
        print("⚙️ Activating Developer Routine...")
        try:
            my_skills = {"speak": speak, "open_app": runner_brain.open_app, "close_app": runner_brain.close_app}
            return automation_brain.execute_routine("work", my_skills)
        except Exception as e:
            return f"Error starting routine: {e}"

    # ======================================================
    # ✅ 4. VISION TRIGGER
    # ======================================================
    # ======================================================
    # ✅ 4. VISION TRIGGER (Connected to Moondream)
    # ======================================================
   
    # ======================================================
    # ✅ 5. DEEP EDUCATION TRIGGERS (Restored)
    # ======================================================
    if any(w in cmd for w in ["study mode", "start class", "teach me", "read file", "scan document"]):
        return json.dumps([["load_study_material", {}]])

    if "save notes" in cmd or "class dismissed" in cmd or "end class" in cmd or "notes" in cmd or "save nodes" in cmd:
        return json.dumps([["save_class_notes", {}]])
    
    if "tutor" in cmd or "professor" in cmd:
         q = cmd.replace("tutor", "").replace("professor", "").strip()
         return json.dumps([["ask_tutor", {"question": q}]])

    if "flashcards" in cmd: return json.dumps([["generate_flashcards", {}]])
    if "quiz me" in cmd or "start quiz" in cmd or "startquiz" in cmd or "begin quiz" in cmd or "beginquiz" in cmd or "Grease me." in cmd: return json.dumps([["start_quiz", {}]])
    
    # Socratic Mode
    if "teach me" in cmd or "help me understand" in cmd:
         q = cmd.replace("teach me", "").replace("help me understand", "").strip()
         return json.dumps([["ask_tutor", {"question": q, "mode": "socratic"}]])
    
    if "run code" in cmd and ("book" in cmd or "pdf" in cmd):
        return json.dumps([["run_textbook_code", {}]])
    
    if "podcast" in cmd or "audio mode" in cmd or "podcost" in cmd or "padcast" in cmd:
        return json.dumps([["ask_tutor", {"question": "Convert the current text into a fun, energetic 2-minute podcast script."}]])

    # ======================================================
    # ✅ 6. INTERVIEW, VISUALIZE, EXAM, SCHEDULE
    # ======================================================
    if "interview me" in cmd:
        topic = cmd.replace("interview me", "").strip() or "coding"
        return json.dumps([["start_mock_interview", {"topic": topic}]])

    if "visualize" in cmd or "diagram" in cmd: return json.dumps([["visualize_logic", {}]])

    if "convert code" in cmd:
        lang = "Python"
        if "java" in cmd: lang = "Java"
        elif "c++" in cmd: lang = "C++"
        return json.dumps([["refactor_code", {"language": lang}]])
    
    if "exam" in cmd or "generate an exam" in cmd or "start exam" in cmd: return json.dumps([["generate_exam", {"difficulty": "hard"}]])
    if "schedule" in cmd: return json.dumps([["create_study_schedule", {"days": 3}]])

    if "video" in cmd or "youtube" in cmd:
        concept = cmd.replace("video", "").replace("youtube", "").strip() or "this topic"
        return json.dumps([["find_video_explanation", {"concept": concept}]])
    
    if "map" in cmd or "chart" in cmd: return json.dumps([["generate_concept_map", {}]])
    if "my level" in cmd or "stats" in cmd: return json.dumps([["check_student_stats", {}]])

    if "explain like i'm 5" in cmd or "feynman" in cmd:
        c = cmd.replace("explain", "").replace("like i'm 5", "").strip()
        return json.dumps([["explain_feynman", {"concept": c}]])

    if "homework" in cmd or "assignment" in cmd: return json.dumps([["give_assignment", {}]])

    if "grade" in cmd or "review" in cmd:
        if ":" in cmd:
            return json.dumps([["grade_work", {"submission": cmd.split(":")[1].strip()}]])
        return json.dumps([["grade_work", {"submission": ""}]]) # Will ask user for input

    if "organize" in cmd or "clean up" in cmd: return json.dumps([["organize_files", {}]])

    if "focus" in cmd or "pomodoro" in cmd:
        return json.dumps([["start_pomodoro", {"minutes": 25}]])

    # ======================================================
    # ✅ 7. CONTEXT AWARE ("This Chapter")
    # ======================================================
    study_context_words = ["this chapter", "this document", "this file", "the text"]
    if any(w in cmd for w in study_context_words):
        return json.dumps([["ask_tutor", {"question": user_command}]])

    # ======================================================
    # ✅ 8. CLOUD SUPER-ROUTER (Writing & Coding)
    # ======================================================
    cloud_keywords = [
        "write", "draft", "compose", "create", "generate", "make a",
        "essay", "poem", "story", "article", "letter", "script",
        "explain", "describe", "what is", "who is", "how to", "why is",
        "code", "python", "program", "debug", "math", "solve", "calculate"
    ]
    
    # Only go to cloud if it's NOT an email/whatsapp command we missed
    if any(w in cmd for w in cloud_keywords) and "email" not in cmd and "whatsapp" not in cmd:
        print("🚀 Routing to CLOUD...")
        return cloud_brain.ask_chatgpt(user_command)

    # ======================================================
    # ✅ 9. SYSTEM REFLEXES
    # ======================================================
    if "clean" in cmd and "system" in cmd: return json.dumps([["clean_system", {}]])
    if "system" in cmd and "health" in cmd: return json.dumps([["check_system_health", {}]])
    if "volume" in cmd: 
        try:
             l = int(''.join(filter(str.isdigit, cmd)))
             return json.dumps([["set_volume", {"level": l}]])
        except: pass

    # ======================================================
    # ✅ 10. STANDARD REFLEXES
    # ======================================================
    if any(w in cmd for w in ["introduce", "meet"]): return '[["introduce_person", {}]]'
    if "time" in cmd: return '[["get_time_date", {"info_type": "time"}]]'

    # ======================================================

    # ======================================================
    # ======================================================
    # ✅ 11. LOCAL APPS (WhatsApp Routing - Fixed)
    # ======================================================
    # --- WHATSAPP ---
    if "whatsapp" in cmd:
        if any(w in cmd for w in ["check", "unread"]): return json.dumps([["check_messages", {}]])
        if "read" in cmd: return json.dumps([["read_chat", {"contact_name": "unknown"}]])
        
        # Media Keywords (File, Photo, Location)
        media_keywords = ["file", "image", "photo", "video", "document", "picture", "fire"]
        if any(w in cmd for w in media_keywords):
             name = "unknown"
             if " to " in cmd:
                 try: name = cmd.split(" to ")[1].split(" on ")[0].strip()
                 except: pass
             return json.dumps([["whatsapp_media", {"contact_name": name, "media_type": "file"}]])
             
        if any(w in cmd for w in ["location", "map", "gps"]):
             return json.dumps([["whatsapp_media", {"contact_name": "unknown", "media_type": "location"}]])

        if "send" in cmd: 
            return json.dumps([["send_whatsapp", {"contact_name": "unknown", "message": "Hello"}]])
        
    # --- EMAIL ---
    if "email" in cmd:
        # 1. Check Inbox
        if any(w in cmd for w in ["check", "unread", "new"]): 
            return json.dumps([["check_email", {}]])
            
        # 2. Read Specific Email
        if "read" in cmd: 
            # Extract name: "Read email from CodeRed" -> "CodeRed"
            name = "unknown"
            if " from " in cmd:
                try: name = cmd.split(" from ")[1].strip()
                except: pass
            return json.dumps([["read_email", {"keyword": name}]])
            
        # 3. Send/Reply
        if "reply" in cmd or "replay" in cmd or "e-mail" in cmd: return json.dumps([["reply_email", {"keyword": "unknown", "topic": "general"}]])
        if "send" in cmd: return json.dumps([["send_email", {"topic": "General"}]])

    # --- WHATSAPP ---
            
        # 3. Send Email (Routing to Tool)
        if "send" in cmd: 
            # Try to grab topic
            topic = "General"
            if "about" in cmd:
                 topic = cmd.split("about")[1].strip()
            return json.dumps([["send_email", {"topic": topic}]])
            
        # 4. Reply
        if "reply" in cmd:
             return json.dumps([["reply_email", {"keyword": "unknown", "topic": "general"}]])

    # ======================================================
    # ✅ 12. FALLBACK (Chat / Memory)
    # ======================================================
    found_memories = memory_brain.retrieve_memory(user_command, n_results=1)
    context_text = f"RELEVANT MEMORY: {found_memories[0]}" if found_memories else ""

    # Return standard chat response
    return cloud_brain.ask_chatgpt(f"System: You are Tara. Be helpful. User: {user_command}\n{context_text}")
    # 🔥 UPDATED PROMPT: Forces JSON for tools
    system_prompt = f"""
    You are Tara, an AI Assistant.
    TOOLS: {json.dumps(TARA_TOOLS)}
    {context_text}
    
    RULES:
    1. If the user wants to open/close/check something, output strict JSON.
       Example: [["open_app", {{"app_name": "notepad"}}]]
    2. Otherwise, reply in plain English.
    """
    
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_command}]
    
    
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.1, "num_ctx": 2048}},
            timeout=300
        )
        if response.status_code != 200: return None
        content = response.json()["message"]["content"].strip()
        try:
            start = content.find('[')
            end = content.rfind(']') + 1
            if start != -1 and end != -1: return content[start:end]
        except: pass
        return content
    except Exception as e:
        print(f"Local Brain Error: {e}")
        return None
    
# --- GLOBAL SILERO VAD FOR SPEECH DETECTION ---
try:
    torch.set_num_threads(1)
    # Load the VAD model from PyTorch Hub
    vad_model, utils = torch.hub.load(
        repo_or_dir='snakers4/silero-vad',
        model='silero_vad',
        force_reload=False # Set to True to download if needed
    )
    (get_speech_timestamps, save_audio, read_audio, VADIterator, collect_chunks) = utils
    VAD_AVAILABLE = True
    VAD_SAMPLING_RATE = 16000 # VAD models typically use 16000 Hz
except Exception as e:
    print(f"Error loading VAD model: {e}")
    VAD_AVAILABLE = False

from fuzzywuzzy import fuzz, process
import requests   # <--- added for LM Studio connection


# ---------- NEW GLOBALS & HELPERS (insert after imports) ----------
from collections import deque
import os, fnmatch, re, json, webbrowser
from datetime import datetime, timedelta
import os
# Set the number of threads for parallel processing (use half your physical cores)
# Find your CPU core count and set OMP_NUM_THREADS.
# Example: If you have 8 physical cores, set this to 4 or 6.
os.environ["OMP_NUM_THREADS"] = "6" # Experiment with values from 4 to 8
INTRO_RUNNING = False
MIC_LOCK = threading.Lock()

# ---------------- SETTINGS ----------------
TEST_MODE = True  # True = continuous listening, False = wake-word mode
MICROPHONE_ID = 1
COMMAND_RECORD_SECONDS = 5
CONVERSATION_TIMEOUT = 8.0
PORCUPINE_ACCESS_KEY = "cQ9mLFM61d0VfeZGEu+zOTdqX8njXrj66r5nhhMZy4Y25EX9t89W2g=="
VOICE = "en-US-JennyNeural"
MODEL_TYPE = "base"
MEMORY_FILE = "tara_memory.json"

# --- AUDIO / SAMPLE RATE and helpers ---
# Use the MIC device default sample rate if possible (avoids PortAudio errors)
try:
    dev_info = sd.query_devices(MICROPHONE_ID)
    SAMPLE_RATE = int(dev_info.get('default_samplerate', 16000))
except Exception:
    SAMPLE_RATE = 16000  # fallback

# Helper: normalize recorded audio to 1D float32 in [-1,1]
# Helper: normalize recorded audio to 1D float32 in [-1,1]
def normalize_audio(audio):
    """
    Accepts numpy audio array from sounddevice:
    - if dtype is int16 -> convert to float32 / 32768.0
    - if float32 -> clip & replace NaNs/Infs
    Returns 1D float32 numpy array ready for faster_whisper.transcribe
    """
    arr = np.asarray(audio)
    # flatten multi-channel
    if arr.ndim > 1:
        arr = arr.flatten()
    # convert int to float32
    if arr.dtype == np.int16:
        # Normalize int16 explicitly
        arr = arr.astype(np.float32) / 32768.0
    elif arr.dtype == np.int32:
        # Normalize int32 explicitly
        arr = arr.astype(np.float32) / 2147483648.0 # Max value for int32
    else:
        # Ensure it's float32 if it's already floating point
        arr = arr.astype(np.float32)

    # replace invalids and clip
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    arr = np.clip(arr, -1.0, 1.0)
    return arr


# ---- GLOBAL WHISPER SETUP ----
try:
    print("Loading Whisper medium.EN model for maximum accuracy...")
    # 'medium.en' is optimized for English alphabet phonetics, which helps with names.
    whisper_name_model = WhisperModel("medium.en", device="cpu", compute_type="int8")
except Exception as e:
    print(f"Error loading model: {e}")
    exit()

        
# Mode management
MODE = "friendly"
LAST_LLM_CONTEXT = deque(maxlen=3)  # store last (user, assistant) pairs

# Optional fuzzy matcher
try:
    from thefuzz import process as fuzzy_process
    FUZZY_AVAILABLE = True
except Exception:
    FUZZY_AVAILABLE = False

APP_CORRECTIONS = {
    "node bed": "notepad",
    "north pad": "notepad",
    "note pad": "notepad",
    "not bad": "notepad",
    "nodepad": "notepad",
    "nodepad++": "notepad++"
}

# ---------------- QUERY CORRECTION MAP ----------------
QUERY_CORRECTIONS = {
    "idf": "ada",
    "ida": "ada",
    "ada file": "ada file",
    "idf file": "ada file",
    "idaf": "ada",
    "adf": "ada"
}


# ---- Voice yes/no confirmation ----
def confirm_action(prompt="Are you sure? Please say yes or no."):
    speak(prompt)
    try:
        samples = int(3 * 16000)
        with MIC_LOCK:
            audio = sd.rec(samples, samplerate=16000, channels=1, dtype="float32", device=MICROPHONE_ID)
            sd.wait()
        audio = audio.flatten()
        segments, _ = model.transcribe(audio, language="en")
        text = "".join(seg.text for seg in segments).lower()
        CURRENT_INPUT_MODE = "voice"

        return any(w in text for w in ["yes","yeah","yup","sure","yep","correct","right"])

    except Exception as e:
        print(f"[confirm_action] Error: {e}")
        return False

# ---- Natural reminder parser ----
def parse_natural_reminder(command_lc):
    now = datetime.now()

    # Handle "in 10 minutes"
    m = re.search(r"remind me to (.+) in (\d+)\s*minutes?", command_lc)
    if m:
        task, mins = m.groups()
        return task.strip(), now + timedelta(minutes=int(mins))

    # Handle "tomorrow at 8 PM" or "tomorrow at 8 p.m."
    m = re.search(r"remind me to (.+) tomorrow at (\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?", command_lc)
    if m:
        task, hh, mm, ampm = m.groups(); hh = int(hh); mm = int(mm) if mm else 0
        if ampm and "p" in ampm and hh != 12: hh += 12
        tomorrow = (now + timedelta(days=1)).replace(hour=hh, minute=mm, second=0, microsecond=0)
        return task.strip(), tomorrow

    # Handle "at 8 PM" or "at 8 p.m."
    m = re.search(r"remind me to (.+) at (\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?", command_lc)
    if m:
        task, hh, mm, ampm = m.groups(); hh = int(hh); mm = int(mm) if mm else 0
        if ampm and "p" in ampm and hh != 12: hh += 12
        when = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if when <= now:
            when += timedelta(days=1)
        return task.strip(), when

    return None, None


# ---- File search ----
def find_local_files(name_query, max_results=5):
    home=os.path.expanduser("~"); hits=[]
    for root,_,files in os.walk(home):
        for f in files:
            if name_query.lower() in f.lower():
                hits.append(os.path.join(root,f))
                if len(hits)>=max_results: return hits
    return hits
# ---------------- FUZZY CONTACT SEARCH ----------------
def fuzzy_find_contact(spoken_name):
    """
    Finds the closest matching contact name from contacts.json
    using Fuzzy Logic (e.g., 'Touseef' -> 'Thouseef').
    """
    try:
        # 1. Load Contacts
        if os.path.exists("contacts.json"):
            with open("contacts.json", "r") as f:
                data = json.load(f)
                # keys are the names, values are numbers/emails
                contact_names = list(data.keys()) 
        else:
            return None, 0

        # 2. Use RapidFuzz to find best match
        from rapidfuzz import process, fuzz
        match, score, _ = process.extractOne(spoken_name, contact_names, scorer=fuzz.ratio)
        
        return match, score
    except Exception as e:
        print(f"Fuzzy Contact Error: {e}")
        return None, 0
# ---- Website opener ----
def open_website(site):
    site=site.strip().lower().replace(" ","")
    sites={"youtube":"https://youtube.com","github":"https://github.com","google":"https://google.com"}
    url=sites.get(site,f"https://{site}.com")
    speak(f"Opening {site} in browser..."); webbrowser.open(url)

# ---- Context LLM query ----
def llm_query_with_context(prompt):
    """Send prompt to local Ollama model and maintain 3-step context."""
    try:
        if "query_local_llm" in globals():
            reply = query_local_llm(prompt)
        else:
            reply = "Local model function not found."

        # store context for better continuity
        LAST_LLM_CONTEXT.append((prompt, reply))
        return reply

    except Exception as e:
        print(f"[llm_query_with_context] Error: {e}")
        return "Sorry partner, local LLM is unavailable right now."


# ---- Simple fact learner ----
def learn_short_fact(command_lc):
    # Accept both "remember that..." and "remember my..."
    m = re.search(r"remember (?:that )?(.+?) (?:is|are|as) (.+)", command_lc)
    if m:
        subj, val = m.groups()
        fact = f"{subj.strip()} -> {val.strip()}"
        CONTEXT_MEMORY.append({
            "user": f"Remember {fact}",
            "assistant": "Fact stored",
            "time": datetime.now().isoformat()
        })
        with open(MEMORY_FILE, "w") as f:
            json.dump(list(CONTEXT_MEMORY), f, default=str)
        speak(f"Okay partner, I’ll remember that {subj.strip()} is {val.strip()}.")
        return True
    return False


# ---- Mode setter ----
def set_mode_from_command(command_lc):
    global MODE
    if any(w in command_lc for w in ["serious mode", "seriously mode", "set to serious"]):
        MODE = "serious"
        speak("Okay, switching to serious mode, partner.")
        return True
    if any(w in command_lc for w in ["friendly mode", "normal mode", "casual mode"]):
        MODE = "friendly"
        speak("Alright, back to friendly mode.")
        return True
    if any(w in command_lc for w in ["study mode", "focus mode", "learning mode"]):
        MODE = "study"
        speak("Study mode activated — let’s learn something new, partner.")
        return True
    return False




# ---------------- PERSONALITY & EMOTION CONTEXT ----------------
TARA_PERSONALITY = {
    "name": "Tara",
    "mood": "neutral",
    "traits": [
        "kind", "empathetic", "intelligent", "supportive", "playful"
    ],
    "style": "calm, friendly, slightly informal",
    "greetings": [
        "Hey partner! I’m here.",
        "Hello! Feeling great today.",
        "Hi there, let’s do something awesome!"
    ]
}

def tara_personality_response(user_input, lm_reply):
    """Blend model output with Tara's emotional and personality layer."""
    # Simple emotion adaptation based on keywords
    emotion_keywords = {
        "sad": "compassionate",
        "angry": "calming",
        "happy": "cheerful",
        "tired": "encouraging"
    }
    mood = "neutral"
    for key, mood_type in emotion_keywords.items():
        if key in user_input.lower():
            mood = mood_type
            break

    tone_prefix = {
        "neutral": "🙂",
        "compassionate": "💛",
        "calming": "🌿",
        "cheerful": "😄",
        "encouraging": "💪"
    }

    emoji = tone_prefix.get(mood, "🙂")
    styled = f"{emoji} {TARA_PERSONALITY['name']}: {lm_reply}"
    return styled



# ---------------- MEMORY ----------------
CONTEXT_MEMORY = deque(maxlen=20)
if os.path.exists(MEMORY_FILE):
    try:
        with open(MEMORY_FILE, "r") as f:
            CONTEXT_MEMORY = deque(json.load(f), maxlen=100)
    except Exception as e:
        print(f"Error loading memory file: {e}")
        CONTEXT_MEMORY = deque(maxlen=100)

REMINDERS = []

# ---------------- FACE & EMOTION ----------------
face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
try:
    emotion_model = load_model("fer2013_mini_XCEPTION.102-0.66.hdf5", compile=False)
    emotion_labels = ['Angry','Disgust','Fear','Happy','Sad','Surprise','Neutral']
    emotion_emojis = {'Angry':'😠','Disgust':'🤢','Fear':'😨','Happy':'😃','Sad':'😢','Surprise':'😮','Neutral':'😐'}
except Exception as e:
    print(f"Error loading emotion model: {e}")
    exit()
if not os.path.exists('faces'): os.makedirs('faces')

# ---------------- PORCUPINE ----------------
# ---------------- PORCUPINE (BLOCKED) ----------------
porcupine_handle = None
print("⚠️ Porcupine wake-word engine is BLOCKED")


# ---------------- WHISPER ----------------
try:
    # New Polyglot Line (Supports Tamil, Kannada, Hindi, etc.)
    print("Loading Polyglot Ear (Multi-Language)...")
    model = WhisperModel("base", device="cpu", compute_type="int8")
except Exception as e:
    print(f"Error loading Whisper model: {e}")
    exit()



# ---------------- OLLAMA LOCAL MODEL CONNECTION ----------------
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:1.5b"   # 🔹 Change this to "phi3:mini" or "llama3.2:1b" when needed

def query_local_llm(prompt):
    """
    Connects Tara to the local Ollama model via REST API.
    Works with TinyLlama, Phi-3, or any other Ollama-supported model.
    """
    try:
        print(f"[TARA → Ollama] Sending: {prompt}")
        response = requests.post(
            OLLAMA_URL,
            headers={"Content-Type": "application/json"},
            json={
                "model": OLLAMA_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        data = response.json()

        # Handle both Ollama formats (depending on version)
        if "message" in data:
            message = data["message"]["content"]
        elif "choices" in data and data["choices"]:
            message = data["choices"][0]["message"]["content"]
        else:
            message = "No valid response from model."

        print(f"[Ollama → TARA] {message}")
        return message.strip()

    except requests.exceptions.Timeout:
        print("Error: Ollama took too long to respond.")
        return "Sorry partner, my local brain was too slow this time."
    except Exception as e:
        print(f"Error connecting to Ollama: {e}")
        return "Sorry partner, I couldn’t reach my local brain right now."


# ---------------- LOCAL AI SEARCH ----------------
def search_with_lm(query):
    """
    Tara uses the local LLM (via Ollama) to search or explain things.
    Applies correction map before sending query.
    """
    speak(f"Searching locally for '{query}'...")

    try:
        # 🔹 Auto-fix commonly misheard keywords before LLM
        q_lower = query.lower()
        for wrong, correct in QUERY_CORRECTIONS.items():
            if wrong in q_lower:
                q_lower = q_lower.replace(wrong, correct)

        corrected_query = q_lower

        # 🔹 Ask local LLM
        result = query_local_llm(corrected_query)

        # 🔹 Apply Tara's personality
        result = tara_personality_response(corrected_query, result)

        speak(result)
        return result

    except Exception as e:
        print(f"[Search error] {e}")
        speak("Sorry partner, I couldn't get any info right now.")
        return "No response"

# ---------------- SPEECH ----------------
from gtts import gTTS
from playsound import playsound
import os
import uuid
import threading


if MIC_LOCK.locked():
    try:
        MIC_LOCK.release()
    except:
        pass

import subprocess # Ensure this is imported at the top

import sounddevice as sd  # Ensure this is imported

import numpy as np  # Needed for volume calculation

import time  # Need this for the timer

def speak(text):
    global ASSISTANT_NAME, IS_SPEAKING
    
    print(f"{ASSISTANT_NAME}: {text}")
    update_ui("SPEAKING", text)

    IS_SPEAKING = True

    # Audio File Setup
    temp_file = "temp_voice.mp3"
    if os.path.exists(temp_file):
        try: os.remove(temp_file)
        except: pass

    # ==========================================
    # 👩 TARA (Human-Like | Interruptible)
    # ==========================================
    if ASSISTANT_NAME == "Tara":
        try:
            # 1. Generate
            tts = gTTS(text=text, lang="en", tld='co.in', slow=False)
            tts.save(temp_file)
            
            # 2. Play
            pygame.mixer.init()
            pygame.mixer.music.load(temp_file)
            pygame.mixer.music.play()
            
            # 🔥 FIX: 1-Second Immunity & Threshold Increase
            start_time = time.time()
            INTERRUPT_THRESHOLD = 50  # Increased from 20 to 50 (Less sensitive to echo)
            
            with sd.InputStream(channels=1, callback=None) as stream:
                while pygame.mixer.music.get_busy():
                    data, _ = stream.read(1024)
                    volume = np.linalg.norm(data) * 10
                    
                    # 🛡️ IMMUNITY SHIELD: Ignore mic for first 1.0 second
                    if time.time() - start_time < 1.0:
                        pygame.time.Clock().tick(10)
                        continue

                    # 3. Check Interruption (Only after 1 second)
                    if volume > INTERRUPT_THRESHOLD:
                        print(f"🛑 Interruption Detected! (Vol: {int(volume)})")
                        pygame.mixer.music.stop()
                        break
                    
                    pygame.time.Clock().tick(10)
            
            pygame.mixer.music.unload()
            pygame.mixer.quit()
            
            if os.path.exists(temp_file): os.remove(temp_file)

        except Exception as e:
            print(f"❌ Tara Error: {e}")

    # ==========================================
    # 🤖 BOLT (Robotic | Blocking)
    # ==========================================
    else:
        try:
            safe_text = text.replace("\n", " ").replace("\r", " ").replace('"', "'")
            vbs_script = f"""
            Set Sapi = CreateObject("SAPI.SpVoice")
            Set Sapi.Voice = Sapi.GetVoices.Item(0)
            Sapi.Rate = 1
            Sapi.Speak "{text}"
            """
            with open("temp_bolt.vbs", "w") as f: f.write(vbs_script)
            subprocess.run(["cscript", "//Nologo", "temp_bolt.vbs"], shell=True)
            if os.path.exists("temp_bolt.vbs"): os.remove("temp_bolt.vbs")
        except: pass

    sd.stop() 
    IS_SPEAKING = False
    update_ui("IDLE", "")

# prevent double speaking
speak_lock = threading.Lock()

def speak_async(text):
    def run():
        with speak_lock:
            speak(text)
    threading.Thread(target=run, daemon=True).start()



def speak_blocking(text):
    """Play TTS synchronously (use inside worker threads where blocking is OK)."""
    # We call speak() which already prints and synthesizes then plays.
    # speak() is synchronous (it uses asyncio.run internally), so this blocks until playback ends.
    speak(text)


# ---------------- MEMORY HELPERS ----------------
def extract_entities_simple(text):
    caps = re.findall(r'\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\b', text)
    filtered = [w for w in caps if w.lower() not in ['thousands','july','october','india','he','she','they']]
    return list(dict.fromkeys(filtered))

def remember_interaction(user_text, assistant_text):
    entities = extract_entities_simple(user_text) + extract_entities_simple(assistant_text)
    CONTEXT_MEMORY.append({
        "user": user_text,
        "assistant": assistant_text,
        "entities": entities,
        "time": datetime.now().isoformat()
    })
    try:
        with open(MEMORY_FILE, "w") as f:
            json.dump(list(CONTEXT_MEMORY), f, default=str)
    except Exception as e:
        print(f"Warning: could not save memory: {e}")

# ---------------- APP MANAGEMENT ----------------
from rapidfuzz import fuzz, process  # make sure this import exists at top

def find_and_launch_app(app_name):
    speak(f"Searching for {app_name}...")

    # 1. Clean up the name
    app_name = app_name.lower().replace(" ", "")
    
    # 2. Check for Common Websites
    WEB_APPS = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "spotify": "https://open.spotify.com",
        "whatsapp": "https://web.whatsapp.com",
        "instagram": "https://www.instagram.com",
        "gmail": "https://mail.google.com",
        "chatgpt": "https://chat.openai.com"
    }
    
    if app_name in WEB_APPS:
        speak(f"Opening {app_name} in browser...")
        webbrowser.open(WEB_APPS[app_name])
        return True

    # 3. Look for local Desktop Apps
    start_menu_paths = [
        os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
        os.path.join(os.environ['PROGRAMDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs')
    ]

    # Gather all apps (store as lowercase -> real_filename map)
    # This fixes the capitalization bug!
    app_map = {} 
    for path in start_menu_paths:
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.endswith(".lnk"):
                    # Key = lowercase name ("blender 4.5"), Value = full path
                    clean_name = file.replace(".lnk", "").lower()
                    full_path = os.path.join(root, file)
                    app_map[clean_name] = full_path

    # Fuzzy match logic
    all_app_names = list(app_map.keys())
    if all_app_names:
        result = process.extractOne(app_name, all_app_names, scorer=fuzz.ratio)
        
        # Threshold 60 allows for loose matches (e.g. "blender" -> "blender 4.5")
        if result and result[1] >= 60:
            best_match_name = result[0]
            best_match_path = app_map[best_match_name]
            
            speak(f"Opening {best_match_name}...")
            
            try:
                os.startfile(best_match_path)
                return True
            except Exception as e:
                print(f"Error launching file: {e}")

    # 4. Final Fallback (Only use this for system commands like 'notepad' or 'calc')
    try: 
        # Only try direct command if fuzzy match completely failed
        print(f"Attempting direct command: {app_name}")
        os.system(f"start {app_name}")
        return True
    except:
        speak(f"I couldn't find an app named {app_name}.")
        return False


from rapidfuzz import fuzz, process

def find_and_close_app(app_name):
    speak(f"Trying to close {app_name}...")

    # Known apps (expand as needed)
    KNOWN = [
        "notepad", "notepad++", "chrome", "excel", "word", "paint",
        "calculator", "vlc", "spotify", "edge", "powerpoint"
    ]

    # Fuzzy match the spoken name
    best_match, score = process.extractOne(app_name, KNOWN, scorer=fuzz.ratio)

    if score >= 70:
        app_name = best_match
        speak(f"I think you meant {app_name}, partner.")

    # Now close process
    closed_any = False
    for proc in psutil.process_iter(['pid', 'name']):
        if app_name.lower() in proc.info['name'].lower():
            try:
                psutil.Process(proc.info['pid']).terminate()
                closed_any = True
            except: pass

    if closed_any:
        speak(f"Successfully closed {app_name}.")
        return True

    speak(f"I could not find any running app named {app_name}.")
    return False


def correct_app_name(app_name, known_apps):
    """
    Uses fuzzy string matching to find the closest app name.
    known_apps: list of common or installed app names.
    Returns the most similar one if similarity > 70%.
    """
    match, score = process.extractOne(app_name, known_apps, scorer=fuzz.ratio)
    if score >= 70:
        print(f"[Fuzzy match] '{app_name}' corrected to '{match}' ({score}%)")
        return match
    return app_name

from PIL import Image, ImageDraw, ImageFont  # <--- Make sure these are imported at the top
# ==============================================================================
#  FULL CORRECTED BLOCK: Name Capture & Introduce Person
# ==============================================================================

def capture_name_whisper(seconds=3, mode="name"):
    """
    Robust audio capture using VAD (Voice Activity Detection).
    - Stops recording exactly when speech ends.
    - Uses specific prompts for Name vs Confirmation vs Spelling.
    """
    if not VAD_AVAILABLE:
        print("[VAD Fallback] VAD not available.")
        return ""

    # VAD Setup
    vad_samplerate = VAD_SAMPLING_RATE
    vad_chunk_size = int(vad_samplerate * 0.032)
    max_speech_samples = int(vad_samplerate * seconds)
    
    stream = None
    try:
        stream = sd.InputStream(
            samplerate=vad_samplerate,
            channels=1,
            dtype='int16', 
            blocksize=vad_chunk_size,
            device=MICROPHONE_ID
        )
        stream.start()

        print(f"VAD: Listening ({mode})...")
        speech_detected = False
        speech_chunks = []
        silence_counter = 0 
        SILENCE_THRESHOLD = 15 # ~0.5 seconds of silence stops recording
        
        # Buffer to catch the start of words (prevent cutting off first letter)
        startup_buffer = [] 
        
        while len(speech_chunks) < max_speech_samples:
            chunk, overflowed = stream.read(vad_chunk_size)
            chunk_tensor = torch.from_numpy(chunk.flatten()).float() / 32768.0

            with torch.no_grad(): 
                speech_prob = vad_model(chunk_tensor, vad_samplerate).item()

            # Sensitivity threshold
            threshold = 0.6 if mode == "spelling" else 0.7

            if speech_prob > threshold:
                speech_detected = True
                silence_counter = 0 

            if speech_detected:
                speech_chunks.append(chunk)
                if speech_prob < 0.3:
                    silence_counter += 1
                else:
                    silence_counter = 0

                if len(speech_chunks) > 5 and silence_counter >= SILENCE_THRESHOLD:
                    break 
            else:
                # Keep a small rolling buffer before speech starts
                startup_buffer.append(chunk)
                if len(startup_buffer) > 5:
                    startup_buffer.pop(0)

        stream.stop()
        stream.close()

        if not speech_detected or len(speech_chunks) < 8:
            return ""

        # Prepend buffer to ensure start of word is captured
        full_audio = startup_buffer + speech_chunks
        audio_int16 = np.concatenate(full_audio, axis=0)
        audio_float32 = audio_int16.astype(np.float32) / 32768.0
        wav = np.ascontiguousarray(audio_float32.flatten())
        
        # --- SMART CONTEXT PROMPTS ---
        if mode == "name":
            # Diverse list to prime the model for Indian/International names
            prompt = "List of names: Mohammed, Thouseef, Rahul, Priya, Joseph, Mary, Arjun, Zara, Anthony, Lakshmi,priyanka,sathvik,pawan,aqib,pradisha,neha,nabeeha,faisal, Ismail, Sarah, Aditi."
        elif mode == "confirm":
            prompt = "Yes, no, yeah, nope, correct, right." 
        elif mode == "spelling":
            # Force model to recognize sequence of letters
            prompt = "The spelling is: A B C D E F G H I J K L M N O P Q R S T U V W X Y Z."
        else:
            prompt = ""
        # -----------------------------
        
        segments, _ = whisper_name_model.transcribe(
            wav, 
            language="en",
            initial_prompt=prompt, 
            no_speech_threshold=0.45 
        )
        
        raw = " ".join(seg.text for seg in segments).strip()
        
        # Spelling Mode: Return raw text (don't filter)
        if mode == "spelling":
            return raw

        # Standard Mode: Filter for noise
        raw = raw.lower()
        raw = re.sub(r"[^a-z ]", "", raw)
        
        noise = {
            "my", "name", "is", "i", "am", "the", "this", "that", "okay", 
            "hey", "hi", "please", "it's", "its", "you", "no", "yes", 
            "what", "a", "of", "and", "or", "to", "at", "me", "so"
        }
        words = [w for w in raw.split() if w not in noise and len(w) > 1] 
        
        if not words:
            raw_words = [w for w in raw.split() if len(w) > 1]
            if raw_words: return raw_words[-1].capitalize()
            return ""

        return words[-1].capitalize()
        
    except Exception as e:
        print(f"[WhisperNameError] {e}")
        if stream: stream.close()
        return ""
    

def save_face_data(face_img, name_str):
        if face_img is not None:
            if not os.path.exists("faces"): os.makedirs("faces")
            filename = f"faces/{name_str}.jpg"
            cv2.imwrite(filename, face_img)
            print(f"[Success] Saved {filename}")
            
            memory_brain.store_memory(f"I met a new friend named {name_str}.")
            speak_async(f"Nice to meet you, {name_str}. I've memorized your face.")
        else:
            speak_async(f"Nice to meet you, {name_str}, but I didn't see your face clearly.")

def introduce_person():
    """
    Smart Focus + Memory Integration.
    """
    # --- HELPER: Draw Emoji ---
    def draw_procedural_emoji(img, emotion, x, y, size=40):
        cv2.circle(img, (x, y), size, (0, 255, 255), -1)
        cv2.circle(img, (x, y), size, (0, 200, 200), 2)
        eye_off_x = int(size*0.35); eye_off_y = int(size*0.25); eye_rad = int(size*0.12)
        cv2.circle(img, (x-eye_off_x, y-eye_off_y), eye_rad, (0,0,0), -1)
        cv2.circle(img, (x+eye_off_x, y-eye_off_y), eye_rad, (0,0,0), -1)
        m_y = y + int(size*0.15); m_w = int(size*0.5)
        if emotion in ['Happy', 'Happy :)']: 
            cv2.ellipse(img, (x, m_y), (m_w, int(size*0.3)), 0, 0, 180, (0,0,0), 3)
        elif emotion in ['Sad', 'Sad :(', 'Fear']: 
            m_y = y + int(size*0.4); cv2.ellipse(img, (x, m_y), (m_w, int(size*0.3)), 0, 180, 360, (0,0,0), 3)
        elif emotion in ['Surprise']: 
            cv2.circle(img, (x, m_y+5), int(size*0.25), (0,0,0), 3)
        else: 
            cv2.line(img, (x-m_w, m_y+10), (x+m_w, m_y+10), (0,0,0), 3)


    def worker():
        global INTRO_RUNNING
        INTRO_RUNNING = True
        
        # 1. TELL GUI TO RELEASE CAMERA
        print("[Camera] Requesting access from GUI...")
        update_ui("CAMERA_BUSY", "I need the camera for a moment...")
        
        # 2. WAIT FOR RELEASE
        time.sleep(3.0) 
        
        cap = None
        try:
            # 3. RETRY LOOP with DIRECTSHOW (The Fix)
            for i in range(3):
                print(f"[Camera] Attempt {i+1} to connect...")
                
                # 🔥 CRITICAL FIX: Add cv2.CAP_DSHOW
                cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                
                if cap.isOpened():
                    # Warm up the camera with a dummy read
                    ret, _ = cap.read()
                    if ret:
                        print("[Camera] Success! Stream is active.")
                        break
                    else:
                        print("[Camera] Opened but frame read failed.")
                        cap.release()
                
                time.sleep(1.5)
            
            if cap is None or not cap.isOpened():
                speak_async("I cannot access the camera. Please check if another app is using it.")
                update_ui("IDLE", "Camera Error")
                return

            # Set Resolution
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            
            speak_blocking("Alright partner — let them look at the camera. No rush.")

            start_time = time.time()
            saved_face = None
            last_frame = None
            
            # --- PHASE 1: Detection Loop ---
            while True:
                ret, frame = cap.read()
                if not ret: 
                    print("[Camera] Frame read failed mid-stream!")
                    break
                    
                frame = cv2.flip(frame, 1) 
                last_frame = frame.copy()
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.3, 5)

                if len(faces) > 0:
                    largest_face = max(faces, key=lambda rect: rect[2] * rect[3])
                    (x, y, w, h) = largest_face
                    pad = int(w * 0.2)
                    y1 = max(0, y-pad); y2 = min(frame.shape[0], y+h+pad)
                    x1 = max(0, x-pad); x2 = min(frame.shape[1], x+w+pad)
                    saved_face = frame[y1:y2, x1:x2].copy()
                    cv2.rectangle(frame,(x,y),(x+w,y+h),(0,255,0),2)

                cv2.imshow("Tara meeting someone", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'): break
                if time.time() - start_time > 20: break 

            # --- PHASE 2: Name & Save ---
            if last_frame is not None:
                cv2.imshow("Tara meeting someone", last_frame)
                cv2.waitKey(1)

            speak_blocking("May I know your name?")
            person_name = capture_name_whisper(4, mode="name")
            
            if person_name:
                speak_blocking(f"Did you say {person_name}?")
                confirm = capture_name_whisper(4.0, mode="confirm")
                confirm = confirm.lower().strip() if confirm else ""

                # 1. IF NAME IS CORRECT
                if "yes" in confirm or "right" in confirm or "yeah" in confirm:
                    if saved_face is not None:
                        if not os.path.exists("faces"): os.makedirs("faces")
                        filename = f"faces/{person_name}.jpg"
                        cv2.imwrite(filename, saved_face)
                        memory_brain.store_memory(f"I met a new friend named {person_name}.")
                        speak_async(f"I have memorized your face, {person_name}.")
                    else:
                        speak_async("I didn't catch a clear face, but nice to meet you.")

                # 2. 🔥 NEW: IF NAME IS WRONG -> ASK FOR SPELLING
                elif "no" in confirm or "wrong" in confirm:
                    speak_blocking("My apologies. Please spell your name for me.")
                    
                    # Capture spelling (raw letters)
                    spelled_name = capture_name_whisper(10.0, mode="spelling")
                    
                    # Clean up spelling (remove spaces "T A R A" -> "Tara")
                    final_name = spelled_name.replace(" ", "").replace("-", "").capitalize()
                    
                    if len(final_name) > 2:
                        speak_blocking(f"Got it. {final_name}.")
                        
                        if saved_face is not None:
                            if not os.path.exists("faces"): os.makedirs("faces")
                            filename = f"faces/{final_name}.jpg"
                            cv2.imwrite(filename, saved_face)
                            memory_brain.store_memory(f"I met a new friend named {final_name}.")
                            speak_async(f"I have memorized your face, {final_name}.")
                    else:
                        speak_async("I couldn't catch the spelling. Let's try later.")

                else:
                    speak_async("Please say yes or no.")

            else:
                speak_async("I didn't catch that name.")

        except Exception as e: 
            print(f"[Critical Camera Error] {e}")
            speak_async("Something went wrong with my vision.")
            
        finally: 
            INTRO_RUNNING = False
            if cap: cap.release()
            cv2.destroyAllWindows()
            
            # 4. GIVE CAMERA BACK TO GUI
            time.sleep(2.0) # Wait 2s to ensure driver is free
            update_ui("IDLE", "")

    threading.Thread(target=worker, daemon=True).start()



from fuzzywuzzy import fuzz, process
import json
import os
from datetime import datetime

KNOWN_APPS_FILE = "known_apps.json"

# ---------------- APP MEMORY ----------------
def load_known_apps():
    if os.path.exists(KNOWN_APPS_FILE):
        try:
            with open(KNOWN_APPS_FILE, "r") as f:
                return json.load(f)
        except:
            return []
    return [
        "notepad", "chrome", "excel", "word", "paint", "calculator",
        "vlc", "spotify", "edge", "powerpoint", "discord", "steam", "whatsapp"
    ]

def save_known_apps(apps):
    try:
        with open(KNOWN_APPS_FILE, "w") as f:
            json.dump(apps, f)
    except Exception as e:
        print(f"[Save apps error] {e}")

def correct_app_name(app_name, known_apps):
    """Use fuzzy matching to fix misheard app names."""
    match, score = process.extractOne(app_name, known_apps, scorer=fuzz.ratio)
    if score >= 70:
        print(f"[Fuzzy match] '{app_name}' corrected to '{match}' ({score}%)")
        return match
    return app_name

def parse_spoken_email(text):
    """
    Converts spoken text into an email format.
    Ex: "thouseef at gmail dot com" -> "thouseef@gmail.com"
    """
    if not text: return ""
    
    # 1. Lowercase and strip
    clean = text.lower().strip()
    
    # 2. Replace common spoken symbols
    clean = clean.replace(" at ", "@").replace(" dot ", ".").replace(" ", "")
    
    # 3. Handle specific edge cases (like "gmail com" -> "gmail.com")
    if "@" in clean and "." not in clean:
        clean = clean.replace("gmail", "gmail.").replace("yahoo", "yahoo.")
        
    # 4. Remove trailing punctuation
    clean = clean.rstrip(".")
    
    return clean

def execute_tool_from_llm(tool_name, args):
    print(f"🔧 Executing Tool: {tool_name}")
    filename = None

    # --- 1. BASIC TOOLS (UNCHANGED) ---
    if tool_name == "open_app":
        find_and_launch_app(args.get("app_name"))
    elif tool_name == "close_app":
        find_and_close_app(args.get("app_name"))
    elif tool_name == "search_web":
        q = args.get("query") if isinstance(args, dict) else str(args)
        open_website(q)
    elif tool_name == "introduce_person":
        introduce_person()
    elif tool_name == "get_time_date":
        now = datetime.now()
        speak(f"It is {now.strftime('%I:%M %p')}")
    # ... inside execute_tool_from_llm ...

    # --- WHATSAPP SUPER-USER SECTION ---
    elif tool_name == "send_whatsapp":
        name_spoken = args.get("contact_name")
        msg = args.get("message")
        
        # 1. FIND CONTACT (Voice -> Fuzzy -> Type Box)
        real_name = contacts_brain.get_email(name_spoken)
        
        if not real_name:
            # Try Fuzzy Match first
            fuzzy_name, score = fuzzy_find_contact(name_spoken)
            if fuzzy_name and score > 60:
                speak(f"Did you mean {fuzzy_name}?")
                with MIC_LOCK: confirm = listen_dynamic(3, 1.0)
                if len(confirm) > 0:
                    text = "".join(s.text for s in model.transcribe(confirm)[0]).lower()
                    if "yes" in text: real_name = fuzzy_name

        # 🔥 THE FIX: If still unknown, POP UP THE TEXT BOX
        if not real_name:
            speak(f"I couldn't find '{name_spoken}'. Please type the name.")
            
            # Open Popup
            real_name = get_gui_input("Enter exact WhatsApp Name:")
            
            if not real_name:
                speak("Operation cancelled.")
                return
                
            # Auto-save for next time
            contacts_brain.save_contact(name_spoken, real_name)
            speak(f"Saved {real_name} to contacts.")

        # 2. GET MESSAGE (Voice -> Type Box)
        if msg == "Hello" or not msg:
            speak("What is the message?")
            with MIC_LOCK: audio = listen_dynamic(8, 2.0)
            
            if len(audio) > 0:
                msg = "".join(s.text for s in model.transcribe(audio)[0]).strip()
            
            # If voice was silent/unclear, Open Popup
            if not msg or len(msg) < 2:
                speak("I didn't catch that. Please type the message.")
                msg = get_gui_input("Enter your message:")
        
        if not msg:
            speak("No message provided.")
            return

        speak(f"Sending to {real_name}...")
        comm_brain.send_whatsapp_message(real_name, msg)

        # 4. Handle Message Content
        if msg == "Hello" or not msg:
            speak("What is the message?")
            with MIC_LOCK: audio = listen_dynamic(8, 2.0)
            if len(audio) > 0:
                msg = "".join(s.text for s in model.transcribe(audio)[0]).strip()
            else:
                msg = "Hello"

        speak(f"Sending message to {real_name}...")
        comm_brain.send_whatsapp_message(real_name, msg)

    elif tool_name == "check_messages":
        speak("Checking your WhatsApp for new messages...")
        unread = comm_brain.read_unread_messages()
        if unread:
            speak(f"You have {len(unread)} new chats.")
            for msg in unread: speak(msg)
        else:
            speak("No new messages.")

    elif tool_name == "read_chat":
        name_spoken = args.get("contact_name")
        real_name = contacts_brain.get_email(name_spoken) or name_spoken
        
        speak(f"Reading chat with {real_name}...")
        msg_text = comm_brain.read_specific_chat(real_name)
        speak(f"{real_name} says: {msg_text}")

    # ... inside execute_tool_from_llm ...
    
    elif tool_name == "whatsapp_media":
        name_spoken = args.get("contact_name")
        m_type = args.get("media_type")
        
        # 1. Resolve Contact
        real_name = contacts_brain.get_email(name_spoken)
        
        if not real_name:
            fuzzy_name, score = fuzzy_find_contact(name_spoken)
            if fuzzy_name and score > 60:
                # (Skip confirm logic for brevity, just assume or ask)
                real_name = fuzzy_name

        # 🔥 If still missing, POP UP INPUT
        if not real_name:
            speak(f"I don't know who '{name_spoken}' is. Please type the name.")
            real_name = get_gui_input("Enter WhatsApp Contact Name:")
            
            if real_name:
                contacts_brain.save_contact(name_spoken, real_name)
            else:
                return

        # 2. Execute
        if m_type == "location":
            speak(f"Sharing location with {real_name}...")
            comm_brain.share_location(real_name)
        elif m_type == "file":
            speak("Select files.")
            f_paths = select_file_safe(allow_multiple=True)
            if f_paths:
                comm_brain.send_whatsapp_file(real_name, f_paths)

    elif tool_name == "whatsapp_call":
        name_spoken = args.get("contact_name")
        is_video = args.get("video", False)
        
        real_name = contacts_brain.get_email(name_spoken) or name_spoken
        
        type_str = "video" if is_video else "voice"
        speak(f"Starting {type_str} call with {real_name}...")
        driver = comm_brain.make_whatsapp_call(real_name, is_video)
        if driver:
            speak("Call started. Press Enter here to end it.")
            input("Press Enter to End Call...")
            driver.quit()

    elif tool_name == "summarize_chat":
        name_spoken = args.get("contact_name")
        real_name = contacts_brain.get_email(name_spoken) or name_spoken
        
        speak(f"Analyzing chat history with {real_name}...")
        history = comm_brain.get_chat_history(real_name)
        
        if history:
            speak("Summarizing conversation...")
            prompt = f"Summarize this WhatsApp chat:\n\n{history}"
            summary = agent_generate(prompt)
            if "{" in summary: 
                try: summary = json.loads(summary).get("summary", summary)
                except: pass
            speak(summary)
        else:
            speak("I couldn't read the history.")
    
    # ... (Keep Email, System, Creator sections below) ...

    # --- 3. SMART EMAIL SYSTEM (FIXED PROMPTS) ---
    elif tool_name == "check_email":
        speak("Checking inbox...")
        emails = email_brain.read_recent_emails()
        if emails and "No new" not in emails[0]:
            speak(f"You have {len(emails)} unread emails.")
            for e in emails: speak(e)
        else: speak("No new emails.")

    elif tool_name == "send_email":
        # 1. 🔥 FIX TOPIC: If topic is missing or "General", ASK FOR IT.
        topic = args.get("topic")
        if not topic or topic.lower() == "general":
            # Check if the user said it in the original command
            # (We don't have the full command here, so we ask)
            topic = get_hybrid_input("What is the email about?")
        
        if not topic: topic = "Important Matter"

        # 2. Get Recipient
        name_or_email = get_hybrid_input("Who is this email for? (Type or Speak)")
        if not name_or_email: return

        # Check contacts
        to_address = contacts_brain.get_email(name_or_email)
        if not to_address:
            to_address = name_or_email

        # 3. Validation Loop
        while not is_valid_email(to_address):
            speak(f"'{to_address}' is not a valid email.")
            to_address = get_hybrid_input("Please type or say the exact email address.")
            if not to_address: return
            to_address = parse_spoken_email(to_address)

        # 4. Drafting (Fixed Prompt to stop "As a professional writer")
        speak(f"Drafting email about {topic}...")
        my_name = "Thouseef"
        
        prompt = f"""
        You are an assistant writing an email for me.
        
        MY DETAILS:
        - Name: {my_name}
        - Topic: {topic}
        - Recipient: {to_address}
        
        INSTRUCTIONS:
        - Write a normal, human email about the topic.
        - Do NOT say "As a professional writer".
        - Do NOT include placeholders like [Recipient Name]. Use "Sir/Madam" if name is unknown.
        - Sign off as {my_name}.
        - Output JSON: {{"subject": "...", "body": "..."}}
        """
        
        email_thought = agent_generate(prompt)
        
        try:
            clean = email_thought.strip()
            if "```" in clean: clean = clean.split("```")[1].replace("json", "").strip()
            draft = json.loads(clean)
            
            subj = draft.get("subject", topic)
            body = draft.get("body", "Content")
            
            print(f"\n📧 DRAFT:\nSubject: {subj}\nBody: {body}\n")
            
            # 5. Confirm & Send
            clean_preview = clean_email_text(body)
            speak(f"Draft ready: {clean_preview[:150]}... Send it?")
            
            confirm = get_hybrid_input("Type 'Send' or Say 'Yes'")
            
            if confirm and ("yes" in confirm.lower() or "send" in confirm.lower()):
                speak("Sending...")
                email_brain.send_email(to_address, subj, body)
                speak("Sent successfully.")
            else:
                speak("Cancelled.")

        except Exception as e:
            print(f"Email Error: {e}")
            speak("I couldn't generate the email.")
            
    elif tool_name == "reply_email":
        from email_brain import LAST_READ_EMAIL

        keyword = args.get("keyword")
        topic = args.get("topic")

        # 1. Decide target email
        if not keyword: keyword = "unknown"

        data = {"found": False}
        if (keyword == "unknown" or "last" in keyword) and LAST_READ_EMAIL:
            speak("Replying to the last email you read.")
            data = {"found": True, "sender": LAST_READ_EMAIL["sender"], "body": LAST_READ_EMAIL["body"]}
        else:
            if keyword != "unknown":
                speak(f"Finding email from {keyword}...")
                data = email_brain.get_email_details(keyword)

        # 2. VALIDATION LOOP (Find the Person)
        while not data.get("found"):
            keyword = get_hybrid_input("I couldn't find that email. Who are we replying to? (Type or Speak)")
            
            if not keyword or keyword.lower() in ["cancel", "stop", "exit", "no"]:
                speak("Cancelled.")
                return

            speak(f"Searching for {keyword}...")
            data = email_brain.get_email_details(keyword)
            
            # Check contacts fallback
            if not data["found"]:
                contact_email = contacts_brain.get_email(keyword)
                if contact_email:
                     data = email_brain.get_email_details(contact_email)

            if not data["found"]:
                speak("Still nothing found.")

        sender_full = data["sender"]
        # 🔥 CLEAN THE INCOMING MAIL FIRST
        # This ensures the AI reads the actual message, not the CSS code.
        clean_incoming_body = clean_email_text(data["body"])

        speak("Reading the mail and drafting a reply...")

        # 3. SMART AUTO-REPLY PROMPT
        # We tell the AI: "Read this mail and decide yourself how to reply."
        prompt = f"""
        You are a smart Personal Assistant named Tara.
        
        INCOMING EMAIL FROM {sender_full}:
        "{clean_incoming_body[:800]}..."
        
        USER'S HINT: "{topic if topic else 'None'}"
        
        INSTRUCTIONS:
        1. ANALYZE the incoming email. What is it asking or saying?
        2. DRAFT A REPLY based on that content.
           - If they ask a question -> Answer it (or say we will check).
           - If they give info -> Acknowledge and say thanks.
           - If 'USER'S HINT' is provided, follow it strictly.
           - If 'USER'S HINT' is 'None', use your best judgment to be helpful.
        3. Sign as Thouseef.
        4. Output strictly JSON: {{ "subject": "...", "body": "..." }}
        """

        try:
            reply_text = agent_generate(prompt)
            if not reply_text: raise Exception("Empty AI response")

            # --- PARSER (Crash Proof) ---
            try:
                start = reply_text.find("{")
                end = reply_text.rfind("}") + 1
                if start != -1 and end != -1:
                    json_str = reply_text[start:end]
                    reply_data = json.loads(json_str)
                    subject = reply_data.get("subject", "Re:")
                    body = reply_data.get("body", "Content error.")
                else:
                    raise ValueError("No JSON found")
            except:
                print("⚠️ JSON recovery mode active.")
                subject = "Re: Reply"
                body = reply_text.replace("```json", "").replace("```", "").strip()

            # 4. Confirm Send (User Review)
            clean_preview = clean_email_text(body)
            speak(f"I drafted this: {clean_preview[:150]}... Send it? (Yes/No)")

            ans = get_hybrid_input("Type 'Send' or Say 'Yes'")

            if ans and ("yes" in ans.lower() or "send" in ans.lower()):
                speak("Sending...")
                email_brain.send_email(sender_full, subject, body)
                speak("Reply sent successfully.")
            else:
                speak("Cancelled.")

        except Exception as e:
            print(f"Reply error: {e}")
            speak("I failed to draft the reply.")

    elif tool_name == "read_email":
        keyword = args.get("keyword")
        speak(f"Looking for email from {keyword}...")
        
        # 1. Main Search
        data = email_brain.get_email_details(keyword)
        
        # 2. Smart Backup (Scan Recent)
        if not data["found"]:
            recent = email_brain.read_recent_emails()
            for r in recent:
                if keyword.lower() in r.lower():
                    # Create a fake data packet from the recent summary
                    data = {"found": True, "body": r, "id": None, "attachments": []}
                    break
        
        # 3. Read Result
        if data["found"]:
            # 🔥 Apply The Nuclear Cleaner
            clean_body = clean_email_text(data['body'])
            
            # If the cleaner deleted EVERYTHING (empty email), warn the user
            if len(clean_body) < 5:
                speak("I found the email, but it seems to be just images or code.")
            else:
                # Read first 300 chars
                speak(f"Here is the email: {clean_body[:300]}")
            
            if data.get("attachments"):
                ans = get_hybrid_input("Download attachments? Yes or No.")
                if ans and "yes" in ans.lower():
                    email_brain.download_attachments(data["id"])
                    speak("Downloaded.")
        else:
            speak(f"I couldn't find any email from {keyword}.")
            
    elif tool_name == "start_quiz":
        # Clear previous history to prevent confusion
        study_brain.QUIZ_MODE_ACTIVE = False 
        speak(study_brain.start_quiz())

    elif tool_name == "submit_quiz_answer":
        # Pass the user's speech to the grading logic
        user_ans = args.get("answer")
        feedback = study_brain.handle_quiz_answer(user_ans)
        speak(feedback)
    elif tool_name == "organize_files":
        speak(study_brain.organize_files())
        
    elif tool_name == "start_pomodoro":
        speak(study_brain.start_pomodoro(args.get("minutes")))
    
    elif tool_name == "give_assignment":
        speak(study_brain.generate_homework())

    elif tool_name == "grade_work":
        # If submission is empty, we might need to ask for input
        work = args.get("submission")
        if not work:
            speak("I'm ready. Paste your code or read your answer now.")
            # Simple input capture (Text input is safer for code)
            work = input("📝 Paste Code/Text here: ")
            
        speak("Grading your submission...")
        result = study_brain.grade_student_work(work)
        print(f"\n{result}\n") # Show grade on screen
        speak("I've put the feedback on your screen.")
    elif tool_name == "check_student_stats":
        speak(study_brain.get_student_stats())

    elif tool_name == "explain_feynman":
        # We can re-use ask_tutor logic but with a special prompt
        prompt = f"Explain '{args.get('concept')}' using the Feynman Technique. Use simple analogies only. No jargon."
        ans = study_brain.ask_tutor(prompt)
        speak(ans)
    
    elif tool_name == "generate_concept_map":
        speak(study_brain.generate_concept_map())
    elif tool_name == "generate_exam":
        speak(study_brain.generate_exam(args.get("difficulty")))
        
    elif tool_name == "create_study_schedule":
        days = args.get("days", 3)
        speak(f"Generating a {days}-day study plan...")
        
        # 1. Generate the text content
        plan_content = study_brain.create_study_schedule(days)
        
        # 2. Save it to a file on the Desktop
        filename = f"Study_Schedule_{days}_Days.txt"
        creator_brain.create_file(filename, plan_content)
        
        # 3. Confirm to user
        speak(f"I have created the file {filename} on your Desktop with your plan.")

    elif tool_name == "find_video_explanation":
        speak(study_brain.find_youtube_explanation(args.get("concept")))

    elif tool_name == "start_mock_interview":
        speak("Setting up the interview room...")
        question = study_brain.start_mock_interview(args.get("topic"))
        speak(question)
        # Note: Your next reply will be handled by the normal 'ask_tutor' or chat flow,
        # which will see the history and continue the roleplay.

    elif tool_name == "visualize_logic":
        speak("Analyzing logic flow...")
        diagram = study_brain.visualize_logic()
        
        # 🔥 FIX: Send the diagram to the GUI (Chat Box)
        # We wrap it in a special tag [DIAGRAM] so the GUI knows to color it.
        formatted_diagram = f"[DIAGRAM]\n{diagram}"
        update_ui("IDLE", formatted_diagram)
        
        speak("I have projected the logic flow on your interface.")

    elif tool_name == "refactor_code":
        lang = args.get("language")
        speak(f"Refactoring code to {lang}...")
        res = study_brain.refactor_code(lang)
        speak("Here is the new code.")
        print(f"\n{res}\n") # Print code to terminal
    
    elif tool_name == "generate_flashcards":
        speak(study_brain.generate_flashcards())

    elif tool_name == "start_quiz":
        speak(study_brain.start_quiz())
        # We need a way to capture quiz answers. 
        # For now, standard chat loop handles it via 'ask_tutor' logic logic or generic chat,
        # but integrating a dedicated quiz loop is advanced. 
        # A simple way: If QUIZ_MODE_ACTIVE is True in study_brain, normal chat answers go to handle_quiz_answer.
    
    elif tool_name == "ask_tutor":
        mode = args.get("mode", "normal")
        # Check if we are in the middle of a quiz
        if study_brain.QUIZ_MODE_ACTIVE:
            ans = study_brain.handle_quiz_answer(args.get("question")) # Treat input as answer
        else:
            ans = study_brain.ask_tutor(args.get("question"), mode)
        speak(ans)

    # --- EDUCATION TOOLS ---
    elif tool_name == "load_study_material":
        speak("Please select the file.")
        f_path = select_file_safe(allow_multiple=False)
        if f_path:
            speak("Scanning material...")
            result = study_brain.load_file(f_path)
            
            # 🔥 NEW: Check for spaced repetition suggestions immediately
            retention_tip = study_brain.check_study_retention()
            
            speak(result)
            if retention_tip:
                speak(retention_tip)

    elif tool_name == "ask_tutor":
        # If the user didn't explicitly say "Tutor", the Cloud Router handles it.
        # But if this tool is called, we use the Study Brain.
        ans = study_brain.ask_tutor(args.get("question"))
        speak(ans)

    elif tool_name == "save_class_notes":
        result = study_brain.save_class_notes()
        speak(result)

    # ... inside execute_tool_from_llm ...
    elif tool_name == "run_textbook_code":
        speak("Scanning document for code...")
        result = study_brain.run_code_from_material()
        speak(result)

    # --- 4. SYSTEM / AUTOMATION / CREATOR / RUNNER (UNCHANGED) ---
    elif tool_name == "check_system_health":
        speak(system_brain.get_system_stats())
    elif tool_name == "clean_system":
        speak(system_brain.clean_temp_files())
    elif tool_name == "power_control":
        system_brain.system_power(args.get("action"))
    elif tool_name == "set_volume":
        if args.get("level"): automation_brain.set_volume(int(args.get("level")))
    elif tool_name == "start_routine":
        my_skills = {"speak": speak, "open_app": find_and_launch_app, "close_app": find_and_close_app}
        speak(automation_brain.execute_routine(args.get("mode_name"), my_skills))


    
    elif tool_name == "run_code":
        fname = args.get("file_name")
        output = runner_brain.run_python_file(fname)
        if "crashed" in output:
            speak("Crashed. Fixing...")
            fix_prompt = f"Fix this python code for {fname}:\n{output}\nJSON keys: file_name, content"
            try:
                fix_data = json.loads(agent_generate(fix_prompt).replace("```json","").replace("```","").strip())
                creator_brain.create_file(fname, fix_data["content"])
                speak(runner_brain.run_python_file(fname))
            except: speak("Fix failed.")
        else: speak(output)
        
    elif tool_name == "create_file":
        speak(creator_brain.create_file(args.get("file_name"), args.get("content")))




def agent_generate(prompt):
    """
    Dedicated function for WRITING content (Emails, Code, etc).
    It forces the AI to output pure JSON content, NO tools.
    """
    print(f"✍️ Generating Content...")
    
    system_prompt = """
    You are a professional Writer and Coder.
    INSTRUCTIONS:
    1. Output ONLY a valid JSON object.
    2. Do NOT use tools. Do NOT return a list.
    3. Just write the requested content.
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.7} # Higher temp for creativity
            },
            timeout=120
        )
        if response.status_code != 200: return None
        return response.json()["message"]["content"].strip()
    except Exception as e:
        print(f"Generation Error: {e}")
        return None

def process_command(command_text):
    # 1. DEFINE GLOBALS
    global LAST_READ_EMAIL, MODE, ASSISTANT_NAME, IS_MUSIC_PLAYING

    command_text = command_text.lower()
    print(f"COMMAND: {command_text}")

    # ======================================================
    # 🗣️ VOICE SWITCHING
    # ======================================================
    if "change voice" in command_text or "switch voice" in command_text:
        if any(w in command_text for w in ["female", "girl", "woman", "tara"]):
            ASSISTANT_NAME = "Tara"
            speak("Voice system restored. I am Tara. How can I help?")
            return
        elif any(w in command_text for w in ["male", "boy", "man", "bolt"]):
            ASSISTANT_NAME = "Bolt"
            speak("Voice system updated. I am Bolt. Ready.")
            return

    # ======================================================
    # 🕌 CULTURAL / RELIGIOUS REFLEXES (Instant Reply)
    # ======================================================
    islamic_phrases = {
        "assalamualaikum": "Walaikum Assalam.",
        "salam": "Walaikum Assalam.",
        "bismillah": "In the name of Allah.",
        "bismillahirrahmanirrahim": "In the name of Allah, the Most Gracious, the Most Merciful.",
        "alhamdulillah": "All praise is due to Allah.",
        "mashallah": "It is as Allah willed.",
        "jazakallah": "Wa iyyakum.",
        "allahu akbar": "Allah is the Greatest.",
        "inshallah": "If Allah wills."
    }
    
    clean_cmd = command_text.replace(" ", "").replace("-", "")
    for phrase, reply in islamic_phrases.items():
        if phrase in clean_cmd:
            speak(reply)
            return

    # ======================================================
    # 🕌 QURAN MODE
    # ======================================================
    if "quran" in command_text:
        if "stop" in command_text:
            speak(quran_brain.stop_quran())
            return

        mode = "continue"
        target = None
        
        if "surah" in command_text or "read" in command_text:
            mode = "specific"
            target = command_text.replace("play", "").replace("read", "").replace("surah", "").replace("quran", "").strip()

        # 1. Download & Prepare
        speak("Fetching Surah...")
        message, file_path = quran_brain.get_surah_file(mode, target)
        
        # 2. Announce (Wait until finished)
        speak(message)
        
        # 3. Play Audio
        if file_path:
            quran_brain.play_audio_file(file_path)
        return

    # ======================================================
    # 👑 LOYALTY MODULE (Who are you?)
    # ======================================================
    if any(w in command_text for w in ["who are you", "introduce yourself"]):
        intro = "I am Tara." if ASSISTANT_NAME == "Tara" else "I am Bolt."
        speak(intro + " Would you like to know about my boss Thouseef?")
        
        # Check for Yes/No answer
        ans = get_hybrid_input("Say 'Yes' or 'No'")
        if ans and ("yes" in ans.lower() or "sure" in ans.lower()):
            speak("Thouseef is my creator and the Commander of this system. He is a visionary BCA student.")
        else:
            speak("Okay, ready for your next command.")
        return

    # ======================================================
    # 👤 GUEST / NAME LOGIC
    # ======================================================
    if "my name is" in command_text or "i am" in command_text:
        name = command_text.replace("my name is", "").replace("i am", "").strip()
        contact_info = contacts_brain.get_email(name)
        
        if contact_info:
            speak(f"Oh, hello {name}! Thouseef has you in his contacts.")
            MODE = "friendly"
        else:
            speak(f"Hello {name}. Nice to meet you.")
        return 

    # ======================================================
    # 🎵 MUSIC TRIGGER
    # ======================================================
    if "play" in command_text and ("music" in command_text or "song" in command_text):
        song = command_text.replace("play", "").replace("music", "").replace("song", "").strip()
        play_music(song)
        return

    if "stop" in command_text and ("music" in command_text or "playing" in command_text):
        IS_MUSIC_PLAYING = False
        speak("Stopping music.")
        import pyautogui
        pyautogui.hotkey('ctrl', 'w') 
        return

    # ======================================================
    # 🧠 MEMORY STORAGE
    # ======================================================
    if command_text.startswith("remember that") or command_text.startswith("remember my"):
        fact = command_text.replace("remember that", "").replace("remember my", "my").strip()
        memory_brain.store_memory(fact)
        speak(f"Okay partner, I've stored that.")
        return

    # ======================================================
    # ☁️ CLOUD BRAIN (The Fallback)
    # ======================================================
    # If no other command matched, ask the AI Brain.
    agent_think(command_text)
    # 2. THINKING
    thought = agent_think(command_text)
    if not thought: return

    # 3. CLEANUP & REPAIR
    cleaned_thought = thought.strip()
    # Remove markdown code blocks if present
    if "```" in cleaned_thought:
        cleaned_thought = cleaned_thought.split("```")[1].replace("json", "").strip()
    
    # Fix "lazy" list formatting (e.g. }{ becomes }, { )
    if re.search(r"\}\s*\{", cleaned_thought):
        cleaned_thought = re.sub(r"\}\s*\{", "}, {", cleaned_thought)
    
    # Ensure it's a list if it looks like a dict
    if cleaned_thought.startswith("{") and not cleaned_thought.startswith("["):
        cleaned_thought = f"[{cleaned_thought}]"

    # 4. ROBUST PARSING
    parsed_data = []
    
    try:
        # Attempt A: Direct Load
        parsed_data = json.loads(cleaned_thought)
    except:
        # Attempt B: Regex Search (Finds JSON blocks hidden in text)
        try:
            matches = re.findall(r'(\[.*?\]|\{.*?\})', cleaned_thought, re.DOTALL)
            for m in matches:
                try:
                    data = json.loads(m)
                    if isinstance(data, list): parsed_data.extend(data)
                    elif isinstance(data, dict): parsed_data.append(data)
                except: pass
        except: pass

    # If parsing failed, just speak the text
    if not parsed_data:
        speak(thought)
        return

    # 5. DEFINE THE HELPER FUNCTION
    def run_action(act):
        tool_name = act.get("tool") or act.get("name") or act.get("function")
        tool_args = act.get("args") or act.get("arguments") or {}

        # --- SMART GUESSING ---
        if not tool_name:
            # Handle "app_name" (Open vs Close)
            if "app_name" in act:
                if any(x in command_text.lower() for x in ["close", "terminate", "exit", "kill"]):
                    tool_name = "close_app"
                else:
                    tool_name = "open_app"
                tool_args = act 

            # Handle "content" -> create_file
            elif "content" in act or ("args" in act and "content" in act["args"]):
                    tool_name = "create_file"
                    if not tool_args: tool_args = act

            # Handle "query" -> search_web
            elif "query" in act or ("args" in act and "query" in act["args"]):
                    tool_name = "search_web"
                    if not tool_args: tool_args = act
            
            # Single Key Fallback
            elif len(act.keys()) == 1 and list(act.keys())[0] in [t["name"] for t in TARA_TOOLS]:
                    tool_name = list(act.keys())[0]
                    tool_args = act[tool_name]

        if tool_name:
            execute_tool_from_llm(tool_name, tool_args)
        else:
            print(f"⚠️ Unknown action format: {act}")

    # 6. EXECUTION LOOP
    try:
        if isinstance(parsed_data, list):
            print(f"⚡ Detected {len(parsed_data)} actions.")
            for action in parsed_data:
                if isinstance(action, dict):
                    run_action(action)
                elif isinstance(action, list) and len(action) == 2:
                    execute_tool_from_llm(action[0], action[1])
                time.sleep(1.0) 

        elif isinstance(parsed_data, dict):
            run_action(parsed_data)
            
    except Exception as e:
        print(f"Execution Error: {e}")
        speak(thought)

# ---------------- REMINDER & MEMORY THREADS ----------------
def reminder_checker_thread():
    while True:
        now = datetime.now()
        remove_list = []
        for r in REMINDERS:
            if now>=r['time']:
                speak(f"Partner, reminder: {r['task']}")
                remove_list.append(r)
        for r in remove_list: REMINDERS.remove(r)
        time.sleep(1)

def memory_autosave_thread():
    while True:
        try:
            with open(MEMORY_FILE,"w") as f:
                json.dump(list(CONTEXT_MEMORY),f,default=str)
        except: pass
        time.sleep(30)


import webbrowser
import subprocess

def open_website(site_name):
    speak(f"Opening {site_name} in browser...")
    urls = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "github": "https://github.com",
        "chatgpt": "https://chat.openai.com"
    }
    if site_name.lower() in urls:
        webbrowser.open(urls[site_name.lower()])
    else:
        webbrowser.open(f"https://www.google.com/search?q={site_name}")

def create_reminder(task, minutes):
    remind_time = datetime.now() + timedelta(minutes=minutes)
    REMINDERS.append({"task": task, "time": remind_time})
    speak(f"Got it! I’ll remind you to {task} in {minutes} minutes, partner.")

def check_system_usage():
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory().percent
    speak(f"System check complete. CPU usage is {cpu}%, memory at {memory}%.")

def listen_dynamic(max_seconds=20, silence_timeout=1.2):
    global IS_MUSIC_PLAYING

    if not VAD_AVAILABLE:
        return sd.rec(int(5 * 16000), samplerate=16000, channels=1, dtype='float32')

    print("🎤 Listening... (Speak now)")
    
    # --- 🎵 MUSIC MODE SENSITIVITY ---
    # If music is ON, we require HIGHER confidence to trigger (0.85 vs 0.5)
    # This filters out background singing but catches your loud commands.
    vad_threshold = 0.75 if IS_MUSIC_PLAYING else 0.5
    
    vad_samplerate = 16000
    chunk_size = 512 
    recorded_audio = []
    silence_counter = 0
    speech_started = False
    
    max_chunks = int((max_seconds * vad_samplerate) / chunk_size)
    silence_chunks_threshold = int((silence_timeout * vad_samplerate) / chunk_size)

    with sd.InputStream(samplerate=vad_samplerate, channels=1, dtype='int16', blocksize=chunk_size) as stream:
        for _ in range(max_chunks):
            chunk, _ = stream.read(chunk_size)
            chunk_tensor = torch.from_numpy(chunk.flatten()).float() / 32768.0
            
            # Check VAD score
            speech_prob = vad_model(chunk_tensor, vad_samplerate).item()
            recorded_audio.append(chunk)

            # Use Dynamic Threshold
            if speech_prob > vad_threshold:
                speech_started = True
                silence_counter = 0 
            else:
                if speech_started:
                    silence_counter += 1
            
            if speech_started and silence_counter > silence_chunks_threshold:
                break
    
    # If in Music Mode, assume we might be done playing if user spoke a command
    if IS_MUSIC_PLAYING and speech_started:
        # Optional: Lower volume or pause logic could go here
        pass

    full_audio = np.concatenate(recorded_audio, axis=0).flatten().astype(np.float32) / 32768.0
    return full_audio


import pywhatkit

IS_MUSIC_PLAYING = False  # Global Flag

def play_music(song_name):
    global IS_MUSIC_PLAYING
    
    # 1. Cleanup: Remove command words so we have just the name
    clean_name = song_name.lower().replace("play", "").replace("music", "").replace("song", "").strip()
    
    # 2. 🔥 THE FIX: Force YouTube to look for MUSIC
    # We append "song" to the search query.
    # "Paro" -> "Paro song"
    # "Believer" -> "Believer song"
    final_query = f"{clean_name} song"
    
    speak(f"Playing {clean_name} on YouTube...")
    
    # 3. Enable Music Mode (Deafness to lyrics)
    IS_MUSIC_PLAYING = True
    
    # 4. Play with the SMART query
    pywhatkit.playonyt(final_query)
    
    speak("I have adjusted my hearing. Speak 'Stop Music' to end it.")
# ---------------- MAIN LOOP ----------------
# --- REPLACEMENT FOR THE BOTTOM OF thouseef.py ---

def main():
    threading.Thread(target=reminder_checker_thread, daemon=True).start()
    threading.Thread(target=memory_autosave_thread, daemon=True).start()

    print("[SYSTEM] Brain Initialized.")
    print("[SYSTEM] TARA STARTED")
    speak("Hi Boss, welcome back. I am online.")

    # 1. TEST MODE (Continuous Listening)
    if TEST_MODE:
        print("[TEST MODE] Listening continuously... (Smart VAD Enabled)")
        while True:
            try:
                # --- 🔥 PRIORITY CHECK: TYPED COMMANDS ---
                if INPUT_QUEUE and not INPUT_QUEUE.empty():
                    try:
                        text_command = INPUT_QUEUE.get_nowait()
                        print(f"⌨️ INPUT: {text_command}")
                        global LAST_INPUT_MODE
                        LAST_INPUT_MODE = "text"
                        process_command(text_command)
                        continue 
                    except: pass
                # -----------------------------------------

                if INTRO_RUNNING:
                    time.sleep(0.1)
                    continue

                # 2. MICROPHONE LISTENING
                with MIC_LOCK:
                    # Listens up to 20s, stops 1.2s after silence
                    command_audio = listen_dynamic(max_seconds=20, silence_timeout=1.2)
                
                # 3. TRANSCRIBE (The Fix is Here)
                if len(command_audio) > 0:
                    
                    # 🔥 ADD PROMPT HERE: Helps AI hear "Paro", "Music", "Stop" correctly
                    smart_prompt = "Context: Voice Assistant. Keywords: Play, Song, Music, YouTube, Stop, Start, Media, Track, Title, Paro, Paru, Believer."
                    
                    # Use 'command_audio', NOT 'wav'
                    segments, _ = model.transcribe(
                        command_audio, 
                        language='en', 
                        initial_prompt=smart_prompt,
                        no_speech_threshold=0.45
                    )
                    
                    command_text = "".join(seg.text for seg in segments).strip()
                    
                    if command_text:
                        LAST_INPUT_MODE = "voice"
                        process_command(command_text)
                else:
                    pass # No speech detected

            except KeyboardInterrupt:
                print("Stopping...")
                break
            except Exception as e:
                print(f"[Test mode error] {e}")
                time.sleep(0.3)

    else:
        # Wake Word logic (if used)
        pass

def start_brain_process(ui_queue, input_queue):
    """
    Called by launcher.py to start the brain in a separate process.
    """
    global UI_QUEUE, INPUT_QUEUE
    UI_QUEUE = ui_queue
    INPUT_QUEUE = input_queue
    main()




if __name__ == "__main__":
    main()


