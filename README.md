# Cat's AI – Dual-Brain Desktop Assistant  
Author: iCat  
Course: CIS 314 – Final Project  
Instructor: [Instructor Name]  
Semester: [Semester]

Cat's AI is a local-first desktop assistant built in Python. It integrates two AI systems:

1. A local offline LLM powered by Ollama.  
2. An optional online LLM powered by OpenAI.

The application includes a graphical user interface, conversational memory, a knowledge extraction system, spellchecking with right-click suggestions, offline and online text generation, image generation using DALL-E 3, and image analysis using vision models.

---

## Features

### AI Modes
- `/offline` — Uses only the Ollama local model.  
- `/online` — Uses OpenAI models; falls back to local mode only if an online error occurs.  
- `/status` — Shows the current mode and last responding brain.  
- `/reset_llm` — Clears memory and knowledge.  
- `/help` — Displays available commands.

### Image Capabilities
- `/image <prompt>` — Generates images using DALL-E 3 (online mode required).  
- Drag and drop or choose an image to analyze it using vision models.  
- Right-click inside the chat to save the most recently generated image.

### Memory & Knowledge
- `memory.json` — Stores conversation history.  
- `knowledge.json` — Stores extracted factual information.

### Spellchecking
- Misspelled words are underlined.  
- Right-click any highlighted word to see suggested corrections.

---

# Installation and Setup

This section provides complete, detailed instructions for installing, configuring, and running Cat’s AI on Windows, macOS, or Linux. It includes all required software, Python dependencies, environment setup steps, Ollama configuration for offline operation, OpenAI configuration for online features, and troubleshooting guidance. By following the steps below in order, any user can set up the full application environment from a clean system with no prior installation.

1) Create the Project Folder  
Choose or create a directory for the project, for example:  
C:\Users\YourName\CatsAI  
Place main.py in this folder.

2) Create a Virtual Environment  
Inside the project directory:  
python -m venv .venv  

Activate it:

Windows (Command Prompt):  
.venv\Scripts\activate  

Windows (PowerShell):  
.venv\Scripts\Activate.ps1  

macOS / Linux:  
source .venv/bin/activate  

Your prompt should now show:  
(.venv)

3) Install Python Dependencies  
Install required libraries:  
pip install openai pillow requests  

Optional spellchecker support:  
pip install pyspellchecker  

If pip complains:  
pip install --upgrade pip  

Dependencies used:  
openai  
requests  
pillow  
pyspellchecker  
tkinter (built into Python on Windows/macOS; Linux installs via package manager)

4) Install and Configure Ollama (Offline AI Brain)  
Ollama provides the local, offline LLM.

Download Ollama from:  
https://ollama.com/download  

Install Ollama.

Start the Ollama server:  
ollama serve  

Pull a model:  
ollama pull llama3:8b  

Verify:  
ollama list  

Cat’s AI assumes:  
Ollama is reachable at http://localhost:11434  
The model name is llama3:8b (change inside the code if needed)

5) Memory and Knowledge Files  
Cat’s AI automatically generates:  
memory.json — conversation history  
knowledge.json — stored facts  

You do not need to create these manually.  
Delete them at any time to reset long-term memory.

6) Configure OpenAI API Key (Online Mode & Image Generation)  
If you want online chat responses, DALL-E image generation, or image analysis, set an OpenAI key.

Create/log into an OpenAI account:  
https://platform.openai.com  

Create an API key:  
https://platform.openai.com/account/api-keys  

Set the environment variable:

Windows (Command Prompt):  
setx OPENAI_API_KEY "sk-YOURKEY"  

Windows (PowerShell):  
[System.Environment]::SetEnvironmentVariable('OPENAI_API_KEY','sk-YOURKEY','User')  

macOS / Linux:  
echo 'export OPENAI_API_KEY="sk-YOURKEY"' >> ~/.bashrc  
source ~/.bashrc  

Verify:

Windows:  
echo %OPENAI_API_KEY%  

macOS / Linux:  
echo $OPENAI_API_KEY  

If using only offline mode, this step is optional.

7) Running Cat’s AI  
Ensure:  
Virtual environment is active  
Ollama is running (ollama serve) if using /offline  
OPENAI_API_KEY is set if using /online or /image  

Run:  
python main.py  

A GUI window for Cat’s AI will appear.

8) Chat Commands  
/offline        Use the local Ollama model  
/online         Use OpenAI models  
/status         Show current mode and last responding brain  
/reset_llm      Reset memory and knowledge files  
/help           Display available commands  
/image <text>   Generate image using DALL-E 3 (online mode required)  
exit            Quit the application  

9) Troubleshooting  
Offline mode not responding:  
ollama serve  
ollama list  

Online mode errors:  
Ensure the OpenAI API key is set correctly.  
Restart the terminal after setting environment variables.  

Image generation issues:  
Ensure your OpenAI account has image-generation access.  
Confirm you are in /online mode.  

Missing dependencies:  
pip install --upgrade pip  
pip install openai pillow requests pyspellchecker

---

# License
See the included `LICENSE` file (MIT License).

---

# Post-Project Reflection (For CIS 314 Submission)
1. Did the project achieve its goals?  
2. Did the goals shift or evolve during development?

---

# Acknowledgements
This project uses Python, Tkinter, Ollama, OpenAI, Pillow, and PySpellChecker.
