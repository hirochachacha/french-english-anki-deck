import csv
import json
import os
import time
import inspect
import genanki
import subprocess
import random
import sys
import argparse
import shutil
from google import genai
from pydantic import BaseModel, Field
from typing import List, Optional

MODEL_ID = 1233319995
DECK_ID = 2022191795

# Setup Gemini Client
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

GEMINI_TEXT_MODEL = "gemini-3.1-flash-lite"
GEMINI_TTS_MODEL = "gemini-3.1-flash-tts-preview"

# Full list of 30 Gemini Prebuilt Voices
MALE_VOICES = [
    "Puck",
    "Charon",
    "Fenrir",
    "Orus",
    "Enceladus",
    "Iapetus",
    "Umbriel",
    "Algieba",
    "Algenib",
    "Rasalgethi",
    "Alnilam",
    "Schedar",
    "Achird",
    "Zubenelgenubi",
    "Sadachbia",
    "Sadaltager",
]
FEMALE_VOICES = [
    "Zephyr",
    "Kore",
    "Leda",
    "Aoede",
    "Callirrhoe",
    "Autonoe",
    "Despina",
    "Erinome",
    "Laomedeia",
    "Achernar",
    "Gacrux",
    "Pulcherrima",
    "Vindemiatrix",
    "Sulafat",
]


class ExampleSentence(BaseModel):
    fr: str = Field(description="Short French sentence (2-6 words)")
    en: str = Field(description="Natural English translation")
    gender_context: str = Field(description="The gender of the speaker: 'm' or 'f'")


class WordContent(BaseModel):
    meaning: str = Field(
        description=inspect.cleandoc("""
            Minimal English translation formatted EXACTLY as: "[Target Word]" => "[English translation]".
            The English translation MUST correspond strictly to the specified Part of Speech.
            Examples:
            - If Target Word is "manger" (VERB): "manger" => "to eat"
            - If Target Word is "de" (PRE): "de" => "of / from"
            - If Target Word is "bon" (ADV): "bon" => "well / good (as an adverb)"
            Do not include meanings of other parts of speech.
        """)
    )
    feminine_form: Optional[str] = Field(
        None,
        description="Feminine singular form. REQUIRED if Part of Speech is ADJ/NOUN and has a natural feminine equivalent.",
    )
    feminine_ipa: Optional[str] = Field(
        None,
        description="IPA of Feminine singular form. REQUIRED if feminine_form is not empty.",
    )
    plural_form: Optional[str] = Field(
        None,
        description="Plural form. REQUIRED if Part of Speech is ADJ:pos.",
    )
    plural_ipa: Optional[str] = Field(
        None,
        description="IPA of Plural form. REQUIRED if plural_form is not empty.",
    )
    examples: List[ExampleSentence] = Field(
        description="3-5 ultra-short (2-6 words) conversational sentences. The target word MUST function ONLY as the specified Part of Speech."
    )


# Define Anki Model
FRENCH_CHUNK_MODEL = genanki.Model(
    MODEL_ID,
    "French Listening Chunk (Interactive)",
    fields=[
        {"name": "Word"},
        {"name": "Ranking"},
        {"name": "Word_Feminine"},
        {"name": "Word_Plural"},
        {"name": "Gender"},
        {"name": "POS"},
        {"name": "IPA"},
        {"name": "IPA_Feminine"},
        {"name": "IPA_Plural"},
        {"name": "Meaning"},
        {"name": "Sentence_1"},
        {"name": "Translation_1"},
        {"name": "Audio_1"},
        {"name": "Sound_1"},
        {"name": "Sentence_2"},
        {"name": "Translation_2"},
        {"name": "Audio_2"},
        {"name": "Sound_2"},
        {"name": "Sentence_3"},
        {"name": "Translation_3"},
        {"name": "Audio_3"},
        {"name": "Sound_3"},
        {"name": "Sentence_4"},
        {"name": "Translation_4"},
        {"name": "Audio_4"},
        {"name": "Sound_4"},
        {"name": "Sentence_5"},
        {"name": "Translation_5"},
        {"name": "Audio_5"},
        {"name": "Sound_5"},
    ],
    templates=[
        {
            "name": "Listening Randomizer",
            "qfmt": inspect.cleandoc("""
                <main class="card-content">
                  <section class="front">
                    <div class="word-container">
                      <span id="word">{{Word}}</span>
                      <span id="ipa">[{{IPA}}]</span>
                      {{#Word_Feminine}}
                        <span class="separator">/</span>
                        <span id="word-feminine">{{Word_Feminine}}</span>
                        <span id="ipa-feminine">[{{IPA_Feminine}}]</span>
                      {{/Word_Feminine}}
                      {{#Word_Plural}}
                        <span class="separator">/</span>
                        <span id="word-plural">{{Word_Plural}}</span>
                        <span id="ipa-plural">[{{IPA_Plural}}]</span>
                      {{/Word_Plural}}
                    </div>
                    <div class="sentence-container" onclick="handleSentenceClick()">
                      <span id="current-sentence" class="hidden">{{Sentence_1}}</span>
                    </div>
                    <div class="audio-container">
                      <audio id="current-audio" controls="" src="{{Audio_1}}" />
                    </div>
                  </section>
                </main>
                
                <script>
                {
                  const currentAudio = document.getElementById('current-audio')
                  const currentSentence = document.getElementById('current-sentence')
                  
                  const audioList = ["{{Audio_1}}", "{{Audio_2}}", "{{Audio_3}}", "{{Audio_4}}", "{{Audio_5}}"].filter((a) => a !== "")
                  const sentenceList = ["{{Sentence_1}}", "{{Sentence_2}}", "{{Sentence_3}}", "{{Sentence_4}}", "{{Sentence_5}}"].filter((a) => a !== "")
                  
                  const randomIdx = Math.floor(Date.now()/86400000) % audioList.length
                  
                  currentAudio.src = audioList[randomIdx]
                  currentSentence.innerText = sentenceList[randomIdx]
                
                  currentAudio.play()
                  
                  const word = "{{Word}}"
                  const pos = "{{POS}}"
                  const gender = "{{Gender}}"
                  
                  if (pos.indexOf('NOM') !== -1) {
                    let displayWord = (gender === 'm' ? "le " : "la ") + word;
                    const vowels = ['a', 'e', 'i', 'o', 'u', 'y', 'h'];
                    if (vowels.indexOf(word.charAt(0).toLowerCase()) !== -1) {
                      displayWord = "l'" + word;
                    }
                    document.getElementById('word').innerText = displayWord
                  }
                
                  function handleSentenceClick() {
                    currentSentence.classList.toggle("hidden")
                  }
                }
                </script>
            """),
            "afmt": inspect.cleandoc("""
                <main class="card-content">
                  <section class="front">
                    <div class="word-container">
                      <span id="word">{{Word}}</span>
                      <span id="ipa">[{{IPA}}]</span>
                      {{#Word_Feminine}}
                        <span class="separator">/</span>
                        <span id="word-feminine">{{Word_Feminine}}</span>
                        <span id="ipa-feminine">[{{IPA_Feminine}}]</span>
                      {{/Word_Feminine}}
                      {{#Word_Plural}}
                        <span class="separator">/</span>
                        <span id="word-plural">{{Word_Plural}}</span>
                        <span id="ipa-plural">[{{IPA_Plural}}]</span>
                      {{/Word_Plural}}
                    </div>
                    <div class="sentence-container">
                      <span id="current-sentence">{{Sentence_1}}</span>
                    </div>
                    <div class="audio-container">
                      <audio id="current-audio" controls="" src="{{Audio_1}}" />
                    </div>
                  </section>
                  <hr>
                  <section class="back">
                    <div class="meaning-container">
                      <span id="meaning">{{Meaning}}</span>
                    </div>
                    <div class="translation-container">
                      <span id="current-translation">{{Translation_1}}</span>
                    </div>
                    <hr>
                    <div class="radio-container">
                      <input type="radio" id="idx1" name="idx" value="0" onchange="handleRadioChange(this)">
                      <label for="idx1" onclick="">1</label>
                      <input type="radio" id="idx2" name="idx" value="1" onchange="handleRadioChange(this)">
                      <label for="idx2" onclick="">2</label>
                      <input type="radio" id="idx3" name="idx" value="2" onchange="handleRadioChange(this)">
                      <label for="idx3" onclick="">3</label>
                      {{#Sentence_4}}
                        <input type="radio" id="idx4" name="idx" value="3" onchange="handleRadioChange(this)">
                        <label for="idx4" onclick="">4</label>
                      {{/Sentence_4}}
                      {{#Sentence_5}}
                        <input type="radio" id="idx5" name="idx" value="4" onchange="handleRadioChange(this)">
                        <label for="idx5" onclick="">5</label>
                      {{/Sentence_5}}
                    </div>
                  </section>
                </main>
                
                <script>
                {
                  const currentAudio = document.getElementById('current-audio')
                  const currentSentence = document.getElementById('current-sentence')
                  const currentTranslation = document.getElementById('current-translation')
                  
                  const audioList = ["{{Audio_1}}", "{{Audio_2}}", "{{Audio_3}}", "{{Audio_4}}", "{{Audio_5}}"].filter((a) => a !== "")
                  const sentenceList = ["{{Sentence_1}}", "{{Sentence_2}}", "{{Sentence_3}}", "{{Sentence_4}}", "{{Sentence_5}}"].filter((a) => a !== "")
                  const translationList = ["{{Translation_1}}", "{{Translation_2}}", "{{Translation_3}}", "{{Translation_4}}", "{{Translation_5}}"].filter((a) => a !== "")
                  
                  const randomIdx = Math.floor(Date.now()/86400000) % audioList.length
                  
                  currentAudio.src = audioList[randomIdx]
                  currentSentence.innerText = sentenceList[randomIdx]
                  currentTranslation.innerText = translationList[randomIdx]
                  
                  document.getElementById(`idx${randomIdx+1}`).checked = true
                  
                  const word = "{{Word}}"
                  const pos = "{{POS}}"
                  const gender = "{{Gender}}"
                  
                  if (pos.indexOf('NOM') !== -1) {
                    let displayWord = (gender === 'm' ? "le " : "la ") + word;
                    const vowels = ['a', 'e', 'i', 'o', 'u', 'y', 'h'];
                    if (vowels.indexOf(word.charAt(0).toLowerCase()) !== -1) {
                      displayWord = "l'" + word;
                    }
                    document.getElementById('word').innerText = displayWord
                  }
                  
                  function handleRadioChange(src) {
                    currentAudio.src = audioList[src.value]
                    currentSentence.innerText = sentenceList[src.value]
                    currentTranslation.innerText = translationList[src.value]
                
                    currentAudio.play()
                  }
                }
                </script>
            """),
        },
    ],
    css=inspect.cleandoc("""
        :root {
          --card-bg: #ffffff;
          --text-primary: #1a1a1a;
          --text-secondary: #666666;
          --accent-color: #007aff;
          --divider: #eeeeee;
          --shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
        }
        
        .night_mode {
          --card-bg: #2c2c2e;
          --text-primary: #ffffff;
          --text-secondary: #a0a0a0;
          --accent-color: #0a84ff;
          --divider: #3e3e40;
          --shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        }
        
        .card {
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
          font-size: 18px;
          text-align: center;
          color: var(--text-primary);
          background-color: #f2f2f7; /* iOS-like background */
          margin: 0;
          padding: 20px;
        }
        
        .night_mode.card {
          background-color: #1c1c1e;
        }
        
        .card-content {
          background-color: var(--card-bg);
          border-radius: 16px;
          box-shadow: var(--shadow);
          padding: 24px;
          max-width: 500px;
          margin: 0 auto;
        }
        
        /* Header / Word section */
        .word-container {
          margin-bottom: 20px;
        }
        
        #word {
          font-size: 48px;
          font-weight: 700;
          display: block;
          margin-bottom: 4px;
        }
        
        #ipa {
          font-size: 24px;
          color: var(--text-secondary);
          font-family: "Lucida Sans Unicode", "Arial Unicode MS", sans-serif;
        }
        
        .separator {
          margin: 0 8px;
          color: var(--divider);
        }
        
        /* Audio section */
        .audio-container {
          margin: 16px 0;
        }
        
        audio {
          width: 100%;
          height: 40px;
        }
        
        /* Meaning & Examples */
        .meaning-container {
          margin: 20px 0;
          font-size: 48px;
          font-weight: 700;
        }
        
        .sentence-container {
          margin: 16px 0 8px 0;
          font-size: 24px;
          font-weight: 600;
          color: var(--text-secondary);
          cursor: pointer;
        }
        
        #current-sentence.hidden {
          filter: blur(12px);
          opacity: 0.3;
        }
        
        .translation-container {
          margin-bottom: 24px;
          font-size: 24px;
          font-weight: 600;
          color: var(--text-secondary);
        }
        
        hr {
          border: 0;
          border-top: 1px solid var(--divider);
          margin: 20px 0;
        }
        
        /* Pill Selectors */
        .radio-container {
          display: flex;
          justify-content: center;
          flex-wrap: wrap;
          gap: 8px;
          margin-top: 20px;
        }
        
        .radio-container input[type="radio"] {
          display: none;
        }
        
        .radio-container label {
          padding: 8px 16px;
          font-size: 20px;
          font-weight: 600;
          border-radius: 20px;
          background-color: var(--card-bg);
          border: 1px solid var(--divider);
          cursor: pointer;
          transition: all 0.2s ease;
          color: var(--text-secondary);
          -webkit-tap-highlight-color: transparent;
        }
        
        .radio-container input[type="radio"]:checked + label {
          background-color: var(--accent-color);
          color: white;
          border-color: var(--accent-color);
          box-shadow: 0 2px 8px rgba(0, 122, 255, 0.3);
        }
        
        .radio-container label:hover {
          background-color: var(--divider);
        }
     """),
)


def parse_lexicon(file_path, limit=1000):
    data_map = {}
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            ortho = row["ortho"]
            cgram = row["Lexique4__Cgram"]
            freq = float(row["Lexique4__FreqMot"]) if row["Lexique4__FreqMot"] else 0.0
            key = f"{ortho}_{cgram}"
            row["freq"] = freq
            row["derivatives"] = []
            data_map[key] = row

    # for some reason, OpenLexicon doesn't handle lemmes of non-pure ADJ type. so do it manually
    data_map["ma_ADJ:pos"]["Lexique4__Lemme"] = "mon"
    data_map["mes_ADJ:pos"]["Lexique4__Lemme"] = "mon"
    data_map["nos_ADJ:pos"]["Lexique4__Lemme"] = "notre"
    data_map["ta_ADJ:pos"]["Lexique4__Lemme"] = "ton"
    data_map["tes_ADJ:pos"]["Lexique4__Lemme"] = "ton"
    data_map["vos_ADJ:pos"]["Lexique4__Lemme"] = "votre"
    data_map["sa_ADJ:pos"]["Lexique4__Lemme"] = "son"
    data_map["ses_ADJ:pos"]["Lexique4__Lemme"] = "son"
    data_map["leurs_ADJ:pos"]["Lexique4__Lemme"] = "leur"
    data_map["mienne_ADJ:pos"]["Lexique4__Lemme"] = "mien"
    data_map["miens_ADJ:pos"]["Lexique4__Lemme"] = "mien"
    data_map["miennes_ADJ:pos"]["Lexique4__Lemme"] = "mien"
    data_map["tienne_ADJ:pos"]["Lexique4__Lemme"] = "tien"
    data_map["tiens_ADJ:pos"]["Lexique4__Lemme"] = "tien"
    data_map["tiennes_ADJ:pos"]["Lexique4__Lemme"] = "tien"
    data_map["sienne_ADJ:pos"]["Lexique4__Lemme"] = "sien"
    data_map["siens_ADJ:pos"]["Lexique4__Lemme"] = "sien"
    data_map["siennes_ADJ:pos"]["Lexique4__Lemme"] = "sien"
    data_map["nôtres_ADJ:pos"]["Lexique4__Lemme"] = "nôtre"
    data_map["vôtres_ADJ:pos"]["Lexique4__Lemme"] = "vôtre"
    data_map["une_ART:ind"]["Lexique4__Lemme"] = "un"
    data_map["une_ADJ:num"]["Lexique4__Lemme"] = "un"
    data_map["cents_ADJ:num"]["Lexique4__Lemme"] = "cent"
    data_map["tels_ADJ:ind"]["Lexique4__Lemme"] = "tel"
    data_map["telle_ADJ:ind"]["Lexique4__Lemme"] = "tel"
    data_map["telles_ADJ:ind"]["Lexique4__Lemme"] = "tel"
    data_map["quelle_ADJ:int"]["Lexique4__Lemme"] = "quel"
    data_map["quels_ADJ:int"]["Lexique4__Lemme"] = "quel"
    data_map["quelles_ADJ:int"]["Lexique4__Lemme"] = "quel"
    data_map["nulle_ADJ:ind"]["Lexique4__Lemme"] = "nul"
    data_map["nuls_ADJ:ind"]["Lexique4__Lemme"] = "nul"
    data_map["nulles_ADJ:ind"]["Lexique4__Lemme"] = "nul"
    data_map["aucune_ADJ:ind"]["Lexique4__Lemme"] = "aucun"
    data_map["aucus_ADJ:ind"]["Lexique4__Lemme"] = "aucun"
    data_map["aucunes_ADJ:ind"]["Lexique4__Lemme"] = "aucun"
    data_map["certaine_ADJ:ind"]["Lexique4__Lemme"] = "certain"
    data_map["certains_ADJ:ind"]["Lexique4__Lemme"] = "certain"
    data_map["certaines_ADJ:ind"]["Lexique4__Lemme"] = "certain"
    data_map["mainte_ADJ:ind"]["Lexique4__Lemme"] = "maint"
    data_map["maints_ADJ:ind"]["Lexique4__Lemme"] = "maint"
    data_map["maintes_ADJ:ind"]["Lexique4__Lemme"] = "maint"
    data_map["toute_ADJ:ind"]["Lexique4__Lemme"] = "tout"
    data_map["tous_ADJ:ind"]["Lexique4__Lemme"] = "tout"
    data_map["toutes_ADJ:ind"]["Lexique4__Lemme"] = "tout"
    data_map["diverses_ADJ:ind"]["Lexique4__Lemme"] = "divers"
    data_map["ces_ADJ:dem"]["Lexique4__Lemme"] = "ce"
    data_map["cet_ADJ:dem"]["Lexique4__Lemme"] = "ce"
    data_map["cette_ADJ:dem"]["Lexique4__Lemme"] = "ce"

    for key, v in list(data_map.items()):
        if v["ortho"] != v["Lexique4__Lemme"]:
            parent_key = f"{v['Lexique4__Lemme']}_{v['Lexique4__Cgram']}"
            if parent_key in data_map:
                r = data_map[parent_key]
                r["freq"] += v["freq"]
                r["derivatives"].append(v)

    filtered = [
        v
        for v in data_map.values()
        if "'" not in v["ortho"]
        and v["ortho"] == v["Lexique4__Lemme"]  # skip derivatives
        and len(v["ortho"]) != 1
        or f"{v['ortho']}_{v['Lexique4__Cgram']}"
        in ["à_PRE", "a_AUX", "y_PRO:per", "ô_NOM"]  # skip garbage
        and v["Lexique4__Cgram"] != "AUX"  # skip past compound
    ]
    filtered.sort(key=lambda x: x["freq"], reverse=True)
    return filtered[:limit]


# --- PIPELINE PHASES ---


def phase_text_preparation(words_progress, global_state, limit):
    print("=== Phase: Text Preparation ===")
    top_words = parse_lexicon("OpenLexicon.tsv", limit=limit)

    # 1. Identify which keys should exist based on current top_words
    target_keys = set()
    key_to_info = {}
    for idx, word_info in enumerate(top_words):
        word = word_info["ortho"]
        key = f"{word}_{word_info['Lexique4__Cgram']}"
        target_keys.add(key)
        key_to_info[key] = (idx, word_info)

    # 2. Filter words_progress: remove keys no longer in top_words
    current_keys = list(words_progress.keys())
    for key in current_keys:
        if key not in target_keys:
            print(f"Removing '{key}' from progress (no longer in top {limit})")
            del words_progress[key]

    # 3. Identify missing or incomplete entries and create requests
    requests = []
    for key in target_keys:
        idx, word_info = key_to_info[key]
        word = word_info["ortho"]

        # If already in progress and has content, skip
        if key in words_progress and "meaning" in words_progress[key]:
            # Update ranking in case it changed
            words_progress[key]["ranking"] = idx + 1
            continue

        # Prepare prompt for missing content
        derivatives_info = ""
        fem_form_hint = ""
        fem_ipa_hint = ""
        if word_info.get("derivatives"):
            sorted_derivs = sorted(
                word_info["derivatives"], key=lambda x: x["freq"], reverse=True
            )
            derivs_str = ", ".join(
                [f"{d['ortho']} (freq: {d['freq']})" for d in sorted_derivs[:15]]
            )
            derivatives_info = (
                f"\nCommon inflections/variants (sorted by frequency): {derivs_str}"
            )
            if "ADJ" in word_info["Lexique4__Cgram"].split(":"):
                for d in word_info["derivatives"]:
                    if (
                        d.get("Lexique4__Genre") == "f"
                        and d.get("Lexique4__Nombre") == "s"
                    ):
                        fem_form_hint = d["ortho"]
                        fem_ipa_hint = d["Lexique4__Phono_IPA"]
                        break

        prompt = inspect.cleandoc(f"""
            Target Word: {word_info["ortho"]}
            Part of Speech: {word_info["Lexique4__Cgram"]}
            Word variants: {derivatives_info}
            Feminine form hint: {fem_form_hint}
            Feminine IPA hint: {fem_ipa_hint}

            Task: Generate content for a language learning card.

            General Instructions:
            - Target audience: A1 French learners.
            - Tone: Natural and conversational.
            - Variety: Use diverse grammatical structures in examples.
        """)

        requests.append(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "config": {
                    "response_mime_type": "application/json",
                    "response_schema": WordContent,
                },
                "metadata": {"key": key},
            }
        )

        # Initialize or update basic info
        if key not in words_progress:
            words_progress[key] = {}

        words_progress[key].update(
            {
                "word": word,
                "ranking": idx + 1,
                "gender": word_info.get("Lexique4__Genre", ""),
                "pos": word_info["Lexique4__Cgram"],
                "ipa": word_info["Lexique4__Phono_IPA"],
            }
        )

    if not requests:
        print("No new words to process.")
        return False
    else:
        print(f"Starting Batch Text Job with {len(requests)} requests...")
        batch_job = client.batches.create(model=GEMINI_TEXT_MODEL, src=requests)
        if global_state.get("text_batch_job_names") is None:
            global_state["text_batch_job_names"] = []
        global_state["text_batch_job_names"].append(batch_job.name)
        global_state["phase"] = "text_polling"
        return True


def phase_text_polling(words_progress, global_state, progress_file, full_progress):
    job_name = global_state["text_batch_job_names"][-1]
    print(f"=== Phase: Text Polling ({job_name}) ===")

    while True:
        job = client.batches.get(name=job_name)
        print(f"[{time.strftime('%H:%M:%S')}] Job state: {job.state.name}")

        if job.state.name == "JOB_STATE_SUCCEEDED":
            print("Retrieving results...")
            inlined_responses = job.dest.inlined_responses
            for res in inlined_responses:
                try:
                    key = res.metadata.get("key")
                    val = json.loads(res.response.text)
                    if key in words_progress:
                        words_progress[key].update(val)
                    else:
                        print(f"unknown key: {key}")
                except Exception as e:
                    print(f"unexpected error for res: {res}: {e}")

            global_state["phase"] = None
            with open(progress_file, "w") as f:
                json.dump(full_progress, f, indent=2, ensure_ascii=False)
            return True
        elif job.state.name in [
            "JOB_STATE_FAILED",
            "JOB_STATE_CANCELLED",
            "JOB_STATE_EXPIRED",
        ]:
            print(f"Job failed with state: {job.state.name}")
            global_state["phase"] = None
            return False

        time.sleep(60)


def phase_audio_preparation(words_progress, global_state):
    print("=== Phase: Audio Preparation ===")
    requests = []
    chunk_limit = 200
    processed_count = 0

    for key, data in words_progress.items():
        if processed_count >= chunk_limit:
            break

        if "examples" not in data:
            continue

        # Check if this word still needs audio
        needs_audio = any(ex["audio"] is None for ex in data["examples"])
        if not needs_audio:
            continue

        processed_count += 1
        for i, ex in enumerate(data["examples"]):
            if ex["audio"] is not None:
                continue

            prompt = inspect.cleandoc(f"""
                # AUDIO PROFILE
                Character: A native French speaker.
                ## THE SCENE
                Context: A natural daily conversation.
                ### DIRECTOR'S NOTES
                Pacing: Natural conversational speed. 
                Tone: Vibrant and friendly.
                #### TRANSCRIPT
                {ex["fr"]}
            """)
            voice_name = random.choice(
                FEMALE_VOICES if ex.get("gender_context") == "f" else MALE_VOICES
            )
            requests.append(
                {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "config": {
                        "response_modalities": ["AUDIO"],
                        "speech_config": {
                            "voice_config": {
                                "prebuilt_voice_config": {"voice_name": voice_name}
                            }
                        },
                    },
                    "metadata": {"key": f"{key}||{i}"},
                }
            )

    if not requests:
        print("No new audio to generate.")
        return False
    else:
        print(
            f"Starting Batch Audio Job for {processed_count} words ({len(requests)} requests)..."
        )
        batch_job = client.batches.create(model=GEMINI_TTS_MODEL, src=requests)
        if global_state.get("audio_batch_job_names") is None:
            global_state["audio_batch_job_names"] = []
        global_state["audio_batch_job_names"].append(batch_job.name)
        global_state["phase"] = "audio_polling"
        return True


def phase_audio_polling(words_progress, global_state, progress_file, full_progress):
    job_name = global_state["audio_batch_job_names"][-1]
    print(f"=== Phase: Audio Polling ({job_name}) ===")

    while True:
        job = client.batches.get(name=job_name)
        print(f"[{time.strftime('%H:%M:%S')}] Job state: {job.state.name}")

        if job.state.name == "JOB_STATE_SUCCEEDED":
            print("Retrieving audio results...")
            inlined_responses = job.dest.inlined_responses
            for res in inlined_responses:
                full_key = res.metadata.get("key")
                key, ex_idx = full_key.split("||")
                ex_idx = int(ex_idx)
                try:
                    audio_data = (
                        res.response.candidates[0].content.parts[0].inline_data.data
                    )
                    if audio_data:
                        safe_key = key.replace(":", "_")
                        audio_filename = f"{DECK_ID}_{safe_key}_{ex_idx}.mp3"
                        audio_path = os.path.join(".media", audio_filename)
                        command = [
                            "ffmpeg",
                            "-y",
                            "-f",
                            "s16le",
                            "-ar",
                            "24000",
                            "-ac",
                            "1",
                            "-i",
                            "pipe:0",
                            "-codec:a",
                            "libmp3lame",
                            "-b:a",
                            "32k",
                            audio_path,
                        ]
                        process = subprocess.Popen(
                            command, stdin=subprocess.PIPE, stderr=subprocess.PIPE
                        )
                        process.communicate(input=audio_data)
                        if key in words_progress:
                            words_progress[key]["examples"][ex_idx]["audio"] = (
                                audio_filename
                            )
                    else:
                        print(f"Missing audio data for key: {full_key}")
                except Exception as e:
                    print(f"unexpected error for res: {res}: {e}")
                    if key in words_progress:
                        words_progress[key]["examples"][ex_idx]["audio"] = "ERROR"

            global_state["phase"] = None

            with open(progress_file, "w") as f:
                json.dump(full_progress, f, indent=2, ensure_ascii=False)
            return True
        elif job.state.name in [
            "JOB_STATE_FAILED",
            "JOB_STATE_CANCELLED",
            "JOB_STATE_EXPIRED",
        ]:
            print(f"Job failed with state: {job.state.name}")
            global_state["phase"] = None
            return False
        time.sleep(60)


def phase_packaging(words_progress):
    print("=== Phase: Packaging ===")
    deck = genanki.Deck(DECK_ID, "French Vocabulary by Frequency")
    package_media = []

    for key, data in words_progress.items():
        if "examples" not in data:
            continue
        fields = [
            data["word"],
            str(data["ranking"]),
            data.get("feminine_form", ""),
            data.get("plural_form", ""),
            data["gender"],
            data["pos"],
            data["ipa"],
            data.get("feminine_ipa", ""),
            data.get("plural_ipa", ""),
            data["meaning"],
        ]
        random.shuffle(data["examples"])
        for i in range(5):
            if i < len(data["examples"]):
                ex = data["examples"][i]
                audio = ex["audio"]
                fields.extend(
                    [ex["fr"], ex["en"], ex["audio"], f"[sound:{ex['audio']}]"]
                )
                if audio:
                    package_media.append(os.path.join(".media", audio))
            else:
                fields.extend(["", "", "", ""])

        # Ensure all fields are strings to avoid genanki TypeError
        fields = [str(f) if f is not None else "" for f in fields]

        note = genanki.Note(model=FRENCH_CHUNK_MODEL, fields=fields)
        deck.add_note(note)

    package = genanki.Package(deck)
    package.media_files = list(set(package_media))
    package.write_to_file("french_vocab.apkg")
    print(f"Package created with {len(words_progress)} items.")
    return True


def clean_assets():
    print("Cleaning assets...")
    files_to_remove = [".progress.json", "french_vocab.apkg"]
    for f in files_to_remove:
        if os.path.exists(f):
            os.remove(f)
            print(f"  Removed {f}")
    if os.path.exists(".media"):
        shutil.rmtree(".media")
        print("  Removed .media/ directory")
    print("Assets cleared.")


# --- MAIN RUNNER ---


def process_pipeline():
    limit = int(os.environ.get("MAX_WORDS", 1000))
    progress_file = ".progress.json"

    if os.path.exists(progress_file):
        with open(progress_file, "r") as f:
            full_progress = json.load(f)
    else:
        full_progress = {"global_state": {}, "words": {}}

    global_state = full_progress.get("global_state", {})
    words_progress = full_progress.get("words", {})

    os.makedirs(".media", exist_ok=True)

    # Determine starting phase: if we have a persisted polling phase, use it.
    # Otherwise, start from text_preparation.
    phase = global_state.get("phase", "text_preparation")

    try:
        while True:
            if phase == "text_polling":
                if phase_text_polling(
                    words_progress, global_state, progress_file, full_progress
                ):
                    phase = "audio_preparation"
                else:
                    phase = "text_preparation"
                continue

            if phase == "text_preparation":
                if phase_text_preparation(words_progress, global_state, limit):
                    # Save state (including phase="text_polling" set inside the function)
                    full_progress["global_state"] = global_state
                    full_progress["words"] = words_progress
                    with open(progress_file, "w") as f:
                        json.dump(full_progress, f, indent=2, ensure_ascii=False)
                    phase = "text_polling"
                else:
                    phase = "audio_preparation"
                continue

            if phase == "audio_preparation":
                if phase_audio_preparation(words_progress, global_state):
                    # Save state (including phase="audio_polling" set inside the function)
                    full_progress["global_state"] = global_state
                    full_progress["words"] = words_progress
                    with open(progress_file, "w") as f:
                        json.dump(full_progress, f, indent=2, ensure_ascii=False)
                    phase = "audio_polling"
                else:
                    phase = "packaging"
                continue

            if phase == "audio_polling":
                if phase_audio_polling(
                    words_progress, global_state, progress_file, full_progress
                ):
                    phase = "packaging"
                else:
                    phase = "audio_preparation"
                continue

            if phase == "packaging":
                phase_packaging(words_progress)
                # After successful packaging, we can clear the transient phase if we want,
                # but we'll break anyway.
                break

    except Exception as e:
        import traceback

        print(f"\nFATAL ERROR: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="French Vocab Anki Batch Generator")
    parser.add_argument(
        "--clean", action="store_true", help="Clear all progress and media assets"
    )
    args = parser.parse_args()

    if args.clean:
        clean_assets()
    else:
        process_pipeline()
