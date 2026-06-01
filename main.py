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
OUTPUT_APKG = "output.apkg"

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
            The English translation MUST correspond strictly to the specified Part of Speech.
            Examples:
            - If Target Word is "manger" (VERB): "to eat"
            - If Target Word is "de" (PRE): "of / from"
            - If Target Word is "bon" (ADV): "well / good (as an adverb)"
            Do not include meanings of other parts of speech.
        """)
    )
    feminine_form: Optional[str] = Field(
        None,
        description="Feminine singular form. REQUIRED only if Target Word is musculine form and Part of Speech is ADJ/NOUN and has a natural feminine equivalent."
    )
    feminine_ipa: Optional[str] = Field(
        None,
        description="IPA of Feminine singular form. REQUIRED only if feminine_form is not empty.",
    )
    plural_form: Optional[str] = Field(
        None,
        description="Plural form. REQUIRED only if Part of Speech is ADJ:pos.",
    )
    plural_ipa: Optional[str] = Field(
        None,
        description="IPA of Plural form. REQUIRED only if plural_form is not empty.",
    )
    examples: List[ExampleSentence] = Field(
        description="3-5 ultra-short (2-6 words) conversational sentences. The target word MUST function ONLY as the specified Part of Speech."
    )


# Define Anki Model
MODEL = genanki.Model(
    MODEL_ID,
    "French Listening Chunk (Interactive)",
    fields=[
        {"name": "Ranking"},
        {"name": "Word"},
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
                <main class="card-content question">
                  <div class="card-meta">
                    <span class="rank-badge">Rank #{{Ranking}}</span>
                    <span class="pos-badge">{{POS}}</span>
                  </div>
                  
                  <section class="front">
                    {{#Word_Feminine}}
                      <!-- Compact horizontal layout (Masc + Fem + optional Plur) -->
                      <div class="words-inline-container">
                        <div class="word-col">
                          <span class="word-col-label">masc</span>
                          <span class="word-col-value">{{Word}}</span>
                          <span class="word-col-ipa">[{{IPA}}]</span>
                        </div>
                        <div class="word-col">
                          <span class="word-col-label">fem</span>
                          <span class="word-col-value">{{Word_Feminine}}</span>
                          <span class="word-col-ipa">[{{IPA_Feminine}}]</span>
                        </div>
                        {{#Word_Plural}}
                          <div class="word-col">
                            <span class="word-col-label">plur</span>
                            <span class="word-col-value">{{Word_Plural}}</span>
                            <span class="word-col-ipa">[{{IPA_Plural}}]</span>
                          </div>
                        {{/Word_Plural}}
                      </div>
                    {{/Word_Feminine}}

                    {{^Word_Feminine}}
                      {{#Word_Plural}}
                        <!-- Compact horizontal layout (Sing + Plur) -->
                        <div class="words-inline-container">
                          <div class="word-col">
                            <span class="word-col-label">sing</span>
                            <span class="word-col-value">{{Word}}</span>
                            <span class="word-col-ipa">[{{IPA}}]</span>
                          </div>
                          <div class="word-col">
                            <span class="word-col-label">plur</span>
                            <span class="word-col-value">{{Word_Plural}}</span>
                            <span class="word-col-ipa">[{{IPA_Plural}}]</span>
                          </div>
                        </div>
                      {{/Word_Plural}}
                      
                      {{^Word_Plural}}
                        <!-- Standard single word layout -->
                        <div class="word-header">
                          <h1 id="word">{{Word}}</h1>
                          <div class="ipa-container">
                            <span id="ipa">[{{IPA}}]</span>
                          </div>
                        </div>
                      {{/Word_Plural}}
                    {{/Word_Feminine}}

                    <div class="sentence-block">
                      <div class="sentence-row">
                        <div class="sentence-text-container">
                          <span id="current-sentence" class="hidden">{{Sentence_1}}</span>
                          <div class="sentence-hint" id="sentence-hint">
                            <svg class="eye-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                              <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                              <circle cx="12" cy="12" r="3"></circle>
                            </svg>
                            <span>Reveal Sentence</span>
                          </div>
                        </div>
                        
                        <button type="button" class="play-btn" id="play-btn">
                          <svg class="play-icon" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M8 5v14l11-7z"/>
                          </svg>
                          <svg class="pause-icon" viewBox="0 0 24 24" fill="currentColor" style="display:none;">
                            <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/>
                          </svg>
                        </button>
                      </div>
                    </div>
                    
                    <audio id="current-audio" src="{{Audio_1}}"></audio>
                  </section>
                
                  <script>
                {
                  const cardContent = document.currentScript.closest('.card-content');
                  const audio = cardContent.querySelector('#current-audio');
                  const playBtn = cardContent.querySelector('#play-btn');
                  const currentSentence = cardContent.querySelector('#current-sentence');
                  
                  const audioList = ["{{Audio_1}}", "{{Audio_2}}", "{{Audio_3}}", "{{Audio_4}}", "{{Audio_5}}"].filter((a) => a !== "");
                  const sentenceList = ["{{Sentence_1}}", "{{Sentence_2}}", "{{Sentence_3}}", "{{Sentence_4}}", "{{Sentence_5}}"].filter((a) => a !== "");
                  
                  const randomIdx = Math.floor(Date.now()/86400000) % audioList.length;
                  
                  audio.src = audioList[randomIdx];
                  currentSentence.innerText = sentenceList[randomIdx];
                
                  audio.play().catch(e => console.log("Autoplay prevented: ", e));
                  
                  const word = "{{Word}}";
                  const pos = "{{POS}}";
                  const gender = "{{Gender}}";
                  
                  const wordCols = cardContent.querySelectorAll('.word-col');
                  const vowels = ['a', 'e', 'i', 'o', 'u', 'y', 'h'];
                  
                  if (pos.indexOf('NOM') !== -1) {
                    if (wordCols.length > 0) {
                      wordCols.forEach(col => {
                        const labelEl = col.querySelector('.word-col-label');
                        const valueEl = col.querySelector('.word-col-value');
                        if (labelEl && valueEl) {
                          const label = labelEl.innerText.trim();
                          const val = valueEl.innerText.trim();
                          let displayWord = val;
                          
                          if (label === 'masc') {
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : "le ") + val;
                          } else if (label === 'fem') {
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : "la ") + val;
                          } else if (label === 'sing') {
                            const article = (gender === 'm' ? "le " : "la ");
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : article) + val;
                          } else if (label === 'plur') {
                            displayWord = "les " + val;
                          }
                          valueEl.innerText = displayWord;
                        }
                      });
                    } else {
                      const wordEl = cardContent.querySelector('#word');
                      if (wordEl) {
                        const val = wordEl.innerText.trim();
                        const article = (gender === 'm' ? "le " : "la ");
                        let displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : article) + val;
                        wordEl.innerText = displayWord;
                      }
                    }
                  }
                
                  function updateUI() {
                    const playIcon = playBtn.querySelector('.play-icon');
                    const pauseIcon = playBtn.querySelector('.pause-icon');
                    if (audio.paused) {
                      playIcon.style.display = 'block';
                      pauseIcon.style.display = 'none';
                      playBtn.classList.remove('playing');
                    } else {
                      playIcon.style.display = 'none';
                      pauseIcon.style.display = 'block';
                      playBtn.classList.add('playing');
                    }
                  }
                  
                  playBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    if (audio.paused) {
                      audio.play().catch(err => console.log(err));
                    } else {
                      audio.pause();
                    }
                  });
                  
                  audio.addEventListener('play', updateUI);
                  audio.addEventListener('pause', updateUI);
                  audio.addEventListener('ended', updateUI);
                  
                  const sentenceTextContainer = cardContent.querySelector('.sentence-text-container');
                  if (sentenceTextContainer) {
                    sentenceTextContainer.addEventListener('click', (e) => {
                      e.stopPropagation();
                      currentSentence.classList.toggle("hidden");
                      const hint = cardContent.querySelector('#sentence-hint');
                      if (currentSentence.classList.contains("hidden")) {
                        if (hint) hint.style.opacity = '1';
                      } else {
                        if (hint) hint.style.opacity = '0';
                      }
                    });
                  }
                  }
                  </script>
                </main>
            """),
            "afmt": inspect.cleandoc("""
                <main class="card-content answer">
                  <div class="card-meta">
                    <span class="rank-badge">Rank #{{Ranking}}</span>
                    <span class="pos-badge">{{POS}}</span>
                  </div>
                  
                  <section class="front">
                    {{#Word_Feminine}}
                      <!-- Compact horizontal layout (Masc + Fem + optional Plur) -->
                      <div class="words-inline-container">
                        <div class="word-col">
                          <span class="word-col-label">masc</span>
                          <span class="word-col-value">{{Word}}</span>
                          <span class="word-col-ipa">[{{IPA}}]</span>
                        </div>
                        <div class="word-col">
                          <span class="word-col-label">fem</span>
                          <span class="word-col-value">{{Word_Feminine}}</span>
                          <span class="word-col-ipa">[{{IPA_Feminine}}]</span>
                        </div>
                        {{#Word_Plural}}
                          <div class="word-col">
                            <span class="word-col-label">plur</span>
                            <span class="word-col-value">{{Word_Plural}}</span>
                            <span class="word-col-ipa">[{{IPA_Plural}}]</span>
                          </div>
                        {{/Word_Plural}}
                      </div>
                    {{/Word_Feminine}}

                    {{^Word_Feminine}}
                      {{#Word_Plural}}
                        <!-- Compact horizontal layout (Sing + Plur) -->
                        <div class="words-inline-container">
                          <div class="word-col">
                            <span class="word-col-label">sing</span>
                            <span class="word-col-value">{{Word}}</span>
                            <span class="word-col-ipa">[{{IPA}}]</span>
                          </div>
                          <div class="word-col">
                            <span class="word-col-label">plur</span>
                            <span class="word-col-value">{{Word_Plural}}</span>
                            <span class="word-col-ipa">[{{IPA_Plural}}]</span>
                          </div>
                        </div>
                      {{/Word_Plural}}
                      
                      {{^Word_Plural}}
                        <!-- Standard single word layout -->
                        <div class="word-header">
                          <h1 id="word">{{Word}}</h1>
                          <div class="ipa-container">
                            <span id="ipa">[{{IPA}}]</span>
                          </div>
                        </div>
                      {{/Word_Plural}}
                    {{/Word_Feminine}}

                    <div class="sentence-block">
                      <div class="sentence-row">
                        <div class="sentence-text-container">
                          <span id="current-sentence">{{Sentence_1}}</span>
                        </div>
                        
                        <button type="button" class="play-btn" id="play-btn">
                          <svg class="play-icon" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M8 5v14l11-7z"/>
                          </svg>
                          <svg class="pause-icon" viewBox="0 0 24 24" fill="currentColor" style="display:none;">
                            <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/>
                          </svg>
                        </button>
                      </div>
                    </div>
                    <audio id="current-audio" src="{{Audio_1}}"></audio>
                  </section>
                  
                  <hr>
                  
                  <section class="back">
                    <div class="translation-block">
                      <span id="current-translation">{{Translation_1}}</span>
                    </div>
                    
                    <div class="selector">
                        <div class="selector-title">Alternate Examples</div>
                        <div class="radio-container">
                        <input type="radio" id="idx1" name="idx" value="0">
                        <label for="idx1" onclick="">1</label>
                        <input type="radio" id="idx2" name="idx" value="1">
                        <label for="idx2" onclick="">2</label>
                        <input type="radio" id="idx3" name="idx" value="2">
                        <label for="idx3" onclick="">3</label>
                        {{#Sentence_4}}
                            <input type="radio" id="idx4" name="idx" value="3">
                            <label for="idx4" onclick="">4</label>
                        {{/Sentence_4}}
                        {{#Sentence_5}}
                            <input type="radio" id="idx5" name="idx" value="4">
                            <label for="idx5" onclick="">5</label>
                        {{/Sentence_5}}
                        </div>
                    </div>
                  </section>
                
                  <script>
                  {
                    const cardContent = document.currentScript.closest('.card-content');
                    const audio = cardContent.querySelector('#current-audio');
                  const playBtn = cardContent.querySelector('#play-btn');
                  const currentSentence = cardContent.querySelector('#current-sentence');
                  const currentTranslation = cardContent.querySelector('#current-translation');
                  
                  const audioList = ["{{Audio_1}}", "{{Audio_2}}", "{{Audio_3}}", "{{Audio_4}}", "{{Audio_5}}"].filter((a) => a !== "");
                  const sentenceList = ["{{Sentence_1}}", "{{Sentence_2}}", "{{Sentence_3}}", "{{Sentence_4}}", "{{Sentence_5}}"].filter((a) => a !== "");
                  const translationList = ["{{Translation_1}}", "{{Translation_2}}", "{{Translation_3}}", "{{Translation_4}}", "{{Translation_5}}"].filter((a) => a !== "");
                  
                  const randomIdx = Math.floor(Date.now()/86400000) % audioList.length;
                  
                  audio.src = audioList[randomIdx];
                  currentSentence.innerText = sentenceList[randomIdx];
                  currentTranslation.innerText = translationList[randomIdx];
                  
                  const activeRadio = cardContent.querySelector(`input[value="${randomIdx}"]`);
                  if (activeRadio) activeRadio.checked = true;
                  
                  const word = "{{Word}}";
                  const pos = "{{POS}}";
                  const gender = "{{Gender}}";
                  
                  const wordCols = cardContent.querySelectorAll('.word-col');
                  const vowels = ['a', 'e', 'i', 'o', 'u', 'y', 'h'];
                  
                  if (pos.indexOf('NOM') !== -1) {
                    if (wordCols.length > 0) {
                      wordCols.forEach(col => {
                        const labelEl = col.querySelector('.word-col-label');
                        const valueEl = col.querySelector('.word-col-value');
                        if (labelEl && valueEl) {
                          const label = labelEl.innerText.trim();
                          const val = valueEl.innerText.trim();
                          let displayWord = val;
                          
                          if (label === 'masc') {
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : "le ") + val;
                          } else if (label === 'fem') {
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : "la ") + val;
                          } else if (label === 'sing') {
                            const article = (gender === 'm' ? "le " : "la ");
                            displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : article) + val;
                          } else if (label === 'plur') {
                            displayWord = "les " + val;
                          }
                          valueEl.innerText = displayWord;
                        }
                      });
                    } else {
                      const wordEl = cardContent.querySelector('#word');
                      if (wordEl) {
                        const val = wordEl.innerText.trim();
                        const article = (gender === 'm' ? "le " : "la ");
                        let displayWord = (vowels.indexOf(val.charAt(0).toLowerCase()) !== -1 ? "l'" : article) + val;
                        wordEl.innerText = displayWord;
                      }
                    }
                  }
                  
                  function updateUI() {
                    const playIcon = playBtn.querySelector('.play-icon');
                    const pauseIcon = playBtn.querySelector('.pause-icon');
                    if (audio.paused) {
                      playIcon.style.display = 'block';
                      pauseIcon.style.display = 'none';
                      playBtn.classList.remove('playing');
                    } else {
                      playIcon.style.display = 'none';
                      pauseIcon.style.display = 'block';
                      playBtn.classList.add('playing');
                    }
                  }
                  
                  playBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    if (audio.paused) {
                      audio.play().catch(err => console.log(err));
                    } else {
                      audio.pause();
                    }
                  });
                  
                  audio.addEventListener('play', updateUI);
                  audio.addEventListener('pause', updateUI);
                  audio.addEventListener('ended', updateUI);
                  
                  const radioContainer = cardContent.querySelector('.radio-container');
                  if (radioContainer) {
                    const radios = radioContainer.querySelectorAll('input[type="radio"]');
                    radios.forEach(radio => {
                      radio.addEventListener('click', (e) => {
                        const val = parseInt(e.target.value);
                        audio.src = audioList[val];
                        currentSentence.innerText = sentenceList[val];
                        currentTranslation.innerText = translationList[val];
                        audio.play().catch(err => console.log(err));
                      });
                    });
                  }
                  }
                  </script>
                </main>
            """),
        },
    ],
    css=inspect.cleandoc("""
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        
        :root {
          --bg-gradient: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
          --card-bg: rgba(255, 255, 255, 0.85);
          --card-border: rgba(255, 255, 255, 0.6);
          --text-primary: #1e293b;
          --text-secondary: #64748b;
          --text-muted: #94a3b8;
          --accent-color: #6366f1;
          --accent-hover: #4f46e5;
          --accent-light: rgba(99, 102, 241, 0.1);
          --accent-glow: rgba(99, 102, 241, 0.2);
          --divider: rgba(226, 232, 240, 0.8);
          --badge-bg: #f1f5f9;
          --badge-border: #e2e8f0;
          --shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.05), 0 4px 12px -2px rgba(0, 0, 0, 0.02);
        }
        
        .night_mode, .nightMode {
          --bg-gradient: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
          --card-bg: rgba(30, 41, 59, 0.75);
          --card-border: rgba(255, 255, 255, 0.08);
          --text-primary: #f8fafc;
          --text-secondary: #cbd5e1;
          --text-muted: #64748b;
          --accent-color: #818cf8;
          --accent-hover: #a5b4fc;
          --accent-light: rgba(129, 140, 248, 0.15);
          --accent-glow: rgba(129, 140, 248, 0.3);
          --divider: rgba(255, 255, 255, 0.08);
          --badge-bg: rgba(255, 255, 255, 0.05);
          --badge-border: rgba(255, 255, 255, 0.05);
          --shadow: 0 20px 40px -15px rgba(0, 0, 0, 0.5);
        }
        
        .card {
          font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
          font-size: 16px;
          text-align: center;
          color: var(--text-primary);
          background: var(--bg-gradient);
          margin: 0;
          padding: 16px;
          align-items: center;
          justify-content: center;
          box-sizing: border-box;
          width: 100%;
        }
        
        .card-content {
          background: var(--card-bg);
          backdrop-filter: blur(16px);
          -webkit-backdrop-filter: blur(16px);
          border: 1px solid var(--card-border);
          border-radius: 24px;
          box-shadow: var(--shadow);
          padding: 24px;
          width: 100%;
          box-sizing: border-box;
          margin: auto;
          transition: transform 0.2s ease;
        }

        .card-content.answer {
          height: calc(100vh - 24px);
          position: relative;
        }

        .mobile .card-content.answer {
          height: calc(100vh - 256px);
        }
        
        /* Meta info */
        .card-meta {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }
        
        .rank-badge {
          font-size: 11px;
          font-weight: 800;
          color: var(--accent-color);
          background: var(--accent-light);
          padding: 4px 10px;
          border-radius: 10px;
          letter-spacing: 0.03em;
        }
        
        .pos-badge {
          font-size: 10px;
          font-weight: 800;
          color: var(--text-secondary);
          background: var(--badge-bg);
          border: 1px solid var(--badge-border);
          padding: 4px 10px;
          border-radius: 10px;
          letter-spacing: 0.05em;
          text-transform: uppercase;
        }
        
        /* Header / Word section */
        .word-header {
          margin-top: 16px;
        }
        
        #word {
          font-size: 48px;
          font-weight: 800;
          letter-spacing: -0.03em;
          margin-bottom: 16px;
          color: var(--text-primary);
          line-height: 1.1;
        }
        
        .ipa-container {
          display: inline-block;
        }
        
        #ipa {
          font-family: "Lucida Sans Unicode", "Arial Unicode MS", sans-serif;
          font-size: 18px;
          color: var(--text-secondary);
          background: var(--badge-bg);
          border: 1px solid var(--badge-border);
          padding: 4px 12px;
          border-radius: 12px;
          font-weight: 500;
        }
        
        /* Compact Horizontal Multi-word layout with top labels */
        .words-inline-container {
          display: flex;
          justify-content: center;
          align-items: flex-start;
          flex-wrap: wrap;
          gap: 16px;
          margin-top: 16px;
        }
        
        .word-col {
          display: inline-flex;
          flex-direction: column;
          align-items: center;
          gap: 6px;
          background: var(--badge-bg);
          border: 1px solid var(--badge-border);
          padding: 8px 16px;
          border-radius: 16px;
          min-width: 90px;
          transition: all 0.2s ease;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
          box-sizing: border-box;
        }
        
        .night_mode .word-col, .nightMode .word-col {
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }
        
        .word-col:hover {
          border-color: var(--accent-color);
          background: var(--accent-light);
        }
        
        .word-col-label {
          font-size: 8px;
          font-weight: 800;
          text-transform: uppercase;
          color: var(--accent-color);
          background: var(--accent-light);
          padding: 2px 6px;
          border-radius: 4px;
          letter-spacing: 0.05em;
          min-width: 32px;
          text-align: center;
        }
        
        .word-col-value {
          font-size: 20px;
          font-weight: 800;
          color: var(--text-primary);
          letter-spacing: -0.02em;
        }
        
        .word-col-ipa {
          font-family: "Lucida Sans Unicode", "Arial Unicode MS", sans-serif;
          font-size: 11px;
          color: var(--text-secondary);
        }
        
        /* Audio Player Button */
        .play-btn {
          position: absolute;
          right: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          width: 36px;
          height: 36px;
          border-radius: 50%;
          border: none;
          background: var(--accent-color);
          color: white;
          cursor: pointer;
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          box-shadow: 0 4px 12px var(--accent-glow);
          outline: none;
          padding: 0;
          flex-shrink: 0;
        }
        
        .play-btn:hover {
          background: var(--accent-hover);
          transform: scale(1.05);
        }
        
        .play-btn:active {
          transform: scale(0.95);
        }
        
        .play-btn svg {
          width: 16px;
          height: 16px;
        }
        
        /* Sentence Block Container */
        .sentence-block {
          background: var(--badge-bg);
          border: 1px solid var(--badge-border);
          border-radius: 18px;
          padding: 16px;
          box-sizing: border-box;
          transition: all 0.2s ease;
          text-align: center;
          margin-top: 40px;
        }
        
        .sentence-block:hover {
          border-color: var(--accent-color);
          background: var(--accent-light);
        }
        
        .sentence-row {
          display: flex;
          align-items: center;
          justify-content: center;
          position: relative;
        }
        
        .sentence-text-container {
          position: relative;
          min-height: 36px;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
        }
        
        #current-sentence {
          font-size: 18px;
          font-weight: 700;
          color: var(--text-primary);
          line-height: 1.4;
          transition: filter 0.3s ease, opacity 0.3s ease;
        }
        
        #current-sentence.hidden {
          filter: blur(8px);
          opacity: 0.15;
          user-select: none;
          pointer-events: none;
        }
        
        .sentence-hint {
          position: absolute;
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 13px;
          font-weight: 700;
          color: var(--accent-color);
          transition: opacity 0.2s ease;
          pointer-events: none;
        }
        
        .sentence-hint svg {
          width: 16px;
          height: 16px;
        }
        
        /* Translation Block Container */
        .translation-block {
          background: var(--accent-light);
          border: 1px dashed var(--accent-color);
          border-radius: 18px;
          padding: 16px;
          margin-top: 12px;
          margin-bottom: 20px;
          min-height: 68px;
          display: flex;
          align-items: center;
          justify-content: center;
          text-align: center;
          box-sizing: border-box;
        }
        
        #current-translation {
          font-size: 18px;
          font-weight: 700;
          color: var(--accent-color);
          line-height: 1.4;
        }
        
        hr {
          border: 0;
          height: 1px;
          background: linear-gradient(to right, transparent, var(--divider), transparent);
          margin: 24px 0;
        }

        .selector {
          position: absolute;
          bottom: 24px;
          left: 24px;
          width: calc(100% - 48px);
        }
        
        /* Tabs / Segmented Control */
        .selector-title {
          font-size: 10px;
          font-weight: 800;
          color: var(--text-muted);
          text-transform: uppercase;
          letter-spacing: 0.05em;
          margin-bottom: 12px;
        }
        
        .radio-container {
          display: flex;
          background: var(--badge-bg);
          border: 1px solid var(--badge-border);
          padding: 4px;
          border-radius: 14px;
          gap: 4px;
          margin-top: 8px;
          justify-content: space-between;
          width: 100%;
        }
        
        .radio-container input[type="radio"] {
          display: none;
        }
        
        .radio-container label {
          display: flex;
          align-items: center;
          justify-content: center;
          min-width: 38px;
          height: 34px;
          font-size: 24px;
          font-weight: 700;
          border-radius: 10px;
          cursor: pointer;
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
          color: var(--text-secondary);
          -webkit-tap-highlight-color: transparent;
        }
        
        .radio-container input[type="radio"]:checked + label {
          background: var(--card-bg);
          color: var(--accent-color);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03), 0 1px 3px rgba(0, 0, 0, 0.02);
        }
        
        .radio-container label:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.03);
        }
     """),
)

class Note(genanki.Note):
  @property
  def guid(self):
    return genanki.guid_for(self.fields[0], self.fields[1])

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
    known_derivatives = [
        {"key": "ma_ADJ:pos", "lemme": "mon"},
        {"key": "mes_ADJ:pos", "lemme": "mon"},
        {"key": "nos_ADJ:pos", "lemme": "notre"},
        {"key": "ta_ADJ:pos", "lemme": "ton"},
        {"key": "tes_ADJ:pos", "lemme": "ton"},
        {"key": "vos_ADJ:pos", "lemme": "votre"},
        {"key": "sa_ADJ:pos", "lemme": "son"},
        {"key": "ses_ADJ:pos", "lemme": "son"},
        {"key": "leurs_ADJ:pos", "lemme": "leur"},
        {"key": "mienne_ADJ:pos", "lemme": "mien"},
        {"key": "miens_ADJ:pos", "lemme": "mien"},
        {"key": "miennes_ADJ:pos", "lemme": "mien"},
        {"key": "tienne_ADJ:pos", "lemme": "tien"},
        {"key": "tiens_ADJ:pos", "lemme": "tien"},
        {"key": "tiennes_ADJ:pos", "lemme": "tien"},
        {"key": "sienne_ADJ:pos", "lemme": "sien"},
        {"key": "siens_ADJ:pos", "lemme": "sien"},
        {"key": "siennes_ADJ:pos", "lemme": "sien"},
        {"key": "une_ART:ind", "lemme": "un"},
        {"key": "une_ADJ:num", "lemme": "un"},
        {"key": "cents_ADJ:num", "lemme": "cent"},
        {"key": "tels_ADJ:ind", "lemme": "tel"},
        {"key": "telle_ADJ:ind", "lemme": "tel"},
        {"key": "telles_ADJ:ind", "lemme": "tel"},
        {"key": "quelle_ADJ:int", "lemme": "quel"},
        {"key": "quels_ADJ:int", "lemme": "quel"},
        {"key": "quelles_ADJ:int", "lemme": "quel"},
        {"key": "nulle_ADJ:ind", "lemme": "nul"},
        {"key": "nuls_ADJ:ind", "lemme": "nul"},
        {"key": "nulles_ADJ:ind", "lemme": "nul"},
        {"key": "aucune_ADJ:ind", "lemme": "aucun"},
        {"key": "aucuns_ADJ:ind", "lemme": "aucun"},
        {"key": "aucunes_ADJ:ind", "lemme": "aucun"},
        {"key": "certaine_ADJ:ind", "lemme": "certain"},
        {"key": "certains_ADJ:ind", "lemme": "certain"},
        {"key": "certaines_ADJ:ind", "lemme": "certain"},
        {"key": "mainte_ADJ:ind", "lemme": "maint"},
        {"key": "maints_ADJ:ind", "lemme": "maint"},
        {"key": "maintes_ADJ:ind", "lemme": "maint"},
        {"key": "toute_ADJ:ind", "lemme": "tout"},
        {"key": "tous_ADJ:ind", "lemme": "tout"},
        {"key": "toutes_ADJ:ind", "lemme": "tout"},
        {"key": "diverses_ADJ:ind", "lemme": "divers"},
        {"key": "ces_ADJ:dem", "lemme": "ce"},
        {"key": "cet_ADJ:dem", "lemme": "ce"},
        {"key": "cette_ADJ:dem", "lemme": "ce"}
    ]
    for derivative in known_derivatives:
        key = derivative["key"]
        lemme = derivative["lemme"]
        if key in data_map:
            data_map[key]["Lexique4__Lemme"] = lemme
        else:
            print(key, lemme)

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
        and (len(v["ortho"]) != 1 or f"{v['ortho']}_{v['Lexique4__Cgram']}" in ["à_PRE", "a_VER", "a_AUX", "y_PRO:per", "ô_NOM"])  # skip garbage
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
        plu_form_hint = ""
        plu_ipa_hint = ""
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
                    if (
                        d.get("Lexique4__Genre") == "p"
                    ):
                        plu_form_hint = d["ortho"]
                        plu_ipa_hint = d["Lexique4__Phono_IPA"]

        prompt = inspect.cleandoc(f"""
            Target Word: {word_info["ortho"]}
            Part of Speech: {word_info["Lexique4__Cgram"]}
            Word variants: {derivatives_info}
            Feminine form hint: {fem_form_hint}
            Feminine IPA hint: {fem_ipa_hint}
            Plural form hint: {plu_form_hint}
            Plural IPA hint: {plu_ipa_hint}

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
                        words_progress[key].update({k: v for k, v in val.items() if v is not None})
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
        needs_audio = any(ex.get("audio") is None for ex in data["examples"])
        if not needs_audio:
            continue

        processed_count += 1
        for i, ex in enumerate(data["examples"]):
            if ex.get("audio") is not None:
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


def render_anki_template(template_str, fields):
    import re
    # 1. Handle conditional blocks: {{#FieldName}} ... {{/FieldName}}
    def replace_conditional(match):
        field_name = match.group(1)
        content = match.group(2)
        val = fields.get(field_name, "")
        if val and val != "":
            return content
        return ""
    
    pattern = r"\{\{#([a-zA-Z0-9_]+)\}\}(.*?)\{\{/\1\}\}"
    rendered = template_str
    prev = None
    while rendered != prev:
        prev = rendered
        rendered = re.sub(pattern, replace_conditional, rendered, flags=re.DOTALL)
    
    # 2. Handle inverted conditional blocks: {{^FieldName}} ... {{/FieldName}}
    def replace_inverted(match):
        field_name = match.group(1)
        content = match.group(2)
        val = fields.get(field_name, "")
        if not val or val == "":
            return content
        return ""
        
    inverted_pattern = r"\{\{\^([a-zA-Z0-9_]+)\}\}(.*?)\{\{/\1\}\}"
    prev = None
    while rendered != prev:
        prev = rendered
        rendered = re.sub(inverted_pattern, replace_inverted, rendered, flags=re.DOTALL)

    # 3. Handle simple fields: {{FieldName}}
    def replace_field(match):
        field_name = match.group(1)
        val = fields.get(field_name, "")
        return str(val)
        
    field_pattern = r"\{\{([a-zA-Z0-9_]+)\}\}"
    rendered = re.sub(field_pattern, replace_field, rendered)
    return rendered


def generate_preview(model, data):
    import html
    import re
    qfmt = model.templates[0]["qfmt"]
    afmt = model.templates[0]["afmt"]
    
    fields_dict = {
        "Word": data["word"],
        "Ranking": str(data["ranking"]),
        "Word_Feminine": data.get("feminine_form", ""),
        "Word_Plural": data.get("plural_form", ""),
        "Gender": data["gender"],
        "POS": data["pos"],
        "IPA": data["ipa"],
        "IPA_Feminine": data.get("feminine_ipa", ""),
        "IPA_Plural": data.get("plural_ipa", ""),
        "Meaning": data["meaning"],
    }
    
    examples = data.get("examples", [])
    for i in range(5):
        if i < len(examples):
            ex = examples[i]
            fields_dict[f"Sentence_{i+1}"] = ex["fr"]
            fields_dict[f"Translation_{i+1}"] = ex["en"]
            fields_dict[f"Audio_{i+1}"] = os.path.join(".media", ex["audio"]) if ex.get("audio") else ""
        else:
            fields_dict[f"Sentence_{i+1}"] = ""
            fields_dict[f"Translation_{i+1}"] = ""
            fields_dict[f"Audio_{i+1}"] = ""

    qfmt_rendered = render_anki_template(qfmt, fields_dict)
    afmt_rendered = render_anki_template(afmt, fields_dict)
    
    # Make radio group names and IDs unique in preview to prevent conflicts
    q_light = qfmt_rendered.replace('name="idx"', 'name="idx_q_light"').replace('id="idx', 'id="idx_q_light_').replace('for="idx', 'for="idx_q_light_')
    q_dark = qfmt_rendered.replace('name="idx"', 'name="idx_q_dark"').replace('id="idx', 'id="idx_q_dark_').replace('for="idx', 'for="idx_q_dark_')
    a_light = afmt_rendered.replace('name="idx"', 'name="idx_a_light"').replace('id="idx', 'id="idx_a_light_').replace('for="idx', 'for="idx_a_light_')
    a_dark = afmt_rendered.replace('name="idx"', 'name="idx_a_dark"').replace('id="idx', 'id="idx_a_dark_').replace('for="idx', 'for="idx_a_dark_')

    def build_card_document(card_html, night_mode=False):
        mode_class = " night_mode" if night_mode else ""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <style>
    html,
    body {{
      width: 100%;
      height: 100%;
      margin: 0;
      overflow: hidden;
    }}

    {model.css}
  </style>
</head>
<body>
  <div class="card{mode_class}">
    {card_html}
  </div>
</body>
</html>
"""

    q_light_srcdoc = html.escape(build_card_document(q_light), quote=True)
    q_dark_srcdoc = html.escape(build_card_document(q_dark, night_mode=True), quote=True)
    a_light_srcdoc = html.escape(build_card_document(a_light), quote=True)
    a_dark_srcdoc = html.escape(build_card_document(a_dark, night_mode=True), quote=True)

    preview_html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>Anki Card Redesign Preview</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    body {{
      background: #0b0f19;
      color: #f8fafc;
      font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
      margin: 0;
      padding: 40px 20px;
      display: flex;
      flex-direction: column;
      align-items: center;
      box-sizing: border-box;
      overflow-x: hidden;
    }}
    html {{
      overflow-x: hidden;
    }}
    *, *::before, *::after {{
      box-sizing: border-box;
    }}
    .header {{
      text-align: center;
      margin-bottom: 40px;
      width: 100%;
      max-width: 720px;
    }}
    .header h1 {{
      font-size: 36px;
      font-weight: 800;
      margin-bottom: 10px;
      background: linear-gradient(135deg, #a5b4fc, #6366f1);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      letter-spacing: -0.02em;
    }}
    .header p {{
      color: #94a3b8;
      font-size: 16px;
      max-width: 600px;
      line-height: 1.6;
      margin: 0 auto;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 399px));
      gap: 40px;
      justify-content: center;
      justify-items: center;
      margin-top: 20px;
      width: 100%;
    }}
    .preview-card-container {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
    }}
    .preview-label {{
      font-size: 14px;
      font-weight: 700;
      color: #6366f1;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .device-frame {{
      --device-scale: 1;
      width: 393px;
      aspect-ratio: 393 / 852;
      border: 3px solid rgba(255, 255, 255, 0.12);
      border-radius: 44px;
      overflow: hidden;
      box-shadow: 0 10px 40px rgba(0, 0, 0, 0.35), inset 0 0 0 1px rgba(255, 255, 255, 0.05);
      background: #000;
      position: relative;
    }}
    .device-viewport {{
      position: absolute;
      top: 0;
      left: 0;
      width: 393px;
      height: 852px;
      transform: scale(var(--device-scale));
      transform-origin: top left;
      background: #000;
    }}
    .anki-header {{
      position: absolute;
      top: 0;
      left: 0;
      width: 393px;
      height: 96.67px;
      background-size: 100% 100%;
      background-repeat: no-repeat;
      z-index: 5;
    }}
    .anki-header.light {{
      background-image: url('assets/anki_header_light.png');
    }}
    .anki-header.dark {{
      background-image: url('assets/anki_header_dark.png');
    }}
    .anki-footer {{
      position: absolute;
      bottom: 0;
      left: 0;
      width: 393px;
      height: 82px;
      background-size: 100% 100%;
      background-repeat: no-repeat;
      z-index: 5;
    }}
    .anki-footer.light {{
      background-image: url('assets/anki_footer_light.png');
    }}
    .anki-footer.dark {{
      background-image: url('assets/anki_footer_dark.png');
    }}
    .preview-card {{
      position: absolute;
      top: 96.67px;
      left: 0;
      display: block;
      width: 393px;
      height: 755.33px;
      border: 0;
      background: transparent;
      z-index: 1;
    }}
    .device-notch {{
      position: absolute;
      top: 0;
      left: 50%;
      transform: translateX(-50%);
      width: 110px;
      height: 30px;
      background: #000;
      border-bottom-left-radius: 18px;
      border-bottom-right-radius: 18px;
      z-index: 10;
      pointer-events: none;
      display: flex;
      justify-content: center;
      align-items: center;
      padding-bottom: 2px;
    }}
    .device-notch-pill {{
      width: 45px;
      height: 4px;
      border-radius: 2px;
      background: rgba(255, 255, 255, 0.25);
    }}
    @media (max-width: 900px) {{
      body {{
        padding: 24px 8px;
      }}
      .header {{
        margin-bottom: 28px;
        padding: 0 8px;
        max-width: 100%;
      }}
      .header h1 {{
        font-size: 24px;
        line-height: 1.18;
        overflow-wrap: anywhere;
      }}
      .header p {{
        overflow-wrap: anywhere;
      }}
      .grid {{
        grid-template-columns: minmax(0, 1fr);
        gap: 28px;
        overflow: hidden;
      }}
      .preview-card-container {{
        width: 100%;
        max-width: 393px;
        overflow: hidden;
      }}
      .device-frame {{
        width: min(393px, calc(100vw - 16px));
        max-width: 100%;
        border-width: 2px;
      }}
    }}
  </style>
</head>
<body>

  <div class="header">
    <h1>Anki Card Design Redesign Preview</h1>
    <p>This preview is dynamically generated from the actual card templates and CSS defined in <code>main.py</code>. It uses <strong>{data['word']}</strong> as a sample card.</p>
  </div>

  <div class="grid">
    
    <!-- LIGHT THEME: QUESTION CARD -->
    <div class="preview-card-container">
      <div class="preview-label">Question Card (Light Mode)</div>
      <div class="device-frame">
        <div class="device-viewport">
          <div class="device-notch"><div class="device-notch-pill"></div></div>
          <div class="anki-header light"></div>
          <iframe class="preview-card" title="Question Card Light Mode" width="393" height="755" srcdoc="{q_light_srcdoc}"></iframe>
          <div class="anki-footer light"></div>
        </div>
      </div>
    </div>

    <!-- NIGHT THEME: QUESTION CARD -->
    <div class="preview-card-container">
      <div class="preview-label">Question Card (Dark Mode)</div>
      <div class="device-frame">
        <div class="device-viewport">
          <div class="device-notch"><div class="device-notch-pill"></div></div>
          <div class="anki-header dark"></div>
          <iframe class="preview-card" title="Question Card Dark Mode" width="393" height="755" srcdoc="{q_dark_srcdoc}"></iframe>
          <div class="anki-footer dark"></div>
        </div>
      </div>
    </div>

    <!-- LIGHT THEME: ANSWER CARD -->
    <div class="preview-card-container">
      <div class="preview-label">Answer Card (Light Mode)</div>
      <div class="device-frame">
        <div class="device-viewport">
          <div class="device-notch"><div class="device-notch-pill"></div></div>
          <div class="anki-header light"></div>
          <iframe class="preview-card" title="Answer Card Light Mode" width="393" height="755" srcdoc="{a_light_srcdoc}"></iframe>
          <div class="anki-footer light"></div>
        </div>
      </div>
    </div>

    <!-- NIGHT THEME: ANSWER CARD -->
    <div class="preview-card-container">
      <div class="preview-label">Answer Card (Dark Mode)</div>
      <div class="device-frame">
        <div class="device-viewport">
          <div class="device-notch"><div class="device-notch-pill"></div></div>
          <div class="anki-header dark"></div>
          <iframe class="preview-card" title="Answer Card Dark Mode" width="393" height="755" srcdoc="{a_dark_srcdoc}"></iframe>
          <div class="anki-footer dark"></div>
        </div>
      </div>
    </div>

  </div>
  <script>
    function syncDeviceScale() {{
      document.querySelectorAll('.device-frame').forEach((frame) => {{
        const viewport = frame.querySelector('.device-viewport');
        if (!viewport) return;
        frame.style.setProperty('--device-scale', String(frame.clientWidth / 393));
      }});
    }}

    window.addEventListener('resize', syncDeviceScale);
    syncDeviceScale();
  </script>
</body>
</html>
"""
    with open("preview.html", "w", encoding="utf-8") as f:
        f.write(preview_html_template)
    print("preview.html successfully synchronized with model templates.")


def phase_packaging(words_progress):
    print("=== Phase: Packaging ===")
    deck = genanki.Deck(DECK_ID, "French Vocabulary by Frequency")
    package_media = []

    for key, data in words_progress.items():
        if "examples" not in data:
            continue
        fields = [
            str(data["ranking"]),
            data["word"],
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

        deck.add_note(Note(model=MODEL, fields=fields))

    package = genanki.Package(deck)
    package.media_files = list(set(package_media))
    package.write_to_file(OUTPUT_APKG)
    print(f"Package created with {len(words_progress)} items.")

    # Generate interactive preview page synced with actual model CSS/templates
    sample_word = None
    # Prioritize a word with feminine and plural forms to demonstrate variant badges
    for key, data in words_progress.items():
        if data.get("feminine_form") and data.get("plural_form"):
            sample_word = data
            break
    if not sample_word:
        # Fallback to any word
        sample_word = next(iter(words_progress.values())) if words_progress else None
    
    if sample_word:
        try:
            generate_preview(MODEL, sample_word)
        except Exception as e:
            print(f"Failed to generate preview.html: {e}")

    return True


def clean_assets():
    print("Cleaning assets...")
    files_to_remove = [".progress.json", OUTPUT_APKG]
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
    phase = global_state.get("phase")
    if phase is None:
        phase = "text_preparation"

    try:
        while True:
            if phase == "text_preparation":
                if phase_text_preparation(words_progress, global_state, limit):
                    # Save state (including phase="text_polling" set inside the function)
                    phase = "text_polling"
                else:
                    phase = "audio_preparation"

                full_progress["global_state"] = global_state
                full_progress["words"] = {k: v for k, v in sorted(words_progress.items(), key=lambda item: item[1]["ranking"])}
                with open(progress_file, "w") as f:
                    json.dump(full_progress, f, indent=2, ensure_ascii=False)

                continue

            if phase == "text_polling":
                if phase_text_polling(
                    words_progress, global_state, progress_file, full_progress
                ):
                    phase = "audio_preparation"
                else:
                    phase = "text_preparation"
                continue

            if phase == "audio_preparation":
                if phase_audio_preparation(words_progress, global_state):
                    # Save state (including phase="audio_polling" set inside the function)
                    full_progress["global_state"] = global_state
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
