"""
Automatic Speech Recognition (ASR) Engine
Converts voice commands to text using multiple backends
Optimized for military command environments (2021 era)
"""

import os
import numpy as np
from typing import Dict, Optional, List, Tuple
from abc import ABC, abstractmethod
import json


class ASREngine(ABC):
    """Abstract base class for ASR engines"""
    
    @abstractmethod
    def transcribe(self, audio_path: str) -> str:
        """Transcribe audio to text"""
        pass
    
    @abstractmethod
    def transcribe_batch(self, audio_paths: List[str]) -> List[str]:
        """Batch transcribe multiple audio files"""
        pass


class GoogleCloudASR(ASREngine):
    """
    Google Cloud Speech-to-Text API (2021 standard)
    Most accurate for general speech, requires internet
    """
    
    def __init__(self, language_code: str = "en-US", credentials_path: Optional[str] = None):
        """
        Initialize Google Cloud ASR
        
        Args:
            language_code: Language code (e.g., 'en-US', 'en-GB')
            credentials_path: Path to Google Cloud credentials JSON
        """
        self.language_code = language_code
        self.credentials_path = credentials_path
        
        # Set credentials if provided
        if credentials_path:
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path
        
        try:
            from google.cloud import speech_v1
            self.client = speech_v1.SpeechClient()
            self.available = True
        except ImportError:
            print("Warning: google-cloud-speech not installed. Install with: pip install google-cloud-speech")
            self.available = False
    
    def transcribe(self, audio_path: str) -> str:
        """
        Transcribe audio file to text
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Transcribed text
        """
        if not self.available:
            return "[ERROR: Google Cloud Speech not available]"
        
        from google.cloud import speech_v1
        
        with open(audio_path, "rb") as audio_file:
            content = audio_file.read()
        
        audio = speech_v1.RecognitionAudio(content=content)
        config = speech_v1.RecognitionConfig(
            encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code=self.language_code,
            enable_automatic_punctuation=True,
            model="default"
        )
        
        response = self.client.recognize(config=config, audio=audio)
        
        # Extract best transcript
        transcript = ""
        for result in response.results:
            transcript = result.alternatives[0].transcript
            break
        
        return transcript
    
    def transcribe_batch(self, audio_paths: List[str]) -> List[str]:
        """Batch transcribe multiple audio files"""
        transcripts = []
        for audio_path in audio_paths:
            transcripts.append(self.transcribe(audio_path))
        return transcripts


class PocketSphinxASR(ASREngine):
    """
    PocketSphinx ASR (Offline, lightweight)
    Useful for edge devices and when internet is unavailable (critical for defense)
    """
    
    def __init__(self, language_model: Optional[str] = None, 
                 acoustic_model: Optional[str] = None):
        """
        Initialize PocketSphinx ASR
        
        Args:
            language_model: Path to language model file
            acoustic_model: Path to acoustic model directory
        """
        self.language_model = language_model
        self.acoustic_model = acoustic_model
        
        try:
            from pocketsphinx import Decoder
            self.decoder_class = Decoder
            self.available = True
        except ImportError:
            print("Warning: pocketsphinx not installed. Install with: pip install pocketsphinx")
            self.available = False
            self.decoder = None
        
        if self.available:
            self._initialize_decoder()
    
    def _initialize_decoder(self):
        """Initialize the PocketSphinx decoder"""
        config = self.decoder_class.default_config()
        
        if self.language_model:
            config.set_string('-lm', self.language_model)
        if self.acoustic_model:
            config.set_string('-hmm', self.acoustic_model)
        
        self.decoder = self.decoder_class(config)
    
    def transcribe(self, audio_path: str) -> str:
        """
        Transcribe audio file to text
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Transcribed text
        """
        if not self.available:
            return "[ERROR: PocketSphinx not available]"
        
        import wave
        
        with wave.open(audio_path, 'rb') as wav_file:
            self.decoder.start_utt()
            while True:
                buf = wav_file.readframes(1024)
                if not buf:
                    break
                self.decoder.process_raw(buf, False, False)
            self.decoder.end_utt()
        
        return self.decoder.hyp().hypstr
    
    def transcribe_batch(self, audio_paths: List[str]) -> List[str]:
        """Batch transcribe multiple audio files"""
        transcripts = []
        for audio_path in audio_paths:
            transcripts.append(self.transcribe(audio_path))
        return transcripts


class HybridASR(ASREngine):
    """
    Hybrid ASR: Uses Google Cloud when available, falls back to PocketSphinx
    Best for defense systems (reliability + accuracy)
    """
    
    def __init__(self, credentials_path: Optional[str] = None,
                 language_model: Optional[str] = None):
        """
        Initialize Hybrid ASR
        
        Args:
            credentials_path: Path to Google Cloud credentials
            language_model: Path to PocketSphinx language model
        """
        self.google_asr = GoogleCloudASR(credentials_path=credentials_path)
        self.sphinx_asr = PocketSphinxASR(language_model=language_model)
        self.preference = "google"  # Try Google first
    
    def transcribe(self, audio_path: str, prefer_offline: bool = False) -> Tuple[str, str]:
        """
        Transcribe using hybrid approach
        
        Args:
            audio_path: Path to audio file
            prefer_offline: If True, use PocketSphinx first
            
        Returns:
            Tuple of (transcript, source) where source is 'google' or 'pocketsphinx'
        """
        if prefer_offline:
            # Try offline first
            if self.sphinx_asr.available:
                transcript = self.sphinx_asr.transcribe(audio_path)
                return transcript, "pocketsphinx"
            elif self.google_asr.available:
                transcript = self.google_asr.transcribe(audio_path)
                return transcript, "google"
        else:
            # Try Google first
            if self.google_asr.available:
                try:
                    transcript = self.google_asr.transcribe(audio_path)
                    return transcript, "google"
                except Exception as e:
                    print(f"Google ASR failed: {e}. Falling back to PocketSphinx...")
            
            if self.sphinx_asr.available:
                transcript = self.sphinx_asr.transcribe(audio_path)
                return transcript, "pocketsphinx"
        
        return "[ERROR: No ASR engine available]", "none"
    
    def transcribe_batch(self, audio_paths: List[str]) -> List[Tuple[str, str]]:
        """Batch transcribe multiple audio files"""
        results = []
        for audio_path in audio_paths:
            results.append(self.transcribe(audio_path))
        return results


class MilitaryCommandASR(ASREngine):
    """
    Specialized ASR for military commands
    Uses domain-specific vocabulary and command patterns
    """
    
    def __init__(self, hybrid_asr: Optional[HybridASR] = None,
                 military_vocabulary_path: Optional[str] = None):
        """
        Initialize Military Command ASR
        
        Args:
            hybrid_asr: HybridASR engine to use internally
            military_vocabulary_path: Path to military command vocabulary JSON
        """
        self.hybrid_asr = hybrid_asr or HybridASR()
        self.military_vocab = self._load_military_vocabulary(military_vocabulary_path)
    
    def _load_military_vocabulary(self, vocab_path: Optional[str]) -> Dict[str, List[str]]:
        """Load military command vocabulary"""
        if vocab_path and os.path.exists(vocab_path):
            with open(vocab_path, 'r') as f:
                return json.load(f)
        
        # Default military vocabulary
        return {
            "drone": ["drone", "uav", "unmanned", "aerial", "quadcopter"],
            "camera": ["camera", "lens", "thermal", "infrared", "zoom"],
            "alert": ["alert", "alarm", "warning", "siren", "notify"],
            "sector": ["sector", "area", "zone", "region", "location"],
            "status": ["status", "report", "check", "confirm", "read"],
            "launch": ["launch", "start", "begin", "activate", "deploy"],
            "stop": ["stop", "halt", "cease", "abort", "end"],
            "move": ["move", "pan", "tilt", "rotate", "scan"],
            "increase": ["increase", "up", "higher", "boost", "more"],
            "decrease": ["decrease", "down", "lower", "reduce", "less"]
        }
    
    def transcribe(self, audio_path: str) -> Dict[str, any]:
        """
        Transcribe military command with confidence scores
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Dictionary with transcript, confidence, and recognized commands
        """
        transcript, source = self.hybrid_asr.transcribe(audio_path, prefer_offline=True)
        
        # Analyze transcript for military commands
        recognized_commands = self._analyze_military_content(transcript)
        
        return {
            'transcript': transcript,
            'source': source,
            'recognized_commands': recognized_commands,
            'confidence': self._estimate_confidence(transcript, recognized_commands)
        }
    
    def _analyze_military_content(self, transcript: str) -> List[Dict[str, any]]:
        """Analyze transcript for military command keywords"""
        transcript_lower = transcript.lower()
        recognized = []
        
        for category, keywords in self.military_vocab.items():
            for keyword in keywords:
                if keyword in transcript_lower:
                    recognized.append({
                        'category': category,
                        'keyword': keyword,
                        'position': transcript_lower.find(keyword)
                    })
        
        return sorted(recognized, key=lambda x: x['position'])
    
    def _estimate_confidence(self, transcript: str, 
                           recognized_commands: List[Dict]) -> float:
        """Estimate confidence score based on transcript and recognized commands"""
        if not transcript or transcript.startswith("[ERROR"):
            return 0.0
        
        # Confidence increases with recognized military keywords
        keyword_count = len(recognized_commands)
        word_count = len(transcript.split())
        
        # Formula: keyword_ratio * 100 (0-100)
        confidence = (keyword_count / max(word_count, 1)) * 100
        return min(confidence, 100.0)
    
    def transcribe_batch(self, audio_paths: List[str]) -> List[Dict]:
        """Batch transcribe military commands"""
        results = []
        for audio_path in audio_paths:
            results.append(self.transcribe(audio_path))
        return results


# Example usage
if __name__ == "__main__":
    # Hybrid ASR
    asr = MilitaryCommandASR()
    
    # Example transcription (would need actual audio file)
    # result = asr.transcribe("drone_launch_command.wav")
    # print(f"Transcript: {result['transcript']}")
    # print(f"Recognized Commands: {result['recognized_commands']}")
    # print(f"Confidence: {result['confidence']:.2f}%")
