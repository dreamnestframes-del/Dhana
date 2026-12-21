#!/usr/bin/env python3
"""Builds script/SINGLE_PROMPT_GOOGLE_TTS.txt (Gemini TTS, voice Charon) and
script/NARRATION_TA_LABELLED.txt from script/narration_ta.json."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
HEAD = 'HOW ELEVATORS PREVENT FALLING — Tamil voice-over prompt\nGoogle AI Studio → Generate speech (Gemini TTS) · Single-speaker · Voice: Charon (alternatives: Orus, Iapetus) · Save the audio as WAV.\nIf AI Studio reads the English directions aloud: put everything above the line "TAMIL NARRATION:"'
P = json.load(open(os.path.join(ROOT, 'script', 'narration_ta.json')))['paragraphs']
open(os.path.join(ROOT, 'script', 'SINGLE_PROMPT_GOOGLE_TTS.txt'), 'w').write(HEAD + '\n' + '\n\n'.join(p['text'] for p in P) + '\n')
open(os.path.join(ROOT, 'script', 'NARRATION_TA_LABELLED.txt'), 'w').write(
    '\n\n'.join(f"[{p['id']}] (scene {p['scene']}, {len(p['text'])} chars)\n{p['text']}" for p in P) + '\n')
print('wrote script/SINGLE_PROMPT_GOOGLE_TTS.txt and script/NARRATION_TA_LABELLED.txt')
