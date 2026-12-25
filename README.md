# AmansBot

AmansBot is a simple chatbot written in Python. This README explains how the
chatbot is made, how every part works, and how to run it locally.

The main program is [chat_bot.py](chat_bot.py). It can be run by itself as a
command-line chatbot. [api.py](api.py) and the files in `static/` provide an
optional browser interface for local use.

## 1. What you need

- Python 3.14 (as currently specified in `Pipfile`)
- A Groq API key
- Pipenv, or another way to install the packages in `Pipfile`

Install the project packages:

```bash
pipenv install
```

## 2. Configure your API key

Create a file named `.env` in the project folder. Add your Groq key exactly in
this form:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Do not commit `.env`, share the key, or expose it in a browser app.

## 3. Start the terminal chatbot

Run:

```bash
pipenv run python chat_bot.py
```

Type a short question at the prompt and press Enter. Type `q` to end the chat.
When the session ends, the program prints the stored messages and a token/cost
summary.

## 4. How `chat_bot.py` is built

### Step A — load configuration and imports

```python
dotenv.load_dotenv()
```

This reads `GROQ_API_KEY` from `.env`. `OpenAI` is used because Groq provides
an API compatible with the OpenAI Python client. `AutoTokenizer` counts input
tokens before the request. `time` adds a small delay while streamed text is
printed.

> Security note: the current file includes `print(os.getenv('GROQ_API_KEY'))`.
> It prints your secret key in the terminal and should be removed before using
> the project outside personal local testing. It has been left unchanged here.

### Step B — create `ChatBot`

```python
bot = ChatBot()
```

`ChatBot.__init__()` does three jobs:

1. Creates an API client with your Groq key and Groq's API base URL.
2. Starts `self.messages` with a `system` prompt. That prompt tells the model
   its name and response style.
3. Starts token counters at zero.

The message history begins like this:

```python
[
    {"role": "system", "content": "...instructions for AmansBot..."}
]
```

### Step C — read messages in `chat()`

`bot.chat()` runs an infinite loop:

1. It asks for terminal input.
2. It exits if you enter `q`.
3. It loads the Llama tokenizer and counts your input tokens.
4. It rejects input longer than 10 tokens.
5. It stops the session after more than 2,000 total API tokens.
6. It calls `self.bot(user_input)` for allowed messages.

`strip().lower()` removes spaces at the beginning/end of the text and converts
your input to lowercase. This also means the model receives lowercase text.

### Step D — ask the model in `bot(message)`

First, the method adds your message to the history:

```python
self.messages.append({"role": "user", "content": message})
```

Then it sends the complete history to Groq:

```python
response = self.llm.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=self.messages,
    stream=True,
)
```

`stream=True` means the answer is returned in small chunks instead of waiting
for the entire answer. The loop reads each chunk, prints it immediately, and
builds `response_text` at the same time.

After streaming completes, the assistant answer is added to `self.messages`.
That is what allows the next request to remember the earlier conversation.

### Step E — print the session report

After you quit, `bot.report()` prints:

- each message stored in chat history;
- total tokens used;
- an estimated cost based on the calculation currently in the code.

## 5. Request flow

```text
You type a message
       |
       v
chat() validates token/session limits
       |
       v
bot() adds the user message to history
       |
       v
Groq API receives the full history and streams an answer
       |
       v
Answer prints in the terminal and is saved in history
```

## 6. Safe customizations

| Goal | Where to change it |
| --- | --- |
| Change the bot's personality/name | The system message in `ChatBot.__init__()` |
| Use another available Groq model | `model='openai/gpt-oss-20b'` in `bot()` |
| Allow longer inputs | `if token_count > 10` in `chat()` |
| Change session token limit | `if self.total_tokens > 2000` in `chat()` |
| Remove the typing-like delay | `time.sleep(0.05)` in `bot()` |

## 7. Current limitations

- Chat history only exists while the program is running.
- The input token check is only applied in terminal mode; calling `bot()`
  directly bypasses it.
- `tiktoken` is imported but not used in the current code.
- The displayed cost is an estimate based on hard-coded rates; confirm current
  provider pricing before relying on it.
- The terminal program is for one local user. Use the browser app (`api.py`)
  when you want a web interface.

## Troubleshooting

**`GROQ_API_KEY` is not available**

Check that `.env` is in the project root, has no extra quotes/spaces around the
variable name, and that you started the command from this project folder.

**Package import error**

Run `pipenv install` again, then use `pipenv run python chat_bot.py` rather
than a different Python environment.

**Model or API request error**

Check your Groq key, network connection, account access, and whether the model
name is available to your Groq account.

## Optional local web interface

The browser chat interface is served by FastAPI at `/`. Start it locally with:

```bash
pipenv run uvicorn api:app --reload
```

Open `http://127.0.0.1:8000` in your browser. The frontend files are:

- `static/index.html` — page structure
- `static/styles.css` — responsive styling
- `static/app.js` — sends messages to `/chat` and displays replies

## Push the project to GitHub

Before pushing, verify that `.env` is not included. It is already listed in
`.gitignore`, so your API key stays on your computer.

```bash
git init
git add .
git commit -m "Create AmansBot chatbot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Replace `YOUR_USERNAME` and `YOUR_REPOSITORY` with your GitHub details. Do not
run `git add .env` or manually upload the `.env` file to GitHub.
