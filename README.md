# French Vocabulary Anki Deck Generator

This tool generates high-quality French vocabulary Anki decks (`.apkg`) with native audio (TTS) and interactive cards using the Gemini Batch API.

---

## 🌟 Key Features
* **Frequency-Based Selection**: Automatically parses and filters the most common words from `OpenLexicon.tsv`.
* **Interactive Card Design**:
  * **Daily Randomizer**: Plays a different example sentence and audio each day to prevent rote memorization.
  * **Sentence Switcher**: Toggle between up to 5 alternative example sentences dynamically on the back of the card.
  * **Automatic Articles**: Definite articles (`le`, `la`, `l'`, `les`) are dynamically prepended to nouns via JavaScript based on gender and starting vowels.
* **Resume Capability**: Progress is saved in `.progress.json`, allowing the script to resume exactly where it was interrupted.

---

## 🛠️ Prerequisites
1. **Python 3.13+**
2. **ffmpeg** (Required to transcode audio files into MP3 format)
   * macOS: `brew install ffmpeg`
3. **Gemini API Key** (Configured as an environment variable)

---

## 🚀 How to Use

### 1. Install Dependencies
```bash
uv venv
uv pip install -r pyproject.toml
```

### 2. Set Environment Variables and Run
```bash
export GEMINI_API_KEY="your-gemini-api-key"
export MAX_WORDS=100 # Number of words to generate (default: 1000)

python main.py
```
*Note: The process includes batch job polling, which can take several minutes. If interrupted, simply run `python main.py` again to resume.*

---

## 📱 How to Preview & Use the Output
* **Interactive Preview**: Open [preview.html](https://hirochachacha.github.io/french-english-anki-deck/preview.html) in your browser to test the card layout (Light/Dark modes), audio playback, and sentence toggling. Running the pipeline will synchronize this file with the latest generated cards.
* **Anki Import**: Import `output.apkg` into Anki via **File -> Import**. Media files will be loaded automatically.

---

## 🧹 Resetting Progress
To delete the cache, generated media, and deck packages to start fresh:
```bash
python main.py --clean
```
