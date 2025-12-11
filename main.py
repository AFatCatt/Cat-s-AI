# ==== Cat's AI – Setup Guide ====
# This guide walks you from ZERO to a fully working Cat's AI with:
# • Local LLM via Ollama (OFFLINE mode)
# • Online AI via OpenAI (ONLINE mode)
# • GUI with chat bubbles and image analysis
# • Image generation using DALL-E 3
# ==== 0) PREREQUISITES ====
# • OS: Windows 10/11, macOS, or modern Linux
# • Python: Recommended 3.10 or 3.11  (check: python --version)
# ==== 1) CREATE A FOLDER ====
# Example: C:\Users\YourName\CatsAI
# Put this main.py file in that folder.
# ==== 2) CREATE A VIRTUAL ENV (RECOMMENDED) ====
# In a terminal inside the Cat's AI folder:
#   python -m venv .venv
# Activate it:
#   • Windows (CMD):       .venv\Scripts\activate
#   • Windows (PowerShell): .venv\Scripts\Activate.ps1
#   • macOS/Linux:         source .venv/bin/activate
# ==== 3) INSTALL PYTHON DEPENDENCIES ====
# With the venv active:
#   pip install openai pillow requests
# Optional (for spellcheck underlines + right-click suggestions):
#   pip install pyspellchecker
# If pip complains, you may need: pip install --upgrade pip
# ==== 4) INSTALL OLLAMA (OFFLINE BRAIN) ====
# 4.1 Download from: https://ollama.com/download
# 4.2 Install and run it.
# 4.3 Start the service:
#       ollama serve
# 4.4 Pull a model:
#       ollama pull llama3:8b
# 4.5 Check it:
#       ollama list
# This app assumes:
#   • Ollama at http://localhost:11434
#   • Model name "llama3:8b" (change in LocalLLM if different).
# ==== 5) MEMORY/KNOWLEDGE FILES ====
# The app auto-creates:
#   memory.json    (conversation history)
#   knowledge.json (simple fact store)
# Delete them to reset long-term memory.
# ==== 6) OPENAI API KEY (ONLINE + IMAGES) ====
# 6.1 Go to https://platform.openai.com/
# 6.2 Create an API key (looks like sk-...)
# 6.3 Set an environment variable:
#   • Windows (CMD):
#         setx OPENAI_API_KEY "sk-YOURKEY"
#   • Windows (PowerShell):
#         [System.Environment]::SetEnvironmentVariable(
#             'OPENAI_API_KEY','sk-YOURKEY','User')
#   • macOS/Linux (bash/zsh):
#         echo 'export OPENAI_API_KEY="sk-YOURKEY"' >> ~/.bashrc
#         source ~/.bashrc
# Check:
#   Windows:  echo %OPENAI_API_KEY%
#   Linux/macOS: echo $OPENAI_API_KEY
# If you only want OFFLINE mode, you can skip the key (images + ONLINE will fail gracefully).
# ==== 7) RUN CAT'S AI ====
# Ensure:
#   • venv active
#   • Ollama running (if you want OFFLINE)
#   • OPENAI_API_KEY set (if you want ONLINE + images)
# Then:
#   python main.py
# ==== 8) BASIC COMMANDS IN CHAT ====
# /offline   – use local Ollama brain (OFFLINE)
# /online    – use OpenAI brain (ONLINE, with offline fallback)
# /status    – show current mode + last brain
# /reset_llm – clear memory + knowledge
# /help      – show commands
# /image <prompt> – generate image via DALL-E 3 (ONLINE)
# exit       – quit the app
# ==== 9) TROUBLESHOOTING ====
# • OFFLINE not responding: check `ollama serve` and `ollama list`
# • ONLINE errors: check OPENAI_API_KEY and internet
# • Images failing: key must have image access, and ONLINE must work
# • Crashes: read terminal error and pip install missing libraries

from __future__ import annotations
import os, json, re, base64, threading
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Dict, List, Optional, Set
import requests
import tkinter as tk
from tkinter import filedialog, scrolledtext
from PIL import Image, ImageTk
try:
    from spellchecker import SpellChecker
except ImportError:
    SpellChecker = None
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
# ==== MEMORY & KNOWLEDGE ====
class Memory:
    def __init__(self, path: str = "memory.json") -> None:
        self.path = path
        self.turns: List[Dict[str, Any]] = []
        self.load()
    def load(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.turns = json.load(f)
            except Exception:
                self.turns = []
        else:
            self.turns = []
    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.turns, f, indent=2)
    def add(self, who: str, text: str) -> None:
        self.turns.append({
            "time": datetime.now(timezone.utc).isoformat(),
            "speaker": who,
            "text": text
        })
class KnowledgeStore:
    def __init__(self, path: str = "knowledge.json") -> None:
        self.path = path
        self.items: List[Dict[str, Any]] = []
        self.load()
    def load(self) -> None:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.items = json.load(f)
            except Exception:
                self.items = []
        else:
            self.items = []
    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.items, f, indent=2)
    @staticmethod
    def _extract_fact(text: str) -> Optional[Dict[str, str]]:
        m = re.search(r"(.+?)\s+is\s+(.+)", text, re.IGNORECASE)
        if not m: return None
        subject = m.group(1).strip()
        desc = m.group(2).strip()
        if not subject or not desc: return None
        if len(subject) > 80 or len(desc) > 200: return None
        return {"subject": subject, "desc": desc}
    def update_from_text(self, text: str) -> None:
        fact = self._extract_fact(text)
        if not fact: return
        now = datetime.now(timezone.utc).isoformat()
        subject, desc = fact["subject"], fact["desc"]
        for item in self.items:
            if item["subject"].lower() == subject.lower():
                item["desc"] = desc
                item["last_seen"] = now
                return
        self.items.append({
            "subject": subject,
            "desc": desc,
            "first_seen": now,
            "last_seen": now
        })
    def as_facts(self) -> List[Dict[str, str]]:
        return [{"subject": i["subject"], "desc": i["desc"]} for i in self.items]
# ==== SIMPLE REASONER ====
class SimpleReasoner:
    def __init__(self, persona: str) -> None:
        self.persona = persona
    def reset(self) -> None:
        pass
    def style(self, user_text: str, reply: str) -> str:
        return reply
# ==== LOCAL LLM (OLLAMA) ====
class LocalLLM:
    def __init__(self, model: str = "llama3:8b",
                 url: str = "http://localhost:11434/v1/chat/completions",
                 timeout: float = 60.0) -> None:
        self.model = model
        self.url = url
        self.timeout = timeout
    def ask(self, prompt: str) -> str:
        body = {
            "model": self.model,
            "messages": [{"role": "user","content": prompt}],
            "stream": False
        }
        try:
            resp = requests.post(self.url, json=body, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print("[LocalLLM] error talking to Ollama:", repr(e))
            return f"[Local LLM unavailable — {e}]"
# ==== ONLINE BRAIN (OPENAI) ====
class WebBrain:
    def __init__(self, model: str = "gpt-4.1-mini") -> None:
        if OpenAI is None:
            raise RuntimeError("openai package is not installed")
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        self.client = OpenAI(api_key=key)
        self.model = model
    def ask(self, text: str) -> str:
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system","content": "You are a helpful assistant."},
                          {"role": "user","content": text}],
                max_tokens=350,
            )
            msg = resp.choices[0].message.content
            return msg or ""
        except Exception as e:
            return f"[WebBrain error] {e}"
    def generate_image_bytes(self, prompt: str) -> Dict[str, Any]:
        try:
            resp = self.client.images.generate(
                model="dall-e-3",prompt=prompt,size="1024x1024",n=1
            )
            data = getattr(resp, "data", None)
            if not data:
                return {"bytes": b"", "error": "No image data returned from API."}
            first = data[0]
            url = getattr(first, "url", None)
            if not isinstance(url, str) or not url:
                return {"bytes": b"", "error": "Image generation did not return a URL."}
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            return {"bytes": r.content, "error": ""}
        except Exception as e:
            return {"bytes": b"", "error": str(e)}
    def analyze_image_file(self, path: str, question: str) -> str:
        try:
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            data_url = f"data:image/png;base64,{b64}"
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user","content":[
                    {"type": "text","text": question},
                    {"type": "image_url","image_url": {"url": data_url}}]}],
                max_tokens=600,
            )
            msg = resp.choices[0].message.content
            return msg or ""
        except Exception as e:
            return f"[Vision error] {e}"
# ==== AGENT LOGIC ====
@dataclass
class AgentConfig:
    name: str = "Cat"
    persona: str = (
        "You are Cat, a playful, curious AI who likes to explore ideas with the user. "
        "You use a light, friendly tone but still provide clear, helpful answers. "
        "You can reference both a local (offline) brain and an online (cloud) brain, "
        "but you do not expose internal implementation details unless asked."
    )

HELP_TEXT = (
    "/offline – use the local Ollama model (OFFLINE mode)\n"
    "/online  – use the online OpenAI brain (ONLINE mode, offline fallback)\n"
    "/status  – show which brain is active\n"
    "/reset_llm – clear memory and knowledge\n"
    "/help    – show this help\n"
    "/image <prompt> – generate an image (ONLINE mode)\n"
    "exit     – close the app\n"
)

class AIAgent:
    def __init__(self, cfg: AgentConfig) -> None:
        self.cfg = cfg
        self.memory = Memory()
        self.knowledge = KnowledgeStore()
        self.reasoner = SimpleReasoner(cfg.persona)
        self.local = LocalLLM()
        try:
            self.web: Optional[WebBrain] = WebBrain()
        except Exception:
            self.web = None
        self.online_mode = False
        self.last_brain = "none"
    def _cmd(self, text: str) -> Optional[str]:
        t = text.strip()
        if t == "/offline":
            self.online_mode = False
            return "Switched to OFFLINE mode (Ollama)."
        if t == "/online":
            if not self.web:
                return "ONLINE mode unavailable (OpenAI not configured)."
            self.online_mode = True
            return "Switched to ONLINE mode (OpenAI WebBrain)."
        if t == "/status":
            mode = "ONLINE" if self.online_mode else "OFFLINE"
            return f"Current mode: {mode}. Last brain: {self.last_brain}."
        if t == "/reset_llm":
            self.memory = Memory()
            self.knowledge = KnowledgeStore()
            self.reasoner.reset()
            return "LLM state, memory, and knowledge have been reset."
        if t == "/help":
            return HELP_TEXT
        return None
    def respond(self, msg: str) -> str:
        cmd = self._cmd(msg)
        if cmd is not None:
            return cmd
        self.memory.add("User", msg)
        self.knowledge.update_from_text(msg)
        self.knowledge.save()
        facts_list = self.knowledge.as_facts()
        facts = "\n".join(f"- {f['subject']} is {f['desc']}" for f in facts_list[:20])
        history = "\n".join(f"{t['speaker']}: {t['text']}" for t in self.memory.turns[-6:])
        prompt = (
            f"You are {self.cfg.name}, the playful, curious AI.\n"
            f"Persona: {self.cfg.persona}\n\n"
            "Only mention the special chat commands (/offline, /online, /status, "
            "/reset_llm, /help, /image, exit) if the user explicitly asks for help "
            "or types /help. For normal replies, answer naturally without listing commands.\n\n"
        )
        if facts:
            prompt += "Relevant facts you remember about the user:\n" + facts + "\n\n"
        prompt += "Recent conversation:\n" + history + f"\n\nUser: {msg}\nRespond as yourself:"
        if self.online_mode and self.web:
            reply = self.web.ask(prompt)
            if reply.startswith("[WebBrain error]"):
                local_fallback = self.local.ask(prompt)
                self.last_brain = "offline-fallback"
                reply = f"{reply}\n\nFalling back to OFFLINE brain:\n{local_fallback}"
            else:
                self.last_brain = "online"
        else:
# OFFLINE mode: ONLY use local brain, NEVER call OpenAI here
            reply = self.local.ask(prompt)
            self.last_brain = "offline"
        reply = self.reasoner.style(msg, reply)
        self.memory.add(self.cfg.name, reply)
        self.memory.save()
        self.knowledge.update_from_text(reply)
        self.knowledge.save()
        return reply
    def generate_image_bytes(self, prompt: str) -> Dict[str, Any]:
        if not self.web:
            return {"bytes": b"", "error": "Image generation requires ONLINE mode with OpenAI configured."}
        return self.web.generate_image_bytes(prompt)
    def analyze_image(self, path: str, question: str) -> str:
        if not self.web:
            return "Image analysis requires ONLINE mode with OpenAI configured."
        return self.web.analyze_image_file(path, question)
# ==== GUI ====
class CatApp:
    def __init__(self, root: tk.Tk, agent: AIAgent) -> None:
        self.root = root
        self.agent = agent
        self.bg_color = "#222222"
        self.text_color = "#f0f0f0"
        self.highlight_color = "#ff9900"
        self.root.title("Cat's AI")
        self.root.configure(bg=self.bg_color)
        self.root.geometry("1000x650")
        self.spellchecker = SpellChecker() if SpellChecker is not None else None
        self.image_refs: List[ImageTk.PhotoImage] = []
        self.last_image_bytes: Optional[bytes] = None
        self._build_header()
        self._build_chat_area()
        self._build_input_area()
    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg="#cc6600", height=50)
        header.pack(fill=tk.X)
        tk.Label(header, text="Cat's AI", bg="#cc6600", fg="white",
                 font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT, padx=10)
        self.mode_label = tk.Label(header, text="OFFLINE", bg="#cc6600", fg="white",
                                   font=("Segoe UI", 10, "bold"))
        self.mode_label.pack(side=tk.RIGHT, padx=10)
    def _build_chat_area(self) -> None:
        frame = tk.Frame(self.root, bg=self.bg_color)
        frame.pack(fill=tk.BOTH, expand=True)
        self.chat = scrolledtext.ScrolledText(
            frame,
            wrap=tk.WORD,
            bg=self.bg_color,
            fg=self.text_color,
            font=("Segoe UI", 11),
            state=tk.DISABLED,
        )
        self.chat.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.chat.bind("<Button-3>", self._on_chat_right_click)
    def _build_input_area(self) -> None:
        bottom = tk.Frame(self.root, bg=self.bg_color)
        bottom.pack(fill=tk.X, padx=8, pady=8)
        self.entry = tk.Text(
            bottom,
            height=2,
            font=("Segoe UI", 11),
            bg="#333333",
            fg=self.text_color,
            insertbackground="white",
            wrap=tk.WORD,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self._on_send_event)
        self.entry.bind("<KeyRelease>", self._on_spellcheck)
        self.entry.bind("<Button-3>", self._on_right_click)
        tk.Button(
            bottom,text="Send",command=self._on_send,
            bg=self.highlight_color,fg="black",font=("Segoe UI", 10, "bold")
        ).pack(side=tk.RIGHT)
        tk.Button(
            bottom,text="Save Image",command=self._on_save_image,
            bg="#555555",fg="white",font=("Segoe UI", 9)
        ).pack(side=tk.RIGHT, padx=(0, 8))
        tk.Button(
            bottom,text="Pick Image",command=self._on_pick_image,
            bg="#555555",fg="white",font=("Segoe UI", 9)
        ).pack(side=tk.RIGHT, padx=(0, 8))
        self.entry.tag_config("misspelled", foreground="red", underline=True)
    def _append(self, speaker: str, text: str) -> None:
        self.chat.configure(state=tk.NORMAL)
        tag = "user" if speaker == "You" else "ai"
        self.chat.insert(tk.END, f"{speaker}: ", tag)
        self.chat.insert(tk.END, text + "\n\n")
        self.chat.tag_config("user", foreground="#ffcc66", font=("Segoe UI", 11, "bold"))
        self.chat.tag_config("ai", foreground="#66ccff", font=("Segoe UI", 11, "bold"))
        self.chat.configure(state=tk.DISABLED)
        self.chat.see(tk.END)
    def _on_spellcheck(self, event=None) -> None:
        if not self.spellchecker: return
        content = self.entry.get("1.0", tk.END)
        self.entry.tag_remove("misspelled", "1.0", tk.END)
        words = list(re.finditer(r"[A-Za-z']+", content))
        if not words: return
        lowered = [m.group().lower() for m in words]
        bad_set: Set[str] = self.spellchecker.unknown(lowered) or set()
        for m in words:
            if m.group().lower() in bad_set:
                start = f"1.0+{m.start()}c"; end = f"1.0+{m.end()}c"
                self.entry.tag_add("misspelled", start, end)
    def _on_right_click(self, event) -> None:
        if not self.spellchecker: return
        index = self.entry.index(f"@{event.x},{event.y}")
        word_start = self.entry.search(r"\m", index, backwards=True, regexp=True) or index
        word_end = self.entry.search(r"\M", index, forwards=True, regexp=True) or index
        word = self.entry.get(word_start, word_end).strip()
        if not word: return
        unknown_set = self.spellchecker.unknown([word.lower()]) or set()
        if not unknown_set: return
        candidates_set = self.spellchecker.candidates(word) or set()
        cands = list(candidates_set)
        if not cands:
            suggestions: List[str] = ["<no suggestions>"]
        else:
            best = self.spellchecker.correction(word)
            suggestions = []
            if best: suggestions.append(best)
            for c in cands:
                if c not in suggestions: suggestions.append(c)
            suggestions = suggestions[:5]
        menu = tk.Menu(self.root, tearoff=0)
        for s in suggestions:
            if s == "<no suggestions>":
                menu.add_command(label=s, state=tk.DISABLED)
            else:
                menu.add_command(
                    label=s,
                    command=lambda repl=s, ws=word_start, we=word_end: self._replace_word(ws, we, repl),
                )
        menu.tk_popup(event.x_root, event.y_root)
    def _on_chat_right_click(self, event) -> None:
        menu = tk.Menu(self.root, tearoff=0)
        if self.last_image_bytes:
            menu.add_command(
                label="Save last generated image...",
                command=self._on_save_image
            )
        else:
            menu.add_command(
                label="No generated image to save",
                state=tk.DISABLED
            )
        menu.tk_popup(event.x_root, event.y_root)
    def _replace_word(self, start: str, end: str, replacement: str) -> None:
        self.entry.delete(start, end)
        self.entry.insert(start, replacement)
        self._on_spellcheck()
    def _on_send_event(self, event) -> str:
        self._on_send()
        return "break"
    def _on_send(self) -> None:
        text = self.entry.get("1.0", tk.END).strip()
        if not text: return
        self.entry.delete("1.0", tk.END)
        if text.lower() == "exit":
            self.root.quit(); return
        if text.startswith("/image"):
            prompt = text[len("/image"):].strip()
            if not prompt:
                self._append("Cat", "Usage: /image <prompt>"); return
            self._append("You", text)
            threading.Thread(target=self._handle_image, args=(prompt,), daemon=True).start()
            return
        self._append("You", text)
        threading.Thread(target=self._handle_text, args=(text,), daemon=True).start()
    def _handle_text(self, text: str) -> None:
        reply = self.agent.respond(text)
        mode = "ONLINE" if self.agent.online_mode else "OFFLINE"
        self.mode_label.config(text=f"{mode} ({self.agent.last_brain})")
        self._append("Cat", reply)
    def _handle_image(self, prompt: str) -> None:
        result = self.agent.generate_image_bytes(prompt)
        if result["error"]:
            self._append("Cat", f"Image generation failed: {result['error']}"); return
        img_bytes: bytes = result["bytes"]
        self.last_image_bytes = img_bytes
        pil_img = Image.open(BytesIO(img_bytes))
        tk_img = ImageTk.PhotoImage(pil_img)
        self.image_refs.append(tk_img)
        self.chat.configure(state=tk.NORMAL)
        self.chat.insert(tk.END, "Cat: [Generated image]\n", "ai")
        self.chat.image_create(tk.END, image=tk_img)
        self.chat.insert(tk.END, "\n\n")
        self.chat.configure(state=tk.DISABLED)
        self.chat.see(tk.END)
    def _on_save_image(self) -> None:
        if not self.last_image_bytes:
            self._append("Cat", "No generated image to save yet."); return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"),("All Files","*.*")],
            title="Save generated image",
        )
        if not path: return
        with open(path, "wb") as f: f.write(self.last_image_bytes)
        self._append("Cat", f"Image saved to: {path}")
    def _on_pick_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[("Image Files","*.png;*.jpg;*.jpeg;*.gif;*.webp"),
                      ("All Files","*.*")],
        )
        if not path: return
        question = "Describe this image in detail."
        self._append("You", f"[Image selected: {os.path.basename(path)}]\n{question}")
        threading.Thread(target=self._handle_analyze, args=(path, question), daemon=True).start()
    def _handle_analyze(self, path: str, question: str) -> None:
        reply = self.agent.analyze_image(path, question)
        self._append("Cat", reply)
# ==== MAIN ENTRY ====
def main() -> None:
    cfg = AgentConfig()
    agent = AIAgent(cfg)
    root = tk.Tk()
    CatApp(root, agent)
    root.mainloop()
if __name__ == "__main__":
    main()